# T67 整合メタデータセット再構築と第2段検証（2026-03-23）

## 目的

正本 `unified_opt_best_t67_fsd21.toml` の第1段 `predictions.csv` から Split Odds メタ CSV を再生成し、
本番と同一の執行オッズ帯（5〜43）・同一系の第2段設定で **ROI プロキシが改善するか**を確認する。

## コマンド（再現）

`docs/analysis/evidence/archive/t67-operational-readiness.md` の「実施済み（2026-03-23）」に同一。

## 結果サマリ

| ステップ              | 設定 / 成果物                                              | `best_roi_proxy_corrected` 目安 | n_bets | 備考                                                                                                  |
| --------------------- | ---------------------------------------------------------- | ------------------------------: | -----: | ----------------------------------------------------------------------------------------------------- |
| burdon HP 固定 runner | `meta_model_t67_fsd21_aligned_split_odds_burdon_lane.toml` |                           1.121 |    265 | ガードレール発火                                                                                      |
| 15 trial 最適化       | `meta_model_optimizer_t67_fsd21_aligned_burdon_lane`       |         1.226（optimizer 集計） |    154 | 当時 `phase2_unlock_min_bets=250` のため `phase2_unlock_ready` false（**2026-03-23 以降は正本 150**） |
| 最適化反映 runner     | `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`   |                           1.221 |    154 | ガードレール発火継続。再実行で `run_meta` の phase2 表示が更新される                                  |

## 結論

- **第1段 pred を T67 に揃える**ことで、第2段メタの ROI プロキシは **1.0 超へ改善**した。
- 週次主レーンへの切替は **ガードレール・週次 shadow・運用合議**後に実施する（phase2 の `n_bets` 閾値は `operations-guide.md` §7 を正本とする）。
