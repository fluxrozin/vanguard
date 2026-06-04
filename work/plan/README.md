# Vanguard Doctrine Integration — 計画書一式

本ディレクトリは [`work/materials/`](../materials/) 配下の Vanguard 思想書（Doctrine 全 5 巻 + 補巻 Vol.VI 資金編）を、現行 Vanguard システム（`docs/spec/` 正本仕様・`src/vanguard/` 実装・`frontend/` UI）へ段階的に統合するための計画文書群である。

**直近改訂（2026-06-04 逆順馬単サテライト Phase R）**: 全体計画 [`reverse-exacta-satellite-plan.md`](./reverse-exacta-satellite-plan.md) · 実装設計 [`reverse-exacta-satellite-design.md`](./reverse-exacta-satellite-design.md) · BT 計画 [`reverse-exacta-satellite-backtest-plan.md`](./reverse-exacta-satellite-backtest-plan.md) · チェックリスト [`reverse-exacta-satellite-checklist.md`](./reverse-exacta-satellite-checklist.md) 起票 — **R0 設計凍結 · BT/実装未着手**。

**直近改訂（2026-06-03 戦術 v3 O1 レビュー）**: O1 計画レビュー **PASS** — evidence [`tactic_preset_v3_o1_plan_review_20260603.md`](../../docs/analysis/evidence/tactic_preset_v3_o1_plan_review_20260603.md) · **O1-PR1 着手可**。

**直近改訂（2026-06-03 戦術 v3 O1 計画）**: O1 実装・実験計画 [`tactic-preset-v3-o1-plan.md`](./tactic-preset-v3-o1-plan.md) 起票 — PR 系列 O1-a〜e · Gate O1 で O2 着手可（本番 GO は O2）。

**直近改訂（2026-06-03 戦術 v3 O0 合議）**: Phase O0 **設計凍結** — チェックリスト 8/8 PASS · evidence [`tactic_preset_v3_o0_consensus_20260603.md`](../../docs/analysis/evidence/tactic_preset_v3_o0_consensus_20260603.md) · **O1 着手可**（本番反映は O2）。

**直近改訂（2026-06-03 戦術プリセット v3 設計 O0）**: Vol.III §07 改訂（**積極 = 参戦機会最大化 · 勝負 = 期待値最大化**）に同期。**v2 `aggressive` → v3 `gamble`（勝負）** · 新 **`aggressive`（積極）** を Phase O0 で設計凍結。計画: [`tactic-preset-v3-design-plan.md`](./tactic-preset-v3-design-plan.md) · 設計: [`tactic-preset-v3-design.md`](./tactic-preset-v3-design.md)。**実装（O1）は未着手** — v2 staging GO は維持。

**直近改訂（2026-06-03 実装監査反映）**: 未完了・本番未反映キューを [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) **§0.2** · [`execution-backlog.md`](../../docs/guide/execution-backlog.md) §未完了キュー · [`strategy-and-roadmap.md`](../../docs/guide/strategy-and-roadmap.md) 残タスクへ転記。監査正本: [`plan_implementation_audit_20260603.md`](../review/plan_implementation_audit_20260603.md)。

**直近改訂（2026-06-03 Phase N 分岐）**: Phase I I0–I5 **完走** · D6 ROI 87.9% **ゲート NG** → [`v35_phase_n_strategy_layer_remediation.md`](./v35_phase_n_strategy_layer_remediation.md) 起票 · N0 合議 evidence 固定。v31 系: E → F → G → I → **N** · J3 → K → L → M（並行）。

**直近改訂（2026-06-02 C#25 prod GO）**: **BetTypeSpec 案 C** — spec 転記 + **`bet_type_spec.py` 実装** + 層 B replay PASS + **NAS prod 反映完了**。証跡: [prod go](../../docs/analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) · Plan §5.1.6 · checklist §4.29。

**直近改訂（2026-06-01 plan.md v2.8 / Vol.III §08 同期）**: Doctrine Vol.III **§08「八券種の掛け金設計」**を本書に同期。**§3.1 受容地図 #21**（八券種の掛け金設計・暗黙知）を新規追加。**§5.1.5** 新設（Kelly / MILP / TacticProfile との対応表）。**§6.3** に「1 レース 2〜3 券種に絞れ」誤読防止を追記。**§11.4** に掛け金設計 / 回収密度 / 券種数副産物 / EV-Stake 分離 4 用語を追加。**実装側コードは変更なし**（doctrine 後追い文書化）。

**直近の改訂（2026-06-01 OTP 運用締め）**: オッズ時点パイプライン **段階 C・D2・D3 完了**（本番 Meta live は τ 列入り）。**段階 E Sprint 3 完了・本番 No-Go**。P0 `2026w22` / Doctrine W1 `2026w23` は DB 0 行で保留。正本: [`odds-time-pipeline-design.md`](../../docs/spec/odds-time-pipeline-design.md) · [`execution-backlog.md`](../../docs/guide/execution-backlog.md) · 証跡: [`otp_ops_recommended_sequence_20260601.md`](../../docs/analysis/evidence/otp_ops_recommended_sequence_20260601.md)

**直近改訂（2026-05-29 マルチユーザー本番切替）**: Phase 0 Gate 0 PASS · Phase 5 **条件付き GO**（CF Access 廃止・Google OAuth 正本）。総合レビュー PASS — [`comprehensive_review_repo_head_20260529.md`](../../docs/analysis/evidence/comprehensive_review_repo_head_20260529.md)。証跡: [`multi_user_auto_predict_phase5_cutover_20260529.md`](../../docs/analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md)

**直近の改訂（2026-05-28 P13 UI ダッシュボード統合）**: P13 思想整合（`V2DoctrineAlignmentPanel`）を `/pro` および Dev `/dev/pro` に統合。専用ルート `/pro/doctrine` を廃止（旧 URL はリダイレクト）。証跡: [`doctrine_integration_P13_dashboard_integration_20260528.md`](../../docs/analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md) · [`webui-guide.md`](../../docs/spec/webui-guide.md) §9.12.7

**直近改訂（2026-05-30 戦術プリセット再設計 v2 完了）**: [`tactic-preset-redesign-design.md`](./tactic-preset-redesign-design.md) **v2.1** — `TacticProfile` 正本 + 戦術選抜 + 賭け金ポリシー。**分散からカバー通過を切離**。Phase 1a–2c 完了・Gate 2 **条件付き GO（staging）**。計画: [`tactic-preset-redesign-plan.md`](./tactic-preset-redesign-plan.md) · 証跡: [`tactic_preset_redesign_oof_20260530.md`](../../docs/analysis/evidence/tactic_preset_redesign_oof_20260530.md)

**前回改訂（2026-05-28 マルチユーザー + 自動予測）**: [`multi-user-auto-predict-plan.md`](./multi-user-auto-predict-plan.md) / [`multi-user-auto-predict-design.md`](./multi-user-auto-predict-design.md) を起票。Google OAuth・ユーザー台帳・per-user 予算・PRO 自動予測（標準固定）・CF Access 廃止を Phase 0–5 で計画。

**前回改訂（2026-05-27 P3 Prod GO 追補）**: checklist §0.1・§4.17g・正本 prod TOML を同期。**本番 prod TOML に doctrine 反映済みは P1（⅛ Kelly）+ P3（kl_filter）**。P6 race_type filter / P5 decision threshold / P4 Firm α は Shadow または既定 OFF。P17 Stage 4 リリース済・Stage 5 観察中。Gate 1–3 **正式**判定は層 A forward（w23+）待ち。P5 / P8 / P11 **着手判定合議**は P3 Prod GO 充足済（G2-P3-4）。

**前回改訂（2026-05-26 同日内追補・plan.md v2.6 / Doctrine Vol.III §07 / Vol.IV §07 拡張 / Vol.VI §06–§08 拡張 の同期統合）**: Doctrine 4 件の改訂を本書に同期した。**本期は実装非破壊**を維持し、新規実装が必要な要件は次クォーター四半期合議に持ち越す判断を採用した。

- **§3.1 受容地図に #19 戦術プリセット・#20 ユーザー裁量心理の吸収装置 を追加**（18 → 20 項目）。#19 は PRO mode 既実装の doctrine 後追い文書化、#20 は心理吸収三装置のうち (a) 的中率文脈表示のみ本期着手・(b) 最大連敗事前開示・(c) 裁量枠隔離は持ち越し。
- **§5.13.4 を新設**: `hit_rate_context` 戦術別期待レンジ表・心理的下限 0.15・規律「監視のみで配分自動変更なし」。
- **§5.17.6.5 doctrine 整合表を追記**: 戦術プリセット 4 不変要素（EV ゲート・¼ Kelly・ガードレール・Layer1 純粋契約）が §0.3 不変条件と完全整合することを明示。PLAY × プリセット直交性も構造的に保証されていることを確認。
- **§8.1 不変条件**: 戦術プリセット 4 不変要素（同型再宣言）・「見送り ≠ 裁量スキップ」の構造的差異を追加。
- **§10 合議事項 #19–#21 を新規追加**: #19 最大連敗事前開示 UI（次クォーター持ち越し）・#20 裁量枠隔離（次クォーター採否決定）・#21 戦術プリセット切替タイミングの doctrine/実装乖離（中間案 (C) 切替頻度監視を初期推奨）。
- **§11.1 同期先**: `methodology-and-metrics.md`・`webui-guide.md`・`optimization-design.md` の 3 件を追加同期対象として登録。

**前版（v2.3）の継続反映**: 既存 `single_race_opt` の過渡期タブー 4 件を受けた **既存 Web UI 全面凍結・P17 Web UI 全面新設計** の方針（Stage 0a–5 / 本期 16 週リリース・統計は新 PRO mode 起点でリセット・Gate 4 通過判定の前提に「P17 リリース完了 + 新統計 forward 観察体制確立」を含める）は継続有効である。加速トラック（A1–A10）は P1〜P15 側の実装・層 B・層 A 短縮を指し、P17 の W1–W16 は短縮しない。

なお同日先行で行った plan.md v2.1（Vol.IV/V 追加 6 新節同期・P16 新設）・v2.2（Vol.VI 統合・8 不変条件・資金統治 4 層スタック・P17 新設）・v2.4（P17 Stage 2 follow-up: 予測履歴・PAT・PLAY 購入分離）・v2.5（戦術 4 択 UI・積極中間プリセット）も継続反映されている。

## 1. 文書構成

| #   | 文書                                                                                                                                                   | 役割                                                           | 主な利用者                      |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------- | ------------------------------- |
| 1   | [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)                                                                                       | 戦略文書（**v2.8.1**）                                         | 全員（最初に読む）              |
| 2   | [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md)                                                                                 | 実施手順書（Plan v2.8 同期）                                   | 実装担当（日次）                |
| 3   | [`doctrine-integration-roadmap.md`](./doctrine-integration-roadmap.md)                                                                                 | ロードマップ                                                   | PM / 運用責任者（週次）         |
| 4   | [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md)                                                                             | チェックリスト（**合議事項 24 件**）                           | Gate 判定者・合議参加者（節目） |
| 5   | [`multi-user-auto-predict-plan.md`](./multi-user-auto-predict-plan.md)                                                                                 | マルチユーザー + 自動予測 実装計画                             | 実装担当・運用責任者            |
| 6   | [`multi-user-auto-predict-design.md`](./multi-user-auto-predict-design.md)                                                                             | 同上 詳細設計                                                  | 実装担当                        |
| 7   | [`tactic-preset-redesign-plan.md`](./tactic-preset-redesign-plan.md)                                                                                   | 戦術プリセット再設計 v2 実装計画（**完了** — Gate 2 条件付き GO） | 実装担当・合議                  |
| 8   | [`tactic-preset-redesign-design.md`](./tactic-preset-redesign-design.md)                                                                               | v2 詳細設計（`TacticProfile` + A–D パイプライン）                 | 実装担当                        |
| 8a  | [`tactic-preset-v3-design-plan.md`](./tactic-preset-v3-design-plan.md)                                                                                 | **v3 Phase O0** — 四プリセット設計（**設計凍結**）                | 合議 · 実装担当                 |
| 8b  | [`tactic-preset-v3-design.md`](./tactic-preset-v3-design.md)                                                                                           | v3 詳細設計（Standard+Delta · 積極/勝負分離）                   | 合議 · 実装担当                 |
| 8c  | [`tactic-preset-v3-o1-plan.md`](./tactic-preset-v3-o1-plan.md)                                                                                         | **v3 Phase O1** — 実装・smoke 計画（**レビュー PASS · 着手可**） | 実装担当 · O2 合議準備          |
| 9   | [`doctrine-integration-plan-amendment-4.7-layer-b-plus.md`](./doctrine-integration-plan-amendment-4.7-layer-b-plus.md)                                 | Plan §4.7 改定案（層 B+）                                      | 合議・Gate 判定者               |
| 10  | [`doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md`](./doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md) | Plan §4.7 / §10 #24 改定案（層 C・`T_preset`）                 | 合議・Gate 判定者               |
| 11  | [`v31_production_mapping_task.md`](./v31_production_mapping_task.md)                                                                                   | v3.1 本番写像 + parity                                         | 実装担当                        |
| 12  | [`v31_phase_e_pre_race_odds_remediation.md`](./v31_phase_e_pre_race_odds_remediation.md)                                                               | t6 pre-race odds remediation                                   | 実装担当                        |
| 13  | [`v31_phase_f_t6_history_remediation.md`](./v31_phase_f_t6_history_remediation.md)                                                                     | t6 履歴欠損 · Branch B                                         | 実装担当                        |
| 14  | [`v31_phase_g_t6_native_evaluation.md`](./v31_phase_g_t6_native_evaluation.md)                                                                       | t6-native G1/G2 BT                                             | 実装担当                        |
| 15  | [`v31_phase_i_layer1_t6_redesign.md`](./v31_phase_i_layer1_t6_redesign.md)                                                                             | Layer1 t6 再設計（**I0–I5 完了 · Phase N へ分岐**）            | 実装担当                        |
| 20  | [`v35_phase_n_strategy_layer_remediation.md`](./v35_phase_n_strategy_layer_remediation.md)                                                               | 戦略層 remediation（**N0 固定 · N1 待ち**）                    | 研究担当                        |
| 16  | [`v31_phase_j3_bet_type_native_ev.md`](./v31_phase_j3_bet_type_native_ev.md)                                                                           | 券種別 native EV 診断（**完了**）                              | 研究担当                        |
| 17  | [`v32_phase_k_prototype_shadow_diagnostic.md`](./v32_phase_k_prototype_shadow_diagnostic.md)                                                         | prototype shadow 診断（**完了**）                            | 研究担当                        |
| 18  | [`v33_phase_l_shadow_run_design.md`](./v33_phase_l_shadow_run_design.md)                                                                               | production-like shadow design（**凍結**）                      | 研究担当                        |
| 19  | [`v34_phase_m_shadow_run_execution_design.md`](./v34_phase_m_shadow_run_execution_design.md)                                                           | shadow run 実行設計（**日次観測継続**）                        | 研究担当                        |
| 21  | [`reverse-exacta-satellite-plan.md`](./reverse-exacta-satellite-plan.md)                                                                               | **Phase R** — 逆順馬単サテライト全体計画（**R0 設計凍結**）    | 研究担当 · 実装担当             |
| 22  | [`reverse-exacta-satellite-design.md`](./reverse-exacta-satellite-design.md)                                                                           | 同上 実装設計（Phase A/B · ゲート · API）                      | 実装担当                        |
| 23  | [`reverse-exacta-satellite-backtest-plan.md`](./reverse-exacta-satellite-backtest-plan.md)                                                           | 同上 R0–R2 オフライン BT 計画                                  | 研究担当                        |
| 24  | [`reverse-exacta-satellite-checklist.md`](./reverse-exacta-satellite-checklist.md)                                                                     | 同上 Gate R チェックリスト                                     | Gate 判定者                     |

## 2. 文書間の責務分担

```text
   plan.md           runbook.md         roadmap.md          checklist.md
  ┌──────┐          ┌─────────┐        ┌──────────┐        ┌─────────────┐
  │ Why  │  ──→  │  How   │  ──→  │  When  │  ──→  │  Did we?   │
  │ What │          │ (steps) │        │ (calendar)│        │ (gates)     │
  └──────┘          └─────────┘        └──────────┘        └─────────────┘
   思想               手順               時間              判定証跡
```

- `plan.md` は **なぜ何を採るのか**を記す（戦略・受容地図・和解パターン）。
- `runbook.md` は **どう実装するのか**を記す（手順・コマンド・差分・完了基準）。
- `roadmap.md` は **いつ動かすのか**を記す（カレンダー・依存・Gate 配置）。
- `checklist.md` は **何を確認したのか**を記す（Gate 通過証跡・合議結果・正本同期）。

## 3. 読み順（初見の場合）

1. `plan.md` §0〜§4 を読む（30 分）。思想と Vanguard の対応を把握する（**§0.3 不変条件 8 原則・§3.0 受容地図の前提（階層・3 制約・DD 4 視点・資金統治 4 層）を必ず読む**）。
2. `plan.md` §5（P1〜P17）と `plan.md` §7（16 週ロードマップ）を流し読み（30 分）。
3. 担当する Phase Pn について `runbook.md` 該当節を熟読（15 分）。**着手前は必ず `runbook.md` §0.6 3 制約 PASS セルフチェック + §0.7.1 資金統治 4 層スタック設計契約を確認する**。
4. `roadmap.md` で今週の自分の位置と前後の依存を確認（10 分）。
5. 着手前に `checklist.md` の事前条件を確認、完了時に事後条件にチェックを入れる。

なお、**P17 Web UI 全面新設計の担当者**は `docs/spec/webui-guide.md` v3.0 Stable と `frontend/src/app/(operator)/`（URL **`/pro` のみ**）の正本運用を参照する。Stage 2 並走期の `frontend/src/app/v2/` は Stage 4 で `(operator)/` に昇格済みである。**2026-06-04**: PLAY モード廃止 — [`play_mode_removal_20260604.md`](../../docs/analysis/evidence/play_mode_removal_20260604.md)。Frontend 専属 / バックエンド専属の責任範囲を `plan.md` §5.17 と `roadmap.md` §7 役割分担で確認すること。**P17 は影響プレビュー API（preview / commit 2 段階分離）が伴うため、プレビュー省略 commit の API レベル拒否を単体テストで保証する規律を最優先で守る**。歴史 PLAY 行の統計混入防御は `pro_mode_stats_filter.py` で維持。既存 UI は `frontend/src/app/legacy/` に隔離（参照用）であり、新機能追加は P17 Stage 4 以降の新 UI に対してのみ受け入れる。

## 4. 改訂・同期の方針

- 戦略レベルの変更（受容項目の追加・棄却、ロードマップ全体の組み換え）は `plan.md` を改訂し、本 README と各文書を同期させる。
- 手順レベルの追補（コマンド変更・追加検証ステップ）は `runbook.md` のみを改訂する。
- スケジュール変更（Gate のずれ・週次配置の変更）は `roadmap.md` のみを改訂する。
- 完了報告・合議結果・Gate 判定は `checklist.md` に追記し、最終的に `docs/analysis/evidence/` にスナップショットを保存する。

## 5. アーカイブ条件

16 週ロードマップが完走（または中止）したら、`plan.md` §11.3 のアーカイブ手順に従い、本ディレクトリの **11 文書**（上表 1–10 + 本 README）を `docs/history/` 配下にまとめて移動する。`work/materials/` 配下の Doctrine 全 5 巻 + 補巻 Vol.VI 資金編は思想素材集として `work/materials/` に残す。**P17 は本期 Stage 0a〜Stage 5 まで完走する想定**であるが、新統計での採用ゲート PASS / FAIL 確定（n*bets ≥ 150 を満たすか）は Stage 5 観察 1 週では足りないため、次クォーター四半期合議に持ち越す。`docs/analysis/evidence/doctrine_integration_P17_next_quarter_handover*<yyyymmdd>.md` に引き継ぎ事項を起票し、次クォーター計画書から参照する。

## 6. 関連正本

- 上位（中長期方針）: [`docs/guide/strategy-and-roadmap.md`](../../docs/guide/strategy-and-roadmap.md)
- 直近キュー: [`docs/guide/execution-backlog.md`](../../docs/guide/execution-backlog.md)
- 仕様正本: [`docs/spec/`](../../docs/spec/) 配下（同期対象は `plan.md` §11.1）
- UI 仕様正本: [`docs/spec/webui-guide.md`](../../docs/spec/webui-guide.md)（P17 Web UI 全面新設計 v3.0 Stable）
- Frontend 実装: [`frontend/`](../../frontend/)（新 UI: `frontend/src/app/(operator)/` → URL **`/pro` のみ**。旧 `/play/*` は `/pro` 301。旧 UI: `frontend/src/app/legacy/` → URL `/legacy/*`）
- 実装監査スナップショット: [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) §0.1（2026-05-27）
- P17 Stage 4 証跡: [`doctrine_integration_P17_stage4_release_20260527.md`](../../docs/analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md)
- P17 Stage 5 監視: [`doctrine_integration_P17_stage5_monitor_20260527.md`](../../docs/analysis/evidence/doctrine_integration_P17_stage5_monitor_20260527.md)
- P17 レガシー UI 運用・削除方針: [`doctrine_integration_P17_legacy_ui_ops_policy_20260527.md`](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)（本番は **`/pro` のみ**、レガシー UI コード削除は Stage 5 観察後）
- P13 思想整合 UI 統合: [`doctrine_integration_P13_dashboard_integration_20260528.md`](../../docs/analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md)
- P17 旧統計スナップショット: `artifacts/legacy_single_race/<yyyymmdd>/`（Stage 4 リリース時点で読み取り専用・Plan §5.17.6.3）
- オッズ時点パイプライン: [`odds-time-pipeline-design.md`](../../docs/spec/odds-time-pipeline-design.md)（C/D3 本番 · E No-Go · 2026-06-01）
- 総合レビュー: [`comprehensive_review_repo_head_20260529.md`](../../docs/analysis/evidence/comprehensive_review_repo_head_20260529.md)
- 入力資料: [`work/materials/`](../materials/) 配下の Doctrine 全 5 巻 + 補巻 Vol.VI 資金編
