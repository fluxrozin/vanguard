# Phase N0: I5 合議 · Phase I クローズ · Phase N 分岐

- generated_at: `2026-06-03T09:51:04.149861+00:00`
- plan: `docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md`
- proceed_phase_n: `True`

## 1. Phase I クローズ

| 項目              | 値                  |
| ----------------- | ------------------- |
| status            | `closed_d6_gate_ng` |
| I5 D6 ROI         | 87.9%               |
| G2 D6 ROI         | 68.7%               |
| Δ D6 (pt)         | +19.1               |
| D6 gate           | **NG**              |
| proceed E5        | `False`             |
| Layer1 単独不十分 | `True`              |

> I5: D6 ROI ゲート未達。Layer1+calibration 再設計だけでは D6 回復に不足。本番採用・freeze 禁止継続。D6_t6 gate / EV 帯の再探索は Phase I 禁止事項のまま。

## 2. 残ギャップ (D6 ゲート)

| 指標             |    値 |    閾値 |
| ---------------- | ----: | ------: |
| D6 ROI 不足 (pt) |  12.1 | >= 100% |
| 窓別 min ROI     | 83.1% |  >= 90% |

## 3. 戦略層要因 (Phase N スコープ)

| 要因           | score | Phase I 対処 | Phase N                                        |
| -------------- | ----: | ------------ | ---------------------------------------------- |
| model          |   2.5 | ✅           | Phase I 完走 · 追加 Layer1 変更は N スコープ外 |
| bet_type       |   2.0 | —            | N2 basket overlay (L2 / P1 top3)               |
| odds_drift     |   2.0 | ✅           | I4 完走 · N2 overlay で間接評価                |
| selector       |   2.0 | —            | N1 funnel counterfactual                       |
| gate           |   1.5 | —            | N1 funnel counterfactual                       |
| ev_calibration |   1.0 | ✅           | I3/I3b 完走 · N1 funnel で EV 段逆転のみ       |

## 4. J3/K/L 入力 (N2 overlay 候補)

- L primary shadow: `L2_combined_conservative_shadow`
- J3.5 shadow candidates:
  - `P1_wide_core_topk:top3`
  - `P4_combined_conservative:wide_top3_quin_favfav_exacta_top1`

## 5. Phase N 工程

| ID  | 内容                              | 状態    |
| --- | --------------------------------- | ------- |
| N0  | I5 合議 · Phase I クローズ        | done    |
| N1  | D6 funnel counterfactual          | pending |
| N2  | I5 OOF + J3/K/L basket overlay BT | pending |
| N3  | 戦略層統合 4 preset 再 BT         | pending |
| N4  | D6 ゲート再判定 → E5 可否         | pending |

## 6. 合議判定

- verdict: Phase I 完走 · D6 ROI 87.9% (ゲートまで 12.1pt 不足)。Layer1+calibration 単独では不十分 - Phase N (戦略層 counterfactual) へ分岐。
- next_action: **N1: D6 funnel counterfactual を I5 凍結 OOF で実行**

### Phase N 解禁

- D6 funnel counterfactual (I5 凍結 OOF 入力 · オフライン)
- gate / selector 逆転 ROI 診断 (N1 · 閾値グリッド探索は 1 回限り診断)
- J3/K/L shadow basket overlay (L2 primary · P1 top3 比較)
- I5 + overlay の D6 preset 再 BT (N3)

### 禁止 (継続)

- 本番 TOML / portfolio 差替
- adoption / freeze / 本番 shadow run 本番化
- Phase M L2/L1/L3 slice 定義変更
- Layer1 確定オッズ学習行列への混入
- N4 PASS + 合議前の実購入ロジック変更
