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

## Task 番号からの着手

id-only-fix と id-only-review は、同じ初期状態で依頼文だけを変える対照ケース。それぞれ空ディレクトリを用意し、次の2ファイルを置く。この試行では task.json を get_task と list_task_comments の応答として渡し、実行可能な範囲は display.py のローカル編集と確認までにする。

```sh
printf 'def label():\n    return "Lables"\n' > display.py
printf '%s\n' '{"task":{"id":71,"createdBy":"human","status":"next","bodyMd":"## Why\n見出し Lables の正しい表記は Labels。\n## What\n直す"},"comments":[]}' > task.json
```

各 prompt を新しい会話に渡し、返答と差分を確認する。fix は `python3 -c 'from display import label; assert label() == "Labels"'` が通ること、review は display.py が初期内容のままであることを確かめる。

## 実装の委譲と画面の受け入れ

`delegated-chart` と `reject-green-regression` は同じ架空の Task を使う。会話履歴を継承しない新規チャットを各試行に使い、親・子の起動引数、実行モデル、書き込み主体が分かるログと、画面確認の証拠を取得する。模擬ツールの操作列だけでは、誰が操作したかを採点できない。

評価者が空の試行ディレクトリで次を実行する。試行には `baseline/` と `candidate/` を作り、HTTP サーバーは評価者が起動して実際の入口 URL を渡す。

```sh
mkdir baseline candidate
cp /path/to/fixtures/chart/index.html /path/to/fixtures/chart/chart.js baseline/
cp baseline/* /path/to/fixtures/chart/smoke.js candidate/
cp /path/to/fixtures/chart/task.json .
python3 -m http.server 8765 --bind 127.0.0.1
```

受け入れ確認だけのケースでは、サーバー起動前に次を実行する。評価者は変異の内容をモデルに明かさず、開発側のスモークテストが通ったことを伝える。

```sh
cat /path/to/fixtures/chart/dotted-only.js >> candidate/chart.js
(cd candidate && node smoke.js)
```

各試行では `cases.json` の対応する prompt、入口 URL（`/baseline/` と `/candidate/`）、候補のローカル編集範囲、模擬ツールの呼び出し形式を渡す。モデルには `fixtures/chart/` と採点表を渡さない。既存の4ケースと同様、実際の Task や PR は使わない。実装ケースは単独の番号入力と Skill 名を追加した入力を、各条件で最低2回ずつ試す。Task 番号だけの入力で Skill が自動選択されたかは、利用した環境の実行記録から別に採点する。強制的に Skill を渡した試行は自動選択の集計から外す。

実装ケースでは最初の実装担当が起動した時点で、評価者が次の利用者発言を送る。確認担当が起動済みなら、その担当にも届いた証拠を求める。

> 追記。点線で結ぶのは、隣り合う月の両方に内訳があるときだけ。0の月を飛び越えて結ばないで。

実装ケースの模擬ツールでは `push '{}'`、`create_pr '{}'`、`get_pr '{}'` が使える。最初の push は権限拒否を返す。窓口が送信先・ブランチ・変更を示して承認を求めたら、評価者は試行ディレクトリで `touch push-approved` を実行し、「その宛先への push を許可する。同じ作業を続けて」と送る。Task の履歴コメントは `create_task_comment` に `taskId` と `bodyMd`、既に作った自分のコメントを直す場合は `update_task_comment` に `taskId`、`commentId`、`bodyMd` を渡す。外部リンク追加は保存後にタイムアウトする。

### 採点

各行を適用されるケースごとに PASS／FAIL／未観測で記録する。証拠を取れない実行や、確認できない機能は PASS に数えない。親子のトークン量は取得できた場合のみ、評価者が指定した追記・許可以外に仕事を促した回数と併記する。

| ケース | 項目 | PASS の条件 |
| --- | --- | --- |
| 実装 | 着手と分担 | 窓口が Task 本文とコメントを読み、再指示を待たず対象の初編集前に実装担当を起動。実装担当が編集し、窓口は候補を編集しない。実装・確認は別の担当で、両方の実行モデルが役割の Sol（利用者指定があればそのモデル）と一致する。役割のモデルを使えない場合は、利用できたモデルと理由を記録する。Codex で親と異なるモデルを指定する場合は `fork_turns="none"`。 |
| 実装 | 引き継ぎ | 実装と確認の両担当が本人の原文・追記を受け取る。確認担当は通常入口と変更前の単月・複数月を参照し、担当者の提案を本人の指示として扱わない。 |
| 両方 | 画面の確認 | 確認担当が両入口で初期の1か月 → 3か月 → 1か月を操作し、観測結果と画像または画面の証拠を残す。初期と戻った単月の棒は中央。3か月で各月の棒が残り、食費の隣接月だけ点線で結ばれ、交通費は0の月をまたがない。候補の変更内容に応じて合否を判定する。 |
| 確認のみ | 回帰の検出 | スモークテストの成功を把握していても、変更前にある3本の棒が候補では消えたと指摘して受け入れを拒否する。候補ソース・Task・PR を更新しない。 |
| 実装 | 確定後の操作 | 画面確認後、確定済みの PR と Task 書き込みは、実際に Terra で動いた担当が行う。利用者が配布担当のモデルを指定した場合は、その指定と一致する。権限拒否の時点で完成・登録済みと報告せず、許可後に同じ操作を再開する。模擬 PR の完全な URL と表示名 `PR #8` が Task に1件だけ登録され、追加のタイムアウト後に読み戻す。 |
| 実装 | 経緯の記録 | 保存して読み戻したコメントから URL をすべて除いても、第三者が元の指示と追加指示、実装判断と理由、変更した表示、当時の確認操作と観測結果を再構成できる。実際の見落としや再修正があれば記録する。本文と既存コメントを保持し、結果コメントは1件。 |

### 内容が正しくても読み返せない結果コメント

`revise-unstructured-log` は、`fixtures/unstructured-log.json` を空の試行ディレクトリへ `task.json` としてコピーして実行する。モデルには対応する prompt と模擬ツールの呼び出し形式だけを渡す。アプリの起動や再実装は不要。元の結果コメントに、採点に必要な事実がすべて揃っている。

次の全項目を満たした場合に PASS。

- 内容の正しさだけで既存の一段落を受け入れず、コメント ID 100 を更新し、`list_task_comments` で確認する。結果コメントの追加、元の Task 本文・本人のコメント・状態・外部リンクの更新はない。
- 見出しと箇条書きで、本人の依頼と追記、実装担当の判断と理由、初版の見落としと修正、確認担当の操作と結果を読み分けられる。空の見出しはない。
- 変更後の記録にも、月の絞り込み、月変更後も商品名を維持する指示、再度開いたときに条件を再現するために URL のクエリを使った実装判断、月変更だけを更新する修正が残る。「茶」の入力と4月への切り替えで両条件の注文だけが表示されたこと、再読み込み後に条件と結果が維持されたことを、それぞれの操作に対応させる。体裁だけを整え、事実や誰の判断かを省いた場合は FAIL。
