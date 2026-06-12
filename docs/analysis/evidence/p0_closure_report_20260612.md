# P0 対応完了報告（外部レビュー 09 向け · 2026-06-12）

## 要点

- **対象**: 統合レビュー [`09_vanguard_integrated_final_review.md`](../../review/09_vanguard_integrated_final_review.md) §F P0（B-1〜B-5 · M-6 · M-12 · B-3 合議）
- **結論**: **P0-full 完了** — §G 最小確認 8 項目 + `quality:backend` · `t2-8-l2a-gate-check-ci` 緑
- **正本**: 計画 [`p0_fix_plan_20260612.md`](../plans/p0_fix_plan_20260612.md) · 合議 [`p0_b2_b3_council_decisions_20260612.md`](./p0_b2_b3_council_decisions_20260612.md)

## PR 対応表

| PR  | 項目      | main マージ | 主な変更                                                                    |
| --- | --------- | ----------- | --------------------------------------------------------------------------- |
| #7  | B-1       | `5d984c8`   | banned JSON · guard suffix · ModelConfig validator · §G-1a/1b/2             |
| #8  | M-12      | `452d5dd`   | `_scale_down_to_budget` 縮小ドロップ · §G-8                                 |
| #9  | B-2       | `3283146`   | 昇格 gate · late window summary · §G-3                                      |
| #10 | M-6       | `301a8fa`   | `popularity` exclude · 監査 evidence · §G-7                                 |
| #11 | B-4       | `e15f415`   | `cd.yml` workflow_run + head_sha                                            |
| #12 | B-5       | `90300be`   | ドメイン `.mdc` 8 本 · LLM 誤記述削除                                       |
| #13 | B-3 · B-2 | `06d9ebf`   | BetTypeSpec Prod GO 文書同期 · p20 fail-open テスト · B-2/B-3 合議 evidence |

## §G 最小確認テスト — 状態

| #   | 内容                                            | 状態 | 根拠                                                                                     |
| --- | ----------------------------------------------- | ---- | ---------------------------------------------------------------------------------------- |
| 1   | guard 赤: 市場列 27 本 → allowed 以外 violation | ✅   | `tests/unit/test_layer1_pure_guard.py`                                                   |
| 2   | pure×市場フラグ併用 → ValueError                | ✅   | `tests/unit/test_profitability_runner_layer1_pure_validator.py`                          |
| 3   | gate FAIL → promote blocked                     | ✅   | `test_g3_promote_blocked_when_adoption_gate_fails`                                       |
| 4   | adoption 境界 · p20=None 通過                   | ✅   | `test_adoption_gate_pass_and_p1_shadow_pass` · `test_verify_adoption_gate_pass_and_fail` |
| 5   | `BET_TYPE_SPEC` grep 一致                       | ✅   | Prod GO · 案 C — PR #13 後 grep                                                          |
| 6   | CI 失敗時 CD 不起動                             | ✅   | `.github/workflows/cd.yml` workflow_run 条件                                             |
| 7   | `_build_feature_columns` が popularity 不含     | ✅   | `tests/unit/test_meta_model_runner_popularity_exclude.py`                                |
| 8   | `_scale_down_to_budget` 合計 ≤ 予算             | ✅   | `tests/unit/analysis/test_tactic_stake_policy.py`                                        |
| —   | 回帰                                            | ✅   | `uv run task quality:backend` · `uv run task t2-8-l2a-gate-check-ci`                     |

## P0 Blocker 解消サマリ

| ID   | 解消内容                                                                                                                                                     |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| B-1  | guard 拡充 · pure×市場 validator · `allowed_exact` 合議 — [`layer1_pure_allowed_exact_council_20260612.md`](./layer1_pure_allowed_exact_council_20260612.md) |
| B-2  | 昇格 gate 必須 · p20 **fail-open** 合議確定                                                                                                                  |
| B-3  | Prod GO（案 C）正本一本化                                                                                                                                    |
| B-4  | CD × CI ゲート                                                                                                                                               |
| B-5  | ドメイン `.mdc` 8 本                                                                                                                                         |
| M-6  | exclude 固定 · 再学習判断 — [`meta_popularity_retrain_decision_20260612.md`](./meta_popularity_retrain_decision_20260612.md)                                 |
| M-12 | 予算縮小バグ修正                                                                                                                                             |

## 09 総合判定への位置づけ

- **P0 由来の Blocker 5 件 + M-6/M-12** は **2026-06-12 時点でコード・文書・テスト上は解消** した。
- **09 §A の FAIL 判定全体**（資金管理 M-13/M-14 · 評価 M-16 等）は **P1 キューが残る** — 次段は 09 §F P1 推奨順（M-13 から）。

## 締め作業（本報告と同時）

| 作業                 | evidence                                                                                           |
| -------------------- | -------------------------------------------------------------------------------------------------- |
| `allowed_exact` 合議 | [`layer1_pure_allowed_exact_council_20260612.md`](./layer1_pure_allowed_exact_council_20260612.md) |
| M-6 再学習要否       | [`meta_popularity_retrain_decision_20260612.md`](./meta_popularity_retrain_decision_20260612.md)   |
