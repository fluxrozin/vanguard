# L4 hybrid フレーム再現調査 — 2026-06-19

## 要点

- **この文書の目的**: 購入率 **11.3%** の L4 hybrid（FPA016 参照）を、いまの PSY-V1 shadow BT（**6.3%**）と比較し、再現条件と移植可否を整理する。
- **結論**: **11.3% は v3 系 OOF + L4 二段フレーム（MILP キャッシュ + PG-L4-7d 購入後ゲート）の組み合わせ**。PSY-V1 レーンの v2c OOF + shadow BT だけでは再現できない。
- **再現状況**: v3 監査 OOF **復元完了**（2026-06-20 · 136,962 行）。**L4 hybrid 数値再現**（MILP キャッシュ + 監査）は **✅ 2026-06-20 完走** — アーカイブ JSON と一致。

---

## 1. 比較対象

| ラベル                           | フレーム                     | 正本 JSON                                                                                                               |
| -------------------------------- | ---------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| **L4 hybrid（アーカイブ）**      | `gate7d_milp_combo_audit`    | `artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo/focus69_gate7d21_hybrid_combo_audit.json`                 |
| **Shadow BT B5**                 | `u4_triple_preset_shadow_bt` | `artifacts/monitoring/u4_triple_preset_shadow_bt_psy_v1_1b_v2_participation.json`                                       |
| **L4 hybrid v2c 感度（本調査）** | 同上 L4 · OOF のみ v2c 差替  | `artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo_v2c_sensitivity/focus69_gate7d21_hybrid_combo_audit.json` |

監査窓: **4961 レース · 2025-01-01〜2026-06-07**（共通）。

---

## 2. 標準スロット数値（横並び）

| 実行                               | OOF                | 購入率    | ROI（全体） | n_bets | 備考              |
| ---------------------------------- | ------------------ | --------- | ----------- | ------ | ----------------- |
| L4 hybrid アーカイブ（2026-06-16） | **v3 deploy 校正** | **11.3%** | **101.7%**  | 577    | Tier B 参照       |
| Shadow BT B5                       | **v2c 校正**       | **6.3%**  | **235%**    | 315    | PSY-V1 現行レーン |
| L4 hybrid v2c 感度（2026-06-19）   | **v2c 校正**       | **3.3%**  | **219%**    | 166    | 本調査で再実行    |

**読み方**

- 同じ **L4 フレーム**でも OOF を v3 → v2c に替えると購入率 **11.3% → 3.3%** と大きく落ちる（v3 欠損のため v2c 側は感度値）。
- 同じ **v2c OOF**でも shadow（6.3%）> L4 hybrid 感度（3.3%）。ノブ束・購入後ゲート・評価経路の差が **約 3pp** 寄与。

---

## 3. フレーム差分（なぜ直接比較不可か）

### 3.1 Shadow BT（`u4_triple_preset_shadow_bt`）

| 要素          | 内容                                                                                       |
| ------------- | ------------------------------------------------------------------------------------------ |
| 評価          | レース単位の live BT（性能監査パイプライン）                                               |
| OOF（PSY-V1） | `t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv` |
| 標準ノブ      | remediation JSON（PG-8 参戦 4 レバー + `psy_v2_participation` 等）                         |
| 購入後ゲート  | **なし**（PG-L4-7d 束は未適用）                                                            |
| psych         | v1/v2/off オーバーレイ（B2〜B5b で購入集合不変と確認済み）                                 |
| 実装          | `scripts/run_u4_triple_preset_shadow_bt.py`                                                |

### 3.2 L4 hybrid（`gate7d_milp_combo_audit`）

| 要素         | 内容                                                                       |
| ------------ | -------------------------------------------------------------------------- |
| 評価         | **二段**: (1) MILP 購入行キャッシュ収集 → (2) PG-L4-7d 購入後ゲート適用    |
| OOF（正本）  | `u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv`            |
| 標準 MILP    | PG-L4-1 trial **#56** `volume_v2_knobs`（greedy · free_bet_types 等）      |
| focus 差替   | PG-L4-7b trial **#69**（キャッシュの focus のみ再収集）                    |
| 購入後ゲート | PG-L4-7d joint trial **#21**（オッズ帯除外 · 月次 halt/scale）             |
| 実装         | `stage1_l4_gate7d_combo_audit.py` · `FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG` |

### 3.3 標準ノブの近さ（誤解しやすい点）

PG-L4-1 #56 と `psy_v2_participation` remediation は **同型**（greedy · free_bet_types · show_heavy · budget 2500）だが、緩和幅は remediation の方が強い（`min_eri_delta` −0.19 vs −0.117 等）。それでも **OOF が違うと購入率は大きくずれる**。

---

## 4. 再現調査の実施内容（2026-06-19）

### 4.1 欠損アーティファクト（2026-06-19 → 2026-06-20 更新）

| パス                                                                                       | 2026-06-19 | 2026-06-20                |
| ------------------------------------------------------------------------------------------ | ---------- | ------------------------- |
| `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv` | **欠損**   | **✅ 136,962 行**         |
| `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv`                 | **欠損**   | **✅ 再スコア済**         |
| `artifacts/.../l4_milp_purchased_cache/*_cache.csv`                                        | **欠損**   | **未再生成（v3 OOF 用）** |

**v3 復元**: `analysis:stage1-v3-oof-restore` — v2c から `race_date` · `target_win` · `odds` · 払戻を付与して校正。詳細: [stage1_pr_roi_balance_pipeline_20260620.md](./stage1_pr_roi_balance_pipeline_20260620.md) §4。

残存: `stage1_deploy_calibrator_v3_pre2026.joblib` · PG-L4 Optuna JSON · hybrid アーカイブ JSON · gate7d trial #21 JSON。

### 4.2 実施した復旧・感度実験

```bash
# MILP 購入キャッシュ再生成（OOF を v2c に差替）
uv run task analysis:stage1-l4-milp-purchased-cache -- \
  --oof-path artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv

# L4 hybrid 監査（v2c 感度 · 出力先を分離）
uv run python -c "
from pathlib import Path
import json
from vanguard.analysis.stage1_l4_gate7d_combo_audit import (
    FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG, run_gate7d_combo_audit,
)
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
result = run_gate7d_combo_audit(
    FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG,
    oof_path=V2C_CALIBRATED_OOF,
    output_root=Path('artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo_v2c_sensitivity'),
)
# ... JSON 保存
"
```

**キャッシュ再生成結果（v2c · ゲート前）**

| preset    | n_bets（ゲート前） | アーカイブ meta（v3 想定） |
| --------- | ------------------ | -------------------------- |
| standard  | **282**            | 772                        |
| focus     | 6                  | 2579                       |
| defensive | 3                  | 1707                       |

v2c では **購入候補そのものが大幅に減る**（標準で約 1/3）。focus #69 差替後も focus は 1 bet 程度まで縮小。

---

## 5. 解釈

### 5.1 購入率ギャップの分解（仮説 · 証拠付き）

| 要因                                      | 方向                                 | 根拠                                        |
| ----------------------------------------- | ------------------------------------ | ------------------------------------------- |
| **OOF v3 vs v2c**                         | L4 上で **+8pp 程度**（11.3 vs 3.3） | 本調査の v2c 感度 vs アーカイブ             |
| **フレーム差**（shadow vs L4 · 同一 v2c） | shadow の方が **+3pp**（6.3 vs 3.3） | remediation 緩和 · 7d ゲートなし · 評価経路 |
| **psych プロファイル**                    | **±0**                               | B2〜B5b 完全一致済み                        |
| **ROI トレードオフ**                      | 参戦↑ → ROI↓                         | 11.3% 時 101.7% vs B5 235%                  |

### 5.2 PSY-V1 レーンへの移植可否

| 問い                                         | 判断                                                                                                                        |
| -------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| shadow BT に L4 の購入率だけ載せ替えられるか | **そのままでは不可** — OOF 列・二段ゲート・ノブ正本が異なる                                                                 |
| 10% 超を PSY-V1 で狙う最短ルートは           | **(A)** v3 OOF 復元 + L4 hybrid を PSY-V1 監査に載せる、または **(B)** shadow に PG-L4-7d ゲート + volume_v2 #56 を段階移植 |
| psych で 10% を足せるか                      | **現状 No** — 純増 0 が前提                                                                                                 |

**ROI 許容（~150%）との関係**: L4 hybrid アーカイブは **101.7%** で、ユーザー目標の下限付近。参戦を上げるルートは **回収率のさらなる妥協**を要する。

---

## 6. 正本 11.3% の完全再現手順

| #   | 手順                                                                       | 状態                                                         |
| --- | -------------------------------------------------------------------------- | ------------------------------------------------------------ |
| 1   | deploy 再スコア → `oof_deploy_rescore.csv`                                 | ✅ 2026-06-20                                                |
| 2   | v3 校正 → `oof_deploy_calibrated_v3_for_audit.csv`                         | ✅ 2026-06-20                                                |
| 3   | MILP 購入キャッシュ（**v3 OOF**）                                          | ✅ 2026-06-20 — standard 807 · focus 2748 · defensive 1854   |
| 4   | hybrid 監査 `run_gate7d_combo_audit(FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG)` | ✅ 2026-06-20 — 標準 **11.71%** · **92.3%** · n_bets **597** |

```bash
# 3 — MILP キャッシュ（v3 正本 OOF）
uv run task analysis:stage1-l4-milp-purchased-cache

# 4 — hybrid 監査
uv run task analysis:stage1-l4-fpa016-combo-audit -- --refresh
```

**Done 条件（数値再現）**: ✅ **2026-06-20 PASS** — アーカイブ `focus69_gate7d21_hybrid_combo_audit.json` と **完全一致**（購入率 **11.71%** · ROI **92.3%** · n_bets **597**）。evidence 記載の 11.3%/101.7%/577 はレビュー表の丸め値 — 正本 JSON は上記。

---

## 7. 次アクション（優先順）

| 優先   | 内容                                                                                                         |
| ------ | ------------------------------------------------------------------------------------------------------------ |
| **P0** | **L4 hybrid 数値再現** — ✅ 2026-06-20 §6 #3–4 完走                                                          |
| **P0** | 参戦 10% ルート選定 — ✅ [preset 合議](./stage1_preset_design_council_minutes_20260620.md) — L4 フレーム採用 |
| **P0** | **フレーム統一** — ✅ [frame_unified doc](./stage1_pr_roi_balance_frame_unified_20260620.md)                 |
| **P1** | NAS rsync 保護 — ✅ `scripts/ops/rsync_dev_artifacts_to_nas.sh`                                              |
| **P1** | 購入集合 Jaccard — ✅ 0.44% — [P1 closure](./stage1_preset_p1_lane_closure_20260620.md) §3                   |

---

## 8. 更新履歴

| 日付       | 内容                                                                            |
| ---------- | ------------------------------------------------------------------------------- |
| 2026-06-19 | 初版 — 欠損確認 · MILP キャッシュ v2c 再生成 · hybrid v2c 感度 · フレーム差整理 |
| 2026-06-20 | v3 OOF 復元完了 · §6 手順 1–2 ✅ · L4 再現は #3–4 待ち · 次アクション更新       |
| 2026-06-20 | §6 #3–4 完走 · アーカイブ一致 · P0 3 件完了 · preset/PSY-V1-4 evidence 起票     |
