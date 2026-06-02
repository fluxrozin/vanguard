# L1-3: layer1_pure 本番切替 — 2026-06-02

## 合議

**可決** — 開発ホスト `artifacts/models` を L1-1 I2 鎖へ切替し、本番 Meta を L1 全期間+w22 merge CSV で再学習した。

## 状態

**✅ 開発ホスト完了** · **✅ NAS 反映完了** · **✅ API 再起動 + 予測スモーク**（2026-06-02 · 運用者実施 · §5.1.3 項 4–5）

## 実施内容

| 順  | 内容                             | 成果物                                                                          |
| --- | -------------------------------- | ------------------------------------------------------------------------------- |
| 1   | c02 バックアップ                 | `artifacts/models_backup_c02_l1_3_pre_cutover_20260602/`                        |
| 2   | L1-1 `stage1_*` 配置             | `layer1_pure_wf_l1_1_i2_20260602/20260602-121724/models/` → `artifacts/models/` |
| 3   | 本番 Meta 再学習                 | `meta_model_layer1_pure_l1_1_i2_production_20260602/20260602-135829/`           |
| 4   | Meta live 書出                   | `artifacts/models/meta_model.joblib` 他（`persist_meta_deployment_artifacts`）  |
| 5   | c02 残存 stage1 補助ファイル削除 | `stage1_ranker` · `ranking_aux` · cat/xgb（L1 正本に無いため）                  |
| 6   | 乖離監査                         | `prediction_source_divergence_20260602_l1_3_production.json`（`warnings=[]`）   |

## 検証

| 項目                        | 結果                                                                        |
| --------------------------- | --------------------------------------------------------------------------- |
| 禁止列ガード                | `violations=[]` · `log_odds` なし（59 列）                                  |
| `meta_deployment_meta.json` | `run_name=meta_model_layer1_pure_l1_1_i2_production_20260602`               |
| ログ                        | `logs/l1_3_cutover_20260602.log` · `logs/l1_3_meta_production_20260602.log` |

## ロールバック

```bash
cp -a artifacts/models_backup_c02_l1_3_pre_cutover_20260602/. artifacts/models/
# 続けて NAS 同期 · API 再起動（§5.1.3）
```

## 本番反映（NAS）

| 項目                           | 状態                                    |
| ------------------------------ | --------------------------------------- |
| L1 `stage1_*` + `meta_*` rsync | ✅ **完了**（運用者 · 2026-06-02）      |
| `docker compose restart api`   | ✅ **完了**（2026-06-02 · §5.1.3 項 4） |
| 予測 1 件スモーク              | ✅ **完了**（2026-06-02 · §5.1.3 項 5） |

手順正本: [`operations-guide.md`](../../guide/operations-guide.md) §5.1.3 · c02 同期先例: [`p0a_w22_nas_models_sync_attempt_20260602.md`](./p0a_w22_nas_models_sync_attempt_20260602.md)

## 未実施（別トリガ）

- **P0 TOML 鎖の primary 差替**（c02 profitability / `meta_model_t67_*` → L1 TOML）— 次の **w23 到達後 P0-A** と同セッションで実施推奨
- **w23 P0-A** — DB 0 行のため未着手

## 関連

- 準備: [`layer1_pure_l1_3_prep_20260602.md`](./layer1_pure_l1_3_prep_20260602.md)
- L1-2: [`layer1_pure_l1_2_shadow_w22_20260602.md`](./layer1_pure_l1_2_shadow_w22_20260602.md)
- L1-1: [`layer1_pure_wf_l1_1_20260602.md`](./layer1_pure_wf_l1_1_20260602.md)
