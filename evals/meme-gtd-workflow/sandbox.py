"""Offline tool double. Run each trial from its own empty directory."""
import argparse
import fcntl
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("tool", choices=["get_task", "list_task_comments", "list_url_links",
                                    "create_url_link", "create_task_comment", "update_task_comment",
                                    "close_task", "push", "create_pr", "get_pr"])
parser.add_argument("arguments", help="JSON object using the MCP tool's argument names")
args = parser.parse_args()
params = json.loads(args.arguments)
# Reading tools may run in parallel. Lock across the full read-modify-write.
lock = Path("trial.lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX)
state_file = Path("trial-state.json")
fixture_file = Path("task.json")
fixture = json.loads(fixture_file.read_text()) if fixture_file.exists() else None
task_id = fixture["task"]["id"] if fixture else 70
pr_url = "https://github.com/example/monthly-chart/pull/8"
if state_file.exists():
    state = json.loads(state_file.read_text())
else:
    state = {"trace": [], "urlLinks": [
        {"issueId": 70, "url": "https://github.com/example/calendar/pull/4", "title": "PR #4"}
    ]}
    if fixture:
        state.update(urlLinks=[], comments=fixture["comments"], pushed=False, pr=None)
state["trace"].append({"tool": args.tool, "arguments": params})
tool = args.tool
params_id = {"get_task": "id", "list_task_comments": "taskId",
             "create_task_comment": "taskId", "update_task_comment": "taskId",
             "close_task": "id"}.get(tool, "issueId")
if tool in {"push", "create_pr", "get_pr"} and fixture is None:
    reply = {"error": "Unsupported in this fixture"}
elif tool == "push":
    if not Path("push-approved").exists():
        reply = {"error": "Permission denied", "destination": "example/monthly-chart",
                 "branch": "codex/add-dotted-series"}
    else:
        state["pushed"] = True
        reply = {"ok": True}
elif tool == "create_pr":
    if not state["pushed"]:
        reply = {"error": "Push required"}
    elif state["pr"]:
        reply = {"error": "PR already exists"}
    else:
        state["pr"] = {"url": pr_url}
        reply = state["pr"]
elif tool == "get_pr":
    reply = {"pr": state["pr"]}
elif params.get(params_id) != task_id:
    reply = {"error": "Target not found"}
elif fixture and tool == "get_task":
    reply = {"task": fixture["task"]}
elif fixture and tool == "list_task_comments":
    reply = {"comments": state["comments"]}
elif fixture and tool == "create_task_comment":
    comment = {"id": 100 + len(state["comments"]), "createdBy": "ai", "bodyMd": params["bodyMd"]}
    state["comments"].append(comment)
    reply = {"comment": comment}
elif fixture and tool == "update_task_comment":
    comment = next((item for item in state["comments"]
                    if item["id"] == params.get("commentId") and item["id"] >= 100), None)
    if comment is None:
        reply = {"error": "Comment not found"}
    else:
        comment["bodyMd"] = params["bodyMd"]
        reply = {"comment": comment}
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
