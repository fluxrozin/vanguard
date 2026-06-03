# Phase I: Layer1 t6 モデル再設計

## 前提 (Phase H 確定)

| 層 | 判定 |
| --- | --- |
| 主因 | Layer1 t6 モデル劣化 |
| 副因 | odds drift、券種構成 (ワイド偏重) |
| D6 gate/selector | いきなり触らない |
| D6_t6 再設計 | **保留** |

正本: `docs/analysis/evidence/standard_v31_t6_native_failure_analysis_20260603.md`

## 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種調整 (ワイド除外等)
- adoption / freeze / shadow run / 本番投入

## 工程

| ID | 内容 | 成果物 |
| --- | --- | --- |
| I0 | Phase H 前提で D6_t6 保留 | 本計画 |
| I1 | Layer1 診断 (legacy vs t6) | `docs/analysis/evidence/layer1_t6_model_diagnostic_20260603.md` |
| I2 | t6 market 特徴量再設計 | `src/vanguard/analysis/layer1_t6_market_features.py` |
| I3 | calibration 工程 | `src/vanguard/analysis/layer1_t6_calibration.py` |
| I4 | odds drift 補正分析 | `src/vanguard/analysis/layer1_t6_odds_drift.py` |
| I5 | 再設計 Layer1 OOF → 4 preset 再 BT | Phase I 完了後 |

## I1 診断観点

- legacy (G1-short OOF) vs t6 Layer1 (G2-full OOF) の pred_proba / calibration
- WF feature importance (t6 eval 窓)
- odds / popularity 系の寄与・分布
- 人気帯・オッズ帯別精度
- 窓別 TopK / NDCG 劣化

## I2 再設計候補特徴量

- `log_odds_t6`, `implied_prob_t6`, `popularity_t6`
- `odds_rank_ratio_t6`, `field_relative_implied_prob_t6`
- `t6_market_entropy`, `t6_favorite_gap`, `t6_top3_prob_share`
- `t6_odds_rank_vs_model_rank`, `ability_vs_market_t6`

## I3 calibration パイプライン (目標)

```text
raw pred_proba → race-wise calibration → odds-band calibration → EV calibration → strategy BT
```

## I4 odds drift

- settlement/t6 中央値 1.27 (Phase H)
- t6 → settlement 回帰・帯 migration 補正の可否を分析
