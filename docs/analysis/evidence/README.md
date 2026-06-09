# Evidence ドキュメント構成

## 目的

`docs/analysis/evidence` の証跡をフェーズ単位で整理し、参照しやすくする。
採否判断の正本は `docs/analysis/roadmap.md` である。

## ディレクトリ構成

- `prelude/`
  - 初期計画・初回総合報告
- `phase0/`
  - 基準線固定
- `phase1/`
  - 戦略最適化
- `phase2/`
  - 敗北ドメイン分析・ガード検証
- `phase3/`
  - テキスト特徴量評価
- `phase4/`
  - モデル再最適化
- `phase45/`
  - 目的関数再設計、運用ガード、MVP暫定採用
  - 動的スリッページ監査の実装・運用引継ぎ（E-21）
  - DM/TM+burden Stage 2 統合（E-22）
  - correction_factor_reference 再ベースライン化（E-23）
  - CatBoost アンサンブル検証（E-24）
  - sire PiT 特徴量探索（E-25）
  - 特徴量探索 Stage2 アブレーション（E-26）
- `phase5/`
  - 二段運用統合シミュレーション

## 横断記録（M3）

M3（馬連/馬単）の同期記録は、証跡ディレクトリ外の正本ドキュメントで管理する。

- `E-27`: M3 実装と比較検証同期（2026-03-19）
  - `docs/analysis/model-and-text-protocol.md` §16
  - `docs/analysis/roadmap.md` §3.5
- `E-28`: M3 再検証（校正+30trial+自動比較）（2026-03-20）
  - `docs/analysis/model-and-text-protocol.md` §16.6
  - `docs/analysis/roadmap.md` §3.6
  - 成果物: `artifacts/portfolio_opt/m3_flow/`

## 横断記録（予測モード二系統化）

- `E-29`: `long_horizon` / `single_race_opt` 二系統運用の統合記録（2026-03-31）
  - `docs/analysis/evidence/single-race-mode-integration-20260331.md`
  - `docs/analysis/roadmap.md` §3.3
  - `docs/analysis/next-actions.md` P2-6
- `E-30`: `single_race_opt` 全方位最適化 第1ラウンド（2026-03-31）
  - `docs/analysis/evidence/single-race-opt-deep-optimization-20260331.md`
  - 成果物: `artifacts/backtest/single_race_opt_experiments_20260331.json`
  - 成果物: `artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_20260331.json`
- `E-31`: `single_race_opt` 段階導入準備（Step5 事前準備詳細, 2026-03-31）
  - `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md`
  - 追加実装: 週次パイプライン引数 `--single-race-selector-mode`
  - 追加証跡: `mvp_weekly/<week>.json` の `single_race_opt_monitoring.selector_mode`

## 横断記録（マルチユーザー + 自動予測）

- **Phase 0 Gate 0**（app-db 基盤）— 2026-05-29 PASS
  - `docs/analysis/evidence/multi_user_auto_predict_app_db_gate0_20260529.md`
  - 正本: `docs/guide/operations-guide.md` §5.10 · `docs/history/plans/multi-user-auto-predict/multi-user-auto-predict-plan.md` Phase 0
- **Phase 5 本番切替**（CF Access 廃止 · OAuth 一本化）— 2026-05-29 条件付き GO
  - `docs/analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md`
  - 正本: `docs/guide/operations-guide.md` §5.9 · `docs/spec/webui-guide.md` §7.9 · `docs/history/plans/multi-user-auto-predict/multi-user-auto-predict-design.md` §10.4

## 横断記録（標準プリセット置換候補実験）

- **E-32**: 標準置換候補の OOF 比較（4 戦術 + 候補 v1/v2/v3）— 2026-06-02 v3 チューニング完了・**`v3_defaults` = トラック B 仮反映**・本番写像は未着手
  - 計画正本: `docs/analysis/evidence/candidate_standard_experiment_plan_20260602.md`
  - 実行: `docs/analysis/evidence/candidate_standard_experiment_runbook_20260602.md`
  - 前提（Phase 0A/0B）: `single_race_ticket_count_sweep_*` · `single_race_multi_ticket_stress_20260602.md`
  - 成果物: `artifacts/monitoring/preset_experiment_comparison_v2_*.json`
  - v3 チューニング: `docs/analysis/evidence/candidate_v3_tune_20260602.md` · `candidate_v3_tune_three_tracks_20260602.json` · `preset_experiment_comparison_v3_20260602.json`
  - コード: `src/vanguard/analysis/experimental_preset_candidate.py` · `candidate_v3_tuning.py` · `preset_experiment_pipeline.py`

## 運用ルール

1. 新規証跡は該当フェーズ配下へ追加する。
2. 正本（`roadmap.md` / `model-and-text-protocol.md` / `operations-guide.md` / `docs/README.md` / `architecture/system-design.md` / `architecture/api-contract.md` / `architecture/betting-optimization-design.md`）から参照する際はフルパスで記載する。
3. 証跡更新時は `docs/README.md` の整合を確認する。
