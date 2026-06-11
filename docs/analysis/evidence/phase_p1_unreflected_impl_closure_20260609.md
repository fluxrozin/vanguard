# P1 — 未反映実装クローズ (AUD-6〜10 · 優先順完走)

- generated_at: `2026-06-11T06:43:51.364328+00:00`
- closure_status: **`COMPLETE`**
- backlog: [`execution-backlog.md`](../../guide/execution-backlog.md)

## 0. 要点

| 項目                             | 値                                           |
| -------------------------------- | -------------------------------------------- |
| **baseline (本番相当) 標準 ROI** | **121.2%**                                   |
| **優先順**                       | AUD-8 → AUD-7 → AUD-10 → AUD-6 → AUD-9       |
| **推奨開発 Shadow スタック**     | **combination** · `COMBO-87106` · Δ +101.3pp |
| **本番 TOML 変更**               | **なし**                                     |

## 1. 単体 BT (優先順)

|  順 | ID         | 機能               | BT          | 標準 ROI | Δ baseline | 開発採否             |
| --: | ---------- | ------------------ | ----------- | -------: | ---------: | -------------------- |
|   1 | **AUD-8**  | firm_bounded       | BT_COMPLETE |   162.2% |    +41.0pp | **DEV_ADOPT_SHADOW** |
|   2 | **AUD-7**  | zone_filter        | BT_COMPLETE |   152.1% |    +30.9pp | **DEV_ADOPT_SHADOW** |
|   3 | **AUD-10** | race_type_filter   | BT_COMPLETE |   152.1% |    +30.9pp | **DEV_ADOPT_SHADOW** |
|   4 | **AUD-6**  | quarter_kelly      | BT_COMPLETE |   134.5% |    +13.3pp | **DEV_ADOPT_SHADOW** |
|   5 | **AUD-9**  | decision_threshold | BT_COMPLETE |   107.5% |    -13.8pp | **REJECT**           |

## 2. 組み合わせ BT

| combo           | 内容                                                          | 含む AUD                    | 標準 ROI | Δ baseline | 開発採否             |
| --------------- | ------------------------------------------------------------- | --------------------------- | -------: | ---------: | -------------------- |
| **COMBO-87**    | firm_bounded + zone_filter                                    | AUD-8, AUD-7                |   162.2% |    +41.0pp | **DEV_ADOPT_SHADOW** |
| **COMBO-8710**  | firm_bounded + zone_filter + race_type_filter                 | AUD-8, AUD-7, AUD-10        |   162.2% |    +41.0pp | **DEV_ADOPT_SHADOW** |
| **COMBO-87106** | firm_bounded + zone_filter + race_type_filter + quarter_kelly | AUD-8, AUD-7, AUD-10, AUD-6 |   222.6% |   +101.3pp | **DEV_ADOPT_SHADOW** |

## 3. 推奨開発 Shadow スタック

- kind: **combination**
- id: `COMBO-87106`
- label / feature: firm_bounded + zone_filter + race_type_filter + quarter_kelly
- aud_ids: ['AUD-8', 'AUD-7', 'AUD-10', 'AUD-6']
- delta_vs_baseline_std_roi_pp: **+101.3pp**
- production_toml_change: **False**

## 4. 注意

- 実行順: AUD-8 → AUD-7 → AUD-10 → AUD-6 → AUD-9 → 組み合わせ 3 本。
- eval 窓 = Phase T promoted L1 (show/top3 v2c) · T6 materialize OOF。
- DEV_ADOPT_SHADOW = 開発用 Shadow TOML / 実験設定での継続検証可。本番 TOML 自動反映なし。
- AUD-9 (decision threshold>0) は eval 劣化のため REJECT 固定。
- Gate 合議 · 層 A forward PASS は本番昇格時のみ再評価。

JSON 正本: `artifacts/monitoring/phase_p1_unreflected_impl_closure_20260609.json`
