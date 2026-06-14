# Stage1 deploy PG-5 — 封印窓 · DSR/PBSR — shadow pilot

- generated_at: `2026-06-14T23:38:48.956666+00:00`
- manifest: `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json`
- JSON 正本: `artifacts/monitoring/stage1_deploy_pg5_sealed_dsr_pbsr/stage1_deploy_pg5_sealed_dsr_pbsr.json`

## 要点

- **判定**: **PARTIAL** — 封印窓(U4)=❌ · DSR/PBSR=✅
- **Tier 昇格 eligible**: **False**
- **本番 TOML 変更**: **なし**

## 1. 封印窓 (U4: 2026-05-01〜2026-06-07)

| プリセット |  ROI% | 純利益(円) | 購入 | 判定 |
| ---------- | ----: | ---------: | ---: | ---- |
| 標準       | 74.84 |     -12730 |   61 | FAIL |
| 集中       | 78.12 |     -87300 |  170 | FAIL |
| 守備       | 35.22 |     -22350 |  120 | FAIL |

## 2. 診断窓 (2026 Q1 · Optuna 汚染あり)

| プリセット |   ROI% | 純利益(円) | 購入 | 判定 |
| ---------- | -----: | ---------: | ---: | ---- |
| 標準       |  71.46 |     -28570 |  130 | FAIL |
| 集中       |  88.90 |    -107550 |  399 | FAIL |
| 守備       | 110.52 |       8460 |  282 | PASS |

## 3. DSR / PBSR (lane 別 · eval 窓日次損益)

| プリセット | n_trials |   DSR |  PBSR | 警告 | 判定 |
| ---------- | -------: | ----: | ----: | ---- | ---- |
| 標準       |       80 | 0.000 | 0.000 | —    | PASS |
| 集中       |       50 | 0.000 | 0.000 | —    | PASS |
| 守備       |       50 | 0.000 | 0.000 | —    | PASS |

## 4. 再現

```bash
uv run task analysis:stage1-deploy-pg5-sealed-dsr-pbsr -- --manifest-path artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json
```
