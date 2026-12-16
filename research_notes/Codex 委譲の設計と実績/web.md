# Codex Desktop の委譲条件と評価方法

## Skill の発火と子の起動はどこで決まるか

### Takeaway

Codex Desktop は適用中の Skill や AGENTS.md からの明示的な委譲指示を受けられる。これは毎回利用者に「エージェントを使え」と入力させずに運用できることを意味する。

### Cited Findings

- Codex は最初に Skill の名前・説明を見て、選択した段階で本文を読む。説明に合う自然文からの起動と、スキルを指定した起動がある。[Build skills](https://learn.chatgpt.com/docs/build-skills#how-codex-uses-skills)
- ローカルのアプリで本人が直接要求した場合および適用されるプロジェクト・Skill の指示が委譲を求めた場合が起動条件。分担、待ち合わせ、返す成果を明記するのが公式の例。親チャットが子の結果を回収し、アプリで子の仕事を開いて確認できる。[Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents?surface=app#triggering-subagent-workflows)

### Inferences

- 「担当には仕様を渡す」「モデルは〇〇が基本」のような条件付き助言を、実装段階へ入るときの最初の操作に置き換える。たとえば「Task を読み実装依頼と確定したら、親がコードを編集する前に実装担当を起動し、訂正込み仕様／対象 repo／完了条件を渡す」。番号のみ・検討のみ・明示呼出し・後続の仕様変更を別々に検証できる。
- 通常は子のスレッドを親から追跡できる。同一案件の検証担当のために利用者管理の独立チャットを新設する必要はない。親をどのモデルで始めるかは依頼を受ける側の設定であり、起動済み親の交代を子のモデル指定だけで実現したことにはならない。

### Gaps

- 公開ガイドは個別チャットの Skill 発火・委譲実績を示さない。実績は #2203 の時系列と照合する。

## モデルと会話・権限をどこまで分けられるか

### Takeaway

親の会話履歴、子モデル、共有環境の権限はそれぞれ別の設定である。

### Cited Findings

- Codex multi-agent V2 の fork は `all` と `none`。モデルまたは reasoning effort を上書きするときは `fork_turns="none"` を使う指示がテストにも反映されている。本環境の spawn_agent の契約も同じ。[OpenAI Codex #51329](https://github.com/openai/codex/pull/51329)・[テスト更新 #51335](https://github.com/openai/codex/pull/51335)
- 公開ガイドは、未指定・設定なしでは親のモデルと effort を継承し、明示したモデルで effort 指定・設定がなければそのモデルの既定になると説明。ローカル Codex は専用の役割定義に model と model_reasoning_effort を持てる。役割ファイルで指定した値は優先する。親の権限・MCP は引き継ぐ。[モデル選択](https://learn.chatgpt.com/docs/agent-configuration/subagents?surface=app#choosing-models-and-reasoning)・[カスタムエージェント](https://learn.chatgpt.com/docs/agent-configuration/subagents?surface=app#custom-agents)
- ローカル調査環境の個人設定 `verifier` は、確認一覧の行と結果を渡す別の dev-flow 用で、`~/.agents/skills/dev-flow/roles/verifier.md` が参照先。2026-12-06 の調査時点でこのパスは存在しなかった。このロールをこの Skill の必須依存にする根拠はない。[現在の定義](/Users/kumac13/.codex/agents/verifier.toml)

### Inferences

- 別モデルの子には、履歴を捨てた場合にも使える引き継ぎを渡す。検証担当へは人が合意した受入条件・入口・観測対象を直接渡し、実装担当の「通った」という結論を渡さずに操作してもらう。`fork_turns="none"` 単独ではファイル・権限の分離にならない。親が追記・修正を受けたら、実行中の子を誘導するか完了した子に追加依頼する。
- ロールを常設する改善は選択肢。まず既存の Skill で起動条件を明文化し、指定・起動・完了を観測するほうが小さい。他リポジトリや他クライアントでも通用させるなら、Astra/Sol/Terra は役割と利用可能なモデルの対応付けとして扱う。

### Gaps

- この調査環境の個人ロールの状態は #2203 当時の失敗原因を示さない。端末のモデル候補や子の起動成功は、子のログなど個別の根拠が必要。

## どう評価すると改善を検出できるか

### Takeaway

文章、ツールを呼んだ記録、利用者から見える成果の三つを突き合わせる。

### Cited Findings

- OpenAI は skill の評価で期待する結果、過程、形式、効率を分け、暗黙・明示両入力を含めて `codex exec --json` のトレースと実成果物を採点する例を公開している。[Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills)

### Inferences

- 新規の使い捨て fixture で、番号のみから実装を特定したか、親の最初の編集より前に子を起動したか、選んだモデル・fork・担当は何か、仕様変更を再配布したか、PR と Task のリンクおよび通常入口からの画面を読み戻したかを、それぞれ切り分けて採点する。端末固有の挙動は実 Desktop で照合する。

### Gaps

- ローカル CLI のイベントと Desktop のイベント表示は同一と仮定できない。チャットに必要な引き継ぎや実端末での利用者体験は、CLI fixture に加え実環境で確認する。
