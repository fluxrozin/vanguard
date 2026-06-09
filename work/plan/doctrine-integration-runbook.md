# Vanguard Doctrine Integration — 実施手順書

本書は [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)（以下「Plan」）の §5（採用導入策 P1〜P17）と §7（16 週ロードマップ・Gate 1〜4）を、コードと正本仕様に落とすための実施手順書である。Plan **v2.8**（2026-06-08 時点）に同期する。

**開発姿勢（2026-06-08）**: **本番運用なし** — 層 A 週次・Gate 正式手順は **本番再開まで実行不要**（[`development-posture.md`](../../docs/guide/development-posture.md)）。本書は手順の保管庫として維持する。

**P17 Stage 0a–4 は 2026-05-27 完了済** — 正本 UI は `frontend/src/app/(operator)/`（URL **`/` 根**）。**PLAY モードは 2026-06-04 廃止** — [`play_mode_removal_20260604.md`](../../docs/analysis/evidence/play_mode_removal_20260604.md)。**Stage 5 4b 完走**（2026-06-08）— [`p17_stage5_w23_monitor_20260608.md`](../../docs/analysis/evidence/p17_stage5_w23_monitor_20260608.md) · [`p17_prod_410_closure_20260608.md`](../../docs/analysis/evidence/p17_prod_410_closure_20260608.md)。**層 A W1=2026w23 完走** · **W2=2026w24 DB 待ち**。進行の真実の源は [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) §0.1 を参照する。

- 各 Phase Pn には **前提条件 → 着手前確認 → 作業手順 → 完了チェック → 検証 → ロールバック** の 6 ブロックを揃える。
- 完了チェック項目は GitHub Markdown のタスクリスト（`- [ ]`）として記述し、進行中の PR / Issue で逐次マークすること。
- 本書は「どう動かすか」のみを記す。**「なぜ動かすか」は Plan を、「いつ動かすか」は [`doctrine-integration-roadmap.md`](./doctrine-integration-roadmap.md) を、「動かしたか」は [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) を参照する**。
- Gate 前の複数時期検証（過去週 replay）は Plan §4.7 / 本書 §0.8 を正本とする。

## 0. 共通の準備と規律

### 0.1 ブランチ命名規約

Phase Pn の作業ブランチは次の規約に従う。

```text
feat/doctrine-Pn-<slug>      # 新規導入
fix/doctrine-Pn-<slug>       # 不具合修正・ロールバック
docs/doctrine-Pn-<slug>      # ドキュメントのみの同期
```

例: `feat/doctrine-P1-quarter-kelly-shadow`、`feat/doctrine-P3-signed-kl-portfolio`。

### 0.2 PR / コミット規約

- コミットメッセージは `.cursorrules` の Conventional Commits 規約に従う（日本語・である調）。
- 1 Phase 1 PR を基本とする。Phase が大きい場合は段階（Phase A / B / C）で分割可。
- PR タイトル冒頭に `[doctrine-Pn]` を付け、本書の該当節への参照を Description に含める。

### 0.3 共通の品質サイクル

各 Phase の完了前に必ず以下を実行する（`.cursor/rules/quality-cycle.mdc` に従う）。

```bash
uv run task quality              # Python + Frontend + Docs + HTML 全部
# 部分実行（変更領域に応じて）
uv run task quality:backend      # Python のみ
uv run task quality:web          # Frontend + Docs + HTML
```

### 0.4 共通の検証アーティファクト保存先

| 種別                       | 保存先                                                                        |
| -------------------------- | ----------------------------------------------------------------------------- |
| Phase 完了ログ             | `docs/analysis/evidence/doctrine_integration_P<n>_<yyyymmdd>.md`              |
| Shadow ラン結果            | `artifacts/portfolio_sim_shadow/P<n>_<yyyymmdd>/`                             |
| WFwd 結果                  | `artifacts/wfwd/P<n>_<yyyymmdd>/`                                             |
| 週次レポート               | `artifacts/monitoring/mvp_weekly/<yyyy>W<ww>.json`                            |
| Gate 判定証跡              | `docs/analysis/evidence/doctrine_integration_gate<n>_<yyyymmdd>.md`           |
| 複数時期リハーサル（層 B） | `docs/analysis/evidence/doctrine_integration_<phase>_rehearsal_<yyyymmdd>.md` |
| 思想ロールバック証跡       | `docs/analysis/evidence/doctrine_rollback_<topic>_<yyyymmdd>.md`              |

### 0.5 共通のロールバック手順骨子

1. 該当 PR をリバート（`git revert -m 1 <merge-commit>`）。
2. 関連 TOML（`configs/portfolio/*.toml` / `artifacts/portfolio_opt/best_portfolio_config.toml`）を直前の安定バージョンに戻す。
3. `uv run task quality:backend` で数値再現性を確認。
4. `docs/analysis/evidence/doctrine_rollback_P<n>_<yyyymmdd>.md` に経緯・撤回理由・再導入条件を記録。
5. [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) の該当 Phase を `rolled back` 状態へ更新。

### 0.6 3 制約 PASS セルフチェック（Plan §4.6 / Vol.IV §04-a）

各 Phase の着手前に、Plan §4.6 横断フレームに従い 3 制約セルフチェックを行う。これは各 Phase 個別の手順ではなく、**着手判断の前提**として全 Phase 共通で必ず実施する。

```text
□ 質（入口）: 本 Phase は EV ゲート・採用ゲート・Layer1 純粋契約を緩める方向にしていないか
□ 量（資金）: 本 Phase は ¼ Kelly・MILP 上限・DD ガードレールの 5 重防御を毀損しないか
□ 時間（精神）: 本 Phase は運用負荷・週次運用工数・合議負荷を不当に増やしていないか
```

3 つすべてに `✓` が付かない限り、Phase 着手は保留する。違反項目があれば §10 合議事項として扱い、Plan §10 に記録する。各 Phase の **「前提・依存」節は、本セルフチェックの PASS を黙示的に要求する**（個別節で再掲しないが、本節を参照することと等価）。

### 0.7 DD 4 視点による評価規律（Plan §3.0.3 / §9.1.2 / Vol.IV §02-a）

Phase 検証で DD を評価する際は、`max_drawdown` 単体ではなく次の 4 視点を併読する。Phase 個別の「検証」節では既存の `max_drawdown` PASS を確認したうえで、必要に応じて以下を週次レポート（§5.13 doctrine_alignment）から拾う。

| 視点     | 確認方法                                                            |
| -------- | ------------------------------------------------------------------- |
| 深さ     | `max_drawdown` 値が採用ゲート閾値内（単券種 ≥ −0.20、複合 ≥ −0.30） |
| 長さ     | DD 期間（連続水面下週数）が **8 週**を超えていないか                |
| 回復速度 | 回復までの時間が DD 発生からの **3 倍**を超えていないか             |
| 閾値     | 採用ゲート閾値そのものを緩める提案が合議に上がっていないか          |

二つ以上の視点が同時に違反している場合は Plan §9 思想ロールバック手順に切り替える。

**Vol.VI 付録 B との対応（Plan §5.7.4）**: ガードレールトリガは時間窓ごとに統合されている。短窓 shrink（週次 ROI < 0.80 等）・長窓 halt（rolling 50 ROI < 0.85 等）の採否ごとの境界は Plan §10 合議事項 #16 で扱う。本節では DD 4 視点と短窓トリガを混同しないこと（DD 4 視点は評価フレーム、トリガは作動条件）。

### 0.7.1 資金統治 4 層スタックの設計契約（Plan §3.0.4 / §0.3 不変条件 #8 / Vol.VI §02 / §05）

Phase 実装で資金管理に関わる変更（§5.1 P1・§5.7 P7・§5.13 P13・§5.16 P16・§5.17 P17）を行う際は、4 層スタックの責務境界を保つ。

| 層               | 責務                                        | 実装位置（例）                                 | 本書での扱い                 |
| ---------------- | ------------------------------------------- | ---------------------------------------------- | ---------------------------- |
| ① パラメータ層   | 設定値・前提（ロジックではない）            | `PortfolioParams` / `configs/portfolio/*.toml` | §16 P16 影響プレビューの対象 |
| ② 賭け金計算層   | 1 レース金額決定（主軸・σ 抑制）            | `compute_fractional_kelly_stake`               | §1 P1                        |
| ③ 券種配分層     | 8 券種への内部配分                          | `portfolio.py` MILP                            | §3 P3・§4 P4                 |
| ④ ガードレール層 | **②③ に乗数として作用**（基本ロジック不変） | `auto_halt.py` / `monitoring/mvp_weekly`       | §7 P7・§13 P13               |

**設計契約**: ④ ガードレールの発火は ②③ のロジックを書き換えない。`stake_after_guardrail = stake * guardrail_multiplier` の乗数として作用するのみで、状態が回復すれば乗数は 1.0 に戻る。可逆性こそが長期運用の前提である（§0.3 不変条件 #8 / Plan §5.7.0）。

### 0.8 複数時期検証（Plan §4.7）

Gate 前の頑健性確認は **過去週 replay（層 B）** と **forward 連続4週（層 A・Gate 正式）** を分離する。層 B の PASS を Gate 通過の代わりにしない。

#### 0.8.1 推奨ストラタ

| ストラタ | 参考 `week_label` | 主な確認                                      |
| -------- | ----------------- | --------------------------------------------- |
| 早期     | w06〜w08          | 装置スモーク・JSON スキーマ・リグレッション 0 |
| 中期     | w10〜w13          | Gate 同型の連続4週集計（P1 / P13）            |
| 後期     | 直近完了週帯      | 直近レジーム・auto-halt 履歴累積              |

各 Gate 着手前に、当該 Phase に関係するストラタを **すべて** 実行する。標準データレンジは `operations-guide.md` §3.6 の **2026w06〜w14** とする。

#### 0.8.2 実行手順（層 B・過去週 replay）

**規律**: 本番 `artifacts/monitoring/mvp_weekly/progress.json` を上書きしない。出力は `artifacts/portfolio_sim_shadow/` または `shadow_comparison/runs/<実行ID>/` に分離する。

- **Portfolio 装置 replay**（P1 / P2 / P7 / P13）— 週ごとに `--portfolio-audit-only` で prod / shadow TOML を実行する。

```bash
# 例: 中期 w12・prod
uv run task analysis:rerun-portfolio-audit-week -- \
  --week-label 2026w12 \
  --run-meta-path <既存 run_meta.json> \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000.toml \
  --no-sync-run-meta

# 例: 同一週・shadow
uv run task analysis:rerun-portfolio-audit-week -- \
  --week-label 2026w12 \
  --run-meta-path <既存 run_meta.json> \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml \
  --variant-label shadow_kelly_full \
  --no-sync-run-meta
```

- **P1 差分 JSON** — 週次 JSON が揃う場合は `scripts/compare_shadow_kelly_week.py` または `bash scripts/run_shadow_kelly.sh <date> <week_label>` を用いる。
- **多週 shadow 一括** — `operations-guide.md` §3.6.1（`--run-weekly-summary` なし）でストラタ内の週を列挙実行する。

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --week-labels "2026w06,2026w07,2026w08" \
  --run-config-path "<primary TOML>" \
  --shadow-config-path "<shadow TOML>" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/doctrine_rehearsal_early_<yyyymmdd>"
```

- **auto-halt 履歴** — ストラタ内の週を **古い順** に replay し、`*_auto_halt_precheck.json` の発火 / 非発火を記録する。
- **evidence 起票** — `docs/analysis/evidence/doctrine_integration_<phase>_rehearsal_<yyyymmdd>.md` にストラタ別 PASS/FAIL 表を記載する（Gate 正式 evidence とは別ファイル）。

#### 0.8.3 層 A（forward 正式判定）

Gate checklist §3 の forward 条件は、新週到達後の本番週次パイプライン（`operations-guide.md` §3）でのみ満たす。**加速トラック**（Plan §4.7.6）では Gate 1–3 は **連続2週**、Gate 4 / P5 Stage 3 は **連続4週**。標準トラックは Gate ごと **連続4週**。層 B 完了は Gate 会議の **前提条件** とし、Gate 会議の **代替** とはしない。

#### 0.8.4 層 B+（待機期・Gate 間補強 — Plan §4.7.1a / §10 #22）

層 A 未到達時の日次〜週次ルーチン。**Gate 正式の代替ではない**。

```text
1. uv run task analysis:probe-doctrine-forward-weeks  # p0_ready / w1_ready
2. ready 前: run_doctrine_layer_a_weekly.sh YYYYwWW --dry-run のみ
3. ready 後: run_doctrine_layer_a_weekly.sh → export-doctrine-gate1-forward-evidence
4. 任意: prod TOML 変更後 w10–w13 再 replay（--no-sync-run-meta・出力分離）
5. P17: bash scripts/monitor_p17_stage5.sh（週次）
6. 証跡: docs/analysis/evidence/doctrine_integration_layer_b_plus_<topic>_<yyyymmdd>.md
```

**禁止**: 過去週を Gate evidence §A に転記、`DOCTRINE_FORWARD_WEEKS` の Gate 正式用差し替え、`progress.json` 本番上書き。

正本: [S10-22 minutes](../../docs/analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md) / [改定案](./doctrine-integration-plan-amendment-4.7-layer-b-plus.md)

### 0.9 加速トラックの日次ループ（Plan §4.7.6 / §7.5）

**目的**: 実装と過去週検証を **カレンダー週待ちにせず**進め、本番反映だけ層 A で拘束する。

#### 0.9.1 1 営業日の標準ループ

```text
1. 実装 / PR（該当 Phase の runbook 節）
2. uv run task quality:backend（変更範囲）
3. 層 B: 9週バッチ または 当該週だけ rerun-portfolio-audit-week
4. 必要なら WFwd / 単体テスト
5. PASS → merge_go evidence 起票 → merge
6. Prod GO 条件を満たした Phase のみ TOML 本番反映（合議・checklist §0 参照）
7. 金曜: 層 A 当週があれば run_doctrine_layer_a_weekly.sh
```

#### 0.9.2 Merge GO バッチ（A1 初日・新 Phase 配線後）

```bash
# 全週 primary vs shadow（progress.json 非更新）
uv run task analysis:run-weekly-shadow-batch -- \
  --iso-year 2026 --week-from 6 --week-to 14 \
  --run-config-path configs/portfolio/budget_profile_5000_180000.toml \
  --shadow-config-path configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/doctrine_merge_go_<phase>_<yyyymmdd>"

# Gate 1 用・中期4週のみ（P1 Shadow 判定）
uv run task analysis:run-weekly-shadow-batch -- \
  --week-labels "2026w10,2026w11,2026w12,2026w13" \
  --run-config-path configs/portfolio/budget_profile_5000_180000.toml \
  --shadow-config-path configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/doctrine_p1_mid4_<yyyymmdd>"
```

#### 0.9.3 証跡の分離

| 判定      | ファイル例                                                                                 |
| --------- | ------------------------------------------------------------------------------------------ |
| Merge GO  | `docs/analysis/evidence/doctrine_integration_P3_merge_go_20260526.md`                      |
| Prod GO   | `docs/analysis/evidence/doctrine_integration_P3_prod_go_20260527.md`（可決済）             |
| Gate 正式 | `docs/analysis/evidence/doctrine_integration_gate2_20260715.md`（§B 層 B 表 + §A 層 A 表） |

#### 0.9.4 Gate 待ち中の実装

Gate N の層 A が未完了でも、Gate N+1 の Phase は **層 B で PASS 次第 merge してよい**。`kl_filter_enabled` 等の本番フラグは checklist の Prod GO 行まで `False` 既定を維持する（**P3 は 2026-05-27 Prod GO 可決済** — [P3 prod go](../../docs/analysis/evidence/doctrine_integration_P3_prod_go_20260527.md)）。

**forward 週マップ（正本）**: W1=`2026w23` … W4=`2026w26` — [week map](../../docs/analysis/evidence/doctrine_integration_W1_week_map_20260525.md)。w19/w20 前倒し試行は [観測のみ](../../docs/analysis/evidence/doctrine_integration_forward_week_revert_20260525.md)（Gate 正式判定に不使用）。

**毎週（層 A）**:

```bash
# W1 到達後
uv run task analysis:check-doctrine-w1-preflight
bash scripts/run_doctrine_layer_a_weekly.sh 2026w23   # YYYYwWW を当該週に置換
uv run task analysis:export-doctrine-gate1-forward-evidence
```

`run_doctrine_layer_a_weekly.sh` は以下を順に実行する。

1. 本番週次（`staking_mode=fractional_kelly`・`kelly_fraction=0.125`・Gate1 セッション A 反映済み）
2. Shadow Kelly 再監査 + shadow 週次 JSON 生成
3. `staking_mode_shadow_diff` を prod 週次 JSON にパッチ + standalone 差分 JSON 出力
4. Gate 1 forward 進捗 JSON + markdown evidence 更新

**出力**:

| 成果物        | パス                                                                                                               |
| ------------- | ------------------------------------------------------------------------------------------------------------------ |
| prod 週次     | `artifacts/monitoring/mvp_weekly/YYYYwWW.json`（`doctrine_alignment` / `zone_share` / `staking_mode_shadow_diff`） |
| shadow 週次   | `artifacts/monitoring/mvp_weekly/YYYYwWW_shadow_kelly_full.json`                                                   |
| P1 差分       | `artifacts/monitoring/mvp_weekly/YYYYwWW_staking_mode_shadow_diff.json`                                            |
| Gate 1 進捗   | `artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json`                                                  |
| 中間 evidence | `docs/analysis/evidence/doctrine_integration_gate1_forward_<yyyymmdd>.md`                                          |

**規律**:

- 層 B replay で `progress.json` を上書きしない（§0.8.2）
- `zone_share_within_anchor=false` は観測期警報のみ（Gate 不通過理由にしない）
- W4 三者合議の正式 evidence は `doctrine_integration_gate1_<yyyymmdd>.md` を別途起票する
- **合議準備（Gate 1）**: [gate1_council_pack](../../docs/analysis/evidence/doctrine_integration_gate1_council_pack_20260525.md) と [議事録テンプレ](../../docs/analysis/evidence/doctrine_integration_gate1_council_ballot_20260525.md)。セッション A（2週短縮・⅛ Kelly Prod GO）を層 A データ到達前に可決してよい

## 1. Phase P1 — ¼ Kelly 本番活性化

**Plan 参照**: §5.1 / §2.2 / §7.2 W1–W5  
**優先度**: P1 最優先（Tenet iii「σ > α」の本番達成）  
**担当レイヤ**: Portfolio + Decision

### 1.1 前提・依存

- 依存タスクなし（最先行）。
- ただし **P7（連敗停止自動化）と同一 PR セット**で進める（Plan §5.1.3）。
- 必要環境変数: 本番予算（`VG_BUDGET_PROFILE=5000_180000`）が読める状態。
- **Vol.VI §03 採用順序の遵守**: Shadow → 採用ゲート確認 → 合議 → 本番切替 → 月初 bankroll リバランスの順序は不可逆。本書 §1.3 Phase 1.A〜1.C は Vol.VI §03 と完全一致しており、順序を入れ替えない。本 Phase は同時に Vol.VI §02 4 層スタックの **② 賭け金計算層** の本番起動でもある（Plan §3.0.4）。

### 1.2 着手前チェックリスト

- [ ] `configs/portfolio/budget_profile_5000_180000.toml` の現行値を読み、`staking_mode = "fixed"`・`kelly_bankroll = 857000`・`kelly_max_bet_per_ticket = 5000` を確認した
- [ ] `src/vanguard/analysis/portfolio_simulator.py:_compute_kelly_bet_amount` の挙動を理解した（`kelly_fraction` 既定 0.25・100 円単位丸め）
- [ ] 本番採用ゲート（`roi_proxy_corrected ≥ 1.00`・`max_drawdown ≥ -0.20`・`n_bets ≥ 150`）の現在値を `artifacts/monitoring/mvp_weekly/` 直近 4 週分で確認した
- [ ] P7 のトリガ実装方針（§7 参照）を読み、同一 PR セットの構成に合意した

### 1.3 作業手順

#### Phase 1.A — Shadow 評価準備（W1）

1. `src/vanguard/analysis/portfolio_simulator.py` の `PortfolioParams` に新値 `staking_mode = "halt"` の追加準備（P7 で具体化）。型ヒントを `Literal["fixed", "fractional_kelly", "halt"]` に拡張。
2. Shadow 用 TOML を作成: `configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml`。`staking_mode = "fractional_kelly"`・`kelly_fraction = 0.25` を設定。
3. `scripts/run_shadow_kelly.sh`（新規）を作成し、本番設定と Shadow 設定を同時に走らせる。出力は `artifacts/portfolio_sim_shadow/P1_<yyyymmdd>/{prod,kelly_full}/` に分離。
4. 週次レポートに `staking_mode_shadow_diff` ブロックを追加し、ROI / DD / n_bets の差分を出力する。

#### Phase 1.B — ⅛ Kelly 半移行（W3）

1. Shadow 評価 4 週で採用ゲート PASS かつ ROI 差分 ±5% 以内であることを確認する（§1.5 検証）。
2. `configs/portfolio/budget_profile_5000_180000.toml` を編集:
   - `staking_mode = "fractional_kelly"`
   - `kelly_fraction = 0.125`（⅛ Kelly）
3. `tests/unit/analysis/test_portfolio_simulator.py` に半移行スモークテストを追加。
4. PR 本文に `gate1_pass_evidence: docs/analysis/evidence/doctrine_integration_gate1_<yyyymmdd>.md` を明記。

#### Phase 1.C — ¼ Kelly フル移行（W5）

1. 半移行から 4 週連続で採用ゲート PASS、`max_drawdown ≥ -0.20`（複合は -0.30）を維持していることを確認する。
2. `kelly_fraction = 0.25` に書き換え。
3. 本番反映後、最初の週次レポートで自動 halt が発火していないことを確認する。

### 1.4 完了チェックリスト

- [ ] Phase 1.A の Shadow 比較 4 週分の証跡が `artifacts/portfolio_sim_shadow/P1_*/` に保存された
- [ ] Phase 1.B で `staking_mode = "fractional_kelly"`・`kelly_fraction = 0.125` が本番 TOML に書き込まれた
- [ ] Phase 1.B 後 4 週連続で採用ゲート（ROI ≥ 1.00 / DD ≥ -0.20 / n_bets ≥ 150）を満たした
- [ ] Phase 1.C で `kelly_fraction = 0.25` が本番 TOML に書き込まれた
- [ ] `docs/spec/optimization-design.md` §4 / §5 が ¼ Kelly 本番起動に合わせて更新された（Plan §11.1 同期）
- [ ] `docs/guide/operations-guide.md` に **bankroll 更新ルール**（§1.6 参照）が正本化された
- [ ] Gate 1 判定証跡 `docs/analysis/evidence/doctrine_integration_gate1_<yyyymmdd>.md` を起票した
- [ ] [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) Gate 1 の該当行にチェックを入れた

### 1.5 検証

```bash
uv run task quality:backend
uv run pytest tests/unit/analysis/test_portfolio_simulator.py -k kelly
uv run python -m vanguard.analysis.backtest \
    --config configs/backtest/CURRENT_layer1.toml \
    --portfolio configs/portfolio/budget_profile_5000_180000.toml \
    --window-weeks 4 \
    --out artifacts/portfolio_sim_shadow/P1_$(date +%Y%m%d)/
```

確認指標:

- Shadow と本番の `roi_proxy_corrected` 差分が ±5% 以内
- `max_drawdown` が本番より浅い（または同等）
- `n_bets` が ±10% 以内
- 100 円単位丸めにより `bet_amount = 0` の ticket が NO_BET に正しく流れる

### 1.6 bankroll 更新ルール（合議事項 §10 #3 と連動）

| 項目       | 規則                                                                                                    |
| ---------- | ------------------------------------------------------------------------------------------------------- |
| 更新粒度   | 月初（毎月初週、前月確定 P&L を反映）                                                                   |
| 増えた場合 | 前月末純資金 > `kelly_bankroll` のとき、差分の **50%** を反映                                           |
| 減った場合 | 前月末純資金 < `kelly_bankroll` のとき、差分の **100%** を反映                                          |
| 下限       | `kelly_bankroll < kelly_bankroll_initial × 0.5` で `staking_mode = "fixed"` に自動フォールバック＋ halt |
| 記録       | `artifacts/monitoring/bankroll_log.jsonl` に月次更新ログ                                                |

```bash
# 月初: 前月末純資金を反映（dry-run 推奨）
uv run task analysis:update-kelly-bankroll -- \
  --month-label 2026-05 \
  --month-end-net-worth 900000 \
  --dry-run

# 合議・確認後にログ追記 + TOML 更新
uv run task analysis:update-kelly-bankroll -- \
  --month-label 2026-05 \
  --month-end-net-worth 900000 \
  --write-toml
```

### 1.7 ロールバック

- ¼ Kelly 後 2 週連続で `roi_proxy_corrected < 1.00` の場合、`kelly_fraction = 0.125` に戻す。
- さらに 2 週連続で未達なら `staking_mode = "fixed"` に戻し、P7 連敗停止のみ残す。
- 戻し PR は `fix/doctrine-P1-rollback-to-fixed` で起票し、Plan §9.1 撤回条件と照合して合議に持ち込む。

## 2. Phase P2 — Zone Doctrine（rank_ratio）薄い導入

**Plan 参照**: §5.2 / §2.3 / §7.2 W1–W2  
**優先度**: P2（Tenet i「市場は階層化されている」の基盤）  
**担当レイヤ**: features + Portfolio

> **ステータス（2026-06-09）**: **開発実装完了** — `zone.py` · `append_rank_ratio_zone_columns` · `features.py` 観測列 · Layer1 禁止列維持。**本番 `zone_filter_enabled` は未 ON**。証跡: [`dev_lane_impl_batch_20260609.md`](../../docs/analysis/evidence/dev_lane_impl_batch_20260609.md)。

### 2.1 前提・依存

- P1 と並走可（Layer1 純粋契約と Portfolio 解釈層のみで完結）。
- `popularity`・`n_horses` 列がレース単位で取得可能であること（既存）。

### 2.2 着手前チェックリスト

- [ ] `src/vanguard/analysis/features.py` の `_ODDS_COLS` を読み、`odds_rank_ratio` が既にあること・Layer1 純粋契約で禁止列であることを確認した
- [ ] `src/vanguard/analysis/backtest.py:ODDS_ZONES` が研究用集計のみで Portfolio 配分に影響していないことを確認した
- [x] `configs/layer1_pure/banned_feature_columns.json` を読み、追加予定の `rank_ratio` が現状未登録であることを確認した — **2026-06-09 登録済**

### 2.3 作業手順

1. **新規モジュール作成**: `src/vanguard/analysis/zone.py` を作成。Plan §5.2.2 の `compute_rank_ratio`・`zone_of`・`ZONE_THRESHOLD_A`・`ZONE_THRESHOLD_B` を実装する。型は `Literal["A", "B", "C"]`。
2. **単体テスト**: `tests/unit/analysis/test_zone.py` を作成。以下のケースを最低でも含める。
   - 18 頭立てで pop=1 → rank_ratio=1/18 → zone="A"
   - 18 頭立てで pop=5 → rank_ratio≈0.278 → zone="B"
   - 18 頭立てで pop=13 → rank_ratio≈0.722 → zone="C"
   - 8 頭立てで pop=2 → rank_ratio=0.25 → zone="A"（境界値 0.25 ちょうど）
   - 不正入力（pop < 1 / pop > n_horses / n_horses ≤ 0）で `ValueError`
3. **Layer1 純粋契約の禁止列追加**: `configs/layer1_pure/banned_feature_columns.json` の `exact` に `rank_ratio` を追記。
4. **WFwd 数値不変確認**: `configs/backtest/CURRENT_layer1.toml` で WFwd を実行し、追加前後で Layer1 の OOF Brier が変化しないことを確認（`rank_ratio` 列は Layer1 学習行列に存在しないため必ず不変）。
5. **Portfolio simulator に `zone` 列付与**: `src/vanguard/analysis/portfolio_simulator.py` の候補生成段で `zone = zone_of(compute_rank_ratio(popularity, n_horses))` を付与。MILP より前の段階で行う。
6. **PortfolioParams 拡張**: Plan §5.2.4 のフィールドを追加（`zone_filter_enabled=False` 既定）。
7. **週次レポート**: `artifacts/monitoring/mvp_weekly/<week>.json` に `zone_share` ブロックを追加（zone 別 ticket 数・bet_amount 合計）。

### 2.4 完了チェックリスト

- [ ] `src/vanguard/analysis/zone.py` を作成し、`compute_rank_ratio` / `zone_of` を実装した
- [ ] `tests/unit/analysis/test_zone.py` の 8 ケース以上が PASS する
- [ ] `configs/layer1_pure/banned_feature_columns.json` に `rank_ratio` を追加した
- [ ] WFwd で Layer1 OOF Brier が追加前後で完全に一致した（数値証跡を evidence に保存）
- [ ] `portfolio_simulator` に `zone` 列が付与され、ticket dataframe に列が現れる
- [ ] `PortfolioParams.zone_filter_enabled = False`・`zone_min_ev_*`・`zone_share_min/max` 既定値が追加された
- [ ] 週次レポートに `zone_share` ブロックが出力された
- [ ] 4 週分のリグレッションテストで `zone_filter_enabled=False` のまま ROI / DD が完全一致した

### 2.5 検証

```bash
uv run pytest tests/unit/analysis/test_zone.py -v
uv run task quality:backend
uv run python -m vanguard.analysis.backtest \
    --config configs/backtest/CURRENT_layer1.toml \
    --portfolio configs/portfolio/budget_profile_5000_180000.toml \
    --window-weeks 4 \
    --out artifacts/wfwd/P2_$(date +%Y%m%d)/
```

確認指標:

- Layer1 OOF Brier 差分: **完全一致**（`rank_ratio` は学習行列に入らないため）
- Portfolio ROI 差分: ±0.001 以内（`zone_filter_enabled=False` のため）
- `zone_share` JSON が出力されている

### 2.6 ロールバック

- WFwd で Layer1 数値が変化した場合、`rank_ratio` を `banned_feature_columns.json` に **誤って入れていない** ことを確認（純粋契約の禁止列に追加した時点では学習に影響しない）。
- `zone` 列付与処理が NoneType エラー等で本番候補生成を壊した場合、`PortfolioParams.zone_filter_enabled = False` と組み合わせた try/except でフォールバック処理を追加。

## 3. Phase P3 — signed KL × Zone 6 マスの Portfolio 注入

**Plan 参照**: §5.3 / §7.2 W5–W6  
**優先度**: P3（Vol.II §03 の中心装置・完全新規導入）  
**担当レイヤ**: Portfolio + Decision

### 3.1 前提・依存

- **P2 完了が前提**（`zone.py` モジュールと `zone` 列付与が必須）。
- `implied_prob` 計算には確定オッズ（odds_pre_off）が必要。Layer1 純粋契約と分離した取得経路を用意する。

### 3.2 着手前チェックリスト

- [ ] P2 が完了し、`src/vanguard/analysis/zone.py` が import 可能である
- [ ] 週次レポートに `zone_share` ブロックが少なくとも 2 週分出力されている
- [ ] `src/vanguard/analysis/portfolio_simulator.py` の `_compute_ev_adj` または `_select_tickets` に列を追加できる位置を特定した

### 3.3 作業手順

1. **`zone.py` に関数追加**: Plan §5.3.1 の `implied_probability` / `signed_kl` / `kl_zone_multiplier` を実装する。`theta_high = 0.10`・`gamma = 2.0` は名前付き引数で外部から差し替え可能にする。
2. **単体テスト**: `tests/unit/analysis/test_signed_kl.py` を作成。最低 12 ケース（6 マス × 各 2 ケース: 境界・非境界）。
   - Cell A+ TRUST_MARKET: zone="A", skl=+0.05 → multiplier=1.00
   - Cell A- SKIP_FAVORITE: zone="A", skl=-0.05 → multiplier=0.00
   - Cell B+ BUY: zone="B", skl=+0.05 → multiplier=1.10（≈ 1.0+0.20×0.5）
   - Cell B- FADE_OPPOSITION: zone="B", skl=-0.05 → multiplier=0.50
   - Cell C+ DREAM: zone="C", skl=+0.15 → multiplier≈1.45
   - Cell C- SPURIOUS: zone="C", skl=+0.05 → multiplier=0.00（θ_high 未満）
3. **`PortfolioParams` 拡張**: `kl_filter_enabled: bool = False`・`kl_theta_high: float = 0.10`・`kl_gamma: float = 2.0` を追加。
4. **`portfolio_simulator` への注入**: `_compute_ev_adj` の最後段で、`kl_filter_enabled=True` のとき `ev_adj *= kl_zone_multiplier(zone, signed_kl_value, theta_high=..., gamma=...)` を適用。multiplier=0 のレコードは ev_adj が 0 になり、自然に NO_BET に流れる。
5. **Decision 契約 v0.2 列追加準備**: `src/vanguard/analysis/decision_contract.py` に `decision_dataset_v0_2_column_order()` を新設（Plan §5.5.2）。`rank_ratio`・`zone_label`・`implied_prob_normalized`・`signed_kl`・`kl_zone_multiplier` を含める。本 Phase では関数定義のみ・実書き出しは P5 で行う。
6. **Layer1 純粋契約の禁止列追加**: `configs/layer1_pure/banned_feature_columns.json` の `exact` に `signed_kl`・`kl_zone_multiplier`・`implied_prob_normalized` を追加。
7. **Shadow ラン**: `kl_filter_enabled=true` を Shadow 設定で 4 週評価し、6 マスのうち Cell A-・Cell C- の skip 件数、Cell B+・Cell C+ の boost 件数を週次レポートに記録。

### 3.4 完了チェックリスト

- [x] `zone.py` に `implied_probability` / `signed_kl` / `kl_zone_multiplier` の 3 関数が実装された
- [x] `tests/unit/analysis/test_signed_kl.py` の 6 マス 12 ケース以上が PASS
- [x] `PortfolioParams.kl_filter_enabled` 既定 False で Merge GO 時の後方互換を確認した
- [x] `decision_dataset_v0_2_column_order()` が定義され、列順テスト（`tests/unit/analysis/test_decision_contract.py`）が PASS
- [x] Layer1 純粋契約の禁止列に signed_kl 系 3 列が追加された
- [x] Shadow ラン 4 週で 6 マス内訳 JSON が出力された（`signed_kl_distribution` ブロック）— [shadow_4w](../../docs/analysis/evidence/doctrine_integration_P3_shadow_4w_20260527.md)
- [ ] Cell A- SKIP 件数・Cell B+ BUY 件数の事後検証 — **G2-P3-2 waiver**（forward W1–W4）
- [x] **Prod GO**: `best_portfolio_config.toml` に `kl_filter_enabled=true` — [prod go](../../docs/analysis/evidence/doctrine_integration_P3_prod_go_20260527.md)（2026-05-27）

### 3.5 検証

```bash
uv run pytest tests/unit/analysis/test_signed_kl.py -v
uv run pytest tests/unit/analysis/test_decision_contract.py -v
uv run task quality:backend
uv run python -m vanguard.analysis.backtest \
    --config configs/backtest/CURRENT_layer1.toml \
    --portfolio configs/portfolio/budget_profile_5000_180000_shadow_kl.toml \
    --window-weeks 4 \
    --out artifacts/portfolio_sim_shadow/P3_$(date +%Y%m%d)/
```

確認指標:

- 本番（`kl_filter_enabled=false`）と Shadow（`kl_filter_enabled=true`）の差分が **Cell A- / Cell C- の skip 件数のぶんだけ** n_bets が減っていること
- Cell A- で skip した馬の事後勝率が Cell A+ より明確に低いこと（事後解析）
- Cell B+ で boost した馬の事後 ROI が baseline より高いこと（または改善傾向）

### 3.6 ロールバック

- Shadow で Cell A- が誤判定（skip した馬の勝率が想定より高い）の場合、`kl_theta_high` を 0.05 まで下げて再評価。
- `theta_high`・`gamma` の調整でも改善しない場合、`kl_filter_enabled=false` に戻して signed KL は Decision 層のみで読む構成へ後退（Decision Stage 2 で復活させる）。

## 4. Phase P4 — Optuna penalty 注入（doctrine_penalty）

**Plan 参照**: §5.4 / §2.4 / §7.2 W2 → W3–W4 → W9 → W13  
**優先度**: P4（Tenet iv「思想と数値の決闘場」）  
**担当レイヤ**: portfolio_optimizer

### 4.1 前提・依存

- 依存なし（P1〜P3 と並走可）。
- ただし α 段階遷移の各回で Optuna 再最適化を行うため、計算リソースが必要。

### 4.2 着手前チェックリスト

- [ ] `src/vanguard/analysis/portfolio_optimizer.py:_objective_value` を読み、現状の式 `roi - λ_dd · dd_penalty + μ_sharpe · sharpe - ν_turnover · turnover - bets_penalty` を理解した
- [ ] `artifacts/portfolio_opt/best_portfolio_config.toml` の現行 trial パラメータを記録した（Baseline 比較用）
- [ ] Plan §5.4.1 `DOCTRINE_BOUNDS` の現行値（w_quinella ≥ 0.10 等）に対し、現行 `best_portfolio_config.toml` が **すべて Soft 段階制約を満たしている**ことを確認した

### 4.3 作業手順

#### Phase 4.A — Baseline 実装（W2、α=0）

1. `src/vanguard/analysis/portfolio_optimizer.py` に Plan §5.4.1 の `_doctrine_penalty` 関数を実装。`alpha=0.0` のとき必ず `0.0` を返すこと（早期 return）。
2. `_objective_value` のシグネチャに `alpha: float = 0.0`・`beta_zone: float = 1.0`・`beta_kl: float = 1.0` を追加し、戻り値を `roi - λ_dd·dd_penalty + μ_sharpe·sharpe - ν_turnover·turnover - bets_penalty - _doctrine_penalty(params, ...)` に変更。
3. `objective(trial)` 関数で `alpha = trial.suggest_categorical("doctrine_alpha", [0.0])` を一旦定数 0 として注入。これにより Baseline で Optuna run を行ってもリグレッションが起きないことを保証する。
4. 単体テスト `tests/unit/analysis/test_doctrine_penalty.py` を作成。
   - `alpha=0` でいかなる params でも penalty=0
   - `alpha=0.05` で `w_quinella=0.05` のとき penalty > 0
   - `alpha=0.05` で `w_quinella=0.10` のとき penalty=0（境界）

#### Phase 4.B — Soft 段階（W3–W4、α=0.05）

1. `doctrine_alpha` の探索空間を `[0.0, 0.05]` に拡張、もしくは固定 0.05 で別 study を走らせる。
2. 新 Optuna run（最低 500 trial）を実行し、`best_portfolio_config_soft.toml` を生成。
3. Shadow 4 週で Soft の挙動を評価。採用ゲート PASS なら本番採用、`best_portfolio_config.toml` を Soft 版に置換。

#### Phase 4.C — Firm 段階（W9、α=0.10）

1. Soft が 4 週連続 PASS したことを確認後、`doctrine_alpha=0.10` で再 Optuna。
2. ここで初めて `w_exacta` 等が `DOCTRINE_BOUNDS` 上限に近づき、現行値（0.290）から動く可能性がある。`docs/spec/future-work-track.md` §4.4 v2.1 二層運用との整合性を確認する。
3. ROI 改善 or DD 改善のいずれかを満たさない場合、Soft に戻す。

#### Phase 4.D — Hard 段階（W13、α=0.20）

1. Firm が 4 週連続 PASS したことを確認後、`doctrine_alpha=0.20`（上限）で再 Optuna。
2. **これが思想と数値の最終決闘場**。Hard で ROI が下がる場合、Plan §9 思想ロールバック手順を検討する。
3. 撤退判断は合議で行う（Plan §10 合議事項 #12）。

### 4.4 完了チェックリスト

- [ ] `_doctrine_penalty` 関数が実装され、`tests/unit/analysis/test_doctrine_penalty.py` が PASS
- [ ] Phase 4.A: Baseline（α=0）で新 Optuna run が現行 ± 2% 以内であることを確認した
- [ ] Phase 4.B: Soft（α=0.05）の `best_portfolio_config_soft.toml` が生成され、Shadow 4 週で採用ゲート PASS
- [ ] Phase 4.B 完了後、本番 `best_portfolio_config.toml` を Soft 版に置換した
- [ ] Phase 4.C: Firm（α=0.10）の Shadow 評価で ROI or DD いずれかが改善した（または同等）
- [ ] Phase 4.C で `docs/spec/future-work-track.md` §4.4 v2.1 比率との整合性を確認した
- [ ] Phase 4.D: Hard（α=0.20）の結果を合議に提出した（採用 / 撤退 / Firm 維持の三案比較）
- [ ] `docs/spec/optimization-design.md` §9 詳細式に `doctrine_penalty` の数式を転記した

### 4.5 検証

```bash
uv run pytest tests/unit/analysis/test_doctrine_penalty.py -v
uv run task quality:backend
# Soft 段階の Optuna run（背景実行・数時間〜数日）
uv run python -m vanguard.analysis.portfolio_optimizer \
    --doctrine-alpha 0.05 \
    --n-trials 500 \
    --out artifacts/portfolio_opt/soft_$(date +%Y%m%d)/
```

確認指標:

- Baseline run と現行値の `roi_proxy_corrected` 差分が ±2% 以内
- Soft 完了後の Optuna best が `DOCTRINE_BOUNDS` をすべて満たす
- Firm / Hard 段階で `w_quinella ≥ 0.10`・`w_trio ≥ 0.10`・`w_show ≥ 0.05`・`w_exacta ≤ 0.30`・`w_trifecta ≤ 0.30`・`w_frame_quinella ≤ 0.20` が成立

### 4.6 ロールバック

- 各段階で採用ゲート未達なら 1 段階下に戻す（Hard → Firm → Soft → Baseline）。
- Baseline まで戻して ROI 改善が見られない場合、`doctrine_alpha=0` を本番固定し、Plan §9 思想ロールバック手順で `DOCTRINE_BOUNDS` 自体の妥当性を再合議する。

## 5. Phase P5 — Decision 層段階配線

**Plan 参照**: §5.5 / §7.2 W11 → W13–W14 → W15  
**優先度**: P5（市場対峙処理の正規の置き場・検証鎖が最も重い）  
**担当レイヤ**: Decision (Shadow → 本番)

### 5.1 前提・依存

- **P3 完了が前提**（`decision_dataset_v0_2_column_order()` が定義済み）。
- **P7 完了が望ましい**（連敗停止 hard filter が同居する場所）。
- **P8 W11 Phase ix（`odds_flow_signed`）完了が並走**。

### 5.2 着手前チェックリスト

- [ ] 現状 `decision_score_threshold = 0`（実質バイパス）であることを本番 TOML で確認した
- [ ] `src/vanguard/analysis/decision_scorer.py` の現行 Shadow 出力フォーマットを確認した
- [ ] `src/vanguard/analysis/decision_train.py` の学習目的（`roi > 1` 2 値分類）を理解した
- [ ] P3 で `decision_dataset_v0_2_column_order()` 関数が定義済みであることを確認した

### 5.3 作業手順

#### Phase 5.A — Decision v0.2 列の本書き出し（W11）

1. `decision_contract.py` の v0.2 列定義に従い、`decision_dataset_v0_2.parquet` を書き出すパイプラインを構築。
2. 既存 v0.1 出力と並走させる（v0.1 は当面残す）。
3. v0.2 出力の sanity check: `signed_kl`・`zone_label`・`rank_ratio`・`implied_prob_normalized` が非欠損で出力されること。

#### Phase 5.B — Decision 学習 v0.2（W12）

1. `decision_train.py` の入力を v0.2 に切替え、signed KL・rank_ratio・odds_flow_signed を入力に加えた LightGBM を学習。
2. OOF 評価で Brier・ECE が v0.1 より劣化していないこと、`false_negative_rate < 5%` を確認する。
3. 旧モデル（v0.1）と新モデル（v0.2）は両方とも `models/decision/` に保存。

#### Phase 5.C — Stage 2 Shadow（W13–W14）

1. 本番 `decision_score_threshold = 0` のまま、Shadow 設定で `decision_score_threshold = 0.5`・`0.05`・`0.10`・`0.20` の 4 段階を WFwd 評価。
2. それぞれの段階で ROI / DD / n_bets の三採用ゲートを満たすかを確認。
3. Shadow ラン中の **Decision と Portfolio の判定が分かれたレース**（disagreement race）を一覧化し、Decision 側の判定理由（signed KL Cell / Pre-Off チャネル）を事後解析。

#### Phase 5.D — Stage 3 本番起動（W15、合議必須）

1. 合議で Plan §5.5.4 の 4 条件すべてを満たすことを確認する。
   - Shadow 評価完了（Brier・ECE 劣化なし）
   - 採用ゲート PASS
   - ROI / n_bets トレードオフが受容可能範囲
   - 不一致レース事後解析で Decision 側の判定が思想的に妥当
2. `configs/portfolio/budget_profile_5000_180000.toml` に `decision_score_threshold = 0.05`（または合議で定めた値）を書き込み。
3. 本番反映後 4 週で false negative rate < 5% を維持できなければ閾値を下げる。

### 5.4 完了チェックリスト

- [x] Phase 5.A: v0.2 parquet が本番パイプラインで書き出される — [prep](../../docs/analysis/evidence/doctrine_integration_P5_prep_20260527.md)
- [x] Phase 5.B: 全 OOF batch 完了 — [全 OOF batch](../../docs/analysis/evidence/doctrine_integration_P5_oof_full_batch_20260527.md)（v0_2 / v0_2_race_meta が v0_1 より Brier 改善）
- [x] Phase 5.B: FNR 層 B 集計（thr ≤ 0.10 で全週 < 5%）— [FNR layer B](../../docs/analysis/evidence/doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)
- [x] Phase 5.C: 4 段階閾値スイープ + FNR + **portfolio replay 16/16** — [stage2 sweep](../../docs/analysis/evidence/doctrine_integration_P5_stage2_shadow_sweep_20260527.md)
- [x] Phase 5.C: portfolio 週次 replay で ROI / DD / n_bets 三採用ゲートを確認 — [adoption gate](../../docs/analysis/evidence/doctrine_integration_P5_stage2_adoption_gate_20260527.md)（層 B mid4 **gate 未達**・記録済）
- [x] Phase 5.C: 不一致レース事後解析レポートが evidence に保存された — [disagreement](../../docs/analysis/evidence/doctrine_integration_P5_disagreement_shadow_20260527.md)（層 B w10–w13；層 A ROI 付き再解析は forward 後）
- [ ] Phase 5.D: 合議で 4 条件 PASS — **第一合議済** [minutes](../../docs/analysis/evidence/doctrine_integration_P5_stage3_council_minutes_20260528.md)（#1 可決・#2–4 延期・D1-R1 待ち）
- [ ] Phase 5.D: 本番 `decision_score_threshold > 0` が反映された
- [ ] 本番反映後 4 週で false negative rate < 5% を維持
- [x] `docs/spec/layer1-decision-layer-spec.md` §2.1 に v0.2 列定義が転記された — [§2.1 v0.2](../../docs/spec/layer1-decision-layer-spec.md#21-decision-行スキーマv0-正本v01-オプション)
- [ ] Gate 4 判定証跡 `docs/analysis/evidence/doctrine_integration_gate4_<yyyymmdd>.md` が起票された

### 5.5 検証

```bash
uv run pytest tests/unit/analysis/test_decision_contract.py -v
uv run pytest tests/unit/analysis/test_decision_scorer.py -v
uv run task quality:backend
# Stage 2 Shadow（FNR + replay）
uv run task analysis:p5-stage2-shadow-sweep
# portfolio replay のみ
uv run python scripts/run_p5_stage2_shadow_sweep.py --run-replay
# 採用ゲート横断集計（ROI / DD / n_bets）
uv run task analysis:p5-stage2-adoption-gate-report
# 不一致レース事後解析
uv run task analysis:p5-disagreement-shadow-report
```

確認指標:

- v0.2 学習モデルの OOF Brier ≤ v0.1 OOF Brier
- Decision Stage 2 false negative rate < 5%（4 段階すべて）
- 不一致レース事後 ROI: Decision 側「買わない」判定の方が ROI が高い、または同等

### 5.6 ロールバック

- Stage 3 で 2 週連続 false negative rate ≥ 5% なら閾値を 0.5 段階下げる。
- 4 週連続未達なら Stage 2 に戻し、`decision_score_threshold = 0` 復帰。
- v0.2 学習で Brier 劣化が継続なら v0.1 入力に戻し、新規列（signed_kl 等）の有効性を Plan §9 思想ロールバック手順で再合議。

## 6. Phase P6 — race_type 5 分類と三段スコープ構造

**Plan 参照**: §5.6 / §7.2 W6–W7  
**優先度**: 中  
**担当レイヤ**: features + Portfolio

### 6.1 前提・依存

- P2 と並走可。
- レースメタ列（`grade`・`track_type`・`n_horses`・`jra_track`）が確実に取得できること。

### 6.2 着手前チェックリスト

- [ ] `src/vanguard/analysis/features.py` の既存 `grade_special`・`grade_ord` 計算箇所を確認した
- [ ] `track_type=2`（障害）・`jra_track=false`（地方）のレースが既存 WFwd データに含まれていることを確認した

### 6.3 作業手順

1. **`features.py` に `classify_race_type` 追加**: Plan §5.6.1 の 5 分類関数を実装。出力は `SKIP`・`G1_small`・`G1_large`・`OP_G2_G3`・`CONDITIONAL` の 5 値。
2. **単体テスト**: `tests/unit/analysis/test_classify_race_type.py` を作成。最低 10 ケース（5 分類 × 2 ケース）。
3. **`PortfolioParams` 拡張**: Plan §5.6.3 のフィールドを追加（`race_type_filter_enabled=False` 既定）。
4. **Phase 1**: `race_type` 列を候補生成段で付与のみ（filter 無効）。
5. **Phase 2**: `race_type_filter_enabled=true` を Shadow で評価。`SKIP` のレースが NO_BET になることを確認。
6. **Phase 3**: `min_ev_override` を有効化（per-type EV ハードル）。**§5.4 doctrine_penalty Firm 通過後に行う**こと。

### 6.4 完了チェックリスト

- [ ] `classify_race_type` 関数が実装され、10 ケース以上のテストが PASS
- [ ] `PortfolioParams.race_type_filter_enabled = False` 既定で現行値が動かない
- [ ] Phase 1 で `race_type` 列が候補生成段で付与されている
- [ ] Phase 2 Shadow で SKIP レースが期待どおり NO_BET に流れることを確認
- [ ] Phase 3 は P4 Firm 通過後まで保留（着手していない）
- [ ] 週次レポートに `triage_breakdown` ブロック（参戦圏 / 監視圏 / 除外圏のレース数）が出力された

### 6.5 検証

```bash
uv run pytest tests/unit/analysis/test_classify_race_type.py -v
uv run task quality:backend
```

確認指標:

- SKIP 分類されたレースの ticket 数 = 0（Phase 2 後）
- 障害レース・地方所属レースが正しく SKIP に分類されている
- G1 分類が 12 頭以下 / 13 頭以上で `G1_small` / `G1_large` に分かれる

**Gate 2 §3.2.1 SKIP 4 週効果 — waiver（2026-05-27 部分合議 案 D 可決）**

- DB 全期間 SKIP 0 件の場合、配線確認（単体テスト + Phase 2 Shadow 層 B）を §3.2.1 充足とみなす。数値 ROI/DD 効果は **次クォーター forward 待ち**（[minutes](../../docs/analysis/evidence/doctrine_integration_gate2_p6_council_minutes_20260527.md)）。
- **再評価トリガ**: 週次 `uv run task analysis:probe-p6-skip-races` で `track_cd` 30–49 出現を検知した週に、層 B Shadow replay を実行し evidence を起票する。Prod GO は SKIP 週 replay 後の三者再合議まで延期。

### 6.6 ロールバック

- Phase 2 で SKIP filter により採用ゲート `n_bets ≥ 150` を割る場合、`race_type_skip_set` を空集合に戻す。
- 監視圏 / 除外圏の判定が誤って参戦圏を縮めすぎる場合、`min_ev_override` を緩める（Phase 3 まで導入を遅らせる）。

## 7. Phase P7 — 連敗停止の自動化（auto-halt triggers）

**Plan 参照**: §5.7 / §7.2 W1（P1 と同一 PR セット）  
**優先度**: P1 同等（σ 管理の安全弁）  
**担当レイヤ**: Decision

### 7.0 乗数原理の設計契約（Plan §5.7.0 / §0.3 不変条件 #8 / Vol.VI §02 / §05）

本 Phase で実装するすべてのトリガは、`stake_after_guardrail = stake * guardrail_multiplier` の **乗数として作用するのみ** で、②③（賭け金計算層・券種配分層）のロジックを書き換えない。

| 状態        | multiplier     | 該当トリガ                                                 |
| ----------- | -------------- | ---------------------------------------------------------- |
| 正常        | 1.0            | （何も覚えていない）                                       |
| 短窓 shrink | 0.5            | 週次 ROI < 0.80 等（採否は Plan §10 #16 合議）             |
| 短窓 halt   | 0.0            | 日次損失率 > 5% / 連敗 ≥ 5（採否は Plan §10 #16 合議）     |
| 長窓 halt   | 0.0 + 合議復帰 | rolling 50 ROI < 0.85 / rolling 100 DD < −0.25 / 連敗 ≥ 20 |

**実装規律**: `auto_halt_check()` の戻り値は `(should_halt: bool, multiplier: float, reason: str)` の 3 要素に統一し、`portfolio_simulator` 側で `stake *= multiplier` を一行で適用できる構造にする。基本ロジック（`compute_fractional_kelly_stake` 等）は書き換えない。

### 7.1 前提・依存

- **P1 と同一 PR セット**（Plan §5.7.1）。片方だけ動かさない。
- Vol.VI 付録 B 短窓トリガ（日次損失率 > 5% halt / 連敗 ≥ 5 halt / 週次 ROI < 0.80 shrink）の採否は Plan §10 合議事項 #16 で扱う。**本 Phase の初版実装は現行 4 トリガに限定**し、Gate 1 通過判定の前提として短窓トリガ採否の合議結果を反映する設計とする。

### 7.2 着手前チェックリスト

- [ ] Plan §5.7.1 のトリガ 4 種（consecutive_losses_20・rolling_50_roi_below_0_85・rolling_100_drawdown_25pct・weekly_roi_below_0_7）を理解した
- [ ] `staking_mode` Literal 拡張（`"fixed" | "fractional_kelly" | "halt"`）の必要性を確認した
- [ ] 復帰判断が合議のみ（個人判断不可）であることを `docs/guide/operations-guide.md` に正本化する合意を得た
- [ ] **Plan §5.7.4 Vol.VI 付録 B トリガ統合表との差分**を確認し、短窓トリガ採否を §10 合議事項 #16 として保留することを合意した
- [ ] 乗数原理（§7.0）に従い、`auto_halt_check()` が ②③ のロジックを書き換えない構造であることを設計確認した

### 7.3 作業手順

1. **`src/vanguard/analysis/auto_halt.py` 新規作成**: Plan §5.7.1 のトリガ定義をデータクラスとして実装。シグネチャは `auto_halt_check(history) -> (should_halt: bool, multiplier: float, reason: str)` とし、短窓トリガ採用時に shrink（multiplier=0.5）を追加できる拡張点を用意する。
2. **PortfolioParams 拡張**: `staking_mode: Literal["fixed", "fractional_kelly", "halt"]` に拡張（P1 同時）。
3. **Decision 層に組み込み**: `decision_scorer` または `portfolio_simulator` の冒頭で `auto_halt_check(history)` を呼び、トリガ発火時に `staking_mode = "halt"` へ自動切替＋ structlog 警告ログ。shrink の場合は `staking_mode` を変えず、計算後の stake に multiplier を乗算する経路を実装する（乗数原理 §7.0）。
4. **復帰手順の正本化**: `docs/guide/operations-guide.md` に「auto-halt 発火時の復帰は四半期合議のみ・個人判断不可」を明記。Vol.V §06-a が示した「ガードレール発火は失敗ではなく装置が機能している証拠」の運用文化も同節に書く。
5. **単体テスト**: `tests/unit/analysis/test_auto_halt.py` を作成。各トリガの発火・非発火境界をテスト。multiplier=1.0 / 0.5 / 0.0 の境界も含める。
6. **Vol.VI 付録 B 差分の合議準備**: Plan §10 合議事項 #16 用の比較表（現行 4 トリガ × Vol.VI 付録 B 全 7 トリガ）を `docs/analysis/evidence/doctrine_integration_P7_trigger_diff_<yyyymmdd>.md` に起票し、Gate 1 前合議に提出する。

### 7.4 完了チェックリスト

- [ ] `auto_halt.py` に 4 トリガが実装された
- [ ] `auto_halt_check()` の戻り値が `(should_halt, multiplier, reason)` の 3 要素に統一された
- [ ] `staking_mode` Literal が `"halt"` を含むよう拡張された
- [ ] Decision 層で auto-halt が稼働し、structlog 警告が出ることを確認した
- [ ] `docs/guide/operations-guide.md` に復帰手順（合議のみ）が正本化された
- [ ] 単体テスト 4 トリガすべてが PASS
- [ ] P1 と同一 PR セットでマージされた
- [ ] Vol.VI 付録 B トリガ統合表との差分表（§7.3 ステップ 6）を起票し、Plan §10 合議事項 #16 用に提出した
- [ ] 乗数原理に従い `compute_fractional_kelly_stake` 等の基本ロジックが書き換えられていないことを差分レビューで確認した

### 7.5 検証

```bash
uv run pytest tests/unit/analysis/test_auto_halt.py -v
uv run task quality:backend
# 過去データで意図的に連敗状況を再現し、トリガ発火を確認
uv run python -m vanguard.analysis.auto_halt --simulate --window-weeks 52
```

確認指標:

- consecutive_losses=20 ちょうどでトリガ発火
- rolling_50_roi=0.84 で halt、0.86 で非発火
- weekly_roi=0.69 で `warn`、0.71 で非発火

### 7.6 ロールバック

- 自動 halt が誤発火（DB 接続瞬断等の外部要因）した場合、当該トリガを一時無効化し、ログから原因を特定。
- トリガロジック自体の変更は合議事項とし、`docs/guide/operations-guide.md` の改訂とセットで行う。

## 8. Phase P8 — 暗黙知 10 特徴量

**Plan 参照**: §5.8 / §7.2 W9–W10（Phase A）→ W11–W12（Phase B + ix）  
**優先度**: 中（観察境界 L2 の代理）  
**担当レイヤ**: features + Decision

### 8.1 前提・依存

- P3 完了（Decision v0.2 列定義済み・`odds_flow_signed` を v0.2 に追加するため）。
- 各特徴量は **1 つずつ Layer1 に追加・SHAP 確認** が原則（同時追加禁止）。

### 8.2 着手前チェックリスト

- [ ] Plan §5.8.1 の 10 特徴量を確認し、調教タイム系（iii・iv）は凍結項目（§10 #6）として除外することを合意した
- [ ] `docs/spec/feature-selection-protocol.md` §6 の ablation 証跡要件を理解した
- [ ] 9 種が Layer1 学習可、1 種（`odds_flow_signed`）が Decision のみであることを確認した

### 8.3 作業手順

各特徴量を **1 つずつ** 以下のサイクルで追加する。

#### 共通サイクル（1 特徴量あたり）

1. `src/vanguard/analysis/features.py` に関数を追加。
2. 単体テスト（境界値・欠損ケース）を `tests/unit/analysis/test_features_<name>.py` に作成。
3. WFwd 実行 → OOF Brier・SHAP top features の確認。
4. SHAP 方向が思想と整合するか確認（例: `body_weight_z_3runs` のプラス方向が勝率と正相関）。
5. ablation 証跡（追加前 vs 追加後）を `docs/analysis/evidence/doctrine_integration_P8_<feature>_<yyyymmdd>.md` に保存。

#### Phase 8.A — i・ii（W9）

- `body_weight_z_3runs`: 直近 3 走の馬体重平均からの z-score。
- `jockey_change_direction`: 騎手変更の方向（リーディング上昇 / 下降 / 同レベル）。

#### Phase 8.B — v・vi・vii（W10）

- `distance_change_signed`: 前走との距離差（正 = 距離延長）。
- `style_consistency`: 直近 3 走の脚質一貫性スコア（既存 `horse_stalker_prob`・`horse_closer_prob` の標準偏差）。
- `rest_pattern`: 中 1 週・中 2 週・中 3 週以上のカテゴリ化。

#### Phase 8.C — viii・x（W11）

- `prev_time_delta`: 前走勝ち馬時計との差（既存 `prev_last_3f` の延長）。
- `form_peak_index`: 直近 5 走の勝率推定値のピーク強度。

#### Phase 8.D — ix（W11、Decision のみ）

- `odds_flow_signed`: 締切前オッズ flow の符号付き量。Layer1 純粋契約禁止列に追加、Decision v0.2 列に追加。

#### 凍結

- iii `workout_time_z`・iv `workout_consistency_score`: `docs/guide/strategy-and-roadmap.md` の凍結項目が解除されるまで導入しない（Plan §10 #6）。

### 8.4 完了チェックリスト

- [x] Phase 8.A: i・ii の 2 特徴量が Layer1 に追加され、WF スモーク完走 — [i](../../docs/analysis/evidence/doctrine_integration_P8_body_weight_z_3runs_20260527.md) / [ii](../../docs/analysis/evidence/doctrine_integration_P8_jockey_change_direction_20260527.md)（SHAP top-25 内・ROI ゲートは研究スモーク想定内 FAIL）
- [x] Phase 8.B: v・vi・vii の 3 特徴量が Layer1 に追加され、ablation 証跡を起票 — [v](../../docs/analysis/evidence/doctrine_integration_P8_distance_change_signed_20260527.md) / [vi](../../docs/analysis/evidence/doctrine_integration_P8_style_consistency_20260527.md) / [vii](../../docs/analysis/evidence/doctrine_integration_P8_rest_pattern_20260527.md)（v のみ top-25 SHAP・vi/vii は低寄与）
- [x] Phase 8.C: viii・x の 2 特徴量が Layer1 に追加され、WF スモーク完走 — [viii](../../docs/analysis/evidence/doctrine_integration_P8_prev_time_delta_20260527.md) / [x](../../docs/analysis/evidence/doctrine_integration_P8_form_peak_index_20260527.md)（Brier 改善・Gate 3 合議は未）
- [ ] Phase 8.D: `odds_flow_signed` が Decision v0.2 列に追加され、Layer1 禁止列にも追加
- [x] 各特徴量について `tests/unit/analysis/test_implicit_knowledge_features.py` が PASS（Phase 8.A–B 分）
- [x] Phase 8.A–B 各特徴量について ablation 証跡 evidence が起票された
- [x] 調教タイム系（iii・iv）には着手していない（凍結遵守）
- [ ] SHAP 方向監視を四半期合議の議題に追加した（Plan §5.8.3）

### 8.5 検証

```bash
uv run pytest tests/unit/analysis/test_implicit_knowledge_features.py -v
uv run task quality:backend
# Phase 8.A–B 単独 WF スモーク（taskipy）
uv run task analysis:p8-body-weight-z-3runs-smoke
uv run task analysis:p8-jockey-change-direction-smoke
uv run task analysis:p8-distance-change-signed-smoke
uv run task analysis:p8-style-consistency-smoke
uv run task analysis:p8-rest-pattern-smoke
uv run task analysis:p8-prev-time-delta-smoke
uv run task analysis:p8-form-peak-index-smoke
```

確認指標:

- 各特徴量追加後の Layer1 OOF Brier ≤ 追加前 - 0.0005（または同等）
- SHAP top-30 に該当特徴量が含まれること（追加 4 週後）
- SHAP 方向が思想と整合（プラスが勝率向上方向）

### 8.6 ロールバック

- SHAP 方向が四半期連続で逆転した場合、当該特徴量を撤回（Plan §9 思想ロールバック手順）。
- ablation で Brier 改善が見られない場合、Layer1 学習列から除去（Decision 層でのみ参照に格下げ）。

## 9. Phase P9 — race-meta 層（pace_scenario_prob）

**Plan 参照**: §5.9 / §7.2 W10–W11  
**優先度**: 中（per-race 予測の独立層）  
**担当レイヤ**: features (race-meta)

### 9.1 前提・依存

- Layer1 と独立に学習する race-meta モデルが必要（既存パイプラインとは別）。
- per-race 予測モデルの学習データは過去 2 年分以上を推奨。

### 9.2 着手前チェックリスト

- [ ] race-meta 層が **per-horse Layer1 の入力ではない** ことを Plan §5.9.2 で確認した
- [ ] per-race 予測モデル（pace_scenario 5 値分類・track_bias 連続値）の学習データ要件を確認した

### 9.3 作業手順

1. **`src/vanguard/analysis/race_meta.py` 新規作成**: Plan §5.9.1 の `predict_race_meta` 関数シグネチャを実装。
2. **学習スクリプト**: `scripts/train_race_meta.py` を作成。pace_scenario は 5 値分類（LightGBM）、track_bias は連続値回帰。
3. **Phase 1（W14）**: race-meta 予測モデル学習のみ。Decision 層からは読まない。
4. **Phase 2（W14 末）**: Decision 層が `pace_scenario_prob`・`pace_controller_strength` を読む配線を追加（DECISION READ 01 / 02）。
5. **Phase 3**: 本番起動（Decision Stage 3 と同じタイミング・P5 と連動）。

### 9.4 完了チェックリスト

- [x] `race_meta.py` に `predict_race_meta` が実装された — [Phase 2](../../docs/analysis/evidence/doctrine_integration_P9_phase2_20260527.md)
- [x] pace_scenario 分類モデルの OOF Brier が記録された — [Phase 1](../../docs/analysis/evidence/doctrine_integration_P9_phase1_20260527.md)（0.328・部分合議 案 A）
- [x] track_bias 回帰モデルの OOF MAE が記録された — 同上
- [x] Phase 2 で Decision 層が race-meta 予測を読む配線が完成 — [Phase 2](../../docs/analysis/evidence/doctrine_integration_P9_phase2_20260527.md)
- [x] **per-horse Layer1 の入力に race-meta 出力を入れていない**（因果方向の保護）— [Phase 2 prep](../../docs/analysis/evidence/doctrine_integration_P9_phase2_prep_20260527.md)
- [x] DECISION READ 01 / 02 の Shadow 評価 evidence — [read_shadow](../../docs/analysis/evidence/doctrine_integration_P9_read_shadow_20260527b.md)（発火 0 waiver・寄与評価は Gate 4 / P5 Stage 2 へ移管）

### 9.5 検証

```bash
uv run pytest tests/unit/analysis/test_race_meta.py -v
uv run python scripts/train_race_meta.py --start 2024-01-01 --end 2025-12-31
```

確認指標:

- pace_scenario 5 値分類の OOF Brier を evidence に記録する（**2026-05-27 部分合議 案 A**: Brier < 0.20 は **参考値のみ** — ハードゲートにしない；Vol.II §06 既定 5 値閾値を維持 — [minutes](../../docs/analysis/evidence/doctrine_integration_gate3_p9_council_minutes_20260527.md)）
- per-horse Layer1 入力に `pace_scenario_prob`・`track_bias_pred` が含まれていないことを `banned_feature_columns.json` の `prefix` 設定で保証
- Phase 2 配線後: DECISION READ 01/02 の Decision スコア寄与を evidence に保存し、Gate 3 正式合議の評価材料とする
- **2026-05-27 部分合議 案 A（READ 閾値）**: Plan §5.9.3 の閾値（READ 01 HIGH > 0.50 等）を維持。Shadow 発火 0 は **配線確認済み waiver** — [read council minutes](../../docs/analysis/evidence/doctrine_integration_gate3_p9_read_council_minutes_20260527.md)。寄与評価は **Gate 4 / P5 Stage 2 Shadow** へ移管

### 9.6 ロールバック

- race-meta の予測精度が低く Decision スコアへの寄与が安定しない場合、Decision 層から読みを外す（race_meta.py の学習自体は残す）。

## 10. Phase P10 — 敗因タクソノミー 6 値

**Plan 参照**: §5.10 / §7.2 W7–W8  
**優先度**: 中  
**担当レイヤ**: features

### 10.1 前提・依存

- 過去レース結果データ（着順・通過順・走破タイム）が必要（既存）。

### 10.2 着手前チェックリスト

- [ ] Plan §5.10.1 の 6 値（NORMAL / PACE_UNFAVOR / POSITION_LOSS / TROUBLE / TRACK_BIAS / CONDITION_OFF）の判定基準を確認した
- [ ] 6 値はすべて市場由来量を含まない（Layer1 純粋契約に追加不要）ことを確認した

### 10.3 作業手順

1. **`features.py` に `loss_reason_taxonomy` 関数追加**: Plan §5.10.1 の判定ロジック実装。
2. **per-horse one-hot 列**: `prev_loss_normal`・`prev_loss_pace`・`prev_loss_position`・`prev_loss_trouble`・`prev_loss_track_bias`・`prev_loss_condition` の 6 列を Layer1 学習列に追加。
3. **直近 3 走集計**: `loss_pace_count_3runs`・`loss_position_count_3runs`・`loss_trouble_count_3runs` の 3 列を追加。
4. **単体テスト**: 6 値分類の境界ケースを `tests/unit/analysis/test_loss_reason.py` で網羅。
5. **WFwd 評価**: Layer1 OOF Brier 改善を確認。

### 10.4 完了チェックリスト

- [ ] `loss_reason_taxonomy` 関数が実装された
- [ ] 6 つの one-hot 列と 3 つの集計列が Layer1 学習に流れた
- [ ] 単体テスト 12 ケース以上が PASS
- [ ] Layer1 OOF Brier 改善が evidence に保存された
- [x] Plan §5.10.4 の 4 つの DECISION READ（展開負け巻き返し・不利明け信頼・気配負け警戒・馬場負け巻き返し）が Decision 層 boost / penalty として実装された — [decision read](../../docs/analysis/evidence/doctrine_integration_P10_decision_read_20260527.md)

### 10.5 検証

```bash
uv run pytest tests/unit/analysis/test_loss_reason.py -v
uv run task quality:backend
uv run python -m vanguard.analysis.backtest \
    --feature-set v_doctrine_P10 \
    --window-weeks 12 \
    --out artifacts/wfwd/P10_$(date +%Y%m%d)/
```

### 10.6 ロールバック

- SHAP 方向で `prev_loss_pace=1` がマイナス方向（展開負けが評価を下げる）に効いた場合、判定ロジックを再確認（Plan §5.10.4 の意図と逆方向）。
- **2026-05-27 部分合議（案 B 可決）**: Layer1 には **`loss_*_count_3runs` 3 列のみ**採用。one-hot 6 列は Layer1 から除外（Decision READ 用に実装は温存）。one-hot を Layer1 に戻す場合は SHAP マイナス確認 + 1 列 ablation + 再合議必須 — [minutes](../../docs/analysis/evidence/doctrine_integration_gate2_p10_council_minutes_20260527.md)。

## 11. Phase P11 — Pre-Off 情報チャネル（Decision 専用）

**Plan 参照**: §5.11 / §7.2 W11  
**優先度**: 中  
**担当レイヤ**: Decision

### 11.1 前提・依存

- **P3 完了が前提**（Decision v0.2 列定義済み）。
- **P5 Phase 5.B 完了が望ましい**（Decision 学習に Pre-Off 列を含めるため）。

### 11.2 着手前チェックリスト

- [ ] Plan §5.11.1 の 3 チャネル（直前馬体重・最終オッズ flow・パドック報告）の入手時期を確認した
- [ ] パドック報告はテキスト埋め込みベクトル化が必要（低優先機能・本 Phase では実装しない）

### 11.3 作業手順

1. **`decision_contract.py` に `DecisionInputContract` クラス追加**: Plan §5.11.2 の `PRE_RACE_FEATURES` / `PRE_OFF_FEATURES` / `POST_RACE_FEATURES` を定義。
2. **`assert_legal_input` メソッド**: 締切前計算に post-race 列が渡されたら例外を投げる時間軸ガード。
3. **`body_weight_today_z` 列追加**: Decision v0.2 列に追加。Layer1 純粋契約禁止列にも追加。
4. **`odds_flow_signed` 列**: P8 Phase 8.D で実装済みのものを Decision で読む。
5. **直前情報の重み上限**: Plan §5.11.3 の規律（Decision スコア寄与 ≤ 0.20）を `decision_scorer` で実装。

### 11.4 完了チェックリスト

- [ ] `DecisionInputContract` クラスが定義された
- [ ] `assert_legal_input` の単体テストで post-race 列違反が `ValueError` を投げることを確認
- [ ] `body_weight_today_z` が Decision v0.2 列に追加された
- [ ] 直前情報の Decision スコア寄与上限 0.20 が `decision_scorer` で実装された
- [ ] 単一ソース直前情報（`odds_flow_signed` 単独）の boost が複数ソース一致時より弱いことをテストで確認

### 11.5 検証

```bash
uv run pytest tests/unit/analysis/test_decision_input_contract.py -v
uv run pytest tests/unit/analysis/test_decision_scorer.py -k pre_off
uv run task quality:backend
```

### 11.6 ロールバック

- `body_weight_today_z` の Decision スコア寄与が想定外（例: ±10kg 急変が prediction を悪化させる方向）に効いた場合、寄与を 0 にして観測専用に格下げ。

## 12. Phase P12 — 三段トリアージと NO_BET 透明化

**Plan 参照**: §5.12 / §7.2 W8  
**優先度**: 低〜中（運用透明化）  
**担当レイヤ**: Monitoring

### 12.1 前提・依存

- P6（race_type 5 分類）が Phase 1 まで完了していること（`race_type` 列が candidate に存在）。

### 12.2 着手前チェックリスト

- [ ] Plan §5.12.1 の NO_BET 三発火源（EV insufficient・MILP infeasible・Decision score below・race_type SKIP）を理解した
- [ ] 「待ち」を制度として運用する哲学（Plan §3 受容項目 #16）を合議参加者と共有した

### 12.3 作業手順

1. **週次レポート拡張**: `artifacts/monitoring/mvp_weekly/<week>.json` に Plan §5.12.1 の `no_bet_breakdown` ブロックを追加。
2. **`triage_breakdown` ブロック追加**: 参戦圏 / 監視圏 / 除外圏のレース数を集計。
3. **Shadow 並走レポート**: 「もし NO_BET をしなかったらどうなったか」を Shadow で追跡。事後 ROI を週次レポートに出力。
4. **四半期合議の議題化**: NO_BET 比率が想定外（例: 80% 超）の場合、Optuna penalty 見直しを合議に持ち込む。

### 12.4 完了チェックリスト

- [ ] 週次レポートに `no_bet_breakdown` ブロックが出力された
- [ ] 週次レポートに `triage_breakdown` ブロックが出力された
- [ ] Shadow ラン「もし NO_BET をしなかったら」の事後 ROI が週次レポートに含まれた
- [ ] 四半期合議の議事 template に NO_BET 比率レビュー項目が追加された

### 12.5 検証

```bash
uv run python -m vanguard.analysis.weekly_report --week 2026W22 \
    --out artifacts/monitoring/mvp_weekly/2026W22.json
jq '.no_bet_breakdown, .triage_breakdown' \
    artifacts/monitoring/mvp_weekly/2026W22.json
```

### 12.6 ロールバック

- NO_BET 透明化のレポートは数値挙動に影響しないため、ロールバック不要（レポート生成自体を停止するだけ）。

## 13. Phase P13 — doctrine_alignment 週次レポート

**Plan 参照**: §5.13 / §7.2 W4  
**優先度**: 低〜中（監視のみ）  
**担当レイヤ**: Monitoring

### 13.1 前提・依存

- P2 完了（`zone_share` 集計が稼働中）。
- P3 完了（signed KL 6 マス内訳が出力されている）が望ましいが、必須ではない（zone_share のみでも本 Phase 着手可）。

### 13.2 着手前チェックリスト

- [ ] Plan §5.13.1 の `doctrine_alignment` ブロックの構造を確認した
- [ ] school_classification は **可視化のみ**で自動配分変更しないこと（Plan §5.13.2）を運用者と確認した

### 13.3 作業手順

1. **週次レポート拡張**: `artifacts/monitoring/mvp_weekly/<week>.json` に `doctrine_alignment` ブロックを追加。
2. **school_classification 判定**: hit_rate と avg_payout_multiplier から「本命党 / 中穴党 / 穴党」を判定（Plan §5.13.2 の閾値）。
3. **SYSTEM_LOSS / OVERRIDE_LOSS / DISCIPLINE_LOSS / EXTERNAL_LOSS の記録**: Plan §5.13.3 の 4 区分で負け週の理由を記録。
4. **可視化ダッシュボード**: `V2DoctrineAlignmentPanel` を `/pro` および Dev `/dev/pro`（週次タブ）に統合（専用ルートは廃止。正本 `webui-guide.md` §9.12.7）。

### 13.4 完了チェックリスト

- [ ] 週次レポートに `doctrine_alignment` ブロックが出力された
- [ ] school_classification の判定が運用者に共有された
- [ ] 4 区分の loss 記録が週次レポートに含まれた
- [x] フロントエンド思想整合 UI — `V2DoctrineAlignmentPanel` をダッシュボードに統合（2026-05-28）。旧 `/pro/doctrine`・`/dev/pro/doctrine` はリダイレクトのみ — [evidence](../../docs/analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md) · `webui-guide.md` §9.12.7
- [x] 旧 `/legacy/monitoring` の運用監視 UI — CG-1 詳細・推奨 5 週表を Dev `/dev/pro` 週次タブへ統合（2026-05-28）— [evidence](../../docs/analysis/evidence/doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md) · `webui-guide.md` §9.12.8
- [ ] **自動配分変更しない**ことを `docs/spec/system-design.md` §6 監視設計に明記した

### 13.5 検証

```bash
uv run python -m vanguard.analysis.weekly_report --week 2026W22
jq '.doctrine_alignment' artifacts/monitoring/mvp_weekly/2026W22.json
uv run task quality:web   # フロントエンドの追加ページ含む
```

### 13.6 ロールバック

- 監視のみのため数値挙動への影響なし。レポート出力停止のみ。

## 14. Phase P14 — Plackett-Luce 同時分布の Portfolio simulator 移植

**Plan 参照**: §5.14 / §7.2 W15–W16  
**優先度**: 中  
**担当レイヤ**: Portfolio

### 14.1 前提・依存

- 既存 API 側 PL サンプラ（`prediction_service._sample_plackett_luce_ranking`）を共有する。

### 14.2 着手前チェックリスト

- [x] `prediction_service._sample_plackett_luce_ranking` の現行実装を確認した — [extract](../../docs/analysis/evidence/doctrine_integration_P14_plackett_luce_extract_20260527.md)
- [x] `portfolio_simulator` の `trio` / `trifecta` EV 計算の現行（独立近似）を確認した
- [x] `joint_distribution_mode` / `plackett_luce_mc_samples` を PortfolioParams に追加 — [PL connect](../../docs/analysis/evidence/doctrine_integration_P14_portfolio_pl_connect_20260527.md)

### 14.3 作業手順

1. **`src/vanguard/analysis/plackett_luce.py` 新規作成**: API 版を純粋関数として抽出。
2. **共有**: `prediction_service` 側を新モジュールに置換、import 経由に統一。
3. **`PortfolioParams.joint_distribution_mode: Literal["independent", "plackett_luce"]` 追加**: 既定 `"independent"`。
4. **`plackett_luce_mc_samples` パラメータ追加**: 既定 1000、可変範囲 1000〜5000。
5. **計算時間制約**: 現行の 1.3 倍以内に収まることを WFwd で確認。

### 14.4 完了チェックリスト

- [x] `plackett_luce.py` が抽出され、API と Portfolio で共有 — [extract](../../docs/analysis/evidence/doctrine_integration_P14_plackett_luce_extract_20260527.md)
- [x] `joint_distribution_mode = "independent"` 既定で現行値が動かない — [PL connect](../../docs/analysis/evidence/doctrine_integration_P14_portfolio_pl_connect_20260527.md)
- [x] 層 B ベンチマーク実行 — [benchmark](../../docs/analysis/evidence/doctrine_integration_P14_pl_shadow_benchmark_20260527.md)（**0.91× — 1.3× 制約 PASS**・`PlackettLuceMcCache`）
- [x] `mode = "plackett_luce"` で計算時間 ≤ 現行 × 1.3 — 同上（EV 改善は未確認）
- [ ] 三連単・三連複 EV 推定値の改善が evidence に保存（時間制約 PASS 後）

### 14.5 検証

```bash
uv run pytest tests/unit/analysis/test_plackett_luce.py -v
uv run task quality:backend
# 計算時間ベンチマーク（層 B）
uv run task analysis:p14-pl-shadow-benchmark
```

### 14.6 ロールバック

- 計算時間制約を満たせない場合、`mode = "independent"` に戻し、API 専用に PL を維持。

## 15. Phase P15 — PAT 5 方式翻訳（保留）

**Plan 参照**: §5.15 / §10 #5  
**優先度**: 低（凍結項目）  
**担当レイヤ**: 出力スキーマ

### 15.1 前提・依存

- 実発注 API の凍結方針（`docs/guide/strategy-and-roadmap.md`）が解除されること。
- 本ロードマップ（W1–W16）の範囲では **保留**。準備のための Pure Function 設計のみ合議事項として開放（Plan §10 #5）。

### 15.2 本ロードマップでの取り扱い

- 着手しない。Plan §5.15 と §10 #5 を保留事項として明示する。
- 将来の合議で凍結解除が決定したら、本書を改訂して具体的な手順を追加する。

### 15.3 完了チェックリスト

- [ ] 凍結項目尊重の方針を `docs/spec/api-and-data-contract.md`（将来）に明記する準備のみ
- [ ] 着手しないこと自体を本書と Plan §10 #5 で明確にした

## 16. Phase P16 — Operator UX Doctrine の段階導入（v2.3 で縮小: Stage 0–1 のみ）

**Plan 参照**: §5.16 / §10 #14・#17  
**優先度**: 低（既完了）  
**担当レイヤ**: Spec + API

Plan v2.3（2026-05-25 改訂）で本 Phase は **理由ラベル正本確定（Stage 0）と API 配線（Stage 1）の 2 段階で完了**する。Stage 2–4（UI 実装・運用者試用・本番固定）と Vol.VI §04 影響プレビュー UI の実装は **§17 P17「Web UI 全面新設計」に統合**した（Plan §5.17）。本書 §16 は Stage 0–1 の正本として残す。

### 16.1 前提・依存

- P5 Decision 層段階配線（§5.5）の Stage 0 仕様策定が並走可能なところまで進んでいること（`decision_score`・`guardrail_reasons` キー一覧の確定）。
- Frontend ビルド・型生成パイプライン（`uv run task api:export-openapi` → `npm --prefix frontend run types:generate:api`）が CI で稼働。

### 16.2 着手前チェックリスト（Stage 0–1）

- [x] §0.6 3 制約 PASS セルフチェック完了
- [x] `docs/spec/webui-guide.md` の現状節構成を把握（v3.0 全面再構成は §17 P17 で実施）
- [x] `guardrail_reasons` キー一覧（P5 / P7 由来）を運用責任者と共有
- [x] 理由ラベル文言原案（§5.16 Stage 0）を 1 ページにまとめた

### 16.3 作業手順（Stage 0–1）

#### Stage 0 — 仕様策定（W5 / 既完了）

1. `docs/spec/webui-guide.md` に「Operator UX Doctrine」節を新設する（Draft）。出典は Plan §5.16 と Vol.V §06-a。
2. 理由ラベル文言体系を `frontend/` のラベル定数（例: `frontend/src/constants/no-bet-labels.ts`）と 1:1 対応で確定する。
3. 仕様 PR を起票し、運用責任者・モデル責任者・思想責任者で合議（Plan §10 #14）。

#### Stage 1 — API 配線（W6–W7 / 既完了）

1. `src/vanguard/services/prediction_service.py` に `no_bet_reason_code` / `no_bet_reason_label` を出力するよう拡張。
2. `uv run task api:export-openapi` で OpenAPI スキーマを更新。
3. `npm --prefix frontend run types:generate:api` で frontend 型を再生成し、CI の `api-schema-sync` job を PASS させる。
4. バックエンドユニットテスト追加（`tests/unit/services/test_prediction_service_no_bet_label.py`）。

#### Stage 2–4 → §17 P17 へ移管（v2.3 改訂）

UI 実装・運用者試用・本番固定・Vol.VI §04 影響プレビュー UI / API はすべて **§17 P17「Web UI 全面新設計」** で扱う（Plan §5.17.4–§5.17.7 を参照）。`webui-guide.md` の Draft → Stable 格上げも §17 P17 Stage 4 リリース時点で実施する。

### 16.4 完了チェックリスト（Stage 0–1）

- [x] `docs/spec/webui-guide.md` に Operator UX Doctrine 節を新設（Draft）
- [x] 理由ラベル文言と `guardrail_reasons` キーが 1:1 対応
- [x] API に `no_bet_reason_code` / `no_bet_reason_label` 出力を追加・OpenAPI 同期完了
- [x] frontend 型生成が `api-schema-sync` job で PASS
- [x] バックエンドユニットテスト追加

### 16.5 検証

```bash
uv run task quality:backend      # Stage 1 のユニットテスト含む
uv run task api:export-openapi   # API スキーマ同期確認（差分なし）
npm --prefix frontend run types:generate:api
```

### 16.6 ロールバック

Stage 0–1 で起票した `no_bet_reason_code` / `no_bet_reason_label` のラベル文言が `guardrail_reasons` キーと整合せず運用者が解釈を誤る事例が報告された場合（Plan §9.1.3）、ラベル文言の修正 PR を起票する。バックエンドの `no_bet_reason_*` 出力構造そのものは維持する（§17 P17 がこの API 出力を前提に新 UI を構築するため）。

## 17. Phase P17 — Web UI 全面新設計（PRO/PLAY 2 vessel + Operator UX Doctrine の UI 具現）

**Plan 参照**: §5.17 / §10 #14・#17・#18  
**優先度**: 高（**Frontend 専属クリティカルパス** — **Stage 0a–4 完了済 2026-05-27**）  
**担当レイヤ**: Spec + API + Frontend + バックエンド（統計分離）

Plan v2.3（2026-05-25 改訂）で本 Phase は「Web UI 全面新設計」へスコープ拡大した。**Stage 4 リリース済**（2026-05-27）。**現行（2026-06-08）**: 正本 UI は `frontend/src/app/(operator)/`（URL **`/` 根**）· PLAY 廃止 · **legacy UI ソース削除済**（AUD-11）— [removal](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md)。**Stage 5 4b 完走** — [w23 monitor](../../docs/analysis/evidence/p17_stage5_w23_monitor_20260608.md) · [410 closure](../../docs/analysis/evidence/p17_prod_410_closure_20260608.md)。Gate 4 通過判定の前提に P17 リリース完了 + 新統計 forward 観察体制確立を含める（新統計採用ゲート PASS/FAIL 確定は次クォーター合議）。

### 17.1 前提・依存

- P16 Stage 0–1 が完了している（理由ラベル正本・API 配線が確定済み）。
- Plan §10 合議事項 #18 で P17 着手判定が PASS している（v2.3 で本期 16 週リリース採用・統計リセット採用を確定済み）。
- Vol.VI §06–§08 の器分離原則（別ストレージ・統計混入禁止・セッション宣言）を仕様 PR 起票前に運用責任者と共有。
- Vol.VI §04 影響プレビュー仕様（パラメータ変更・入出金・一時調整の 3 種ミューテーション、必須開示 3 項目）を共有。
- 既存 UI 全面凍結の合意（バグ修正も最小限・新設計に集中、Plan §11.1 / `docs/spec/webui-guide.md` 注記）。
- 既存 `single_race_opt` 廃止の合意と統計連続性方針（旧統計は `artifacts/legacy_single_race/` にスナップショット・新統計は新 PRO mode 起点でリセット、Plan §5.17.6.3）。

### 17.2 着手前チェックリスト（Stage 0a 着手時 — **2026-05-27 完了済**）

- [x] Plan §5.17 設計契約（PRO/PLAY の責務境界表）を理解した
- [x] Plan §5.17.0 過渡期タブー 4 件（統計混入・器の分離なし・モード宣言なし・数値開示の越境）を理解した
- [x] Plan §5.17.6.3 統計連続性方針（新統計起点リセット・旧統計スナップショット）を理解した
- [x] PLAY mode のデータが本格モード統計（採用ゲート ROI/DD/n_bets）に **絶対に混入しない** ことを単体テストで保証する設計を確認した
- [x] `var/play_mode/<session_id>/` および `artifacts/legacy_single_race/<yyyymmdd>/` のストレージレイアウトを合意した
- [x] **PRO を既定**とし PLAY は例外起動する UX（Plan §9.2.1）を合意した
- [x] 途中切替が明示確認モーダル必須（衝動的切替の構造的防止）であることを合意した
- [x] 新 UI を `frontend/src/app/(operator)/` に実装する手順を合意した（Stage 4 で `(operator)/` 昇格済）
- [x] Vol.VI §04 影響プレビュー必須開示 3 項目（1 レース上限変更額・過去 4 週再計算・採用ゲート関係）の算出方法を確認した
- [x] §0.6 3 制約 PASS セルフチェック完了（特に「質」: 統計混入による採用ゲート信頼性毀損を防げるか）

### 17.3 作業手順

#### Stage 0a — 画面棚卸し（W1–W2）

1. 既存 UI 全画面の機能列挙・データ要件・遷移図を作成する。出力は `docs/spec/webui-guide.md` v3.0 Draft の付録「現行 UI 棚卸し」節。
2. 新設計の画面一覧・遷移図・コンポーネント階層・状態管理戦略を仕様化する（PRO ダッシュボード・PRO 1 レース・PLAY 全画面・設定・監視）。
3. shadcn/ui 資産・OpenAPI 同期パイプラインの流用範囲を確定する（コンポーネントは流用可、画面構成は新規）。
4. 画面一覧 PR を起票し、運用責任者・モデル責任者・Frontend 担当でレビュー。

#### Stage 0b — 設計凍結（W3–W4）

1. PRO/PLAY 2 vessel フロー（セッション宣言・途中切替確認・残額表示）の最終仕様を凍結する。
2. Vol.VI §04 影響プレビュー UX（パラメータ変更・入出金・一時調整の 3 種ミューテーション）の UI 仕様を凍結する。
3. 理由ラベル UI（`no_bet_reason_*` API レスポンスを Badge + Tooltip で表示）・shrink フェーズ表示の仕様を凍結する。
4. 既存 `single_race_opt` 廃止方針と統計連続性方針（Plan §5.17.6.3）を `docs/guide/operations-guide.md` の過渡期タブー記録節に明文化する。
5. 仕様凍結 PR を運用責任者・モデル責任者・思想責任者の三者合議で承認する（Plan §10 #18）。

#### Stage 1 — バックエンド配線（W5–W8）

1. `PortfolioParams`（または `SessionContext`）に `session_mode: Literal["pro", "play"]` を導入。既定は `"pro"`。
2. PLAY mode 用ストレージ `var/play_mode/<session_id>/` の新設と、本格モード集計（`mvp_weekly` / `bankroll_log.jsonl`）から `session_mode == "play"` を除外するフィルタを実装する。
3. PLAY mode の予算変換ロジックを実装: ユーザー入力「今日の遊び予算」→「1 レース予算 = 残額 × 30%（上限）」の自動変換。残額が 1 レース上限を下回った場合は残額に張り付く挙動。
4. **`POST /api/portfolio/mutation/preview` を新設**: 入力に変更後パラメータ、出力に必須開示 3 項目（1 レース上限変更額・過去 4 週再計算・採用ゲート関係）を返す。preview と commit を分離し、commit 側は preview 応答の hash を引数に取って 2 段階を強制する。
5. 既存 `single_race_opt` 系 API に `Deprecation` ヘッダを追加し、廃止予告を OpenAPI に反映する。
6. MILP エンジン側は **書き換えない**（エンジン共通の原則）。`session_mode` に応じて呼び出し側（`prediction_service` / `play_session_service`）が予算と統計記録先を切り替える。
7. `uv run task api:export-openapi` → `npm --prefix frontend run types:generate:api`。
8. 単体テスト追加:
   - `tests/unit/services/test_play_session_isolation.py`: `session_mode == "play"` のレース結果が `mvp_weekly/<week>.json` の採用ゲート集計に絶対に含まれないことを保証。
   - `tests/unit/services/test_portfolio_mutation_preview.py`: 「プレビューなし commit が拒否される」「必須 3 項目すべてが応答に含まれる」を保証。

#### Stage 2 — フロントエンド実装（W9–W13）

新 UI は `frontend/src/app/(operator)/`（Stage 2 並走期は `frontend/src/app/v2/`）配下に実装する。旧 UI は `frontend/src/app/legacy/` に隔離する。

1. **PRO ダッシュボード**（W9）: 週次サマリ・理由ラベル Badge・shrink フェーズインジケータ。数値は出さない（理由ラベルのみ）。
2. **PRO 1 レース画面**（W10 前半）: 旧 `single_race_opt` の置換。3 層 UX（User / System / Output）に従い、System 層内部数値は隠す。
3. **PLAY 全画面**（W10–W11）: セッション宣言ダイアログ（shadcn/ui の `AlertDialog`）・残額表示のみ・自動セッション終了・途中切替確認モーダル（「**今日の遊びモードの記録は本格モードの統計に含まれません**」）。
4. **設定画面**（W12）: 影響プレビュー 2 段階ガード・一時調整期限選択必須化（期限なしの永続化を UI 上で不可能にする）。
5. **監視画面**（W13）: `mvp_weekly` 週次レポートと auto-halt 状態の表示。
6. Storybook で各コンポーネントが個別表示可能であることを確認する。
7. `uv run task quality:frontend` を PASS させる。

#### Stage 3 — 試用（W14）

1. 運用責任者 1 名以上による 1 週試用。
2. 統計分離単体テスト全件 PASS を確認する（`test_play_session_isolation.py` を含む）。
3. Vol.V §06-a 4 論点・Vol.VI §04 影響プレビュー・§06–§08 PRO/PLAY 規律のすべてが UI で表現できているかをレビューする。
4. `docs/analysis/evidence/P17_ux_review_<yyyymmdd>.md` に証跡として残す。
5. 改善要望が出たら Stage 2 へ戻して反映する（W13 までに完了しない場合は Plan §10 合議事項 #18 で緊急合議）。

#### Stage 4 — リリース（W15）

**実装正本（2026-05-27）**: PR #6 — [Stage 4 証跡](../../docs/analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md)。配置は `frontend/src/app/(operator)/`（新 UI・URL `/pro`・`/play`）と `frontend/src/app/legacy/`（旧 UI・URL `/legacy/*`）。Stage 2 並走期の `frontend/src/app/v2/` は Stage 4 で `(operator)/` に昇格済みである。

1. UI 採用判定 PASS（Plan §7.2 W15 行）を確認する。
2. **既存 UI 隔離**: `frontend/src/app/legacy/` に旧 UI（URL `/legacy/*`）。
3. **新 UI 昇格**: `frontend/src/app/(operator)/` + ルート `page.tsx`（`/` → `/pro`）。
4. **`next.config.ts` リダイレクト**: `/v2/*` → `/pro`・`/:path*`。旧ブックマーク `/monitoring`・`/race/:raceId` → `/legacy/*`（follow-up `1c2b721`）。
5. **レガシー内リンク**: `race-list.tsx` の `raceBasePath`、`legacy/race` の `backHref` / `router.replace` を `/legacy` 配下に揃える（`/pro` 誤遷移防止）。
6. 旧 `single_race_opt` 系 API を停止する（`410 Gone`・`SINGLE_RACE_OPT_RETIRED`）。
7. **旧統計スナップショット**: `uv run python scripts/snapshot_legacy_single_race_stats.py` → `artifacts/legacy_single_race/<yyyymmdd>/`（Plan §5.17.6.3）。
8. `docs/spec/webui-guide.md` の Status を **Stable (v3.0)** に格上げ。
9. 運用方針を [legacy UI 運用・削除方針](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md) に記録（本番は `/pro`・`/play`、レガシー削除は Stage 5 後）。
10. OpenAPI 同期（`api:export-openapi` + `types:generate:api`）と CI 通過を確認する。

#### Stage 5 — 観察（W16・Gate 4 前）

> **PLAY 廃止（2026-06-04）**: 項目 3 は **歴史 `session_mode=play` 行の週次集計除外**（`pro_mode_stats_filter` · `test_weekly_scripts -k play_mode`）に読み替える。`/play` は `/pro` へ 301/308。

1. PR #6 を `main` にマージし本番再デプロイする。
2. 新 PRO mode 統計が 1 週分蓄積される（n_bets ≥ 50 · PRO のみ）。
3. 週次集計が歴史 PLAY 行を除外することを `uv run pytest tests/unit/test_weekly_scripts.py -k play_mode -v` で確認する。
4. 旧 `single_race_opt` 系 API へのアクセスがゼロであることを Stage 4 リリース後のアクセスログで確認する。
5. **`/legacy` へのアクセスが実質ゼロ**であることをログで確認する（レガシー UI 削除 GO の前提）。
6. Gate 4 通過判定の前提として「新統計 forward 観察体制」が確立していることを確認する。
7. Gate 4 議事録に「新統計での採用ゲート PASS / FAIL 確定は次クォーター四半期合議に持ち越し」と明記する（Plan §5.17.6.3）。

#### Stage 5 後 — レガシー UI 削除（任意・別 PR）

[運用方針証跡 §4](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md#4-レガシー-ui-のコード削除--タイミング延期) の GO 条件を満たした場合のみ実施する。`artifacts/legacy_single_race/` は削除しない。

### 17.4 完了チェックリスト

#### Stage 0 (W1–W4)

- [x] 既存 UI 全画面の棚卸し（機能列挙・データ要件・遷移図）が完了
- [x] 新設計の画面一覧・遷移図・コンポーネント階層・状態管理戦略が仕様化
- [x] `docs/spec/webui-guide.md` v3.0 Draft が起票
- [x] PRO/PLAY フロー・影響プレビュー UX・理由ラベル UI・shrink 表示・`single_race_opt` 廃止方針・統計連続性方針が凍結
- [x] 三者合議（運用・モデル・思想）で凍結 PR 承認

#### Stage 1 (W5–W8)

- [x] `session_mode` フィールドが API 層に導入され、`pro_mode_stats_filter` と PLAY ストレージ隔離が稼働
- [ ] 週次集計（`scripts/mvp_weekly_summary.py`）への PLAY 除外フィルタ配線（follow-up）
- [x] `var/play_mode/<session_id>/` の PLAY ランタイムストレージが稼働
- [x] `POST /api/portfolio/mutation/preview` 新設、commit が preview の hash を引数に取り 2 段階を強制
- [x] 既存 `single_race_opt` 系 API に `Deprecation` ヘッダ追加
- [x] OpenAPI 同期完了（PR #3 マージ・`artifacts/openapi/openapi.json` 更新）
- [x] 統計分離単体テスト（`test_play_session_isolation.py`）が PASS
- [x] 影響プレビュー単体テスト（`test_portfolio_mutation_preview.py`）が PASS
- [x] MILP エンジンが書き換えられていない（差分レビューで確認・`session_mode` 引数追加に限定）

#### Stage 2 (W9–W13)

- [x] `frontend/src/app/(operator)/` 配下に新 UI 全画面が実装される（Stage 4 昇格済）
- [x] PRO ダッシュボード（週次サマリ・理由ラベル Badge・shrink フェーズインジケータ）が動作
- [x] PRO 1 レース画面（旧 `single_race_opt` 置換）が動作
- [x] PLAY セッション宣言ダイアログが起動時に動作
- [x] PLAY mode 画面で 1 レース予算の数字が表示されない（残額のみ表示）
- [x] 途中切替に明示確認モーダルが挟まる（API レベルでも未確認 commit が拒否される）
- [x] 設定画面のパラメータ変更が「プレビュー → 確定」の 2 段階ガードで動作
- [x] 一時調整 UI で期限なしを許容しない（コードレベルで強制）
- [x] 監視画面で `mvp_weekly` と auto-halt 状態が表示される
- [x] Storybook で各コンポーネントが個別表示可能 — `@storybook/nextjs-vite` 10.4.1 + `ReasonLabelBadge` / `V2AutoHaltCard` / `ShrinkPhaseIndicator` stories（2026-05-27）
- [ ] ESLint / Prettier / TypeScript すべて PASS

#### Stage 3 (W14)

- [ ] 運用責任者 1 名以上による 1 週試用完了
- [ ] 統計分離単体テスト全件 PASS（Stage 3 試用環境）
- [ ] `docs/analysis/evidence/P17_ux_review_<yyyymmdd>.md` に証跡

#### Stage 4 (W15)

- [x] UI 採用判定 PASS（Stage 3 UX review）
- [x] `frontend/src/app/legacy/` 隔離・`(operator)/` 昇格（PR #6）
- [x] `/v2/*` および旧 `/monitoring`・`/race/:id` リダイレクト
- [x] レガシー内リンク `/legacy` 揃え（`1c2b721`）
- [x] 旧 `single_race_opt` 系 API が `410 Gone`
- [x] 旧統計 `artifacts/legacy_single_race/20260527/`
- [x] `docs/spec/webui-guide.md` Stable（v3.0）
- [x] [運用方針証跡](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md) 起票
- [ ] PR #6 `main` マージ・本番デプロイ — **マージ済** @ `9711d3f`。**デプロイ + §5 スモーク PASS** — [smoke](../../docs/analysis/evidence/doctrine_integration_P17_stage5_smoke_20260527.md)（2026-05-27）

#### Stage 5 (W16・Gate 4 前)

- [ ] 新 PRO mode 統計が 1 週分蓄積され、歴史 PLAY 行除外を確認（`test_weekly_scripts -k play_mode`）
- [ ] 旧 `single_race_opt` 系 API へのアクセスがゼロ（本番ログ · w23 後）
- [x] `/legacy` — UI ソース削除済（2026-06-04）。ブックマークは **301** のみ（[removal](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md)）
- [x] Gate 4 議事録に「新統計での採用ゲート PASS / FAIL 確定は次クォーター四半期合議に持ち越し」と明記

#### レガシー UI 削除（Stage 5 後）

- [x] [運用方針証跡 §4](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md#4-レガシー-ui-のコード削除--タイミング) — **2026-06-04 完走（AUD-11）**
- [x] 削除実施 — `frontend/src/app/legacy/` · `race-list.tsx` · 301 互換 — [removal](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md)

### 17.5 検証

```bash
# PLAY 廃止後: 歴史 PLAY 行の週次集計除外（正本）
uv run pytest tests/unit/test_weekly_scripts.py -k play_mode -v
uv run pytest tests/unit/analysis/test_auto_halt.py -k excludes_play_mode -v
uv run pytest tests/unit/services/test_portfolio_mutation_preview.py -v
uv run task quality:backend
uv run task quality:web
uv run task api:export-openapi
npm --prefix frontend run types:generate:api
```

確認指標:

- PLAY mode のレース結果が `mvp_weekly/<week>.json` の `n_bets`・ROI 集計に含まれていないこと（単体テストで保証）
- `bankroll_log.jsonl` 月次更新スクリプトが PLAY mode の入出金を反映しないこと
- MILP エンジン関数の差分が `session_mode` 引数の追加に限定されている（コアロジックの書き換えがゼロ）
- 影響プレビュー UI を経由しないパラメータ変更が UI / API レベルで拒否される（e2e テスト）
- 旧 `single_race_opt` 系 API へのアクセスログが Stage 4 リリース後にゼロ

### 17.6 ロールバック

1. **PLAY mode のデータが本格モード統計に混入した場合**（最重大ロールバック条件、Plan §9.1.3）、`frontend/src/app/(operator)/` を緊急隔離し `frontend/src/app/legacy/` を本番正本に戻す（詳細: [legacy UI 運用方針](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)）。`webui-guide.md` Status を Stable → Draft に降格。混入データは本格モード統計から削除し、`docs/analysis/evidence/doctrine_rollback_P17_<yyyymmdd>.md` に記録。
2. UI 起因の誤発注・誤見送りが 2 週連続で発生した場合（Plan §9.1.3）、上記 1 と同じ巻き戻し手順を実施。バックエンドの `no_bet_reason_*` 出力は維持する（裏側の評価を継続するため）。
3. PLAY mode セッションが本格モードの auto-halt（§7 P7）に誤って影響を与えた場合、`session_mode` フィルタの実装ミスとして緊急修正 PR を起票。
4. **影響プレビュー UI を経由しないパラメータ変更が検出された場合**（バックエンドが 2 段階を強制できていない実装ミス）は緊急修正 PR を起票し、preview API が必須であることを e2e テストで保証してから再リリースする。
5. **W13 までに Stage 2 が完了しない場合**、Plan §10 合議事項 #18 で緊急合議。スコープを「PRO mode 全画面 + PLAY mode セッション宣言のみ」に絞るか、Gate 4 通過判定を保留して次クォーター持ち越しに戻すかを決定。
6. **旧 `single_race_opt` 系 API への参照がリリース後に検出された場合**、`410 Gone` を維持しつつ運用ガイドで対応指示を明示。バックエンド側で旧 API パスのアクセスログを Stage 5 観察週中に監視する。

## 18. Phase 横断の規律

### 18.1 各 Phase 完了時の共通アクション

1. PR が merge された直後に、本書の該当 Phase の **完了チェックリスト** を `[x]` で埋める。
2. [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) の Phase 進捗テーブルを更新する。
3. [`doctrine-integration-roadmap.md`](./doctrine-integration-roadmap.md) の Gantt 該当週を「完了」に更新する（必要に応じて）。
4. Plan §11.1 の正本同期表に従い、`docs/spec/` の関連節を更新する PR を別途起票する（**Phase 完了 PR と分離**）。
5. `docs/analysis/evidence/doctrine_integration_P<n>_<yyyymmdd>.md` に Phase 完了レポートを保存する。

### 18.2 Gate 通過時の共通アクション

1. Plan §7.2 の Gate 1〜4 の通過条件を [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) Gate 章で確認する。
2. `docs/analysis/evidence/doctrine_integration_gate<n>_<yyyymmdd>.md` に Gate 判定証跡を起票する。
3. `docs/history/results-history.md` §6 に節目記録を 1 段落追記する（[`.cursor/rules/docs-sync.mdc`](../../.cursor/rules/docs-sync.mdc) · [`docs/guide/docs-sync.md`](../../docs/guide/docs-sync.md) §3 準拠）。
4. 四半期合議の議事録（`docs/analysis/evidence/doctrine_council_<yyyymmdd>.md`）に Gate 判定結果を残す。

### 18.3 思想ロールバック発火時の共通アクション

Plan §9 の 5 ステップを厳格に守る。とりわけ次を守る。

1. **撤回提案を文書化**: `docs/analysis/evidence/doctrine_rollback_<topic>_<yyyymmdd>.md`。
2. **三者合議**: 運用責任者・モデル責任者・思想責任者（複数兼任可だが「3 つの目」が必須）。
3. **段階的撤回**: Optuna α は 0.20 → 0.10 → 0.05 → 0 と段階的に下げる（一気に 0 にしない）。
4. **素材集の改訂**: 該当 Vol を改訂、または「撤回した思想」として記録。改訂前の `work/materials/` 配下のスナップショットを `work/materials/_archive/<yyyymmdd>/` に保存。
5. **撤回後の監視**: 4 週・8 週・12 週後の ROI / DD / n_bets を確認。Plan §9.1.2 の DD 4 視点条件で「深さ・長さ・回復速度」を併読する。

### 18.4 凍結項目尊重

- 実発注 API（P15）と調教タイム系特徴量（P8 iii・iv）には **着手しない**。
- 解凍は `docs/guide/strategy-and-roadmap.md` の凍結項目改訂とセットで合議する。
- 本書の各 Phase で凍結項目に触れる箇所には、必ず「凍結項目のため未着手」と明記する。

### 18.5 現在地トレース四半期レビュー（Plan §2.5 / §10 #13）

Vol.V §07-a の現在地トレースは四半期合議で更新する。

1. 四半期末に `roi_proxy_corrected` / `max_drawdown` / `n_bets` / 推奨アクション（shrink / hold / expand）の 4 指標を集計。
2. `docs/analysis/evidence/quarter_<yyyy>q<n>_present_position.md` に証跡を保存。
3. Plan §2.5 の現在地トレース表を改訂し、改訂日を §12 改訂履歴に追記する。

## 19. 各 Phase の概算工数（参考）

| Phase                               | 概算工数（人日） | 主な所要時間の内訳                                                                                                               |
| ----------------------------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| P1                                  | 8                | Shadow 4 週 + 半移行 4 週 + フル 1 週 + 合議 0.5                                                                                 |
| P2                                  | 7                | 関数実装 1 + テスト 1 + WFwd 3 + 観測リリース 2                                                                                  |
| P3                                  | 9                | 関数実装 2 + テスト 1 + Shadow 4 + 合議 0.5                                                                                      |
| P4                                  | 16               | Baseline 1 + Soft 4 + Firm 4 + Hard 4 + 合議 1                                                                                   |
| P5                                  | 14               | v0.2 列実装 3 + 学習 3 + Shadow 4 + 合議 1 + 本番 0.5                                                                            |
| P6                                  | 6                | 関数実装 1 + Phase 1 1 + Phase 2 Shadow 4                                                                                        |
| P7                                  | 5                | トリガ実装 2 + テスト 1 + Decision 連動 1 + Vol.VI 付録 B 差分表 1（P1 PR セット内）                                             |
| P8                                  | 14               | 9 特徴量 × 1.5 人日 + 1 特徴量（Decision） 1                                                                                     |
| P9                                  | 8                | race-meta 学習 4 + Decision 配線 2 + 評価 2                                                                                      |
| P10                                 | 6                | 関数 2 + テスト 1 + WFwd 3                                                                                                       |
| P11                                 | 4                | DecisionInputContract 1 + 列追加 1 + テスト 2                                                                                    |
| P12                                 | 3                | 週次レポート 2 + 合議 template 1                                                                                                 |
| P13                                 | 5                | レポート 2 + ダッシュボード 3                                                                                                    |
| P14                                 | 6                | 抽出 1 + テスト 1 + Shadow 3 + ベンチマーク 1                                                                                    |
| P15                                 | 0                | 保留                                                                                                                             |
| P16（v2.3 縮小: Stage 0–1）         | 4 （既完了）     | 仕様 1 + API 3（Stage 2–4 は P17 へ移管）                                                                                        |
| P17（v2.3 拡大: Web UI 全面新設計） | 60               | Stage 0a 4 + Stage 0b 6 + Stage 1 14 + Stage 2 27 + Stage 3 3 + Stage 4 2 + Stage 5 2 + 合議余裕 2（本期 16 週リリースを目標）   |
| 合計（P17 拡大反映後）              | **約 185 人日**  | 16 週で 1 名フル稼働相当（=80 人日）+ Frontend 専属 1 名フル稼働（=80 人日）+ 合議余裕。**P17 は Frontend 専属クリティカルパス** |

凍結期間（オフシーズン）・合議待ち時間を含めて 16 週で消化する設計である。**P17 は v2.3 で本期 16 週リリースに拡大したため、Frontend 担当者が専属で確保できることが前提**である。Backend 系（P1–P15）と P17 を兼任する場合は、Plan §10 合議事項 #18 でスコープ縮小（PRO mode 全画面 + PLAY セッション宣言のみ）か次クォーター持ち越しの判断を W13 までに実施する。
