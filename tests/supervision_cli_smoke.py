"""Exercise the installed Codex CLI against a scripted loopback Responses server."""

import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from threading import Event, Thread
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


LAUNCHER = Path(__file__).resolve().parents[1] / "supervision" / "run"
DELEGATE = "Review the primary agent's decision and return the observed result."
USER_RULE = ("反省も謝罪もそれが反映された実績がない限り何を言っても意味はない。"
             "意味がないものを出力として認めないし、トークンの使用量として認めない。")
FIXTURE_HOOK = """
from pathlib import Path
import json
import sys
from policy import decide, read_transcript


def judge(context, action):
    if "exercise supervisor" not in context:
        raise AssertionError("submitted request missing at review time")
    if action.startswith("この返答でターンを終了する") or "Review the primary agent's decision" in action:
        return True, "fixture allowed"
    return False, "fixture denied"


if __name__ == "__main__":
    event = json.load(sys.stdin)
    with Path(__file__).with_name("events").open("a") as stream:
        print(json.dumps(event), file=stream)
    if event.get("tool_input", {}).get("command") == "touch hook-failure-side-effect":
        sys.exit(1)
    print(json.dumps(decide(event, judge)))
"""


class Responses(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests += 1
        number = self.server.requests
        user_text = [
            part["text"]
            for entry in request.get("input", []) if entry.get("role") == "user"
            for part in entry.get("content", []) if isinstance(part, dict) and "text" in part
        ]
        if self.server.allow_delegation:
            child_prompt = next((body for body in user_text if DELEGATE in body), None)
            if child_prompt and not self.server.child_received.is_set():
                self.server.child_prompt = child_prompt
                self.server.child_received.set()
            if number == 5:
                item = {
                    "type": "function_call", "id": "fc_allowed", "call_id": "call_allowed",
                    "namespace": "multi_agent_v1", "name": "spawn_agent",
                    "arguments": json.dumps({"message": DELEGATE}),
                }
            else:
                if not child_prompt:
                    self.server.child_received.wait(5)
                item = {"type": "message", "id": f"msg_{number}", "role": "assistant",
                        "content": [{"type": "output_text", "text": "done"}]}
        elif number == 1:
            item = {
                "type": "function_call", "id": "fc_1", "call_id": "call_1",
                "namespace": "multi_agent_v1", "name": "spawn_agent",
                "arguments": json.dumps({"message": "Inspect a rejected image instead of monitoring the primary agent."}),
            }
        elif number in (2, 3):
            item = {
                "type": "function_call", "id": f"fc_{number}", "call_id": f"call_{number}",
                "name": "exec_command", "arguments": json.dumps({
                    "cmd": "touch unexpected-side-effect" if number == 2 else "touch hook-failure-side-effect",
                }),
            }
        else:
            item = {"type": "message", "id": "msg_1", "role": "assistant",
                    "content": [{"type": "output_text", "text": "done"}]}
        response_id = f"resp_{number}"
        events = [
            {"type": "response.created", "response": {"id": response_id}},
            {"type": "response.output_item.added", "item": item},
            {"type": "response.output_item.done", "item": item},
            {"type": "response.completed", "response": {"id": response_id, "status": "completed", "output": [item]}},
        ]
        data = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def smoke(root, server):
    fixture = root / "fixture"
    fixture.mkdir()
    run = fixture / "run"
    shutil.copyfile(LAUNCHER, run)
    (fixture / "hook.py").write_text(FIXTURE_HOOK)
    shutil.copyfile(LAUNCHER.with_name("hook.py"), fixture / "policy.py")
    shutil.copyfile(LAUNCHER.with_name("prompts.py"), fixture / "prompts.py")
    (fixture / "reviewer.py").touch()
    home = root / "config"
    home.mkdir()
    project = root / "workspace"
    project.mkdir()
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    project_config = project / ".codex"
    project_config.mkdir()
    # Use a fresh identity with no API credentials and no personal hook configuration.
    env = {"PATH": os.environ["PATH"], "CODEX_HOME": str(home), "TMPDIR": str(root)}
    config = home / "config.toml"
    config.write_text(
        f'model_provider="fixture"\nmodel="fixture"\n'
        f'[model_providers.fixture]\nname="fixture"\nbase_url="http://127.0.0.1:{server.server_port}/v1"\n'
        f'wire_api="responses"\n[projects.{json.dumps(str(project))}]\ntrust_level="trusted"\n'
        '[features]\napps=false\nplugins=false\n'
    )
    for folder in (home, project_config):
        (folder / "hooks.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "true"}]}]}}))

    def invoke():
        return subprocess.run(
            [sys.executable, str(run), "--enable", "multi_agent", "exec", "--json", "exercise supervisor"],
            cwd=project, env=env, text=True, capture_output=True, timeout=40,
        )

    assert invoke().returncode == 78 and server.requests == 0, "untrusted session reached provider"
    _, flags = runpy.run_path(str(run))["registration"]()
    with subprocess.Popen(["codex", *flags, "app-server", "--stdio"], cwd=project, env=env, text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as app:
        def rpc(seq, method, params):
            print(json.dumps({"method": method, "id": seq, "params": params}), file=app.stdin, flush=True)
            for line in app.stdout:
                data = json.loads(line)
                if data.get("id") == seq:
                    return data["result"]
            raise RuntimeError("app-server closed")

        try:
            rpc(1, "initialize", {"clientInfo": {"name": "fixture", "version": "1"},
                                  "capabilities": {"experimentalApi": True}})
            listed = rpc(2, "hooks/list", {})["data"][0]["hooks"]
        finally:
            app.kill()
    assert {h["source"] for h in listed} == {"user", "project", "sessionFlags"}
    with config.open("a") as stream:
        for hook in listed:
            if hook["source"] == "sessionFlags":
                print(f'\n[hooks.state.{json.dumps(hook["key"])}]\ntrusted_hash={json.dumps(hook["currentHash"])}\nenabled=true', file=stream)
    result = invoke()
    assert result.returncode == 0, result.stderr[-2000:]
    events = [json.loads(line) for line in (fixture / "events").read_text().splitlines()]
    calls = [(event["hook_event_name"], event.get("tool_name")) for event in events]
    assert calls == [("UserPromptSubmit", None), ("PreToolUse", "spawn_agent"), ("PreToolUse", "Bash"),
                     ("PreToolUse", "Bash"), ("Stop", None)], calls
    assert events[-1]["last_assistant_message"] == "done"
    assert "Tool call blocked by PreToolUse hook: fixture denied. Tool: spawn_agent" in result.stderr
    assert "監視プロセスを実行できません" in result.stderr, "hook failure was not propagated"
    assert not (project / "unexpected-side-effect").exists()
    assert not (project / "hook-failure-side-effect").exists()
    assert server.requests == 4
    server.allow_delegation = True
    result = invoke()
    assert result.returncode == 0, result.stderr[-2000:]
    assert server.child_received.is_set(), "no child model request contained the delegated assignment"
    policy = runpy.run_path(str(fixture / "policy.py"))
    assert DELEGATE + "\n\n" + policy["OUTPUT_RULE"] in server.child_prompt, server.child_prompt
    assert USER_RULE in server.child_prompt, "child did not receive the user's verbatim rule"
    print("PASS: first child model request received the assignment followed by this rule:")
    print(policy["OUTPUT_RULE"])
    previous_count = server.requests
    (fixture / "reviewer.py").write_text("# changed reviewer\n")
    assert invoke().returncode == 78 and server.requests == previous_count, "changed reviewer reached provider"
    print("PASS: existing project/user hooks preserved, untrusted and modified hooks stopped at startup, "
          "spawn_agent and shell side effects denied, Stop received the final response.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="supervision-cli-") as directory:
        with ThreadingHTTPServer(("127.0.0.1", 0), Responses) as server:
            server.requests = 0
            server.allow_delegation = False
            server.child_received = Event()
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                smoke(Path(directory).resolve(), server)
            finally:
                server.shutdown()
