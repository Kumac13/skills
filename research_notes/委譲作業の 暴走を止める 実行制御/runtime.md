# 委譲作業の待機・予算・停止を実行時に制御する

## 親を起こすイベントをどう選ぶか

### 結論

待機をランタイム側に移す。子の状態は永続化し、利用者入力、完了、要判断のブロック、期限、予算到達で親を再開する。進捗通知は子とタスク状態の版ごとに集約し、別の再開理由が来たときに最新の状態を渡す。

### 観測・一次資料

- 会話 `01a279f7-ffc4-75c2-9311-7eba5969c939` の親ログを 2026-12-16 00:04:06.857 JST で切った。呼出しと結果を `call_id` で対応づけ、結果直後から次の応答・モデル使用量の記録までに配信された `agent_message` を数えた。65 回の待機のうち通常完了 51 件の全件に通知があり、利用者入力で中断 9、abort 4、締め時点で結果未記録 1。通常完了の通知は `MESSAGE` 49 と `FINAL_ANSWER` 2。abort 後にも `MESSAGE` が 1 件あった。親の `wait_agent` と `send_message` を生成したモデル要求は計 4,361,203 と 2,651,985 総トークン。全ファイルではそれぞれ 74 回・5,155,972 と 40 回・2,740,080 で、締め時刻が違う。これは要求単位の使用量の帰属であり、ツール自体のトークン原価とは異なる。[親ロールアウト](/Users/kumac13/.codex/sessions/2026/12/15/rollout-2026-12-15T22-50-26-01a279f7-ffc4-75c2-9311-7eba5969c939.jsonl)
- 既に `wait_agent` は通知か利用者入力で復帰していた。たとえば 23:01:00 JST に mock の通知で復帰し、2.15 秒後の次の呼出しは再び待機だった。23:01:52 JST に current の通知で復帰した直後は、mock と current に送信してから待機した。待機呼出しを廃止してランタイムが休眠を管理すれば、モデルが「もう一度待つ」判断をする必要がなくなる。通知によって親の処理が必要かどうかは別に判定する。[親ロールアウト](/Users/kumac13/.codex/sessions/2026/12/15/rollout-2026-12-15T22-50-26-01a279f7-ffc4-75c2-9311-7eba5969c939.jsonl:294)
- Temporal の Signal はイベント履歴に記録され、Python の `workflow.wait_condition` は条件や期限で待機を解除できる。Claude Managed Agents もイベントストリームを提供し、マルチエージェントの子の開始・終了・承認要求などを通知する。これらは実装の先例。[Temporal Workflow message passing](https://docs.temporal.io/develop/python/workflows/message-passing) [Claude Session event stream](https://platform.claude.com/docs/en/managed-agents/events-and-streaming) [Claude Session threads](https://platform.claude.com/docs/en/managed-agents/session-threads)

### 実ログの再生と限界

- 実ログの配信順を入力に、完了と利用者入力だけを通す条件を適用した。観測された待機復帰に対応する通常通知 50 件をバッファへ回し、完了通知 2 件と利用者入力による中断 9 件を即時復帰に残せた。利用者入力の中断件数は待機結果から数えたもので、親ターン全体の利用者発言数とは別。通常通知 50 件の直後の最初のモデル出力レコードは、次の待機が 27、メッセージ送信が 9、推論が 9、メッセージ出力が 3、起動が 1、再依頼が 1。この粗い条件だと同じ時点に行った確認や指示まで遅らせるため、採用条件には `blocked`・`needs_decision`、検証可能な成果の提出など、明示されたイベント種別を加える。受信側で重複排除し、待機状態の保存と受信カーソルを整合させる。そうすれば再接続時の再配送と休眠設定に先行した通知を扱える。[親ロールアウト](/Users/kumac13/.codex/sessions/2026/12/15/rollout-2026-12-15T22-50-26-01a279f7-ffc4-75c2-9311-7eba5969c939.jsonl)
- 再生対象は当時の通知ヘッダーと順序。本文の暗号化された記録には、通知の緊急性を分類する材料がない。ランタイムの省トークン効果、修正にかかる時間、モニター 43 回の sleep の代替効果は未計測。安全に省略できる通知を確定するには、当時の本文または発行側で記録した型付きイベントと、その後の親の判断を比較する必要がある。

## 親子全体の予算と停止をどう強制するか

### 結論

ルートを共有予算の単位とし、親・監視役・全子孫・再試行を同じ台帳に載せる。消費後の集計に加え、モデル呼出し前の原子的な予約、期限の継承、新規受付を閉じる停止状態を組み合わせる。

### 観測・一次資料

- Claude Managed Agents のセッション予算は、同一セッションの全スレッドの公開価格ベースの使用額を合算し、次のモデル要求前に各スレッドを止める。既に進行中の要求は終了でき、後続ツールも走り得る。公式例は上限 $0.10 に対し $0.12 で停止。Claude Agent SDK の同時子数・深さの制限と `max_budget_usd` は個別の制御。現在の Codex 会話で同じ仕組みを使える証拠は得ていない。[Claude Session budgets](https://platform.claude.com/docs/en/managed-agents/budgets) [Secure your Managed Agents deployment](https://platform.claude.com/docs/en/managed-agents/secure-deployment) [公式予算実例](https://platform.claude.com/cookbook/managed-agents-cma-cap-session-spend) [Claude Agent SDK の制限](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5#controlling-subagent-spawning)
- OpenAI Agents SDK はランごとの総入力・キャッシュ済み入力・出力などを集計し、報告のない失敗試行の使用量は把握できない。`max_turns` はモデル呼出し回数の上限。ストリーミングの `cancel` は即時とターン終了後を区別し、後者では保留中のツールも実行する。[OpenAI Agents SDK Usage](https://openai.github.io/openai-agents-python/usage/) [Runner](https://openai.github.io/openai-agents-python/ref/run/) [Results](https://openai.github.io/openai-agents-python/ref/result/)
- Temporal は親終了時にポリシーに応じて子へ中止または強制終了を伝える。実行中の作業は中止伝達の有無と受け手の協力が必要。Retry Policy は最大試行数、対象外の失敗、バックオフを持ち、Activity の Schedule-to-Close が全試行の期限になる。[Temporal Child Workflows](https://docs.temporal.io/child-workflows) [Activity Execution](https://docs.temporal.io/activity-execution) [Retry Policy](https://docs.temporal.io/encyclopedia/retry-policies)

### 実装案と限界

- 子の起動・再開・モデル呼出し・有料ツールの各入口で、共有台帳に `確定消費 + 未精算予約 + 今回の上限 <= 予算` を一つのトランザクションで検査する。トークンはキャッシュ分を含む総入力＋出力を数え、金額は別に追跡する。キャッシュ命中は確定まで割引を見込まず、入力上限、モデルの最大出力、ツール費用の最大額から予約。使用量が未報告なら予約を維持し、確実な計上根拠がある時点で精算する。呼出しを全て同じゲートに通し、見積値が実際の消費の上限であることが厳密な上限の条件。親が結果を返せるよう終了報告の余力を先に確保する。
- 上限・期限・利用者停止で新規受付を即時閉じ、子孫・キュー・実行中ツールに中止を伝播する。停止要求と停止確認を区別し、応答待ちには期限を設ける。確認が取れず遅れて戻った結果は記録し、期限切れの実行に書き込み権限を戻さない。外部に確定済みの変更や、独立して継続するサービスは別途照合する。
- 再試行は一時的失敗だけに限定し、論理作業 ID と試行上限を子の作り直しでも引き継ぐ。受付後に応答を失った副作用付き操作は、同じ操作 ID の結果を照会してから再試行する。親・SDK・HTTP クライアントの各層が独立に再試行すると回数は乗算されるため、実際の送信すべてを台帳に記録する。期限固定、最大試行数、バックオフ、冪等キーを実行時に適用する。
- 当時のモデル要求の事前見積値、子孫すべての開始・精算時刻、未報告分、中止後も残る外部作用の記録がないため、この会話で厳格な予算上限や中止完了時刻を再現できていない。97.6% キャッシュという全体実績は、消費量の上限と金額上限をそれぞれ評価すべき根拠になる。具体的な上限値は今回のログから導いていない。
