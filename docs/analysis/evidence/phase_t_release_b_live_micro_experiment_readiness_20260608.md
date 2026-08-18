# Phase T Release B — Live Micro Experiment Readiness

- generated_at: **2026-08-12**
- 前提: [`phase_t_release_b_dry_run_log_review_20260605.md`](./phase_t_release_b_dry_run_log_review_20260605.md)

## 0. Verdict

| 項目                                | 結果      |
| ----------------------------------- | --------- |
| **live_micro_experiment_readiness** | **ready** |
| **release_b_live_micro_activation** | **PASS**  |
| **real_betting_automation**         | **False** |
| **manual_purchase_logging**         | **True**  |
| **production_activation**           | **False** |

**要点**: dry-run 監査 PASS 後、**管理者限定 · 手動購入ログ** の live micro 実験へ進める。
**自動投票 · 一般公開 · 本番 TOML/flag 変更は未実施**である。

## 1. 前提ゲート

- dry-run log review: **True**
- live readiness (log review): **True**
- log events (dry-run): **55**

## 2. live micro 運用契約

- activation_mode: **live_micro**
- candidate: **t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c**
- policy: **top2_per_race**
- user_scope: **admin_only**
- evaluate API: **dry-run 固定** (自動投票不可)
- manual-purchase API: **live micro active 時のみ** (JRA 投票は人手)
- budget/stop-loss/rollback/logging: **有効**

## 3. 確認項目

- verification verdict: **PASS**
- checks: 17

確認内容:

1. dry-run log review = PASS · live_micro_experiment_readiness = allowed
2. 管理者のみ `/dev/release-b-experimental` と API を利用できる
3. `POST /api/release-b/experimental/activate-live-micro` で live micro を有効化
4. `POST /api/release-b/experimental/manual-purchase` で手動購入を JSONL 記録
5. evaluate API は引き続き dry-run 固定 (real_betting_automation=false)
6. 本番 TOML/flag は変更していない

## 4. 本番設定の非変更

- portfolio TOML: `artifacts/portfolio_opt/best_portfolio_config.toml`
- sha256 (記録): `afc09623e3e9b14c…`
- production_activation: **False**

## 5. 次の運用

1. 開催日に evaluate (dry-run) → ガード OK の馬のみ人手で購入
2. `manual-purchase` で submitted / result を記録
3. 日次で JSONL 完全性・予算・rollback を確認
4. Release C (T-G6) は別工程 · 新 sealed holdout 必須

JSON 正本: `artifacts/monitoring/phase_t_release_b_live_micro_experiment_readiness_20260608.json`
