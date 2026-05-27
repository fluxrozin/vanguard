# Doctrine Integration P10 — Merge GO — 2026-05-25

## 概要

`loss_reason_taxonomy` 6 値と one-hot ヘルパの実装 Merge GO 証跡。

## 完了

- `src/vanguard/analysis/loss_reason.py`
- `tests/unit/analysis/test_loss_reason.py` PASS

## 未着手（A7 以降）

- [x] `prev_loss_*` DataFrame 付与 + 1 列 ablation（`prev_loss_pace`）— [evidence](doctrine_integration_P10_prev_loss_pace_ablation_20260527.md)（2026-05-27）
- [x] 残り 5 one-hot の TOML + taskipy スモーク登録（2026-05-27・[short slot batch](doctrine_integration_short_slot_batch_20260527.md)）
- [x] `loss_*_count_3runs` 3 列用 TOML + `analysis:p10-prev-loss-counts-smoke`（2026-05-27）
- [x] 発火率集計（2024-01〜02）— [pace ablation](doctrine_integration_P10_prev_loss_pace_ablation_20260527.md)
- [x] 残り 5 one-hot + counts の ablation スモーク実行（2026-05-27）— [batch evidence](doctrine_integration_P10_prev_loss_ablation_batch_20260527.md)
- [x] Gate 2 #8 部分合議（案 B 可決・counts のみ Layer1）— [minutes](doctrine_integration_gate2_p10_council_minutes_20260527.md)
- [x] counts-only 採用案メモ — [adoption](doctrine_integration_P10_counts_only_layer1_adoption_20260527.md)
- [ ] 母艦 TOML / デフォルトフラグ PR（2026-06-10 目安）
