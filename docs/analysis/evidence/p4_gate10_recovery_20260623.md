# P4 gate10 — portfolio_trials 復元 + 監査再実行 — 2026-06-23

## 要点

- **欠落**: `artifacts/portfolio_opt/hard_20260528/portfolio_trials.csv`（Optuna DB のみ残存）
- **復元**: `optuna_study.db` から **50 trial** を CSV 再出力（最適化は再実行しない）
- **監査**: ローカルに週次 CSV がある **2026w24/w25** で gate10 select / audit を再実行

## 復元コマンド

```bash
uv run python -c "
from pathlib import Path
import optuna, pandas as pd
from vanguard.analysis.portfolio_optimizer import _rebuild_trial_rows
root = Path('artifacts/portfolio_opt/hard_20260528')
study = optuna.load_study(study_name='portfolio_opt_fixed_prediction', storage=f'sqlite:///{root}/optuna_study.db')
df = pd.DataFrame(_rebuild_trial_rows(study)).sort_values('score', ascending=False)
df.to_csv(root / 'portfolio_trials.csv', index=False)
"
```

出力: `portfolio_trials.csv` — **50 行**

## gate10 再実行（週次サブセット）

```bash
uv run task analysis:p4-opt-gate10-audit -- --replay-id 20260623 --trials 1,36 --weeks 2026w24,2026w25
uv run task analysis:p4-opt-gate10-select -- --replay-id 20260623 --top-k 5 --weeks 2026w24,2026w25
```

| 成果物       | パス                                                                                  |
| ------------ | ------------------------------------------------------------------------------------- |
| OPT-4 audit  | `artifacts/portfolio_sim_shadow/p4_opt4_20260623/p4_opt4_audit_20260623.json`         |
| OPT-2 select | `artifacts/portfolio_sim_shadow/p4_opt2_20260623/p4_opt2_gate10_select_20260623.json` |

## 結果（w24/w25 · 2 週）

| candidate    | gate10_pass | mean_roi | 備考                                            |
| ------------ | ----------- | -------- | ----------------------------------------------- |
| trial 36     | true        | 0.755    | OOF study best · replay_status FAIL（週次 KPI） |
| trial 1      | false       | 0.359    | 20260528 正本では PASS だった mid4 週           |
| firm_bounded | false       | 0.553    | 基準自身                                        |

**status**: `FAIL` · **prod_go**: `false` — **本番 TOML 置換なし**（2026-05-28 合議どおり Firm bounded 維持）

## 解釈

- CSV 欠落は **復旧済み**。gate10 CLI は再実行可能。
- w24/w25 のみでは 20260528 の mid4 週（w10–w13）と **窓が異なる** ため、数値は正本 [`doctrine_integration_P4_opt_gate10_20260528.md`](./doctrine_integration_P4_opt_gate10_20260528.md) と直接比較しない。
- **本番判断は変えない** — 層 B 監査・記録目的の再実行。

## 判定

P4 gate10 **blocked → 復旧完了**（ローカル週次サブセットで実行確認）。
