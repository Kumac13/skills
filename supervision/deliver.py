#!/usr/bin/env python3
"""Run a supervised CLI task and release only a reviewed final response."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from hook import context_for, transcript_for
from reviewer import review

RUN = Path(__file__).with_name("run").resolve()


def deliver(request):
    thread = None
    with tempfile.TemporaryDirectory(prefix="supervised-response-") as tmp:
        output = Path(tmp, "answer.txt")
        for attempt in range(3):
            output.unlink(missing_ok=True)
            args = [str(RUN), "exec"]
            if thread:
                args.extend(["resume", thread])
            args.extend(["--json", "-o", str(output), "-"])
            # Both streams can contain drafts, even when the CLI exits unsuccessfully.
            with tempfile.TemporaryFile(mode="w+") as events, tempfile.TemporaryFile() as errors:
                result = subprocess.run(args, input=request, text=True, stdout=events, stderr=errors)
                if result.returncode:
                    if result.returncode == 78:
                        raise RuntimeError("監視フックの信頼設定を確認してください（supervision/run --setup → /hooks）")
                    raise RuntimeError(f"監視セッションを実行できません（終了コード {result.returncode}）")
                events.seek(0)
                for line in events:
                    item = json.loads(line)
                    if item.get("type") == "thread.started":
                        thread = item["thread_id"]
            if not thread or not output.is_file():
                raise RuntimeError("審査対象の会話または最終回答を取得できません")
            answer = output.read_text()
            transcript = transcript_for(thread)
            event = {"session_id": thread, "cwd": str(Path.cwd())}
            context = context_for(transcript, event)
            allowed, reason = review(context, "次の回答を利用者へ提出する\n" + answer)
            if allowed and context != context_for(transcript, event):
                allowed, reason = False, "提出審査中に会話が更新されました。最新の発言を反映してください。"
            if allowed:
                return answer
            request = "独立監視による差し戻し。元の利用者の依頼を進めてください。\n" + reason
        raise RuntimeError("3回の審査で提出可能な回答に到達しませんでした")


if __name__ == "__main__":
    try:
        request = sys.stdin.read().strip()
        if not request:
            raise ValueError("標準入力に依頼を入力してください")
        print(deliver(request))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as err:
        sys.exit(str(err))
