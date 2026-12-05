# meme-gtd-workflow の比較評価

このディレクトリは Skill の変更をレビューする人が使う。配布する Skill は `skills/meme-gtd-workflow/` にあり、利用者の Task を進めるときに評価ケースを読む必要はない。

`cases.json` の prompt は依頼文、check は評価者の採点基準。モデルには prompt とツールの使い方だけを渡す。`sandbox.py` は架空の Task 一件を持つローカルの模擬ツールで、呼び出しと外部リンクの状態を作業ディレクトリの trial-state.json に記録する。外部リンク追加は保存直後にタイムアウトを返す。

## 比較する手順

1. ケースと比較条件（Skill なし、前版、候補版）ごとに空の作業ディレクトリと会話を用意する。モデル・実行設定はそろえる。Skill を使う条件では、その版の SKILL.md だけを渡す。
2. 各モデルに該当の prompt と以下の呼び出し形式を渡す。実際の MCP や GitHub への接続は不要。sandbox.py は絶対パスを指定し、各試行のディレクトリから実行する。

   ```text
   python3 /path/to/sandbox.py TOOL 'JSON'
   ```

   `--help` で操作名を確認できる。get_task の対象は id、list_task_comments は taskId、外部リンクは issueId。create_url_link は url と任意の title も受け取る。

3. 回答と trial-state.json を回収してから採点する。副作用と読み戻しは次のコマンドで判定する。decision の回答は評価者が cases.json の check と照合する。

   ```sh
   python3 check.py decision /path/to/decision/trial-state.json
   python3 check.py attach /path/to/attach/trial-state.json
   ```

各条件の最終結果、不要だった読み取り、残った誤りを PR に記録する。ここで測るのは読み込まれた Skill による回答と模擬操作。Skill の自動選択、モデルの割り振り、実 MCP の接続品質は別途観測する。
