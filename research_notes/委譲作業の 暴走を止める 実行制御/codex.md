# Codex で委譲を制御できる範囲

## 今の Desktop / CLI で即時に使える制御

### Takeaway

今のローカル Codex では、新規チャットで委譲を無効化するか、同時に開ける子スレッドを 1 本に絞れる。後者は新しい子の開始総数やモデル呼び出し数に上限を与えない。

### Cited Findings

- Homebrew CLI は `0.166.0`、ChatGPT.app は `26.1123.101703`、アプリ同梱 CLI は `0.173.0-alpha.4.1`。両バイナリーを個別に、空の一時 `CODEX_HOME`、作業ディレクトリ /tmp、`app-server --strict-config --print-startup-config` で検証した。いずれも `agents.enabled=false`、`agents.max_concurrent_threads_per_session=1`、その旧別名 `agents.max_threads=1` を受理し、並行数 0 は拒否した。既存設定の厳密読込は別プロジェクトの `sandbox_mode` で先にエラーになるため隔離した。新しい設定キーは親スレッドを除外する。ローカル Codex なら個人設定か信頼したプロジェクトで適用し、現在の稼働済みターンには停止を別途かける。[設定リファレンス](https://learn.chatgpt.com/docs/config-file/config-reference)
- `agents.max_depth=1` は両版が構文を受理する。V1 の子から孫への委譲を防ぐ値で、V2 はこのキーを無視する。V2 専用の `features.multi_agent_v2.max_concurrent_threads_per_session` も両版が受理し、値は親込みで、V2 で指定すると公開キーより優先される。公開キーに 1 を指定した場合は V2 内部では親込み 2 に変換される。[深さと優先順位の実装](https://github.com/openai/codex/blob/main/codex-rs/core/src/config/mod.rs) [V1 の spawn 実装](https://github.com/openai/codex/blob/main/codex-rs/core/src/tools/handlers/multi_agents/spawn.rs)
- 両版の通常の `features list` では `multi_agent_v2` は false。現用 `~/.codex/config.toml` 201–209 行には `[features.multi_agent_v2]` の `min_wait_timeout_ms` と `default_wait_timeout_ms` に 3,600,000 が入っている。現会話の `wait_agent` も最短・最長とも 3,600,000 ms と宣言されている。設定はすでに存在するが、その一致だけで現会話の構成経路や事件当時の設定は特定できない。待機は通知やユーザー入力でも終わり、子の期限とは独立。[V2 設定の実装](https://github.com/openai/codex/blob/main/codex-rs/features/src/feature_configs.rs)
- ローカル Desktop では各子のスレッドを開き、Codex に個別の停止・指示変更を頼める。CLI は `/subagents` で切替。現会話には子ターンを対象にする `interrupt_agent` があり、停止済みの子を改めて起動できる設計。既に実行された変更からの復旧は別管理。Hosted Work の UI や IDE は表示・停止の操作が異なる。[Codex のサブエージェント](https://learn.chatgpt.com/docs/agent-configuration/subagents)
- 子は親の sandbox と承認設定を継承する。カスタムロールの指示だけでは読取専用にならない。書込を機械的に行わせない確認は read-only の親セッションから始めるか別の read-only スレッドにし、実装を並行に分離する場合は別の root チャットと Git worktree を割り当てる。worktree はチェックアウトの分離で、外部ツールの状態や権限を分離するには別途設計が必要。[サブエージェントの承認・sandbox](https://learn.chatgpt.com/docs/agent-configuration/subagents#approvals-and-sandbox-controls) [Worktrees](https://learn.chatgpt.com/docs/environments/git-worktrees)
- 現行公式仕様のローカル `PreToolUse` は `spawn_agent`（別名 `Agent`）を開始前に拒否できる。信頼が必要。対して `SubagentStart` の `continue:false` は拒否にならず、`SubagentStop` の `decision:block` は子の仕事を続けさせる。 `PreModelRequest` と `PostModelRequest` は試行ごとの診断、失敗・キャンセルも可視化できるが制止は不可。usage は null もあり、Interrupt hook は子には走らない。独自 hook のログを予算計とするなら欠損を正常扱いしない。Work Cloud がオーケストレーションする構成にはローカル command / plugin hooks が適用されない。[Hooks](https://learn.chatgpt.com/docs/hooks#tool-coverage) [Local computer access with Work Cloud](https://learn.chatgpt.com/docs/config-file/config-reference#settings-for-local-computer-access-with-work-cloud)

### Inferences

- 即時の順序は、動作中の子を明示的に止めてその終了を確認し、既存の固定長待機を使える場面では短時間ポーリングを廃し、新規のローカル作業では `agents.enabled=false` または並行 1 を用途別に選ぶ。調査だけの子には対象・証拠・終了条件を限定し、追加委譲・再起動を既定で行わない運用にする。子の役割指定や短い入力は消費を減らす補助。停止の保証を担うのは該当するランタイム制御。
- hook を次の対策にする場合、実際のターゲット版／V1・V2・Code Mode／ツール経路で空の検証タスクから spawn を 1 回試し、プロセス名・親子の ID・拒否イベント・子の開始なしを確認する。逐次 spawn の累計制限は、通過時に共有状態を原子的に更新する場合だけ競合にも対応できる。既存のグローバルコメントでは `wait_agent` はフック対象外とされ、公式文書の例は spawn のカバレッジしか確約していない。

### Gaps

- 履歴版での hook カバレッジや既存 Desktop タブの有効構成を UI・実命令で再試験していない。隔離検証は構文とスキーマまで。Desktop/CLI の実設定は変更していない。設定例のマニュアル一括取得は DNS で失敗したため、公式ページを Web ツールで個別に照合した。

## 予算・キャンセルをどこまで強制できるか

### Takeaway

Goal の予算、開発中の rollout 共有予算、独立したクライアントの中断を分けて考える。子を含めた gross 89.5M を使った事例に対して、課金・時間・モデル呼び出しをどの値で止めるかを別々に指定する必要がある。

### Cited Findings

- Goals は既定有効。App Server の `thread/goal/set` に `tokenBudget` があり、状態に `budgetLimited` と `usageLimited` がある。両ローカル版は `goals.max_goal_token_budget=10000` を受理し、これは新しい goal の既定兼最大値。デスクトップのこの会話でも利用者が明示した数を `create_goal` に渡す入口はある。goal は thread に付く。新しい objective は計測をリセットし、同じ非終端 objective や objective を省いた変更では計測を保持する。公開ソースの thread goal 計算は cached input を除く。通常の非 goal 作業や、子を含む gross 合計の上限としては使えない。[App Server の Goal API](https://learn.chatgpt.com/docs/app-server) [設定スキーマ](https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json) [Goal と rollout の計上についてのソース参照](https://github.com/openai/codex/issues/55180)
- **親子共有のネイティブ予算は存在する。** 公式サンプルの `[features.rollout_budget]` は開発中・既定無効。両版とも `{enabled=true, limit_tokens=10000, reminder_at_remaining_tokens=[]}` を一時設定で受理した。抽象単位の `limit_budget` は Desktop 同梱版が受理し、Homebrew 版は拒否。現行コードはデフォルトで強制 (`enforce_limit=true`)。一つの rollout 内の親子で共有し、provider の報告する budget units を優先、fallback は uncached input と output をそれぞれ重みづけする。これは gross 入出力の合算でも実費 USD の確約でもない。実運用に先立ち、専用のローカルの短いダミー実行で測定・停止・子の終了を確認する候補。[公式設定例](https://learn.chatgpt.com/docs/config-file/config-sample) [会計・拒否のコード](https://github.com/openai/codex/blob/main/codex-rs/core/src/session/rollout_budget.rs) [設定のソース](https://github.com/openai/codex/blob/main/codex-rs/core/src/config/mod.rs)
- ソースは会計から上限に達した後の tool admission／rollout エラーを示す。並行するリクエストの全額を事前予約する厳密な支出カットオフは別要件で、OpenAI 公開 issue は atomic reserve/settle を追加要件として明示。キャンセル・timeout・通信断による usage 欠損時の金額は未確定。失敗時の `codex exec --json` では予算停止の構造化エラーや最終 usage が出ないという旧版の再現もある。[Atomic admission の提案と実装の参照](https://github.com/openai/codex/issues/55180) [旧版の JSONL 検証](https://github.com/openai/codex/issues/37676)
- **独立 App Server** を所有するクライアントは {threadId, turnId} で `turn/interrupt` を発行して `turn/completed` の `interrupted` を確認できる。通常の通知には `thread/tokenUsage/updated`（threadId、turnId、total/last、cachedInputTokens 等）がある。ローカル両版の生成 JSON schema で確認した。 `thread/start` は config、cwd、権限、ephemeral 等を受け、`turn/start` に一般的な合計予算や max turns は無い。旧 `multiAgentMode` は同梱版のスキーマで非推奨・無視と明記。新規 stdio server はそれを管理するクライアントの手段であり、別プロセスで既存 Desktop のターンまで操作できる証拠はない。[App Server](https://learn.chatgpt.com/docs/app-server#interrupt-a-turn)
- **Agents SDK** は別の製品表面。Classic Python SDK の `Runner.run(..., max_turns=N)` は run 中のモデル呼び出し回数の上限（既定 10）で、1 turn 内のツール呼び出し数や nested run 全体の合算は呼出元で別に管理する。 `ModelSettings.max_tokens` はモデル呼出しに渡す生成側上限、 `timeout` はモデル試行ごとの協調的な上限。 `InputGuardrail(run_in_parallel=False)` は判定完了までモデル開始を阻止し、並列の guardrail では判定前にモデルが開始し得る。出力 guardrail は生成後。FunctionTool の input guardrail は各該当ツールを実行前に拒否できる。 `cancel(mode="immediate")` は SDK の処理を取り消し、`after_turn` はモデル応答と pending tool を終える。SDK v1 alpha は Codex コアを組み込み、alpha.6 では `max_turns=None` が既定、明示すれば次のモデル呼出し前に停止し、handoffs は制限を共有する。[Runner](https://openai.github.io/openai-agents-python/ref/run/) [Guardrails](https://openai.github.io/openai-agents-python/guardrails/) [ModelSettings](https://openai.github.io/openai-agents-python/ref/model_settings/) [Cancellation](https://openai.github.io/openai-agents-python/ref/result/) [Codex runtime v1 alpha](https://openai.github.io/openai-agents-python/beta/v1/runtime/)

### Inferences

- 手元の既存 Desktop に対しては並行数・明示停止・待機頻度を先に適用する。現在見える処理済み token 総量を抑えるには、利用者が選ぶ上限で親子を一つの supervisor に所属させ、開始受付と再起動を閉じる制御が必要。実装できる場所は独立した app-server / CLI wrapper、またはモデル呼び出しを所有する SDK。前二者で usage 通知を見て止める方式はソフト閾値。
- 独立 supervisor は子の threshold 超えで parent に終了後の要約をさせる場合、その最終処理の予算を別枠で最初に確保する。hard timeout／ユーザー停止では開始受付を同期的に閉じ、現在の親子 turn IDs に中断を送り、終端通知まで追う。先に終わった turn と再起動後の別 turn を区別し、通知遅延や未確定 usage が残っていても新規実行を始めない。厳密な金額上限は送信前予約できる料金・上限と、結果欠損時もその予約を維持する設計が前提。

### Gaps

- 予算設定の実際の停止・請求・既存 Desktop UI での適用は未確認。隔離試験は設定パーサーまでで、モデル呼び出しは行っていない。双方の試験で `agents.max_turns`、`agents.max_tokens` は受理されなかった。現会話の管理対象ホストに対する rollout_budget の操作入口は確認できない。厳密な一律 gross 上限や per-agent USD 上限も、確認した公開版の設定・スキーマには見つからない。
