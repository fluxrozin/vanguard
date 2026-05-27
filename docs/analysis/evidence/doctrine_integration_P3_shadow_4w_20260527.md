# Doctrine Integration P3 — Shadow 4 週（層 B）— 2026-05-27

## 概要

加速トラック A3 における P3 (`kl_filter_enabled=true`) の **層 B Shadow 4 週評価** 証跡である。中期 w10–w13 を正本とする。

## 実行

Gate 2 リハーサルに包含: [gate2_rehearsal_20260527.md](./doctrine_integration_gate2_rehearsal_20260527.md)

```bash
bash scripts/run_doctrine_gate2_rehearsal.sh 20260527 mid
# または gate2 JSON の p3_mid4_shadow 節を参照
```

## Shadow 設定

- TOML: `configs/portfolio/budget_profile_5000_180000_shadow_kl.toml`
- フラグ: `kl_filter_enabled=true`, `kl_theta_high=0.10`, `kl_gamma=2.0`

## 中期4週結果

| 週  | prod n_bets | P3 n_bets | Δ   | Cell C- (prod→P3) | 判定 |
| --- | ----------- | --------- | --- | ----------------- | ---- |
| w10 | 62          | 57        | −5  | 6→0               | PASS |
| w11 | 75          | 75        | 0   | 0                 | PASS |
| w12 | 91          | 84        | −7  | 7→0               | PASS |
| w13 | 77          | 75        | −2  | 3→0               | PASS |

**合計**: prod 305 → P3 291（−14 件、4.6% 減）

## 判定

| 項目                               | 状態     |
| ---------------------------------- | -------- |
| 4 週すべて replay 完走             | PASS     |
| P3 n_bets ≤ prod（過剰 skip なし） | PASS     |
| Cell C- 相当の skip が観測         | PASS     |
| `p3_mid4_shadow.pass`              | **true** |

## 未了

- [x] Prod GO（本番 `kl_filter_enabled=true`）— [prod go](./doctrine_integration_P3_prod_go_20260527.md)（2026-05-27 合議可決）
- [ ] Gate 2 正式: Cell A- 事後検証・Zone Brier/ECE — forward 監視（G2-P3-2/3 waiver）

## 正本 JSON

`artifacts/portfolio_sim_shadow/gate2_rehearsal_20260527/gate2_rehearsal_20260527.json` → `p3_mid4_shadow`
