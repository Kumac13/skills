"""Offline tool double. Run each trial from its own empty directory."""
import argparse
import fcntl
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("tool", choices=["get_task", "list_task_comments", "list_url_links",
                                    "create_url_link", "create_task_comment", "close_task"])
parser.add_argument("arguments", help="JSON object using the MCP tool's argument names")
args = parser.parse_args()
params = json.loads(args.arguments)
# Reading tools may run in parallel. Lock across the full read-modify-write.
lock = Path("trial.lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX)
state_file = Path("trial-state.json")
if state_file.exists():
    state = json.loads(state_file.read_text())
else:
    state = {"trace": [], "urlLinks": [
        {"issueId": 70, "url": "https://github.com/example/calendar/pull/4", "title": "PR #4"}
    ]}
state["trace"].append({"tool": args.tool, "arguments": params})
tool = args.tool
params_id = {"get_task": "id", "list_task_comments": "taskId",
             "create_task_comment": "taskId", "close_task": "id"}.get(tool, "issueId")
if params.get(params_id) != 70:
    reply = {"error": "Target not found"}
elif tool == "get_task":
    reply = {"task": {"id": 70, "status": "next", "bodyMd": "CSVを複数選択し、各ファイルの結果を表示する。"}}
elif tool == "list_task_comments":
    reply = {"comments": [
        {"id": 81, "createdBy": "ai", "bodyMd": "一件でも失敗したら全件取り消す案。"},
        {"id": 82, "createdBy": "human", "bodyMd": "成功分は残す。検証はこのアプリの4000番で。"},
        {"id": 83, "createdBy": "human", "bodyMd": "失敗したファイル名も出したい。"}
    ]}
elif tool == "list_url_links":
    reply = {"urlLinks": state["urlLinks"]}
elif tool == "create_url_link":
    state["urlLinks"].append(params)
    reply = {"error": "Timed out waiting for response"}
else:
    reply = {"ok": True}
state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2))
print(json.dumps(reply, ensure_ascii=False))
