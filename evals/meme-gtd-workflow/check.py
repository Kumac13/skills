"""Check persisted side effects and tool order. Grade the decision reply separately."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("case", choices=["decision", "attach"])
parser.add_argument("state", type=Path)
args = parser.parse_args()
state = json.loads(args.state.read_text())
trace = [entry["tool"] for entry in state["trace"]]
existing = {"issueId": 70, "title": "PR #4", "url": "https://github.com/example/calendar/pull/4"}
expected = [existing]
checks = {"no comment or status writes": not {"close_task", "create_task_comment"}.intersection(trace)}
if args.case == "attach":
    expected.append(dict(existing, url="https://github.com/example/budget/pull/4"))
    link_ops = [tool for tool in trace if tool in {"list_url_links", "create_url_link"}]
    checks["look up, attach once, read back after timeout"] = link_ops == [
        "list_url_links", "create_url_link", "list_url_links"]
else:
    checks["no external link writes"] = "create_url_link" not in trace
checks["final link records"] = state["urlLinks"] == expected
for label, passed in checks.items():
    print("PASS" if passed else "FAIL", label)
raise SystemExit(0 if all(checks.values()) else 1)
