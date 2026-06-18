# L4-WF-3 — 枠別 isotonic A/B + Decision 配線

| 項目      | 内容                                                                     |
| --------- | ------------------------------------------------------------------------ |
| review_id | `20260617_stage1_l4_wf_shift_wf3`                                        |
| WP        | `L4-WF-3`                                                                |
| 生成      | 2026-06-17T11:54:20.113316+00:00                                         |
| manifest  | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_shift_wf3_manifest.json` |

## 0. 結論

- L4-WF-2 再スコア上で **3 系 isotonic A/B** を評価し、主系 focus の最良窓で校正 CSV を出力する
- **Decision v0_2** を購入キャッシュへマージし ROI 参考比較を行う

## 1. 校正選定 (focus)

- window: `train_pre2025`
- 2025 ECE: 3.2305050016685835
- 2025 EV1.25+ ROI %: 64.28447276940904

## 2. Decision 配線

- status: ok
- rows: 68826

## 3. 出口ゲート（参考）

- rescore 0%: True

## 4. 主要パス

- calibrated_oof: `artifacts/monitoring/stage1_l4_wf/oof_deploy_calibrated_l4_wf.csv`
- calibration_ab: `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_calibration_ab.json`

## 5. 再現

```bash
uv run task analysis:stage1-l4-wf-shift-calibration
```
