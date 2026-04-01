# P2-8 完了条件チェック（2026-03-31）

## 判定対象

`docs/analysis/next-actions.md` の P2-8 完了条件 3 点を、当日生成済み成果物で確認する。

## 条件1: runtime 補正有効化週で `recommended_action` が悪化しないこと

- 対象週 `2026w11` / `2026w12` / `2026w13` の `mvp_weekly/<week>.json` はすべて
  `operation_recommendation.action = "shrink"` であり、runtime 補正監査 (`runtime_correction_monitoring.enabled=true`) を有効化した状態で出力されている。
- `baseline / balanced / conservative` の profile 切替 shadow 比較は同値であり、週次判定の劣化は確認されない
  （証跡: `docs/analysis/evidence/p2-8-runtime-profile-shadow-batch-20260331.md`）。
- 補足として replay 比較でも、推奨は `baseline` であり `n_bets` の非劣化を満たす。

判定: **満たす**

## 条件2: `mean_n_bets_ratio` が運用許容下限（0.5）を下回らないこと

- `artifacts/monitoring/mvp_weekly/runtime_profile_replay_summary_t30_candidates_20260331.json`
  の `profile_summary.*.mean_n_bets_ratio_vs_baseline` は全 profile で `1.0` である。
- replay のガードレール `n_bets_guardrail_floor = 0.5` を全 profile が満たす。

判定: **満たす**

## 条件3: `operations-guide.md` / `system-design.md` / `next-actions.md` の記載が一致していること

- `next-actions.md`:
  - Step6 完了
  - 初期推奨 profile を `baseline.toml` と明記
  - 再評価条件（`t60/default` カバレッジ増加時）を明記
- `operations-guide.md`:
  - §13.5 に同じ初期推奨 profile と replay 再評価手順を明記
- `system-design.md`:
  - §15.3.1 に同じ運用初期値ポリシー（baseline + `mean_n_bets_ratio_vs_baseline >= 0.5`）を明記

判定: **満たす**

## 結論

P2-8 完了条件 3 点はすべて満たしたと判断する。
運用初期値は `configs/runtime_correction/baseline.toml` とし、
`t60/default` 帯の実運用カバレッジ増加時に replay で再評価する。
