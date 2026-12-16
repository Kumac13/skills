# Codex の委譲をどこで制御するか

## 標準のチャットで分担できる条件

### Takeaway
現行ローカル Codex は適用された Skill が明示的に委譲を要求すれば子を起動できる。番号だけで暗黙選択できたこと、Skillを読んだこと、正しいモデルで実際に起動したことは別々に測れる。[Codex Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents?surface=app)・[Build skills](https://learn.chatgpt.com/docs/build-skills)

### Cited Findings
- 初期は名前・説明を提示し、選択したときに本文を読む。明示指定のほか、説明により暗黙選択できる。[Build skills](https://learn.chatgpt.com/docs/build-skills)
- この版の Codex では全履歴 fork でモデルや reasoning を上書きできず、上書きには `fork_turns="none"`。新しい文脈には仕事を完結させる情報を明示的に渡す。この制約はツール利用時の独自条件で、各 API に一般化すべきでない。[Codex ツール仕様のスナップショット更新](https://github.com/openai/codex/pull/51335)
- 専用役割は `~/.codex/agents/` またはプロジェクトの `.codex/agents/` に置ける。モデルを設定した専用 TOML が優先され、設定していないときは明示 spawn・agents 既定・親の順。子は親の sandbox/承認を継承。別の子へ push を回しても権限は増えない。[Codex Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents?surface=app)
- 本機の現時点の verifier は dev-flow 固有の手順と確認一覧 JSON の行番号を要求し、model は指定していない。対象 money の確認に同じ契約があるとは見なせない。[個人設定](/Users/kumac13/.codex/agents/verifier.toml)

### Inferences
- 第一段階は既存チャットで実装と判定した時点に「子を起動する」を結び、主担当に原文・訂正・対象・境界、独立確認担当に原文・変更前の状態・利用入口を渡す。検討のみの依頼は別経路とする。役割ごとモデルを固定する TOML は複数案件で分担を反復する際に有効。配布できる環境かを確認する前に他の repo 向けの verifier を一律に呼ぶと、その repo の手続まで持ち込む。

### Gaps
- 本機の現在設定だけで当時の全設定は復元できない。個別実行の実モデルは子の記録を優先する。

## チャット用 Skill の成功を外からどう判定できるか

### Takeaway
暗黙・明示のケースを分け、手順と成果をそれぞれ採点できる。CLI と Desktop のツール構成・承認表示・コネクター差は実機の chat でも確認する。[OpenAI の Skill eval](https://developers.openai.com/blog/eval-skills)・[Codex app-server](https://learn.chatgpt.com/docs/app-server)

### Cited Findings
- 公式評価例は通常の言い回しと Skill の明示指定を並べ、`codex exec --json` が発行する JSONL を保存してコマンド実行順と成果物を照合する。表示文だけを判定した場合には発見しにくい未実行を拾える。[Testing Agent Skills Systematically](https://developers.openai.com/blog/eval-skills)
- app-server の `thread/turns/list` は保存済みの履歴を再開せず読める。`fileChange` は変更提案を含み `item/completed` で成功・失敗・拒否が確定する。shell経由の変更は `commandExecution` と `turn/diff/updated` も照合する。`turn/completed` の状態は完了・中断・失敗に分かれる。[Codex app-server](https://learn.chatgpt.com/docs/app-server)

### Inferences
- 子作成と初回実装編集の順番、親子 ID・各子の実モデル・書込み担当、ユーザー追記と各子への連絡、PR/Task リンク・コメントの読み戻しをチェックする。親が作業を宣言しただけ、子が起動しただけ、turn が completed のいずれも成果物の存在証明にはならない。CLI の繰り返しに加え、本物のチャットと同じ MCP/Skill/端末で確認する。

### Gaps
- 実モデル・spawn 引数・ファイルの実変更を単一のイベント種別だけで網羅できる保証はない。対象ビルドのイベントを確認し、欠落項目は観測不可として扱う。

## 外部オーケストレーターを導入する境界

### Takeaway
単発のチャットで役割と結果の回収を明確にするならネイティブの子で足りる。厳密な段階遷移は小さな SDK 制御、未処理タスクを無人でポーリングして再試行する常駐サービスは Symphony が参考になる。[Codex SDK](https://learn.chatgpt.com/docs/codex-sdk)・[Symphony 仕様](https://github.com/openai/symphony/blob/main/SPEC.md)

### Cited Findings
- Codex SDK はローカルのスレッドの開始・続行・再開を提供し、app-server はモデル指定・承認・イベント・履歴を扱う独自クライアント向け。旧 `codex mcp-server` は現行ドキュメントで廃止。[Codex SDK](https://learn.chatgpt.com/docs/codex-sdk)・[Codex app-server](https://learn.chatgpt.com/docs/app-server)
- Agents SDK は窓口が回答を所有し専門役をツールとして使う方法と、会話の制御を専門役に移す handoff を区別する。#2172 の窓口・判断・引き渡しを維持する設計は前者に近い。[OpenAI orchestration and handoffs](https://developers.openai.com/api/docs/guides/agents/orchestration)
- OpenAI Symphony は対象チケットをポーリングし、専用 workspace を作り、同時数・再試行・状態変化による停止・ログを管理する。トラッカー接続に候補/状態読み取りの adapter が必要。PR やコメントの業務ロジックは対象外で、workflow とツールが実施する。[Symphony 仕様](https://github.com/openai/symphony/blob/main/SPEC.md)

### Inferences
- モデル・手順を必ず通す必要がある場合は、モデルを指定した実装→独立確認→確定の各段階に、担当の結果と実物をアプリ側で確認してから次を起動する。書込は一つに集約し、再開時は既存 PR/リンクを照合する。永続化・承認経路・コネクター・認証の整備が追加コスト。通常のチャットでの修正を先に検証し、厳格さや複数の無人案件が本当に必要なときに外部化を検討する。Symphony を入れてもユーザー意図の解釈や画面の妥当性の判定は別途要る。

### Gaps
- 当該 Desktop と同じアプリ接続を SDK クライアントでも使用できるか、meme-gtd 用 tracker adapter の実装が存在するか、本件では実験していない。
