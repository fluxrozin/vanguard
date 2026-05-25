# Vanguard Doctrine Integration — 進捗・Gate・合議・同期チェックリスト

本書は [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)（以下「Plan」）の §7（16 週ロードマップ・Gate 1〜4）・§10（合議事項 12 件）・§11.1（正本同期）の進捗を追跡する**生きたチェックリスト**である。各 Phase / Gate / 合議事項 / 同期項目が完了するたびに `[ ]` を `[x]` に書き換え、根拠 evidence へのリンクを追記する。

進行中の状態は本書を真実の源とする。日次の手順は [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md)、時間軸は [`doctrine-integration-roadmap.md`](./doctrine-integration-roadmap.md) を参照する。

## 1. Phase 進捗ダッシュボード

各 Phase の状態を `🟢 完了 / 🟡 進行中 / ⚪ 未着手 / 🔴 ロールバック / ⏸ 保留 / 🚫 凍結` の 6 段階で表す。

| Phase | タイトル                                  | 状態   | 担当 | 着手予定週 | 完了週 | 主証跡パス                                                                |
| ----- | ----------------------------------------- | ------ | ---- | ---------- | ------ | ------------------------------------------------------------------------- |
| P1    | ¼ Kelly 本番活性化                        | 🟡     | 運用 | W1         | —      | `docs/analysis/evidence/doctrine_integration_P1_*.md`                     |
| P2    | Zone Doctrine（rank_ratio）薄い導入       | 🟡     | モデル | W1         | —      | `docs/analysis/evidence/doctrine_integration_P2_*.md`                     |
| P3    | signed KL × Zone 6 マスの Portfolio 注入  | ⚪     | —    | W5         | —      | `docs/analysis/evidence/doctrine_integration_P3_*.md`                     |
| P4    | Optuna penalty 注入（doctrine_penalty）   | 🟡     | Optuna | W2         | —      | [P4 Soft W0](../../docs/analysis/evidence/doctrine_integration_P4_soft_20260525.md) |
| P5    | Decision 層段階配線                       | ⚪     | —    | W11        | —      | `docs/analysis/evidence/doctrine_integration_P5_*.md`                     |
| P6    | race_type 5 分類と三段スコープ            | ⚪     | —    | W6         | —      | `docs/analysis/evidence/doctrine_integration_P6_*.md`                     |
| P7    | 連敗停止の自動化（auto-halt triggers）    | 🟡     | 運用 | W1         | —      | `docs/analysis/evidence/doctrine_integration_P7_*.md`                     |
| P8    | 暗黙知 10 特徴量                          | ⚪     | —    | W9         | —      | `docs/analysis/evidence/doctrine_integration_P8_*.md`                     |
| P9    | race-meta 層（pace_scenario_prob）        | ⚪     | —    | W10        | —      | `docs/analysis/evidence/doctrine_integration_P9_*.md`                     |
| P10   | 敗因タクソノミー 6 値                     | ⚪     | —    | W7         | —      | `docs/analysis/evidence/doctrine_integration_P10_*.md`                    |
| P11   | Pre-Off 情報チャネル（Decision 専用）     | ⚪     | —    | W11        | —      | `docs/analysis/evidence/doctrine_integration_P11_*.md`                    |
| P12   | 三段トリアージと NO_BET 透明化            | ⚪     | —    | W8         | —      | `docs/analysis/evidence/doctrine_integration_P12_*.md`                    |
| P13   | doctrine_alignment 週次レポート           | 🟡     | —    | W4         | —      | `docs/analysis/evidence/doctrine_integration_P13_*.md`                    |
| P14   | Plackett-Luce 同時分布の Portfolio 移植   | ⚪     | —    | W15        | —      | `docs/analysis/evidence/doctrine_integration_P14_*.md`                    |
| P15   | PAT 5 方式翻訳（凍結）                    | 🚫     | —    | —          | —      | 着手しない（Plan §6.2.5 / §10 #5）                                        |
| P16   | Operator UX Doctrine（P5 並走）           | 🟡     | —    | W5         | —      | [P16 Stage0](../../docs/analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md) |

## 2. Phase 着手前確認チェックリスト

各 Phase の着手前に [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md) の該当節「着手前チェックリスト」を参照し、すべてのチェックが `[x]` になってから着手する。本書では各 Phase の着手判定のみを記録する。

- [x] P1 着手判定（Plan §5.1 / runbook §1.2）— W1 Phase 1.A 実装中（[evidence](../../docs/analysis/evidence/doctrine_integration_W0_kickoff_20260525.md)）
- [x] P2 着手判定（Plan §5.2 / runbook §2.2）— zone 列付与・PortfolioParams 拡張完了
- [ ] P3 着手判定（Plan §5.3 / runbook §3.2、要 P2 完了）
- [x] P4 着手判定（Plan §5.4 / runbook §4.2）— Baseline `_doctrine_penalty` 実装完了
- [x] P4 W0 Soft Optuna 50 trials 完走 — [evidence](../../docs/analysis/evidence/doctrine_integration_P4_soft_20260525.md)（best=α=0.0）
- [x] W1 層 A 週次運用手順確認 — [evidence](../../docs/analysis/evidence/doctrine_integration_W1_ops_readiness_20260525.md)
- [x] W1 週ラベル対応（W1=2026w23）— [week map](../../docs/analysis/evidence/doctrine_integration_W1_week_map_20260525.md)
- [x] 層 A オーケストレーション — `scripts/run_doctrine_layer_a_weekly.sh` / `check_doctrine_gate1_forward.py`
- [x] P4 W0/W1 運用方針（Baseline α=0.0 固定）— [evidence](../../docs/analysis/evidence/doctrine_integration_P4_policy_council_20260525.md)
- [ ] P5 着手判定（Plan §5.5 / runbook §5.2、要 P3 完了）
- [ ] P6 着手判定（Plan §5.6 / runbook §6.2）
- [x] P7 着手判定（Plan §5.7 / runbook §7.2、P1 と同一 PR セット）— auto_halt.py + run_weekly_pipeline 配線完了
- [ ] P8 着手判定（Plan §5.8 / runbook §8.2、要 P3 完了）
- [ ] P9 着手判定（Plan §5.9 / runbook §9.2）
- [ ] P10 着手判定（Plan §5.10 / runbook §10.2）
- [ ] P11 着手判定（Plan §5.11 / runbook §11.2、要 P3 + P5 Phase 5.B 完了）
- [ ] P12 着手判定（Plan §5.12 / runbook §12.2、要 P6 Phase 1 完了）
- [x] P13 着手判定（Plan §5.13 / runbook §13.2、要 P2 完了）— [evidence](../../docs/analysis/evidence/doctrine_integration_P13_20260525.md)
- [ ] P14 着手判定（Plan §5.14 / runbook §14.2）
- [ ] P16 着手判定（Plan §5.16 / runbook §16.2、要 §10 #14 ラベル文言確定）— Stage 0 Draft 完了 [evidence](../../docs/analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md)。Stage 1（Web UI 実装）は §10 #14 合議後

### 2.1 3 制約 PASS セルフチェック共通（Plan §4.6 / runbook §0.6）

各 Phase の着手判定の前提として、3 制約 PASS セルフチェックを共通実行する。Phase 個別に判定するのではなく、本書ではグローバルに 1 回確認すれば足りる。

- [x] 質（入口）: EV ゲート・採用ゲート・Layer1 純粋契約を緩める方向にしていないか（全 Phase 共通）
- [x] 量（資金）: ¼ Kelly・MILP 上限・DD ガードレールの 5 重防御を毀損しないか（全 Phase 共通）
- [x] 時間（精神）: 運用負荷・週次運用工数・合議負荷を不当に増やしていないか（全 Phase 共通）

### 2.2 複数時期検証（Plan §4.7 / runbook §0.8）

Gate 前リハーサル（層 B）と forward 正式判定（層 A）を分離する。各 Gate 着手前に、当該 Phase に関係するストラタを **すべて** 実行し、rehearsal evidence を起票する。

| ストラタ | 参考週 | 対象 Phase（例） |
| -------- | ------ | ---------------- |
| 早期     | w06〜w08 | P2 装置・P13 スキーマ |
| 中期     | w10〜w13 | P1 Shadow 連続4週・P7 precheck |
| 後期     | 直近完了週帯 | 全 Phase のレジーム外挿 |

- [x] Plan §4.7 の 2 層（層 A / 層 B）の役割分離を理解した
- [x] 層 B replay で本番 `progress.json` を上書きしない手順を確認した（runbook §0.8.2）
- [x] Gate 1 前: 3 ストラタの rehearsal evidence を起票した（[evidence](../../docs/analysis/evidence/doctrine_integration_gate1_rehearsal_20260525.md)）
- [ ] Gate 2 前: P3 / P6 関連ストラタの rehearsal evidence を起票した
- [ ] Gate 3 前: P8 / P5 関連ストラタの rehearsal evidence を起票した
- [ ] Gate 4 前: P5 Stage 2 / P14 関連ストラタの rehearsal evidence を起票した

**規律**: checklist §3 の Gate 通過条件（連続4週 forward）は層 A のみで満たす。層 B の結果を Gate 正式 evidence に混在させない。

## 3. Gate 通過判定チェックリスト

### 3.1 Gate 1 — σ 管理通過判定（計画週: W4）

**前提**: P1（¼ Kelly Shadow → ⅛ Kelly 半移行）・P7（auto-halt）・P2（Zone Doctrine 観測専用）・P4 Soft（α=0.05）・P13（doctrine_alignment レポート初回）。

**通過判定者**: 運用責任者 + モデル責任者 + 思想責任者の三者合議。

**判定証跡パス**: `docs/analysis/evidence/doctrine_integration_gate1_<yyyymmdd>.md`

#### 3.1.1 通過条件

- [ ] P1: ⅛ Kelly 本番反映後 4 週連続で採用ゲート PASS
  - [ ] `roi_proxy_corrected ≥ 1.00`
  - [ ] `max_drawdown ≥ -0.20`（複合は -0.30）
  - [ ] `n_bets ≥ 150`
- [x] P7: auto-halt の 4 トリガがすべて Shadow で正しく発火・非発火を判定できることを確認 — [evidence](../../docs/analysis/evidence/doctrine_integration_P7_auto_halt_rehearsal_20260525.md)（層 B 12 週 prod/shadow + ユニットテスト）
- [x] P7: `docs/guide/operations-guide.md` に復帰手順（合議のみ）が正本化された — §4.3.4
- [x] P2: `zone_filter_enabled=False` のままで Layer1 OOF Brier が完全一致 — [evidence](../../docs/analysis/evidence/doctrine_integration_P2_layer1_brier_20260525.md)（構造的不変 + 検証スクリプト PASS）
- [x] P2: `configs/layer1_pure/banned_feature_columns.json` に `rank_ratio` が追加された
- [ ] P4 Soft: Shadow 4 週で採用ゲート PASS、Baseline 比で ROI 差分 ±2% 以内 — オフライン Optuna 完走 [evidence](../../docs/analysis/evidence/doctrine_integration_P4_soft_20260525.md)（best=α=0.0。**層 A forward 4 週は未着手**）
- [ ] P13: `doctrine_alignment` ブロックが週次レポートに 2 週以上連続で出力された

#### 3.1.2 通過判定結果

- [ ] 判定日時: ____________
- [ ] 判定者署名: ____________
- [ ] 判定結果: 通過 / 不通過（一方を選択）
- [ ] 通過の場合: P1 ¼ Kelly フル移行を W5 で実行
- [ ] 不通過の場合: 撤退案を [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md) §1.7 ロールバック手順に従い実行

### 3.2 Gate 2 — Zone × KL 通過判定（計画週: W8）

**前提**: P3（signed KL × Zone 6 マス Shadow 完了）・P6（race_type 5 分類 Phase 2 Shadow）・P10（敗因タクソノミー Layer1 学習）・P12（NO_BET 透明化レポート）・P4 Firm α=0.10 候補。

**通過判定者**: 運用責任者 + モデル責任者 + 思想責任者の三者合議。

**判定証跡パス**: `docs/analysis/evidence/doctrine_integration_gate2_<yyyymmdd>.md`

#### 3.2.1 通過条件

- [ ] P3: Cell A-（SKIP_FAVORITE）の skip 件数が事後的に不的中レースであることが確認できた
- [ ] P3: Cell B+（BUY）の boost 件数が事後 ROI で改善傾向を示した
- [ ] P3: Cell C-（SPURIOUS）の skip 件数が想定範囲内（過剰 skip でない）
- [ ] P3: Zone 別 Brier・ECE が現行と同等以上
- [ ] P3: 計算時間制約（現行 × 1.3 以内）を遵守
- [ ] P6: SKIP filter（障害・地方）の効果が 4 週で確認できた
- [ ] P6: 採用ゲート `n_bets ≥ 150` を割っていない
- [ ] P10: 敗因 6 値の SHAP 方向が思想と整合
- [ ] P12: NO_BET 三発火源内訳が週次レポートで透明化された
- [ ] P4 Firm: Soft 比で ROI 改善 or DD 改善のいずれかを満たす

#### 3.2.2 通過判定結果

- [ ] 判定日時: ____________
- [ ] 判定者署名: ____________
- [ ] 判定結果: 通過 / 不通過
- [ ] 通過の場合: P4 Firm 本番採用、P8 暗黙知導入開始
- [ ] 不通過の場合: P3 を Decision のみで読む構成へ後退、または `kl_theta_high` を 0.05 に下げて再評価

### 3.3 Gate 3 — 暗黙知 + Decision v0.2 通過判定（計画週: W12）

**前提**: P8（暗黙知 Phase A〜D 完了）・P9（race-meta 学習）・P5 Phase 5.A（v0.2 列実装）・P5 Phase 5.B（v0.2 学習）・P11（Pre-Off DecisionInputContract）。

**通過判定者**: 運用責任者 + モデル責任者 + 思想責任者の三者合議。

**判定証跡パス**: `docs/analysis/evidence/doctrine_integration_gate3_<yyyymmdd>.md`

#### 3.3.1 通過条件

- [ ] P8 Phase A: i・ii の SHAP 寄与が Layer1 top-30 に含まれる
- [ ] P8 Phase B: v・vi・vii の SHAP 方向が意図と整合
- [ ] P8 Phase C: viii・x の ablation 証跡で Brier 改善を確認
- [ ] P8 Phase D: `odds_flow_signed` が Decision v0.2 列に追加され、Layer1 禁止列にも追加された
- [ ] P9: pace_scenario 5 値分類の OOF Brier が想定範囲内
- [ ] P9: per-horse Layer1 入力に race-meta 出力を入れていない（因果方向保護）
- [ ] P5 Phase 5.B: v0.2 入力 LightGBM の OOF Brier が v0.1 より改善 or 同等
- [ ] P5 Phase 5.B: `false_negative_rate < 5%` を Shadow で確認
- [ ] P11: `DecisionInputContract` の `assert_legal_input` が時間軸ガード違反を `ValueError` で投げる
- [ ] P11: 直前情報の Decision スコア寄与が 0.20 を超えない
- [ ] 凍結項目: 調教タイム系（暗黙知 iii・iv）に着手していない
- [ ] **P16 Stage 4 本番固定**: UI 採用判定 PASS、`webui-guide.md` が Stable に格上げ、UI 起因の誤判定なし

#### 3.3.2 通過判定結果

- [ ] 判定日時: ____________
- [ ] 判定者署名: ____________
- [ ] 判定結果: 通過 / 不通過
- [ ] 通過の場合: P4 Hard α=0.20 開始、P5 Stage 2 Shadow 開始
- [ ] 不通過の場合: 該当特徴量を撤回（Plan §9 思想ロールバック手順）。P16 のみ不通過の場合は P16 だけを Stage 2 v0.1 へ巻き戻し、Gate 3 の他項目は判定継続

### 3.4 Gate 4 — Decision 本番起動 + PL 通過判定（計画週: W16）

**前提**: P4 Hard（α=0.20 結果）・P5 Stage 2 Shadow 完了・P5 Stage 3 合議完了・P9 Decision 連動・P14 Plackett-Luce。

**通過判定者**: 運用責任者 + モデル責任者 + 思想責任者の三者合議。

**判定証跡パス**: `docs/analysis/evidence/doctrine_integration_gate4_<yyyymmdd>.md`

#### 3.4.1 通過条件

- [ ] P4 Hard: α=0.20 で ROI が下がらないことを確認、または「思想を改訂する」「Firm に戻す」の合議完了
- [ ] P5 Stage 3: 4 条件すべて満たした（Shadow 完了・採用ゲート PASS・ROI/n_bets トレードオフ受容・不一致レース解析完了）
- [ ] P5 本番反映後 4 週で `false_negative_rate < 5%` を維持
- [ ] P9: race-meta の DECISION READ 01 / 02 が Decision スコア寄与に貢献
- [ ] P14: `joint_distribution_mode = "plackett_luce"` で計算時間 ≤ 現行 × 1.3
- [ ] P14: 三連単・三連複 EV 推定値の改善が evidence に保存
- [ ] 全 16 週のロードマップが完走（または明確な中止判断）

#### 3.4.2 通過判定結果

- [ ] 判定日時: ____________
- [ ] 判定者署名: ____________
- [ ] 判定結果: 通過 / 不通過
- [ ] 通過の場合: 完走レポート作成、四半期合議で次クォーター計画策定、Plan §11.3 アーカイブ手順実行
- [ ] 不通過の場合: 中止判断、未完了 Phase を `docs/history/` に「未到達」として記録

## 4. 合議事項チェックリスト（Plan §10 15 件）

各合議事項について、合議実施日・結論・正本反映先を記録する。

**論点整理（合議前）**: [doctrine_integration_s10_council_brief_20260525.md](../../docs/analysis/evidence/doctrine_integration_s10_council_brief_20260525.md)  
**第 1 回合議（2026-05-25）**: [議事録](../../docs/analysis/evidence/doctrine_integration_s10_council_minutes_20260525.md)

### 4.1 #1 命名統一（Track A/B/C か Stage1/Meta/Portfolio か）

- [x] 合議実施: 2026-05-25
- [x] 結論: Vanguard 正本は Stage1/Meta/Portfolio。Track A/B/C は Doctrine 翻訳表のみ
- [x] 翻訳辞書（Plan §11.4）を `docs/README.md` §7 に転記

### 4.2 #2 Zone 境界・signed KL の `theta_high`/`gamma`・`DOCTRINE_BOUNDS`

- [x] 合議実施: 2026-05-25
- [x] 結論: 境界 0.25/0.60・DOCTRINE_BOUNDS 現行値確定。観測期 anchor 違反は警報のみ。theta/gamma は P3 まで据置
- [x] 観測期ルールを `docs/guide/operations-guide.md` §4.3.2 に正本化
- [x] Gate 2 前 WF 集計 evidence — [P2 zone_share WF](../../docs/analysis/evidence/doctrine_integration_P2_zone_share_wf_20260525.md)
- [x] 四半期合議で walk-forward 集計に応じて anchor を調整 — [anchor 再合議 2026-05-25](../../docs/analysis/evidence/doctrine_integration_P2_anchor_review_20260525.md)（**現行維持**）

### 4.3 #3 bankroll 更新ルール

- [x] 合議実施: 2026-05-25
- [x] 結論: `operations-guide.md` §4.3.1 を bankroll 正本とする。2.0× 上限は四半期見直し
- [x] 採用案を `docs/guide/operations-guide.md` §4.3.1 に正本化（合議確定注記追記済み）
- [x] `bankroll_log.jsonl` 更新スクリプト — `scripts/update_kelly_bankroll.py` / `uv run task analysis:update-kelly-bankroll`
- [x] W0 初回ログ — `artifacts/monitoring/bankroll_log.jsonl`（2026-05 bootstrap, initial=857000）

### 4.4 #4 Defense/Core/Satellite ラベル追加可否

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: **保留**（Optuna penalty / DOCTRINE_BOUNDS で代替）

### 4.5 #5 PAT 5 方式翻訳 Pure Function の準備可否

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: 準備のみ可。本番接続は実発注解凍まで禁止

### 4.6 #6 調教タイム系特徴量の解凍タイミング

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: P8 暗黙知 iii・iv は導入しない

### 4.7 #7 A2 棄却項目の再挑戦条件

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: P5-1 異種モデル ensemble 完了まで凍結
- [x] 条件を `docs/spec/feature-selection-protocol.md` §6.1 に明確化

### 4.8 #8 Decision 配線の責任分界

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: 純粋関数モジュール共有（`zone.py` 実装済みを前例）

### 4.9 #9 中止判定の主体

- [x] 合議実施: 2026-05-25
- [x] 結論: Gate 単位三者合議。**3 Gate 連続不通過**でロードマップ中止を検討
- [x] `docs/guide/operations-guide.md` §4.3.3 に正本化

### 4.10 #10 brier_per_zone / ece_per_zone / shap_direction_consistency の採用ゲート追加

- [ ] 合議実施: 延期（Gate 2 通過後の四半期合議）
- [ ] 結論: ____________
- [x] 次回日程 — [deferred schedule](../../docs/analysis/evidence/doctrine_integration_s10_deferred_council_schedule_20260525.md)（暫定 **2026-08-18 週**）

### 4.11 #11 機会損失の意図的受容（受容項目 #16）の運用責任者教育

- [ ] 合議実施: 延期（四半期常設）
- [ ] 結論: ____________
- [x] 次回日程 — 同上（暫定 **2026-08-04 週**・W6 四半期中間）

### 4.12 #12 思想と数値の最終決闘での仲裁者

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: Hard α=0.20 で ROI 低下時は思想改訂（Tenet iv）。W13 で最終確認

### 4.13 #13 現在地トレース（Plan §2.5）のレビュー頻度・記録様式

- [ ] 合議実施: 延期（2026 Q3 四半期）
- [ ] 結論: ____________
- [x] 次回日程 — [deferred schedule](../../docs/analysis/evidence/doctrine_integration_s10_deferred_council_schedule_20260525.md)（暫定 **2026-09-15 週**）

### 4.14 #14 P16 Operator UX 理由ラベル文言体系・上書き機能の可否

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: 理由ラベル 1:1 対応。上書き機能は本期実装しない
- [x] W5 までに `docs/spec/webui-guide.md` / `frontend/src/constants/no-bet-labels.ts` に正本化 — [P16 Stage0 evidence](../../docs/analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md)（**Draft**）

### 4.15 #15 DD 期間・回復時間の閾値（Plan §9.1.2）

- [ ] 合議実施: 延期（Gate 2 前 WF 集計）
- [ ] 結論: ____________
- [x] 次回日程 — [deferred schedule](../../docs/analysis/evidence/doctrine_integration_s10_deferred_council_schedule_20260525.md)（暫定 **2026-08-04 週**・Gate 2 前）

### 4.16 現在地トレース履歴（四半期更新）

| 四半期      | `roi_proxy_corrected` | `max_drawdown` | `n_bets` | 推奨アクション | 証跡                                                                         |
| ----------- | --------------------- | -------------- | -------- | -------------- | ---------------------------------------------------------------------------- |
| 2026 Q2 初期 | 1.2544                | −0.011         | 152      | shrink         | Vol.V §07-a 2026w18 スナップショット（Plan §2.5）                            |
| 例: 2026 Q3 | —                     | —              | —        | —              | `docs/analysis/evidence/quarter_2026q3_present_position.md`                  |

## 5. 正本同期チェックリスト（Plan §11.1）

各 Phase 完了に伴い、`docs/spec/` 等の正本を同期させる PR を起票する。同期 PR は Phase 完了 PR と分離する（runbook §16.1）。

### 5.1 `docs/spec/system-design.md`

- [ ] Plan §0.3 不変条件を §3.1 設計原則に転記
- [ ] Plan §2 四基底原理採点を新章として転記
- [ ] Plan §4 和解 4 パターンを新章として転記
- [ ] Plan §5.5 Decision 配線の Stage 移行を §4.4 に追記
- [ ] Plan §5.9 race-meta 層を新章として追記
- [ ] Plan §5.13 doctrine_alignment 監視を §6 監視設計に追記
- [ ] Plan §8 不変条件 / 可変条件を §3 設計原則に追記

### 5.2 `docs/spec/optimization-design.md`

- [ ] Plan §5.1 ¼ Kelly の段階移行ルールを §4 / §5 に追記
- [ ] Plan §5.2 Zone Doctrine を新節として追記
- [ ] Plan §5.3 signed KL × Zone を新節として追記
- [ ] Plan §5.4 doctrine_penalty の数式を §9 詳細式に転記
- [ ] Plan §5.14 PL Portfolio を §4.1 に追記

### 5.3 `docs/spec/layer1-decision-layer-spec.md`

- [ ] Plan §5.5 Decision 配線の v0.2 列定義を §2.1 に転記
- [ ] Plan §5.6 race_type 5 分類と三段スコープを新節に追記
- [ ] Plan §5.11 DecisionInputContract を §3 に追記

### 5.4 `docs/spec/methodology-and-metrics.md`

- [ ] Plan §5.8 暗黙知 10 特徴量を §4 特徴量辞書に追記
- [ ] Plan §5.10 敗因タクソノミーを §4 / §5 に追記
- [ ] Plan §5.13 school_classification 監視指標を追記

### 5.5 `docs/spec/feature-selection-protocol.md`

- [ ] Plan §5.8 暗黙知 10 特徴量の ablation 証跡要件を §6 に追記
- [ ] Plan §5.10 敗因タクソノミーの 6 値分類を追記
- [ ] Plan §5.11 Pre-Off チャネルの時間軸規律を §11 に追記

### 5.6 `docs/spec/future-work-track.md`

- [ ] Plan §5.4 Optuna penalty Hard 段階で v2.1 比率と矛盾が出た場合の §4.4 同期手順

### 5.7 `docs/guide/strategy-and-roadmap.md`

- [ ] Plan §7.1 優先度の変更時に同期
- [ ] Plan §7.3 Rollback 発火時の凍結項目（合議事項 #6・#7）の改訂

### 5.8 `docs/guide/operations-guide.md`

- [ ] Plan §5.1.4 bankroll 更新ルール（合議事項 #3）を新節として追記
- [ ] Plan §5.6 race_type 5 分類の本番投入手順を追記
- [ ] Plan §5.7 auto-halt 復帰手順を新節として追記
- [ ] Plan §5.12 三段トリアージのモニタリング運用を追記
- [ ] Plan §9 思想ロールバック手順を新節として追記

### 5.9 `docs/guide/execution-backlog.md`

- [x] Plan §7.2 ロードマップの各週タスクをキューに分解（W1 着手前に実施）— [execution-backlog §Doctrine](../../docs/guide/execution-backlog.md#doctrine-integration-週次キューw1w4)
- [ ] 各 Phase 完了時にキューを消化マーク

### 5.10 `configs/portfolio/budget_profile_5000_180000.toml`

- [ ] Phase 1.B: `staking_mode="fractional_kelly"`・`kelly_fraction=0.125` 反映
- [ ] Phase 1.C: `kelly_fraction=0.25` 反映
- [ ] P5 Stage 3: `decision_score_threshold` 本番値反映
- [ ] P14: `joint_distribution_mode="plackett_luce"`（採用時）

### 5.11 `artifacts/portfolio_opt/best_portfolio_config.toml`

- [ ] P4 Soft: 新最適化結果に置換 — **見送り**（best=α=0.0、本番 v2.1 config との差分大。[P4 evidence](../../docs/analysis/evidence/doctrine_integration_P4_soft_20260525.md)）
- [ ] P4 Firm: 新最適化結果に置換（採用時）
- [ ] P4 Hard: 新最適化結果に置換（採用時）

### 5.12 `configs/layer1_pure/banned_feature_columns.json`

- [ ] P2: `rank_ratio` を `exact` に追加
- [ ] P3: `signed_kl`・`kl_zone_multiplier`・`implied_prob_normalized` を `exact` に追加
- [ ] P8 Phase D: `odds_flow_signed` を `exact` に追加
- [ ] P9: race-meta 出力（`pace_scenario_prob_*`・`track_bias_pred_*`）を `prefix` に追加
- [ ] P11: `body_weight_today_z` を `exact` に追加

### 5.13 `docs/spec/webui-guide.md`

- [x] P16 Stage 0: Operator UX Doctrine 節を新設（Vol.V §06-a 転写）— §3.4 Draft
- [x] P16 Stage 0: 理由ラベル文言体系を確定（合議事項 #14 と連動）— [evidence](../../docs/analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md)
- [ ] P16 Stage 1: API スキーマ（`no_bet_label`）を反映
- [ ] P16 Stage 4: 本番固定後に Status を Draft → Stable へ格上げ

### 5.14 `frontend/` 配下

- [x] P16 Stage 0: 理由ラベル定数下書き — `frontend/src/constants/no-bet-labels.ts`
- [ ] P16 Stage 1: OpenAPI 型生成完了（`npm --prefix frontend run types:generate:api`）
- [ ] P16 Stage 2: 理由ラベル表示コンポーネント実装（shadcn/ui のバッジ＋ Tooltip）
- [ ] P16 Stage 2: shrink フェーズインジケータを dashboard ヘッダに実装
- [ ] P16 Stage 4: ESLint / Prettier / TypeScript すべて PASS

### 5.15 `docs/spec/methodology-and-metrics.md`（DD 4 視点）

- [ ] Plan §3.0.3 DD 4 視点フレーム（深さ・長さ・回復速度・閾値）を §5 評価軸に転記
- [ ] DD 期間・回復時間の閾値（合議事項 #15）を確定し本書に明記

## 6. アーカイブチェックリスト（W16 完走時）

Plan §11.3 のアーカイブ手順を順次実行する。

- [ ] §5 採用導入策 P1〜P14・P16 が本番化された項目は §11.1 同期先正本に転記済み
- [ ] §7.4 P-H1〜P-H3 の是正状況を `docs/history/results-history.md` §6 に追記済み
- [ ] 本 `work/plan/` 配下の 4 文書（README / plan / runbook / roadmap / checklist）を `docs/history/doctrine-integration-plan-2026q3.md`（パス末尾の四半期は完走時点に合わせる）に移動
  - [ ] README.md は移動先で「doctrine-integration-archive/README.md」等にリネーム
  - [ ] plan.md は最重要本体としてアーカイブ
  - [ ] runbook.md・roadmap.md・checklist.md は補助としてアーカイブ
- [ ] `work/materials/` 配下の Doctrine 全 5 巻は `work/materials/` に残す（Plan §11.3 Step 4）
- [ ] `work/plan/` ディレクトリ自体は他の実行中計画書がなければ削除（Plan §11.3 Step 5）
- [ ] `docs/history/results-history.md` §6 に完走レポート 1 段落を追記
- [ ] 四半期合議で次クォーター計画を策定し、新規 `work/plan/<next>.md` を起票

## 7. ロールバック発火記録

思想ロールバック（Plan §9）が発火した場合、本書に記録する。

| 発火日       | Phase / 項目                | 撤回理由             | 撤回後の状態          | 再導入条件              | 証跡パス                                                |
| ------------ | --------------------------- | -------------------- | --------------------- | ----------------------- | ------------------------------------------------------- |
| 例: -        | 例: P8 暗黙知 vi            | SHAP 方向逆転        | 学習列から除去        | SHAP 方向の安定化       | `docs/analysis/evidence/doctrine_rollback_*.md`         |
| —            | —                           | —                    | —                     | —                       | —                                                       |

## 8. メンテナンス規律

- 本書は **生きたチェックリスト**である。Phase 進捗が変わるたびに更新する。
- `[ ]` を `[x]` に変えるコミットは 1 PR にまとめず、進捗都度コミットする（変更履歴の細粒度を保つ）。
- 完走後（W16）または中止後に、本書は Plan §11.3 のアーカイブ手順に従い `docs/history/` に移動する。
- 進行中の凍結（オフシーズン等）は §1 進捗ダッシュボードの状態列に `⏸` で示し、解除後に元の状態に戻す。
