# Phase T Release B — Dry-run Activation

- generated_at: **2026-06-06**
- 前提: [`phase_t_release_b_runtime_guard_20260605.md`](./phase_t_release_b_runtime_guard_20260605.md)

## 0. Verdict

| 項目                                | 結果       |
| ----------------------------------- | ---------- |
| **release_b_dry_run_activation**    | **PASS**   |
| **dry_run_activation**              | **PASS**   |
| **admin_only_experimental_runtime** | **active** |
| **real_betting**                    | **False**  |
| **production_activation**           | **False**  |

**要点**: Release B を **dry-run · admin-only** で起動した。**実投票・一般公開・本番 TOML/flag 変更は未実施**である。

## 1. 固定内容

- activation_mode: **dry_run**
- candidate: **t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c**
- policy: **top2_per_race**
- user_scope: **admin_only**
- budget/stop-loss/rollback/logging: **有効**
- public_exposure: **False**

## 2. 確認項目

- verification verdict: **PASS**
- checks: 17

確認内容:

1. 管理者のみ `/dev/release-b-experimental` を利用できる
2. evaluate API は dry-run で候補を返す
3. 予算超過・calibrated 閾値・odds 下限・rollback で no-bet/display-only
4. JSONL に 21 項目を保存する
5. 本番 TOML/flag は変更していない

## 3. 本番設定の非変更

- portfolio TOML: `artifacts/portfolio_opt/best_portfolio_config.toml`
- sha256 (記録): `a6acc300e80a6a51…`
- production_activation: **False**

## 4. 次のゲート

1〜数日分の dry-run ログを確認し、live 小額実験へ進むかを**別ゲート**で判定する。

JSON 正本: `artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json`
