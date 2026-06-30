# PATB-S2 Shadow Optuna 実行記録 — 2026-06-28

**設計合議**: [stage1_patb_s2_design_council_minutes_20260627.md](./stage1_patb_s2_design_council_minutes_20260627.md)  
**起票**: [stage1_patb_s2_bet_type_layer3_redesign_entry_20260627.md](./stage1_patb_s2_bet_type_layer3_redesign_entry_20260627.md)  
**本番 TOML 自動反映**: **禁止**（継続）

## 要点

- **結論**: **S2-D1 · S2-D2 とも S2-R（rejected）** — 全窓 D1（ROI ≥100% · 購入率 10〜14%）未達
- **S2-D1**: decouple #49 は探索窓 ROI 130% だが全窓 **n_bets=1** — 実用不可
- **S2-D2**: `exacta_only` **87.6%** · `no_trio` **87.1%** — PATB-4 と同水準
- **次**: **S2-D3** 再合議（設計合議 §4 Q-S2-4）· manifest **不変**

---

## 1. 実行

| 項目      | 内容                                                                                                       |
| --------- | ---------------------------------------------------------------------------------------------------------- |
| コマンド  | `uv run task analysis:stage1-patb-s2-shadow-execution`                                                     |
| 所要      | 約 **2 時間**（D1 decouple 80 + ROI 80 + gate 80 · D2 gate 80×2）                                          |
| 正本 JSON | [`patb_s2_shadow_execution.json`](../../artifacts/monitoring/stage1_patb_s2/patb_s2_shadow_execution.json) |
| ログ      | [`patb_s2_shadow_execution.log`](../../artifacts/monitoring/stage1_patb_s2/patb_s2_shadow_execution.log)   |

---

## 2. S2-D1 — ソフト G-CORR + decouple 再探索

| 段階                 | trials | 最良    |   全窓 ROI |    購入率 | n_bets | 判定       |
| -------------------- | -----: | ------- | ---------: | --------: | -----: | ---------- |
| decouple             |     80 | **#49** | **130.0%** | **0.02%** |  **1** | D2 ❌      |
| ROI recovery（soft） |     80 | #65     |   164.6%\* |    2.6%\* |      — | 探索窓のみ |
| gate recovery        |     80 | #0      |     130.0% |     0.02% |      1 | D1/D2 ❌   |

\* 探索窓指標 — 全窓再評価で参戦帯未達

**診断**: ソフト G-CORR でも **全窓で買い目が崩壊**（PATB-3 ROI Optuna と同型の窓依存）。**S2-R 確定**。

**成果物**

- [`defensive_decouple_optuna.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d1/decouple/defensive_decouple_optuna.json)
- [`s2_d1_decouple_best_full_window.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d1/decouple/s2_d1_decouple_best_full_window.json)
- [`pg7_defensive_roi_recovery_optuna.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d1/roi_recovery/pg7_defensive_roi_recovery_optuna.json)
- [`s2_d1_gate_recovery.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d1/gate_recovery/s2_d1_gate_recovery.json)

---

## 3. S2-D2 — 券種プロファイル固定 + ゲート主軸

| job        | ③ 固定        | gate 最良 ROI | 購入率 | n_bets | D1  | D2  |
| ---------- | ------------- | ------------: | -----: | -----: | --- | --- |
| **S2-D2a** | `exacta_only` |     **87.6%** |  10.3% |    929 | ❌  | ✅  |
| **S2-D2b** | `no_trio`     |     **87.1%** |  10.3% |    931 | ❌  | ✅  |

ゲート seed: PATB-3 **#77** を enqueue。

**診断**: 券種身分変更だけでは **PATB-4 上限（~91%）を超えず**。**S2-R 確定**。

**成果物**

- [`s2_d2_exacta_only_gate_recovery.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d2/exacta_only/s2_d2_exacta_only_gate_recovery.json)
- [`s2_d2_no_trio_gate_recovery.json`](../../artifacts/monitoring/stage1_patb_s2/s2_d2/no_trio/s2_d2_no_trio_gate_recovery.json)

---

## 4. 合議判定（機械）

| 設計      | verdict                     | PATB-5   | 本番 manifest |
| --------- | --------------------------- | -------- | ------------- |
| **S2-D1** | **s2_r_rejected_candidate** | **禁止** | **不変**      |
| **S2-D2** | **s2_r_rejected_candidate** | **禁止** | **不変**      |
| **S2-D3** | **再合議待ち**              | —        | —             |

---

## 5. 再現

```bash
uv run task analysis:stage1-patb-s2-shadow-execution
# D1 のみ
uv run task analysis:stage1-patb-s2-shadow-execution -- --design d1
# D2 のみ
uv run task analysis:stage1-patb-s2-shadow-execution -- --design d2
```

---

## 6. 更新履歴

| 日付       | 内容                             |
| ---------- | -------------------------------- |
| 2026-06-28 | 初版 — S2-D1/D2 完走 · 両方 S2-R |
