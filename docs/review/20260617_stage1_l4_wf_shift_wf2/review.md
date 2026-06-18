# L4-WF-2 — OOF/deploy 再生成 · 70 列整合ゲート

| 項目      | 内容                                                                     |
| --------- | ------------------------------------------------------------------------ |
| review_id | `20260617_stage1_l4_wf_shift_wf2`                                        |
| WP        | `L4-WF-2`                                                                |
| 生成      | 2026-06-17T08:25:28.891273+00:00                                         |
| manifest  | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_shift_wf2_manifest.json` |

## 0. 結論

- WF OOF に **deploy 再スコア列** を付与し、70 列整合 + 0% 失敗ゲートを評価する
- 本番 `artifacts/models` は **触らない** — レーン models のみ使用

## 1. ゲート

| ゲート     | pass | 詳細               |
| ---------- | ---- | ------------------ |
| 70 列整合  | True | lane=70 · canon=70 |
| rescore 0% | True | 失敗行=0 / 68826   |
| **総合**   | True | —                  |

## 2. 主要パス

- oof_deploy_rescore: `artifacts/monitoring/stage1_l4_wf/oof_deploy_rescore_l4_wf.csv`
- failures: `artifacts/monitoring/stage1_l4_wf/rescore_failures_l4_wf.json`

## 3. 再現

```bash
uv run task analysis:stage1-l4-wf-shift-oof-deploy

# 途中再開
uv run task analysis:stage1-l4-wf-shift-oof-deploy

# ゲートのみ
uv run task analysis:stage1-l4-wf-shift-oof-deploy -- --skip-rescore
```
