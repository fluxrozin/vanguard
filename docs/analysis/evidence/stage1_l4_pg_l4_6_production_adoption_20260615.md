# Stage1 L4 PG-L4-6 — 本番 remediation 採用 — 2026-06-15

## 要点

- **合議可決** — FPA015 **Tier B** を本番 remediation 正本へ採用 · PG-6 Tier C shadow **置換**。
- **export 完走** — `deploy_remediation_config.json` · `stage1_l4_production_manifest.json` 更新済み。
- **portfolio TOML 自動反映禁止** — remediation + manifest のみ。

## 正本

| 種別         | パス                                                                                                                   |
| ------------ | ---------------------------------------------------------------------------------------------------------------------- |
| remediation  | `artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json`                                        |
| named export | `artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_l4_fpa015_tier_b.json`                       |
| manifest     | `artifacts/monitoring/stage1_deploy_remediation/stage1_l4_production_manifest.json`                                    |
| shadow 同期  | `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json`（L4 で上書き）               |
| 議事録       | [`stage1_l4_fpa015_production_council_minutes_20260615.md`](./stage1_l4_fpa015_production_council_minutes_20260615.md) |

## 再現

```bash
uv run task analysis:export-stage1-l4-production-config
```

## MILP · ゲート（manifest 正本）

| 枠       | MILP trial  | ゲート trial |
| -------- | ----------- | ------------ |
| 標準     | PG-L4-1 #56 | PG-L4-4 #4   |
| 利益最大 | PG-L4-2 #16 | PG-L4-4 #38  |
| 別券種   | PG-7 #17    | PG-L4-4 #49  |
