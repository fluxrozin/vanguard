# L4-WF-4 — MILP キャッシュ + FPA 再監査

| 項目      | 内容                                                                     |
| --------- | ------------------------------------------------------------------------ |
| review_id | `20260617_stage1_l4_wf_shift_wf4`                                        |
| WP        | `L4-WF-4`                                                                |
| FPA       | `20260617_u4_production_performance_audit_fpa017_l4_wf_shift`            |
| 生成      | 2026-06-17T12:00:33.937097+00:00                                         |
| manifest  | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_shift_wf4_manifest.json` |

## 0. 結論

- 新 WF OOF 上で L4 MILP 購入キャッシュを再生成し、FPA015 型 3 系監査を実行する
- 採用判定は FPA015 baseline 対比 + Phase 0 2025 非劣化

## 1. FPA ゴール

- G-ROI: False
- G-YEAR: False
- Tier: —

## 2. L4-WF 採用判定

- pass: False

## 3. 主要パス

- audit_oof: `artifacts/monitoring/stage1_l4_wf/oof_deploy_calibrated_l4_wf_for_audit.csv`
- milp_cache: `artifacts/monitoring/stage1_l4_wf/l4_milp_purchased_cache`
- fpa_json: `artifacts/monitoring/stage1_l4_wf/fpa017_l4_wf_shift_audit.json`

## 4. 再現

```bash
uv run task analysis:stage1-l4-wf-shift-fpa-audit
```
