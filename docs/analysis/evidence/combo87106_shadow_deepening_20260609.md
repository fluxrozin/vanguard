# COMBO-87106 開発 Shadow 深掘り — U1 完走

- generated_at: `2026-06-09T14:48:00+09:00`
- u1_status: **`COMPLETE`**
- 親計画: [`v39_combo87106_shadow_deepening_plan.md`](../../history/plans/quarterly/v39_combo87106_shadow_deepening_plan.md)

## 要点

- **この文書の目的**: 有望な買い方設定（COMBO-87106）が偶然でないか、もう一段確かめた結果を記録する。
- **読者が取る判断**: **開発 Shadow で継続観察** — 回収率は高いが、購入回数が極端に少ない。本番設定への反映はしない。
- **いま関係あること**: U1 は完走済み。**U3 合議も 2026-06-09 完走**。v39 Q3 計画は **closed**。

---

## 1. U1-0 — 初回正本の突合

| 項目                         | パス                                                                                                               | 状態         |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------ | ------------ |
| 初回 closure JSON            | `artifacts/monitoring/phase_p1_unreflected_impl_closure_20260609.json`                                             | ✅ 一致      |
| 初回 closure evidence        | `docs/analysis/evidence/phase_p1_unreflected_impl_closure_20260609.md`                                             | ✅ 一致      |
| firm_bounded ポートフォリオ  | `artifacts/portfolio_opt/firm_bounded_20260527/best_portfolio_config.toml`                                         | ✅ 存在      |
| Shadow overlay（¼ Kelly 込） | `configs/portfolio/budget_profile_5000_180000_shadow_combo_firm_zone_race_kelly.toml`                              | ✅ 存在      |
| eval OOF（2023–24 窓）       | `artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2023_2024.csv` | ✅ 29,340 行 |
| eval OOF（2024–25 窓）       | `.../oof_predictions_eval_2024_2025.csv`                                                                           | ✅ 27,846 行 |

---

## 2. U1-1 — 再現 BT（pro_quint 入口）

| 指標                    | 初回（2026-06-09） |   今回再実行 |        差分 |
| ----------------------- | -----------------: | -----------: | ----------: |
| 標準 preset 回収率(ROI) |         **222.6%** |   **222.6%** | **−0.04pp** |
| baseline 比             |       **+101.3pp** | **+101.3pp** |      **≈0** |
| baseline 標準 ROI       |             121.2% |       121.2% |           — |

**判定: PASS** — ±5pp 以内で再現できた。

実行: `uv run task analysis:run-phase-p1-unreflected-impl-bt` → `uv run task analysis:run-phase-p1-unreflected-impl-closure --from-runs`

---

## 3. U1-2 — early / late 分割（eval 窓 2 本）

主判定は **pro_quint の窓別 ROI** とする。early = eval_2023_2024、late = eval_2024_2025。

| 設定               |  early ROI | early 購入数 |   late ROI | late 購入数 |
| ------------------ | ---------: | -----------: | ---------: | ----------: |
| **COMBO-87106**    | **141.1%** |           11 | **397.3%** |           5 |
| COMBO-8710（対照） |     110.1% |          197 |     219.5% |         178 |

**判定: PASS** — 両窓とも回収率 100% 以上。

### 参考 — p44 経路（portfolio_simulator 単体）

split-date = `2024-07-01`（eval 窓境界と一致）。購入回数は多いが、全体回収率（スリッページ 3% 込）は early **72.2%** · late **33.0%** と pro_quint 結果と乖離する。経路差として記録のみ。

---

## 4. U1-3 — 券種別 KPI（L2a · p44 経路）

正本: `artifacts/analysis/combo87106_l2a_kpi_20260609.md`

| 券種                     | early 購入数 | late 購入数 | early ROI | late ROI |
| ------------------------ | -----------: | ----------: | --------: | -------: |
| trifecta（三連単）       |          278 |         287 |    601.8% |   260.7% |
| frame_quinella（枠連）   |           72 |          83 |    123.3% |   136.6% |
| win（単勝）              |           11 |           2 |    125.9% |        — |
| quinella / exacta / trio |         少数 |        少数 |        0% |       0% |
| show / wide              |            0 |           0 |         — |        — |

**pro_quint 母数**: 標準 preset 合計 **16 件** — 採用ゲート下限（150 件）を **大きく下回る**。**WARN**。

---

## 5. U1-4 — ¼ Kelly 寄与（COMBO-8710 対照）

| 指標         | COMBO-87106 | COMBO-8710 |   Kelly 寄与 |
| ------------ | ----------: | ---------: | -----------: |
| 合算標準 ROI |      222.6% |     162.2% |  **+60.4pp** |
| early 窓     |      141.1% |     110.1% |  **+31.0pp** |
| late 窓      |      397.3% |     219.5% | **+177.8pp** |

¼ Kelly は回収率を押し上げるが、購入回数を **375 → 16** まで減らす副作用が大きい。

---

## 6. 総合判定（U3 合議向け推奨案）

| 項目            | 判定                                 |
| --------------- | ------------------------------------ |
| U1-1 再現       | **PASS**                             |
| U1-2 窓別安定   | **PASS**（pro_quint）                |
| U1-3 母数       | **WARN**（n_bets=16 ≪ 150）          |
| U1-4 Kelly 効果 | **PASS**（+60.4pp、副作用あり）      |
| **U1 総合**     | **継続観察（CONTINUE_OBSERVATION）** |
| 本番 TOML 変更  | **なし**                             |

**推奨**: 開発 Shadow TOML で継続。本番再開時に Gate 候補化を U3 で再議。母数不足（¼ Kelly + filter 叠加）の緩和案は別タスク。

---

## 7. 禁止事項遵守

- sealed holdout を fit/tuning に未使用 ✅
- 本番 `best_portfolio_config.toml` 無断変更なし ✅
- AUD-9 Decision threshold>0 未混入 ✅

JSON 正本: `artifacts/monitoring/combo87106_shadow_deepening_20260609.json`
