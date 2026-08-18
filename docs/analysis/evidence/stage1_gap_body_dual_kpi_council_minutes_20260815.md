# GAP-BODY-1 二重 KPI 合議議事録 — 2026-08-15

## 要点

- **決定**: 別案の推奨②（二重 KPI）で進む。第1候補は **容量上げ（obj_lgbm_cap）**。
- **合格条件**: 予測差 Go **かつ** 週次執行 ROI が本番に対して非劣。片方だけでは採用しない。
- **禁止維持**: 閾値緩和 · 温度本番ON · 本番 TOML/models 差替。

精査: [`stage1_gap_body_alt_levers_scrutiny_20260815.md`](stage1_gap_body_alt_levers_scrutiny_20260815.md)

---

## 1. 出席・形式

| 項目 | 内容                                       |
| ---- | ------------------------------------------ |
| 日時 | 2026-08-15                                 |
| 形式 | 運用者指示「推奨②で進めて」                |
| 前提 | C10 は差のみ合格 · ROI スイープ全 T 非適用 |

---

## 2. 議決

| ID              | 質問                                    | 議決        |
| --------------- | --------------------------------------- | ----------- |
| **Q-GAP-ALT-1** | 二重 KPI 1 本で進むか（close ではない） | ✅ **可決** |
| **Q-GAP-ALT-3** | 第1候補は obj_lgbm_cap か               | ✅ **可決** |
| **Q-GAP-ALT-2** | 閾値・温度本番禁止を維持するか          | ✅ **維持** |
| **GB-DKPI-0b**  | 影 analysis（予測再生成 + 監査）許可    | ✅ **許可** |

不合格ならレーン close を既定とする（追加の闇雲実験はしない）。

---

## 3. Done 条件（二重 KPI）

### 予測差（従来同型 · 216R · eval_lomo）

- gap P50 ≥ 0.08 **または** 通過≈0.10 ≥ 0.50
- gap=0 ≤ 0.02

### 執行 ROI（w30–w32 · 本番 portfolio TOML）

次のいずれか:

1. **厳格**: 3 週すべて影 ROI ≥ 本番 ROI
2. **緩和**: 合算 ROI ≥ 本番 **かつ** 週次悪化が 1 週以下

両方（差 + ROI）を満たして初めて **conditional_go**。片方のみは **no_go**。

---

## 4. 実行仕様

| 項目      | 値                                                                                   |
| --------- | ------------------------------------------------------------------------------------ |
| 影 models | `artifacts/monitoring/stage1_gap_body_objective_shadow_20260815/obj_lgbm_cap/models` |
| 予測      | 週次 CSV をベースに、影 models + eval_lomo で `pred_proba` を差し替え                |
| 監査      | `rerun-portfolio-audit-week` · `--no-sync-run-meta`                                  |
| 出力      | `artifacts/monitoring/stage1_gap_body_dual_kpi_lgbm_cap_20260815/`                   |

---

## 5. 実行結果（2026-08-15）

| 軸       | 結果                                        |
| -------- | ------------------------------------------- |
| 予測差   | no_go（P50≈0.080 手前 · 通過≈0.412）        |
| 執行 ROI | no_go（3 週すべて悪化 · 合算 ROI 大幅低下） |
| dual     | **no_go**                                   |

証拠: [`stage1_gap_body_dual_kpi_lgbm_cap_20260815.md`](stage1_gap_body_dual_kpi_lgbm_cap_20260815.md)  
クロージャ: [`stage1_gap_body_lane_closure_20260815.md`](stage1_gap_body_lane_closure_20260815.md)

---

## 6. 更新履歴

| 日付       | 内容                                   |
| ---------- | -------------------------------------- |
| 2026-08-15 | 初版（二重 KPI · lgbm_cap · 実行許可） |
| 2026-08-15 | 実行完了 · dual no_go · レーン close   |
