# Doctrine Integration P6 — Phase 2 Shadow filter（層 B）— 2026-05-27

## 概要

P6 Phase 2 (`race_type_filter_enabled=true`) の **層 B Shadow 評価** 証跡である。SKIP（障害・地方）レースを NO_BET にする filter の配線確認が目的である。

## 実行

Gate 2 リハーサルに包含: [gate2_rehearsal_20260527.md](./doctrine_integration_gate2_rehearsal_20260527.md)

## Shadow 設定

- TOML: `configs/portfolio/budget_profile_5000_180000_shadow_race_type_filter.toml`
- フラグ: `race_type_filter_enabled=true`, `race_type_skip_set={"SKIP"}`

## 中期4週結果

| 週  | prod n_bets | P6 n_bets | Δ   | race_type_skip 件数 | 判定 |
| --- | ----------- | --------- | --- | ------------------- | ---- |
| w10 | 62          | 62        | 0   | 0                   | PASS |
| w11 | 75          | 75        | 0   | 0                   | PASS |
| w12 | 91          | 91        | 0   | 0                   | PASS |
| w13 | 77          | 77        | 0   | 0                   | PASS |

**4週合計 n_bets**: 305（採用ゲート ≥150 を満たす）

## 判定

| 項目                                     | 状態                                     |
| ---------------------------------------- | ---------------------------------------- |
| filter 有効時に prod と同等以上の n_bets | PASS                                     |
| 4週合計 n_bets ≥ 150                     | PASS                                     |
| SKIP レース filter 効果                  | **未観測**（本レンジに SKIP レースなし） |
| `p6_mid4_shadow.pass`                    | **true**                                 |

## 所見

w06–w14 の週次予測 CSV は JRA 平地中心であり、`classify_race_type=SKIP` に該当するレースが含まれない。filter 配線自体は Merge GO 済み単体テストで担保されている。**SKIP 含有週**（障害開催週・地方データ）での forward 再評価が Gate 2 正式条件 §3.2.1 に必要である。

## 未了

- [ ] SKIP 含有週での skip 件数・採用ゲート再確認
- [ ] Prod GO（本番 filter 有効化）

## 正本 JSON

`artifacts/portfolio_sim_shadow/gate2_rehearsal_20260527/gate2_rehearsal_20260527.json` → `p6_mid4_shadow`
