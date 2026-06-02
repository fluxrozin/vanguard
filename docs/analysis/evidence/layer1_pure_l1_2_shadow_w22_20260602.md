# L1-2: layer1_pure shadow（2026w22）— 2026-06-02

## 目的

`execution-backlog.md` **L1-2**: L1-1 Run `20260602-121724` の `stage1_*` を一時差替し、**2026w22** で c02 primary との shadow 比較・`prediction_source_divergence` 監査・Meta CSV 再生成を行う（**L1-3 本番差替は未実施**）。

## 状態

**✅ 完了**（DB 復旧後 `scripts/ops/l1_2_shadow_w22.sh` 一括完走 · exit 0 · ログ `logs/l1_2_shadow_w22_20260602_db_resume.log`）

## 実行サマリ

| Step | 内容                                                       | 成果物                                                                                                                            |
| ---- | ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 0–1  | c02 バックアップ · L1-1 `stage1_*` 差替                    | `artifacts/models_backup_c02_l1_2_20260602`                                                                                       |
| 1b   | w22 stage1 推論（train〜2026-05-24 · test 2026-05-25〜31） | `artifacts/backtest/layer1_pure_wf_l1_1_i2_w22_infer_20260602/20260602-130821/`                                                   |
| 2    | メタ CSV（base + w22 merge）                               | `artifacts/meta_dataset/layer1_l1_1_i2/l1_1_i2_meta_dataset_w22_merged_20260602.csv`                                              |
| 3    | Meta shadow Run                                            | `artifacts/meta_model/meta_model_layer1_pure_l1_1_i2_shadow_w22_20260602/20260602-133848/`                                        |
| 4–5  | 週次抽出 · portfolio audit                                 | `artifacts/monitoring/mvp_weekly/2026w22_predictions_meta_week_l1_1_i2.csv`（706 行）· `2026w22_l1_1_i2_metrics_by_bet_type.json` |
| 6    | 乖離監査（L1 載せ替え中 · 100 レース）                     | `artifacts/monitoring/prediction_source_divergence_20260602_l1_2_w22.json`                                                        |
| 7    | c02 `artifacts/models` 復元                                | `log_odds` / `implied_prob` 確認済み                                                                                              |
| 8    | primary 比較 JSON                                          | `artifacts/monitoring/mvp_weekly/shadow_comparison/2026w22_l1_1_i2_vs_primary.json`                                               |

## 主要指標（参考 · 週次窓）

| 鎖                | n_bets（週次シナリオ） | roi_proxy（週次） | 備考                                                |
| ----------------- | ---------------------- | ----------------- | --------------------------------------------------- |
| primary（c02）    | 2                      | 0.0               | `artifacts/monitoring/mvp_weekly/2026w22.json`      |
| shadow（l1_1_i2） | 1                      | 5.2               | `.../20260602-133848/run_meta.json` `best_scenario` |

サンプルが極小のため週次 ROI の優劣判定は行わない。L1-2 の完了条件は shadow 鎖の再現と監査記録である。

## 乖離監査（Step 6）

- `n_races_audited=100` · `realtime_failure_rate=0.0`
- `warnings`: `mean_l1_win_prob=0.6673 > 0.15` · `top_horse_match_rate=0.32 < 0.7`
- **解釈**: L1 stage1 載せ替え中のパイプライン CSV とリアルタイム経路の τ/特徴差による既知残差（`operations-guide.md` §5.2.2 · OTP-D3）。本番切替（L1-3）判断材料として記録のみ。

## 再実行

```bash
bash scripts/ops/l1_2_shadow_w22.sh 2>&1 | tee logs/l1_2_shadow_w22_$(date +%Y%m%d).log
```

## 関連

- L1-1: [`layer1_pure_wf_l1_1_20260602.md`](./layer1_pure_wf_l1_1_20260602.md)
- primary w22: [`p0a_w22_prep_20260601.md`](./p0a_w22_prep_20260601.md)
