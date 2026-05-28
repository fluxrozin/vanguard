# Doctrine Integration P4-OPT-2 / OPT-4 — gate10 連動選定・監査 — 2026-05-28

## 概要

P4 ポートフォリオ Optuna の **`study.best` と gate10 非連動**問題に対し、合議可決済みの P4-OPT-2 / OPT-4 を実装・層 B 実走した。

**本番 TOML 置換は禁止**（Layer B / 監査のみ）。Firm bounded 維持方針は変わらない。

## 実装

| 項目                   | パス                                                             |
| ---------------------- | ---------------------------------------------------------------- |
| コア                   | `src/vanguard/analysis/p4_gate10_tools.py`                       |
| CLI                    | `scripts/run_p4_opt_gate10.py`（`select` / `audit`）             |
| 既存 replay リファクタ | `scripts/run_p4_firm_shadow_replay.py` → 上記モジュール利用      |
| task                   | `analysis:p4-opt-gate10-select` / `analysis:p4-opt-gate10-audit` |

### P4-OPT-2（top-K → gate10 best）

```bash
uv run task analysis:p4-opt-gate10-select -- \
  --replay-id 20260528 \
  --top-k 5 \
  --trials-csv artifacts/portfolio_opt/hard_20260528/portfolio_trials.csv
```

| 項目             | 値                                                                                    |
| ---------------- | ------------------------------------------------------------------------------------- |
| soft 基準        | `firm_bounded_20260527/best_portfolio_config.toml`                                    |
| study best (OOF) | trial **36** · score **≈1.056**                                                       |
| gate10 best      | trial **47** · mean ROI **≈1.753**                                                    |
| divergence       | **true**（OOF #1 ≠ gate10 #1）                                                        |
| JSON             | `artifacts/portfolio_sim_shadow/p4_opt2_20260528/p4_opt2_gate10_select_20260528.json` |

top-5 内 gate10 PASS: trial 47, 41, 1（trial 36 / 46 は FAIL）。

### P4-OPT-4（trial 1 / 36 / Firm bounded 横並び）

```bash
uv run task analysis:p4-opt-gate10-audit -- \
  --replay-id 20260528 \
  --trials 1,36
```

| candidate             | OOF score | gate10       | mean ROI | worst DD |
| --------------------- | --------- | ------------ | -------- | -------- |
| trial 36 (study best) | 1.056     | **FAIL**     | 0.487    | -20900   |
| trial 1               | 0.389     | **PASS**     | 1.733    | -14900   |
| firm_bounded          | —         | — (基準自身) | 1.273    | -10099   |

JSON: `artifacts/portfolio_sim_shadow/p4_opt4_20260528/p4_opt4_audit_20260528.json`

## 含意

- OOF study best (36) と gate10 採用 best は **一致しない** — OPT-2 で機械的に分離可能であることを確認した。
- gate10 PASS 候補は Firm bounded 比で ROI 改善するが、**本番候補 TOML の置換根拠にはならない**（Hard 50t 正本・Firm bounded 維持合議は維持）。
- OPT-1 / OPT-3 完了 — [holdout interior evidence](./doctrine_integration_P4_opt_holdout_interior_20260528.md)

## 参照

- [portfolio opt methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)
- [P4 Hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md)
