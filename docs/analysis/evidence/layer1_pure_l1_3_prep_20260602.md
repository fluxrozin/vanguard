# L1-3 準備: layer1_pure 本番切替 — 2026-06-02

## 状態

**→ 切替完了**: [`layer1_pure_l1_3_cutover_20260602.md`](./layer1_pure_l1_3_cutover_20260602.md)（2026-06-02 合議可決）

| 前提                         | 状態                                                                                          |
| ---------------------------- | --------------------------------------------------------------------------------------------- |
| L1-1 I2 PASS                 | ✅ `20260602-121724`                                                                          |
| L1-2 w22 shadow              | ✅ [`layer1_pure_l1_2_shadow_w22_20260602.md`](./layer1_pure_l1_2_shadow_w22_20260602.md)     |
| L1-1 `stage1_*` 禁止列ガード | ✅ `violations=[]` · `artifacts/doctrine_integration/l1_3_stage1_feature_guard_20260602.json` |
| w23 P0-A / Doctrine W1       | ⏳ DB 0 行（プローブ `w1_ready=false`）                                                       |

## 合議可決後の作業順（開発ホスト）

1. **ガード再確認**: `bash scripts/ops/l1_3_production_cutover.sh`（dry-run）
2. **開発ホスト適用**: `CONFIRM_L1_3_CUTOVER=1 bash scripts/ops/l1_3_production_cutover.sh`
3. **P0 鎖 TOML 差替**（4 本 `test_end` + profitability c02→L1 · meta primary→L1 正本）— 新週到達後の P0-A と同セッション推奨
4. **NAS 同期 · API 再起動**: [`operations-guide.md`](../../guide/operations-guide.md) §5.1.3（[`p0a_w22_nas_models_sync_attempt_20260602.md`](./p0a_w22_nas_models_sync_attempt_20260602.md) と同手順 · L1 `stage1_*` + `meta_*`）
5. **証跡**: `results-history.md` §6 追記 · divergence JSON 1 件
6. **ロールバック**: `artifacts/models_backup_c02_l1_3_pre_cutover_20260602/` → `artifacts/models/`

## 正本パス（切替元）

| 用途                         | パス                                                                                                                  |
| ---------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| L1 stage1                    | `artifacts/backtest/layer1_pure_wf_l1_1_i2_20260602/20260602-121724/models/`                                          |
| L1 meta（暫定 · shadow Run） | `artifacts/meta_model/meta_model_layer1_pure_l1_1_i2_shadow_w22_20260602/20260602-133848/`                            |
| c02 ロールバック             | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260601-184216/models/` |
| L1 profitability TOML        | `configs/backtest/layer1_pure_wf_l1_1_i2_20260602.toml`                                                               |
| L1 meta shadow TOML          | `configs/backtest/meta_model_layer1_pure_l1_1_i2_shadow_w22_20260602.toml`                                            |

**注**: 本番 meta は shadow Run の流用ではなく、合議後に **L1 全期間メタ CSV** で `meta-model-run` を primary 名で再実行することを推奨する（`l1_1_i2_meta_dataset_w22_merged_20260602.csv` 等）。

## L1-2 乖離監査（切替判断の参考）

- `prediction_source_divergence_20260602_l1_2_w22.json`: `top_horse_match_rate=0.32` · warnings あり（τ 差の既知残差）
- 週次 ROI は primary/shadow ともベット極小 — **採否は合議・ゲート外指標で判断**

## 関連

- L1-2: [`layer1_pure_l1_2_shadow_w22_20260602.md`](./layer1_pure_l1_2_shadow_w22_20260602.md)
- spec: [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §2
