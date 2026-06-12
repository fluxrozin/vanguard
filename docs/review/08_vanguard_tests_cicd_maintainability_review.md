# Tests, CI/CD, and Maintainability Review

対象: `8557b64`（profile=code）。読解: `.github/workflows/ci.yml`・`cd.yml`（全文）、`pyproject.toml`（pytest/taskipy/coverage 設定）、`tests/`（319 ファイルの構造・skip 全数・mock 密度・assert 欠落の機械走査）、`tests/integration/test_batch_vs_realtime_regression.py`、`docker-compose.yml`・`alembic_app/`、重複定義の探索（`_normalize_weights`・券種フィールド群）。テスト実行は本環境では行っていない（uv/依存未整備のため。コマンドは §I に提示）。01–07 の所見を前提に差分のみを新規 ID で扱う。

## A. 総合判定

**PASS with follow-ups**（Major 3 件・Minor 5 件。Blocker なし）

テスト資産は量・質ともに高い（319 ファイル、xfail/skip マーカー乱用なし、assert 欠落テスト 0 — 機械走査で確認）。CI は lint / format / 型 / unit / 収益ゲート回帰 / API 契約同期 / frontend build / docs format の 6 ジョブ構成で、特に **L2a 凍結 fixture による収益ゲート回帰**と **OpenAPI↔生成型のコミット差分検査**は同種プロジェクトで稀な水準である。残る問題は、(1) **CD が CI の成功を前提としない**（main push で即デプロイ）、(2) デプロイが「旧コンテナ停止 → ビルド」の順で**失敗時に自動復旧手段がない**、(3) 最重要の学習/推論一致テストとアーティファクト前提のガード系テストが**CI 環境では常に skip** される、の 3 点に集約される。

## B. Blocker / Major / Minor / Nit

### TC-M1（Major）CD が CI の成功にゲートされていない

- **該当**: `.github/workflows/cd.yml` 行 3–7（`on: push: branches: [main]`、`workflow_run` / `needs` なし。CI と完全並列）
- **内容**: main へ push すると、CI（quality / gate-check / schema-sync）が**失敗しても** NAS デプロイが走る。ブランチ保護の有無はリポジトリ設定であり ZIP からは**未確認**だが、ワークフロー定義単体では「壊れたコミットの自動本番反映」を止める仕組みがない。
- **なぜ危険か**: 01 レビュー CR-M4（Cursor が main へ push しうる）・06 EV-B1（gate なし昇格）と連鎖すると、「ゲート未検証の変更が品質チェックも経ずに本番へ」という最短事故経路が成立する。
- **推奨修正**: cd.yml を `workflow_run`（CI 完了 + conclusion==success）トリガーに変更するか、main のブランチ保護（required checks）を必須化して evidence 化する。
- **最小確認**: CI 故意失敗のコミットで CD が起動しない（または保護で push 自体が弾かれる）こと。

### TC-M2（Major）デプロイ手順が stop→build の順で、失敗時に自動ロールバックがない

- **該当**: `cd.yml` デプロイスクリプト（`compose stop api frontend` → `rm -f` → `up -d --build`。コメント「旧 api が 8000 を保持すると Bind failed になるため、先に止める」）
- **内容**: ビルドは旧コンテナ停止後に始まるため、(a) ビルド時間ぶんの計画停止が毎回発生し、(b) **ビルド/起動失敗時は旧サービスが既に消えており**、status=fail 検知（exit 17）後の復旧は手動（旧コミット再 push か NAS 直接操作）。コード同期も「.env / var / artifacts 以外を全削除 → tar 展開」方式で、旧リビジョンは NAS に残らない。health check 失敗時（exit 56）も同様。ロールバック方針のドキュメントは ZIP 外（deploy.md — 未確認）。
- **推奨修正**: ① 先に build（`compose build`）→ 成功後に stop/up へ分離（ポート競合は `up -d --no-build` 直前の stop で足りる）。② 直前イメージへタグ付与（`:previous`）し、fail 時に `up -d` で旧イメージ復帰するフォールバック節を追加。③ ロールバック手順を deploy.md に明文化。
- **最小確認**: 故意のビルド失敗（Dockerfile 構文エラー）で旧サービスが生存し続けること。

### TC-M3（Major）アーティファクト前提のテストが CI で恒常 skip され、ガードとして機能しない

- **該当**: `tests/integration/test_batch_vs_realtime_regression.py` 行 91–104（predictions.csv 不在 / DB 接続不可で skip）、`tests/unit/test_best_portfolio_config_v21_layer.py` 行 19・29（**本番 TOML と昇格バックアップの整合検査**が、ファイル不在で skip）、`tests/unit/release_b/toml_sha_support.py` 行 19–26、`tests/unit/test_decision_scorer.py` 行 175、`tests/unit/test_structured_comment_ablation_toml.py` 行 39 ほか（skip 全 38 箇所のうち約 10 箇所が artifacts/TOML 条件）
- **内容**: pytest は `-ra` で skip を報告するが、CI は skip を失敗扱いしない。結果として、(a) 学習/推論一致（P2-5 回帰）は **CI では一度も走らない**（NAS/ローカルの artifacts 環境専用）、(b) 昇格 TOML の整合ガード（v21 layer 検査）は対象ファイルが無い環境で常に緑、という「存在しないものは検査しない」構造になっている。テスト自体の品質は高いだけに、実行環境の欠落が保証の穴になっている。
- **推奨修正**: ① CI に「期待 skip リスト」を固定し、想定外の skip 増加を fail にする軽量チェックを追加。② 週次で NAS 上の artifacts 環境に対し integration + artifacts 条件テストを回す scheduled job（または NAS cron）を運用化し、結果を evidence 化。③ 昇格系ガードは「ファイル不在 = skip」ではなく、昇格タスク実行時のフック（promotion 内）で必ず走らせる（06 EV-B1 修正と統合）。
- **最小確認**: CI ログの skip 件数がベースラインと一致すること。

### TC-m1（Minor）`quality:backend` の pytest が無印で、CI ではダミー DB 環境変数頼みの暗黙 skip 設計

`pyproject.toml` 行 205: `pytest` に `-m "not integration"` 等のフィルタが無く、CI はダミー `DB_*` を与えて「接続失敗 → 各テストが自前 skip」する設計（ci.yml コメントが自認）。意図は通るが、接続を試みてタイムアウトする経路（`--timeout=30`）が増えると CI が不安定化する。明示マーカー運用（CI は `-m "not integration"`）への移行を推奨。

### TC-m2（Minor）`_normalize_weights` の二重実装と券種フィールドの三重列挙

`portfolio_simulator.py` 行 301 と `prediction_service.py` 行 530 に同名同義の実装が併存し、さらに `bet_type_budget_caps.portfolio_bet_type_weights` が第三の列挙を持つ。w\_\* 8 フィールドの手書き列挙は prediction_service 内だけで 26 箇所。新券種追加時に 3 実装の同期漏れが起きやすい（§G の触点分析参照）。共通モジュールへの一本化を推奨。

### TC-m3（Minor）`test_milp_per_ticket_cap` の `if not result.empty:` ガードが空解でも PASS する

05 レビュー BS 系で既出。`assert not result.empty` を先行させるべき（テスト名と検証内容の不一致の代表例。これ以外の名前・内容不一致は走査範囲で検出されなかった）。

### TC-m4（Minor）phase_t_u 系「監査スクリプト型テスト」の比重

`tests/unit/analysis/` の `test_t6_native_ev_*`（15 本）・`test_phase_t_u*` 群は、固定の設計文書/JSON を生成・検証する「分析の写経」型で、ロジックの境界値テストではない。リグレッション価値はあるが、05/06 で挙げた未テスト領域（`_scale_down_to_budget` 超過、`evaluate_gate1` 境界、guardrail×MILP）と比べ投資配分が逆転している。
**正の所見**: assert なしテスト 0 件（AST 走査）、xfail 0 件、dirty-equals 依存はほぼなし（2 箇所）で「構造だけ見て値を見ない」型の弱 assert は蔓延していない。mocker は 50 ファイル 297 箇所で、サービス境界（DB・推論エンジン）に限定されており過剰ではない。

### TC-m5（Minor）pulp の上限ピン理由・依存更新方針のコメント不在

`pulp>=3.3.0,<3.3.2`（05 BS-n1 再掲）。Renovate/dependabot 設定も見当たらず、依存更新の運用が docs（ZIP 外）依存。

### TC-n1（Nit）CI に coverage 閾値がない

`[tool.coverage]` 設定はあるが CI で `--cov` 実行・閾値 fail がない。重要モジュール（milp_selector / tactic_stake_policy / doctrine_gate1_forward）に限定した閾値導入が現実的。

### TC-n2（Nit）CD の `printf "%b"` による秘密鍵復元はエスケープ含有鍵で脆い

検証（`ssh-keygen -yf`）があるため事故は検知される。実害なし。

## C. テスト品質レビュー

| 領域                  | テスト有無                                                                                                        | 品質                           | 懸念                                                               | 追加すべき最小テスト            |
| --------------------- | ----------------------------------------------------------------------------------------------------------------- | ------------------------------ | ------------------------------------------------------------------ | ------------------------------- |
| EV 式                 | ○（candidates 系・`test_phase_b_calibration_kelly` ほか）                                                         | 値ベース assert で良           | 分析系 EV（capped×alpha）と執行系の系統テストなし（02 SP-M2）      | 両系統の数値固定テスト 1 本ずつ |
| Kelly / staking       | ○（`test_tactic_stake_policy` 5 本・`test_kelly_bankroll_weekly_update`・`test_bankroll_update`）                 | 高                             | **予算超過固定点の欠落**（05 BS-M1 再現ケース）                    | b_disp=300×5 券ケース           |
| MILP                  | △（`test_milp_per_ticket_cap` 1 本）                                                                              | 弱（空解 PASS・type_cap のみ） | halt / multiplier / kelly cap 未検証（05 BS-M2）                   | §J P0-2                         |
| 払戻・的中判定        | ○（`test_single_race_backtest_settlement` 34 assert・`test_payout_repository`・`test_portfolio_settlement_slip`） | 高                             | 同着ケースなし（03/05 継続）                                       | 同着 fixture 1 本               |
| リークガード          | ○（`test_layer1_pure_guard`・`test_meta_model_odds_leak_filter`・`test_model_oof_inner_splits`）                  | 中                             | `_t6` 接尾辞の素通りを検出しない（03 DL-B1）、fail-open を仕様固定 | §J P0-1                         |
| API 契約              | ○（auth 3 ファイル・mutation preview・各 routes テスト + CI schema-sync）                                         | 高                             | v2→v3 preset 意味変更の mapper テストなし（07 OS-M2）              | snapshot 互換テスト             |
| auto_halt / guardrail | ○（`test_auto_halt` 3 ファイル・`test_dev_lane_followup_verification`）                                           | 中                             | multiplier→賭け金到達の end-to-end なし（05 BS-M3）                | live 経路 1 本                  |
| adoption gate         | △（rolling/L2a は厚い。`doctrine_gate1_forward` 直接・promotion ガードなし）                                      | 弱                             | 境界値・p20 欠損・promotion 連動が空白（06）                       | §J P0-3                         |
| 境界値・異常系        | △                                                                                                                 | 領域による                     | 確率 [0,1]・100 円単位のプロパティテストなし                       | §J P1                           |
| 回帰テスト            | ◎（L2a 凍結 fixture・CI 常時実行）                                                                                | 模範的                         | batch↔realtime 回帰が CI 外（TC-M3）                               | scheduled 実行                  |

## D. skip / xfail / weak assertion 監査

- **xfail: 0 件。skip マーカー: 0 件。`pytest.skip()` 動的呼び出し: 38 件**（全数確認）。内訳は (a) DB 接続不可（integration）、(b) artifacts / 本番 TOML 不在（約 10 件 — TC-M3）、(c) データ条件未成立（「候補なし」等 少数）。**バグ隠蔽目的の skip は検出されなかった**が、(b) は環境次第でガードが消える構造的弱点。
- **weak assertion**: assert ゼロのテスト 0（AST 走査）。dirty-equals は 2 箇所のみ。`if not result.empty:` 型の条件付き assert は milp テストの 1 箇所（TC-m3）。
- **mock 過多**: 297 patch / 50 ファイル。`test_prediction_race_inference` 等はサービス境界（cache・budget・ML エンジン）のみを差し替え、対象ロジック（rehydrate 判定・per-user 再計算）は実体実行 — 妥当。**実質検証されていない重要ロジック**は mock 起因ではなく「テスト不在」起因（MILP 内部・gate1 境界・stake 縮小固定点）である。
- **テスト名と内容の一致**: 走査範囲で不一致は TC-m3 の 1 件のみ。`test_none_mode_scales_down_when_over_budget` は名前どおりだがケース選択が穴を外している（05 BS-M1）。

## E. CI/CDレビュー

- **CI 構成**: backend-quality（ruff check + format --check + **ty 型検査** + pytest）、strategy-gate-check（L2a 凍結 fixture の収益ゲート回帰 — **戦略変更の事故をデータで止める設計は特筆**）、frontend-lint-build、api-schema-sync（export → 型生成 → `git diff --exit-code` — 契約drift を機械遮断）、docs-format-check。PR と main push の両方で起動。**判定: 構成は十分**。
- **CI が skip しているもの**: integration 全部と artifacts 条件テスト（TC-M3）。明示 deselect ではなく環境不在による暗黙 skip（TC-m1）。
- **secrets**: CI 側はダミー DB のみで実 secret 不使用。CD は 6 secrets の事前検証、`StrictHostKeyChecking=yes` + known_hosts を secret から供給、鍵は `chmod 600` + `ssh-keygen -yf` 検証、`.env` は NAS 残置優先・bootstrap 時のみ `umask 177` で書き込み — **秘密管理は丁寧**。ログへ秘密を echo する箇所なし。
- **役割分担と CI の十分性**: Linux(CI)=品質・契約、NAS=サービング、Windows=JV-Link 取込。**Windows 側 ETL と NAS 上の artifacts に対する自動検証が CI に存在しない**のが構造的な穴（TC-M3 の scheduled job 提案で吸収可能）。`scripts/` が CI の lint 対象に含まれるか（pyproject の ruff 設定は scripts を参照）は、scripts 不在 zip では**未確認**。
- **失敗時の安全側**: CI 失敗は merge 阻止に使える（保護設定は未確認）。CD 失敗は exit 17/18/56 で**検知**はするが**復旧しない**（TC-M2）。デプロイの並行実行は `concurrency: deploy-production` で直列化済み（良）。

## F. デプロイ安全性レビュー

- **migration**: `alembic_app` は手動適用前提（CD に `alembic upgrade` ステップ**なし** — 暗黙適用しないのは安全側。ただし「コード新・スキーマ旧」のズレ検知も無い）。起動時のスキーマ版検査（alembic current と head の一致 warning）の追加を推奨。`docker/app-db/init.sql` は拡張のみで、スキーマは migration に一元化 — 良い。
- **ロールバック**: 自動なし（TC-M2）。`promote_standard_toml` の `.bak` 退避（06 参照）と git revert + 再 push が実質手段。
- **本番/開発設定の分離**: `.env` は NAS 専用・CD は上書きしない、`VANGUARD_ENV` 分岐、CORS 本番空。**混入リスクの実例は `.env.example` の BetTypeSpec=1**（02 SP-B1）のみ。
- **deploy ユーザー・SSH・ポート**: BatchMode・Strict known_hosts・ポートは secret 化。NAS 上で root か一般ユーザーかは未確認。health check は `127.0.0.1:${VANGUARD_UI_PORT}` で外部非依存 — 妥当。

## G. 保守性・拡張性レビュー

- **券種追加の触点**（新券種 1 つで同期が必要な箇所の実測）: `ALL_BET_TYPES`（simulator / models の 2 定義）、`PortfolioParams` の `w_* / ev_threshold_* / min_odds_* / max_odds_* / max_tickets` 系フィールド群、`_normalize_weights` ×2 + `portfolio_bet_type_weights`（TC-m2）、候補ビルダー（`_build_*_candidates` の if/elif 系列 — 約 700 行帯）、`bet_type_calibrator` の predict 系、`_PayoutIndex` の type 分岐、`STAKE_UNIT_MULTIPLIER_V1`、NoBetReason の `<TYPE>_EV_BELOW_THRESHOLD`、frontend `bet-types.ts` / 表示ラベル、OpenAPI enum、テスト群。**約 12〜15 触点**で、if 塊そのものより「並列フィールドの手書き列挙」が主リスク。`BetTypeSpec.stake_unit_multiplier` が未知券種で ValueError（サイレント 1.0 禁止）にしている設計は、追加漏れを早期検出する良い柵 — 同じ fail-loud を `_normalize_weights` 系にも広げるべき。
- **preset の重複定義**: 数値正本は `tactic_profile.py` に一元化（spec から明示委譲 — 良）。重複は docs 側の個数表記（02 SP-M3）と、v2/v3 改称の表示解決（07 OS-M2）。
- **ハードコード**: ゲート定数は `doctrine_layer_a_config` に集約（良）。残置は evidence 出力名の日付（06 EV-m3）、`DEFAULT_RACE_ID` 等のテスト定数（許容）。
- **backend/frontend/docs/tests 同期**: 契約は CI で機械同期、docs は docs-sync ルール + format check のみ（**リンク切れ・節番号参照の検査なし** — webui-guide §9.9.7 参照型ルールが平易化リライトで壊れるリスクは 01 CR-M2 と同根）。markdown link checker の CI 追加を推奨。

## H. ドキュメント整合性レビュー

02 レビューの結論を維持しつつ本フェーズ視点で要約する: 仕様正本の自己宣言と相互参照様式は強い一方、(a) BetTypeSpec 三つ巴矛盾（SP-B1）、(b) 開発姿勢の重複 drift（SP-M1/CR-B1）、(c) PLAY 残骸 3 箇所（SP-m2）、(d) Cursor ルールの LLM 補助予測残骸（CR-M1）が未解消。**「開発者が次に何をすべきか」**の正本（execution-backlog.md）は ZIP 外で未確認だが、コード内に `P0_WEEK_LABEL = "2026w22"`（doctrine_layer_a_config 行 22、「update weekly until w23 starts」コメント）という**手動更新前提のプレースホルダ**があり、backlog とコード定数の二重管理が drift 源になっている。CI の docs 検査は format のみで、整合検査（リンク・節参照・PLAY 残骸 grep）が無い — `rg "PRO / PLAY" docs/spec` を CI に足すだけで (c) の再発は防げる。

## I. 反証コマンド

1. **CD が CI 非依存（即時）**:

```bash
rg -n "workflow_run|needs:" .github/workflows/cd.yml || echo "CI ゲートなし (=TC-M1)"

```

1. **stop→build 順とロールバック不在（即時）**:

```bash
rg -n "compose stop|rm -f|up -d --build|previous" .github/workflows/cd.yml

```

1. **skip 全数と artifacts 条件（即時）**:

```bash
rg -n "pytest.skip\(" tests | wc -l
rg -n "pytest.skip\(" tests/unit | rg "toml|artifacts|無い|missing"

```

1. **weak assertion / xfail（即時）**:

```bash
rg -n "xfail|pytest.mark.skip" tests | wc -l   # 期待: 0
rg -n "if not result.empty" tests/unit/analysis/test_milp_per_ticket_cap.py

```

1. **重複実装（即時）**:

```bash
rg -n "def _normalize_weights" src/vanguard --type py

```

1. **CI 相当のローカル実行（任意・中時間・DB 不要）**:

```bash
uv sync --frozen --all-groups && uv run task quality:backend
uv run task t2-8-l2a-gate-check-ci

```

1. **integration の skip 確認（任意・要DB/要artifacts）**:

```bash
uv run pytest -m integration -ra tests/integration/

```

1. **docs 残骸 grep（即時・CI 追加候補）**:

```bash
rg -n "PRO / PLAY" docs/spec/

```

## J. 最小追加テストセット

**P0（本番昇格前に必須 — Blocker/Major 修正の固定）**

1. **リークガード現行世代検出**（03 DL-B1）: `T6_NATIVE_MARKET_FEATURE_NAMES` + 軌道 15 列を guard に通し、allowed 以外**全件**検出を assert。
2. **MILP 安全柵**（05 BS-M2）: halt で空選抜 / `kelly_max_bet_per_ticket` 反映 / `guardrail_multiplier=0.5` で合計半減、の 3 assert。
3. **adoption gate 境界 + promotion 連動**（06 EV-B1）: `evaluate_gate1` の 4 境界値（1.00 / −0.20 / 150 / p20=None）と、gate FAIL summary で `run_phase_t_u_production_promotion(promote=True)` が TOML を書かないこと。
4. **予算縮小固定点**（05 BS-M1）: b_disp=300・1000 円 ×5 で合計 ≤ b_disp。
5. **Meta 特徴の確定人気除外**（03 DL-M1）: `_build_feature_columns` が `popularity` を返さないこと（修正とセット）。

**P1（運用再開までに）** 6. 確率プロパティテスト: blend/stack/calibration 経由の出力 ∈[0,1]・レース内正規化 Σ=1。7. 推論欠損列の fail-loud（04 PL-M3）: 欠損列 1 本で warning、閾値超で failure_code。8. 同着決済 fixture（win 2 頭・place 4 頭）の実払戻突合。9. strict odds_source（03 DL-M3）: `odds_t30_source` 欠落 CSV で例外。10. fallback circuit 遷移（OFF→ON 化とセット、07 OS-M1）。

**P2（保守性）** 11. `_normalize_weights` 一本化後の同値テスト（3 実装の出力一致を固定してから統合）。12. CI skip ベースライン検査（TC-M3 ①）。13. v2 snapshot → v3 表示 mapper 互換（07 OS-M2）。14. 新券種追加チェックリストの lint 化: `ALL_BET_TYPES` に仮券種を足して落ちるべき箇所が全て落ちることを確認する meta テスト。

---

**未確認事項の明示**: GitHub ブランチ保護設定、NAS の deploy ユーザー権限、`scripts/` の lint 対象性、deploy.md / execution-backlog.md（ZIP 外）、CI の実際の skip 件数ログ、coverage 実測値は未確認である。
