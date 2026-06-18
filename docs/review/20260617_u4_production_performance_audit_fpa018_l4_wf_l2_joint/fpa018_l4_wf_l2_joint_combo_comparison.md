# FPA018 — L4-WF-L2 joint Optuna 上位候補 combo 横並び

| 項目        | 内容                                                                                           |
| ----------- | ---------------------------------------------------------------------------------------------- |
| review_id   | `20260617_u4_production_performance_audit_fpa018_l4_wf_l2_joint`                               |
| Optuna 正本 | `artifacts/monitoring/stage1_l4_wf/oof_joint_optuna/stage1_l4_joint_milp_gate_v8d_optuna.json` |
| tier_s pass | **0**                                                                                          |

## variant 比較

| variant                 | Tier | tier_s | focus 2025 | focus overall |
| ----------------------- | ---- | ------ | ---------: | ------------: |
| fpa015_baseline         | —    | ❌     |      78.9% |         81.5% |
| focus69_gate7d21_hybrid | —    | ❌     |      89.9% |         80.2% |
| l2_optuna_trial_17      | C    | ❌     |     120.7% |        114.4% |
| l2_optuna_trial_46      | B    | ❌     |          — |             — |
| l2_optuna_trial_71      | C    | ❌     |     103.5% |        111.1% |

## 再現

```bash
uv run task analysis:stage1-l4-wf-l2-fpa-combo-audit
```

**本番 TOML 自動反映禁止**
