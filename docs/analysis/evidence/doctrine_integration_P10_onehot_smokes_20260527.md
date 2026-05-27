# Doctrine Integration P10 — one-hot 5 列 Layer1 スモーク — 2026-05-27

## 概要

Gate 2 #8 部分合議（案 B: **counts 3 列のみ Layer1**）に伴い、残り **5 one-hot 列**の Layer1 単独スモークを完走した。各 run は profitability_runner 短窓（2024-01〜2025-03）である。

## 実行

```bash
uv run task analysis:p10-prev-loss-trouble-smoke
uv run task analysis:p10-prev-loss-normal-smoke
uv run task analysis:p10-prev-loss-position-smoke
uv run task analysis:p10-prev-loss-track-bias-smoke
uv run task analysis:p10-prev-loss-condition-smoke
```

TOML: `configs/backtest/layer1_pure_P10_prev_loss_{trouble,normal,position,track_bias,condition}_only_20260527.toml`

## 結果サマリ

| 列         | run_dir suffix    | WF 5-fold 完了            | profitability decision     |
| ---------- | ----------------- | ------------------------- | -------------------------- |
| trouble    | `20260527-194623` | ✅ mean_logloss_cal≈0.236 | FAIL（採用ゲート・想定内） |
| normal     | `20260527-195443` | ✅                        | FAIL                       |
| position   | `20260527-200158` | ✅                        | FAIL                       |
| track_bias | `20260527-200914` | ✅                        | FAIL                       |
| condition  | `20260527-201644` | ✅                        | FAIL                       |

**解釈**: スモーク目的は **パイプライン・Layer1 57 特徴量配線の健全性** であり、`decision=FAIL` は ROI 採用ゲート未達として記録する。one-hot 6 列は Layer1 母艦から除外済（合議案 B）。

## checklist 連動

- P10 Layer1 採用: **counts のみ** — [counts-only 採用案](./doctrine_integration_P10_counts_only_layer1_adoption_20260527.md)
- 本バッチ: one-hot 単独の SHAP/ablation 証跡として Gate 2 層 B に追加

## 参照

- [gate2 P10 minutes](./doctrine_integration_gate2_p10_council_minutes_20260527.md)
- [short slot batch](./doctrine_integration_short_slot_batch_20260527.md)
