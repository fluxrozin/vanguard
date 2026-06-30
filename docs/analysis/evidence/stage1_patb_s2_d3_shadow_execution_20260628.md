# PATB-S2-D3 Shadow 実行記録 — 2026-06-28

**再合議**: [stage1_patb_s2_d3_design_council_reopen_20260628.md](./stage1_patb_s2_d3_design_council_reopen_20260628.md)  
**前提**: [S2-D1/D2 実行](./stage1_patb_s2_shadow_execution_20260628.md) — 両方 **S2-R**  
**本番 TOML 自動反映**: **禁止**（継続）

## 要点

- **結論**: **S2-D3 も S2-R（rejected）** — 全窓 D1 実用基準未達
- **DEF-03-F**: gate 最良 ROI **346%** だが購入率 **0.6%** · n_bets **29**
- **DEF-03-G**: gate 最良 ROI **307%** だが購入率 **0.9%** · n_bets **44**
- **次**: PATB-S2 レーン **クローズ** — PATB-5 manifest/UI は **引き続き deferred**

---

## 1. 実行

| 項目      | 内容                                                                                                        |
| --------- | ----------------------------------------------------------------------------------------------------------- |
| コマンド  | `uv run task analysis:stage1-patb-s2-d3-shadow-execution`                                                   |
| 所要      | 約 **55 分**（F 完走）+ **33 分**（G 再実行）— manifest JSON 破損で F 完走後に一度停止、修復後 G のみ再実行 |
| 正本 JSON | [`s2_d3_shadow_summary.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d3/s2_d3_shadow_summary.json)    |
| 統合 JSON | [`patb_s2_shadow_execution.json`](../../artifacts/monitoring/stage1_patb_s2/patb_s2_shadow_execution.json)  |

---

## 2. DEF-03-F (`def_s5_greedy_tight`)

| 段階          | trials | 最良 ROI | 購入率 | n_bets | D1  | D2  |
| ------------- | -----: | -------: | -----: | -----: | --- | --- |
| Optuna 全窓   |     80 | **229%** |   2.0% |     97 | ❌  | ❌  |
| gate recovery |     80 | **346%** |   0.6% |     29 | ❌  | ❌  |

**診断**: ROI は高いが **購入が極端に少ない**。gate 適用後はさらに縮小。**S2-R 確定**。

**成果物**

- [`s2_d3_def-03-f_optuna.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d3/def-03-f/s2_d3_def-03-f_optuna.json)
- [`s2_d3_def-03-f_gate_recovery.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d3/def-03-f/s2_d3_def-03-f_gate_recovery.json)

---

## 3. DEF-03-G (`def_s1_ev_strict`)

| 段階          | trials | 最良 ROI | 購入率 | n_bets | D1  | D2  |
| ------------- | -----: | -------: | -----: | -----: | --- | --- |
| Optuna 全窓   |     80 | **255%** |   2.5% |    123 | ❌  | ❌  |
| gate recovery |     80 | **307%** |   0.9% |     44 | ❌  | ❌  |

**診断**: F より購入は多いが **10〜14% 帯に届かず**、gate 後は再び実用不可。**S2-R 確定**。

**成果物**

- [`s2_d3_def-03-g_optuna.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d3/def-03-g/s2_d3_def-03-g_optuna.json)
- [`s2_d3_def-03-g_gate_recovery.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d3/def-03-g/s2_d3_def-03-g_gate_recovery.json)

---

## 4. 合議判定（機械）

| 設計        | verdict                     | PATB-5   | 本番 manifest |
| ----------- | --------------------------- | -------- | ------------- |
| **S2-D3-F** | **s2_r_rejected_candidate** | **禁止** | **不変**      |
| **S2-D3-G** | **s2_r_rejected_candidate** | **禁止** | **不変**      |
| **S2 全体** | **レーンクローズ**          | deferred | **不変**      |

---

## 5. 再現

```bash
uv run task analysis:stage1-patb-s2-d3-shadow-execution
# G のみ
uv run task analysis:stage1-patb-s2-d3-shadow-execution -- --variant DEF-03-G
```

---

## 6. 更新履歴

| 日付       | 内容                                                 |
| ---------- | ---------------------------------------------------- |
| 2026-06-28 | 初版 — F/G 完走 · とも S2-R · PATB-S2 レーンクローズ |
