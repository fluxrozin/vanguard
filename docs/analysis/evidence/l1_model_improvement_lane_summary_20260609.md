# 基礎モデル改善レーン — 効果順サマリ — 2026-06-09

## 要点

- **この文書の目的**: 効果順で着手した L1 改善の結果と次手をまとめる。
- **読者が取る判断**: v2c 校正は維持。低確率帯の追加補正は **研究のみ**。
- **いま関係あること**: 次は **発走前オッズ軌道特徴** の Layer1 配線を検討する。

---

## 1. ① 低確率帯局所校正 (v2e) — 完走

正本: [`phase_t_t5_v2e_low_prob_calibration_ablation_20260609.md`](./phase_t_t5_v2e_low_prob_calibration_ablation_20260609.md)

| 判定        | 内容                                                                  |
| ----------- | --------------------------------------------------------------------- |
| **verdict** | **v2c_baseline_retained_v2e_fail**                                    |
| **校正**    | ECE 0.014 → 0.0105、低確率ビン gap 1.58pt → 0.53pt（popularity_band） |
| **順位**    | detection_score_raw **維持**（drift_guard との違い）                  |
| **馬券**    | 標準 ROI +41pp だが **保守 ROI -4.5pp** → 採用不可                    |

**教訓**: 帯別 Platt 全置換（drift_guard）と同様、強い校正は **保守プリセットを損ねる**。quantile_bin12 は保守 ROI 99.5%（+1.1pp）で標準は横ばい — **保守特化の別 ablation** 候補。

---

## 2. ② 発走前オッズ軌道 — 次手（未着手）

| 項目        | 状態                                                                          |
| ----------- | ----------------------------------------------------------------------------- |
| 実装        | `odds_trajectory_features.py`（drift_60_30, late_drift 等）                   |
| Layer1 配線 | **未完了** — OTP-E は研究レーン No-Go だが **特徴量としての ablation は可能** |
| 契約        | `layer1-decision-layer-spec` · 発走前のみ                                     |

---

## 3. ③ P5-1 多様アンサンブル — 再開不要

`future-work-track.md` §3.4 · T6-10 ペア脚 **FAIL** 済み。新特徴・新主モデルなしでの再実行は優先度低。

---

## 4. コマンド

```bash
uv run task analysis:run-phase-t-t5-v2e-low-prob-calibration-ablation
uv run python scripts/merge_phase_t_t5_v2e_bt_verdict.py
```
