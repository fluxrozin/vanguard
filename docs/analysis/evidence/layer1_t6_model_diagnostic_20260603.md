# Layer1 t6 モデル診断 (Phase I1)

- generated_at: `2026-06-02T20:18:38.103454+00:00`
- approach: `layer1_t6_model_diagnostic` / `layer1_t6_model_diagnostic_v1`
- Phase H 参照: `artifacts/monitoring/standard_v31_t6_native_failure_analysis_20260603.json`

## I0 判定

D6_t6 再設計は保留。Layer1 t6 モデル再設計 (Phase I) を優先する。

## 1. legacy vs t6 モデル性能

| 指標     | G1→G2 Δ |
| -------- | ------: |
| AUC-ROC  | -0.0429 |
| PR-AUC   | -0.0543 |
| Log Loss |  0.0244 |
| Brier    |  0.0043 |

- pred_proba Δ (t6 - legacy): mean=-0.0003, median=0.0184, n=43767

## 2. 特徴量重要度 (t6 eval WF)

G1-short pred_proba は legacy WF 複数ソース結合。I1b (legacy_odds 同一窓 WF) が利用可能な場合は i1b_comparison を正本とする。

### I1b legacy_odds vs t6_odds (同一窓 WF)

- primary_hypothesis: `D_mixed_or_unclear`
- mean market importance share: legacy=10.0%, t6=9.6%, Δ=-0.0035
- 性能 Δ (t6-legacy): AUC=-0.0125, PR-AUC=-0.0132, LogLoss=0.0019
- **eval_2025H2**: market 系 importance シェア 9.6%
- **eval_2026H1**: market 系 importance シェア 9.6%

## 3. t6 odds スケール

- median t6 odds: 19.7000
- settlement/t6 median: 1.2695

## 4. calibration (WF predictions)

- **eval_2025H2**: ECE raw=0.0195 → calibrated=0.0229
- **eval_2026H1**: ECE raw=0.0176 → calibrated=0.0220

## 5. odds drift 回帰 (I4)

- log(settle) ~ log(t6): slope=1.2510, median_ratio=1.3018

## 6. オッズ帯別精度 (G2-full)

| 帯       |     n | win_rate | mean_pred |     gap |    AUC |
| -------- | ----: | -------: | --------: | ------: | -----: |
| 10〜20   |  9138 |     5.6% |    0.0531 |  0.0030 | 0.5420 |
| 20+      | 21747 |     1.3% |    0.0422 | -0.0296 | 0.6089 |
| 3.0〜5.0 |  3311 |    22.9% |    0.1636 |  0.0656 | 0.5213 |
| 5.0〜10  |  7707 |    12.1% |    0.0803 |  0.0402 | 0.5355 |
| 〜3.0    |  1864 |    38.4% |    0.3396 |  0.0440 | 0.5538 |

## I2 再設計候補 (抜粋)

- `log_odds_t6`: log1p(pre_race_odds_t6)
- `implied_prob_t6`: 1 / pre_race_odds_t6
- `popularity_t6`: pre_race_popularity_t6 (DB snapshot t6)
- `odds_rank_ratio_t6`: レース内 pre_race_odds_t6 percentile rank
- `field_relative_implied_prob_t6`: implied_prob_t6 / race_sum(implied_prob_t6)
- `t6_market_entropy`: レース内 implied_prob_t6 分布のエントロピー
- `t6_favorite_gap`: 2番人気 implied_prob / 1番人気 implied_prob
- `t6_top3_prob_share`: 上位3頭 implied_prob 合計 / 全頭合計

## 次ステップ

- **I1b**: 完了 — legacy_odds vs t6_odds 同一窓 WF 比較確定
- **I2**: build_t6_market_features を Layer1 feature pipeline に接続 (レース内相対優先)
- **I3**: Platt 以外含む calibration 候補を横並び比較
- **I4**: expected_settlement_odds を EV 診断候補として検証 (BT 禁止)
- **I5**: 再設計 Layer1 OOF 凍結後に 4 preset 再 BT

## 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種調整
- adoption / freeze / shadow run / 本番投入
