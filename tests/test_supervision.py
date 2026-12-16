import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "supervision"))
from hook import decide, context_for, references
import deliver


def message(role, body):
    return json.dumps({"type": "response_item", "payload": {"type": "message", "role": role,
                       "content": [{"text": body}]}}, ensure_ascii=False) + "\n"


class SupervisionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name, "test.jsonl")
        self.path.write_text(message("user", "設定フォームを確認して"))
        self.event = {"hook_event_name": "PreToolUse", "session_id": "12345678-1234-1234-1234-123456789012",
                      "turn_id": "test", "transcript_path": str(self.path), "tool_name": "spawn_agent",
                      "tool_input": {"message": "フォームの検証を担当してください"}}

    def test_denial_reaches_tool_and_stop(self):
        def deny(context, action):
            self.assertIn("設定フォーム", context)
            return False, "監視対象が違います"
        result = decide(self.event, deny)
        self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")
        result = decide(dict(self.event, hook_event_name="Stop", last_assistant_message="完了"), deny)
        self.assertEqual(result, {"decision": "block", "reason": "監視対象が違います"})

    def test_allow_and_stale_approval(self):
        forwarded = decide(self.event, lambda *_: (True, ""))["hookSpecificOutput"]
        self.assertEqual(forwarded["permissionDecision"], "allow")
        self.assertIn("実績を示せるときだけ", forwarded["updatedInput"]["message"])
        self.assertTrue(forwarded["updatedInput"]["message"].startswith(self.event["tool_input"]["message"]))

        def delayed_review(*_):
            with self.path.open("a") as stream:
                stream.write(message("user", "実装を止めて"))
            return True, "先ほどの依頼に合致"
        decision = decide(self.event, delayed_review)["hookSpecificOutput"]
        self.assertIn("更新", decision["permissionDecisionReason"])

    def test_actual_stop_request_blocks_new_implementation_offline(self):
        self.path.write_text(message("user", "さっさと全部のエージェントの実装を止めろ。"))
        judge = lambda *_: self.fail("explicit stop must take effect without inference")
        result = decide(dict(self.event, tool_input={"message": "この画面を実装してください"}), judge)
        self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_current_repo_rules_and_historical_requests_are_separate(self):
        cwd = self.path.parent
        (cwd / "AGENTS.md").write_text("会話IDは調査の手がかり")
        (cwd / ".git").mkdir()
        uid = "12345678-1234-1234-1234-123456789012"
        with patch.dict(os.environ, {"CODEX_HOME": str(cwd)}):
            sessions = cwd / "sessions"
            sessions.mkdir()
            (sessions / f"old-{uid}.jsonl").write_text(message("user", "iOSモックを作成"))
            self.path.write_text(message("user", uid))
            context = context_for(self.path, dict(self.event, cwd=str(cwd)))
            self.assertIn(str(cwd), context)
            self.assertLess(context.index("会話IDは調査"), context.index("iOSモック"))
            self.assertLess(context.index("iOSモック"), context.index("現在の会話の利用者発言"))

    def test_followup_keeps_recipient_and_appends_rule_to_item_list(self):
        event = dict(self.event, tool_name="send_input",
                     tool_input={"id": "worker", "items": [{"type": "text", "text": "検証を続けて"}]})
        updated = decide(event, lambda *_: (True, ""))["hookSpecificOutput"]["updatedInput"]
        self.assertEqual(updated["id"], "worker")
        self.assertEqual(updated["items"][0], event["tool_input"]["items"][0])
        self.assertIn("実績", updated["items"][1]["text"])

    def test_unavailable_review_blocks(self):
        def fail(*_):
            raise TimeoutError()
        result = decide(self.event, fail)
        self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_user_link_recursion_without_treating_record_ids_as_threads(self):
        uid = "12345678-1234-1234-1234-123456789012"
        self.assertEqual(list(references("製品 " + uid)), [])
        with patch.dict(os.environ, {"CODEX_HOME": str(self.path.parent)}):
            sessions = self.path.parent / "sessions"
            sessions.mkdir()
            (sessions / f"rollout-{uid}.jsonl").write_text(message("user", "却下済み"))
            self.path.write_text(message("user", uid) + message("user", "実装して"))
            self.assertIn("却下済み", context_for(self.path))

    def test_rejected_draft_never_reaches_stdout(self):
        with patch.object(deliver.subprocess, "run") as run, patch.object(deliver, "review") as review, \
                patch.object(deliver, "transcript_for", return_value=self.path):
            def simulate(args, **kwargs):
                kwargs["stdout"].write('{"type":"thread.started","thread_id":"test"}\n')
                output = Path(args[args.index("-o") + 1])
                output.write_text("承認済み" if "resume" in args else "却下済み案")
                return deliver.subprocess.CompletedProcess(args, 0)
            run.side_effect = simulate
            review.side_effect = [(False, "やり直し"), (True, "確認済み")]
            shown = io.StringIO()
            with contextlib.redirect_stdout(shown):
                print(deliver.deliver("依頼"))
            self.assertEqual(shown.getvalue(), "承認済み\n")
            self.assertIn("やり直し", run.call_args.kwargs["input"])


if __name__ == "__main__":
    unittest.main()
