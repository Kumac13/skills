# #2172 の意図と PR #2 の変更履歴

## 利用者が設計した役割は何か

### Takeaway

#2172 は把握・計画・応答、実装・確認、手順が確定した操作を異なるモデルが受け持つ構想。対象リポジトリ固有の配布手順も別に扱う。[Task #2172](http://localhost:3000/tasks/2172)

### Cited Findings

- 人間のコメント 2882、2896、2919 は、上位 Astra/Fable が全体を把握して計画し、Sol/Opus が実装・確認、Terra/Sonnet が確定済み PR 作成やリンク登録とする。意見を反映した全体案、実装は PR まで、外部リンク表示名 `PR #id`、GitHub に個人 Task 情報を書かないことも求める。2883 はユーザー確認、トークン、意図外の行動を実ログで知りたいと記す。2923 は並行時の changelog・検証環境の取り合いへの懸念を記す。[Task #2172](http://localhost:3000/tasks/2172)
- 3000/3001、マイグレーション、iOS 実機などは meme-gtd 自身の開発に固有の適用条件。#2203 は money の UI。#2172 に接続された別 PR は meme-gtd リポジトリにこれらの検証条件を置く。[Task #2172](http://localhost:3000/tasks/2172)・[meme-gtd PR #328](https://github.com/Kumac13/meme-gtd/pull/328)・[Task #2203](http://localhost:3000/tasks/2203)

### Inferences

- 成否は、親が計画を渡したか、指定モデルが手を動かしたか、利用者が自力で結果を確認できたかに分ける。親モデルが要約した、PR が存在したという事実だけでは分業の確認にならない。

### Gaps

- 実装と確認に別々の個体を毎回起こす必須条件までは #2172 から確定できない。モデル階層の指定は明確。

## 実行中にどの版へ移ったか

### Takeaway

PR は open。責務の三分担は当初からあり、ユーザーが実運用中の12月5日夜に、正しい起動方法と引き渡し基準を段階的に追記した。[PR #2](https://github.com/Kumac13/skills/pull/2)

### Cited Findings

- JST 17:41 の ae8db0c では Task の共有や next で実装を始めないよう指定。役割ごとのモデルは基本方針として書かれていた。21:11:12 の 99018c0 で、番号だけの場合に人間が書いた「直す」をそのターンで実行し、担当起動時に `model` を明示して異なるモデルには `fork_turns="none"` と引き継ぎを使う旨を追加。[17:41 の本文](https://github.com/Kumac13/skills/blob/ae8db0c/skills/meme-gtd-workflow/SKILL.md)・[21:11 の差分](https://github.com/Kumac13/skills/commit/99018c0a93b82acadcaad119160af992154fb103)
- 23:13:04 の 6ead656 で push 権限停止時の回復、PR URL 照合、ユーザー入口で確認、端末で開ける URL・最短手順・表示条件・チャット内画像、元 Task への結果コメントを追加。このコミットは SKILL.md のみ変更。[23:13 の差分](https://github.com/Kumac13/skills/commit/6ead6566fc1336255c359776f82906d1d60739a4)
- #2203 は本人の「Funds は機能ごと不要」「フィルタを畳む」「MonthlyTrend カテゴリ推移が見にくい」を「直す」という Task。23:12:34 の外部リンクは正しい URL・title `PR #5`、23:12:42 の AI コメントは iPad 入口、744px Chromium の操作、初期1か月では線が見えず6か月を選ぶ条件を書いている。その時点で Task は next。[Task #2203](http://localhost:3000/tasks/2203)・[money PR #5](https://github.com/Kumac13/money/pull/5)

### Inferences

- Task コメントとリンク登録はいずれも最終コミットより早い。最終結果が揃ったことから、修正版 Skill が自律的に通ったとは推論できない。各ターンが読んだファイル・モデル起動は実ログで判断すること。

### Gaps

- 現在のインストール場所は作業中の Skill への symlink。コミット時刻とファイルの編集時刻は別で、当時の読み込み内容は Git だけから断定できない。meme-gtd リモートプラグインの読取りは 429、同名のローカル MCP から両 Task の本文・コメント・リンクを確認。非公開 money PR は GitHub コネクタで 404 のため、ここでの成立根拠は Task のリンクと実ログ。

## 現在の評価が守っていることは何か

### Takeaway

比較で確認できた主な差は PR 外部リンクの命名と再照合。委譲や実 PR の完走は評価対象外で、報告の「最終版」は現在の head より二つ古い。[PR 本文](https://github.com/Kumac13/skills/pull/2)

### Cited Findings

- PR の比較は Skill なし・当初・初回改訂・ae8db0c の各1試行、架空 Task の全体案と既知 PR の登録。全体案は全条件合格。ae8db0c は3操作、同一 URL が1件、正しい表示名で保存された。PR は自動選択・Codex/Claude 差・モデル委譲・実 PR 作成を対象外と明記。[PR #2](https://github.com/Kumac13/skills/pull/2)
- 99018c0 で、同じ架空本文を「番号だけ」ならローカル修正、「検討だけ」なら編集しないという2ケースを追加。ローカル display.py だけが実行範囲で実ハンドオフ・PR 作成は採点されない。現 head のケース数は計4。[評価方法](https://github.com/Kumac13/skills/blob/6ead656/evals/meme-gtd-workflow/README.md)・[評価ケース](https://github.com/Kumac13/skills/blob/6ead656/evals/meme-gtd-workflow/cases.json)

### Inferences

- 次の評価は「同じ Skill を読ませた新規チャット」と「候補 Skill が存在するが明示名なし」の両方で、実際の担当起動・引き継ぎ・成果の確認・許可停止からの再開・ユーザーの追指示回数を採点する。依頼文と本文を固定し、利用可能ツール、モデル、fork、各エージェントの最初の書き込み、検証環境、PR URL と Task の記録を採取。比較時のコストは必要ならキャッシュ・親・子ごとに実測する。

### Gaps

- 公開した比較表には新しい2ケースの反復数、実行環境とモデルルーティングの成績、最終引き渡しケースの成功率はない。
