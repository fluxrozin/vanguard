# Doctrine Integration P4 — Firm Shadow 層 B replay — 2026-05-27

## 概要

Gate 2 条件 #10（P4 Firm: Soft 比 ROI/DD）向けに **α=0.10 候補**と Soft baseline を w10–w13（層 B 中期4週）で portfolio-audit-only replay した。本番 `best_portfolio_config.toml` への置換は **禁止**（Gate 2 正式通過 + 層 A forward 待ち）。

## 実行コマンド

```bash
uv run python scripts/run_p4_firm_shadow_replay.py --replay-id 20260527
```

## 規律遵守

| 項目                   | 結果                                          |
| ---------------------- | --------------------------------------------- |
| `progress.json` 非更新 | ✅ `--no-sync-run-meta` + variant `p4_firm_*` |
| 本番週次 JSON 非上書き | ✅ variant サフィックス分離                   |
| Prod GO                | ✅ **禁止** (`prod_go: false`)                |

## 比較正本

| variant | パス                                                                      |
| ------- | ------------------------------------------------------------------------- |
| Soft    | `artifacts/portfolio_opt/soft_20260525/best_portfolio_config.toml`        |
| Firm    | `artifacts/portfolio_opt/firm_shadow_20260527/best_portfolio_config.toml` |

## 週次結果（w10–w13）

| 週  | Soft n_bets | Soft ROI | Soft maxDD | Firm n_bets | Firm ROI | Firm maxDD | Δ ROI | Δ maxDD |
| --- | ----------- | -------- | ---------- | ----------- | -------- | ---------- | ----- | ------- |
| w10 | 169         | 0.550    | -12291     | 169         | 0.550    | -12291     | 0     | 0       |
| w11 | 230         | 0.585    | -2634      | 230         | 0.585    | -2634      | 0     | 0       |
| w12 | 213         | 0.566    | -27965     | 213         | 0.566    | -27965     | 0     | 0       |
| w13 | 218         | 0.478    | -31485     | 218         | 0.478    | -31485     | 0     | 0       |

**4週合計**: n_bets=830（Soft=Firm 完全一致）

## Gate 2 #10 判定

| 指標               | Soft   | Firm   | 改善     |
| ------------------ | ------ | ------ | -------- |
| mean ROI (4週加重) | 0.545  | 0.545  | ❌       |
| worst maxDD        | -31485 | -31485 | ❌       |
| **gate10_pass**    | —      | —      | **未達** |

## 所見

- Firm 候補は Soft W0 重み + `doctrine_alpha=0.10` 固定であり、現行重みは **DOCTRINE_BOUNDS 内**のため `_doctrine_penalty ≈ 0`（[prep](doctrine_integration_P4_firm_shadow_prep_20260527.md) 通り）。
- 層 B replay でも Soft/Firm の portfolio 出力は **bit 一致**（ROI/DD/n_bets すべて同一）。
- Gate 2 #10 の「ROI 改善 or DD 改善」は **未達**。Firm 効果測定には **再 Optuna（α=0.10 固定探索）** または制約違反重みへの変更が必要である。

## 集計 JSON

`artifacts/portfolio_sim_shadow/p4_firm_shadow_20260527/p4_firm_shadow_20260527.json`

## 次アクション

- [ ] Firm 専用 Optuna run（探索空間 α=0.10 固定）で重み再探索
- [ ] Gate 2 正式判定は層 A forward 到達後
- [ ] Prod GO は Gate 2 通過 + 合議後

## 参照

- [Firm prep](doctrine_integration_P4_firm_shadow_prep_20260527.md)
- [Gate 2 formal prep](doctrine_integration_gate2_formal_prep_20260527.md) §3.2.1 #10
