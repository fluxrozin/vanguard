# Doctrine Integration P14 — 実週次 PL EV replay — 2026-05-27

## 概要

合成ベンチ（[PL benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md)）に続き、**mvp_weekly w10–w13** の実 predictions 上で `independent` vs `plackett_luce` の trio/trifecta 平均 EV を比較した。

## 実行

```bash
uv run task analysis:p14-pl-weekly-ev-replay
```

正本: `artifacts/portfolio_sim_shadow/P14_pl_weekly_ev_20260527/p14_pl_weekly_ev_replay.json`

スクリプト: `scripts/run_p14_pl_weekly_ev_replay.py`

## 集計結果（4 週平均 delta = PL − independent）

| 指標              | 平均 delta | 判定         |
| ----------------- | ---------- | ------------ |
| trio_mean_ev      | **−0.191** | PL より低 EV |
| trifecta_mean_ev  | **−1.009** | PL より低 EV |
| pl_ev_improvement | **false**  | 改善なし     |

## 週別サマリ

| week    | n_races | trio Δ | trifecta Δ |
| ------- | ------- | ------ | ---------- |
| 2026w10 | 48      | −0.161 | −1.038     |
| 2026w11 | 72      | −0.210 | −0.987     |
| 2026w12 | 72      | −0.197 | −1.016     |
| 2026w13 | 72      | −0.197 | −0.995     |

## 解釈

- 実週次でも PL は **independent より保守的**（合成ベンチと同方向）
- Gate 4 §3.4.1「EV 改善」は **未達** — 本番 `joint_distribution_mode` は **`independent` 既定維持**（**案 A waiver 可決** — [minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md)）

## checklist 影響

- §3.4.1 P14 EV 改善: evidence **保存済** + **waiver 可決** — 本番 GO は PL 切替不可（independent 維持）
- §2 P14 本番 Shadow 着手判定: **保留**（変更なし）

## 参照

- [PL benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md)
- [P14 readiness](./doctrine_integration_P14_readiness_20260527.md)
- [gate4 formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)
