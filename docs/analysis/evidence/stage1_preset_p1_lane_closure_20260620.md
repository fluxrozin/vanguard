# P1 レーン完走 — 堅実 shadow · L4 参戦 · NAS 保護 — 2026-06-20

## 要点

- **この文書の目的**: PSY-V1-4 後の P1 3 件（堅実 shadow · L4 参戦 · NAS 保護）の完走記録である。
- **読者が取る判断**: **堅実候補は shadow で帯内** · **L4 hybrid は参戦 10% 超を別プリセットとして検証済み** · **NAS 同期は exclude スクリプトを正本とする**。
- **いま関係あること**:
  - 堅実(新規): **6.3% / 235%** — 参考帯 6〜8% · ROI 200% 超
  - L4 参戦候補: **11.7% / 92.3%** — 10% 超達成 · 標準 shadow と **Jaccard 0.44%**
  - NAS: `scripts/ops/rsync_dev_artifacts_to_nas.sh` — OOF / MILP キャッシュ除外

---

## 1. 堅実プリセット shadow 設計

| 項目             | 値                                        |
| ---------------- | ----------------------------------------- |
| 正本 remediation | `deploy_remediation_config.json` (FPA016) |
| psych            | v1                                        |
| Shadow BT run_id | `steady_preset_shadow_b2`                 |
| 購入率           | **6.31%** — 参考帯 6〜8% **in_band**      |
| 回収率           | **234.8%** — 目標 200% 超 **✅**          |
| n_bets           | 315                                       |
| 純利益           | +339,680 円                               |

**設計方針（③）**: 標準と同一券種身分（単勝・連系バランス）· **②** は FPA016 remediation 正本 · 利益最大・別券種とは独立。

**成果物**: `artifacts/monitoring/u4_triple_preset_shadow_bt_steady_preset_shadow_b2.json`

---

## 2. L4 hybrid — 参戦 10% 超（別プリセット検証）

| 項目      | 値                                                |
| --------- | ------------------------------------------------- |
| フレーム  | `gate7d_milp_combo_audit` · v3 OOF · PG-L4-7d #21 |
| 正本 JSON | `focus69_gate7d21_hybrid_combo_audit.json`        |
| 購入率    | **11.71%** — 参考帯 10〜14% **in_band**           |
| 回収率    | **92.3%** — ユーザー許容 ~150% の下限付近         |
| n_bets    | 597                                               |
| 10% 超    | **✅**                                            |

**解釈**: shadow + PG-8 では 10% 未達だったが、**L4 二段フレーム**なら参戦目標を満たす。回収はトレードオフで低下する。

---

## 3. 購入集合 Jaccard（独立性）

| 比較       | shadow 堅実 | L4 hybrid 標準 | Jaccard              |
| ---------- | ----------- | -------------- | -------------------- |
| 券種キー数 | 315         | 597            | **0.44%**            |
| 重複       | 4 点        | —              | overlap 1.3% / 0.67% |

**判定**: **独立性 OK**（Jaccard ≪ 0.5）— 4 プリセット案の「購入集合が被らない」条件を満たす。

---

## 4. NAS rsync 保護

**正本スクリプト**: `scripts/ops/rsync_dev_artifacts_to_nas.sh`

```bash
bash scripts/ops/rsync_dev_artifacts_to_nas.sh [NAS_DEST]
# 既定: /volume1/docker/vanguard/artifacts
```

**除外パターン**

| パターン                               | 理由                      |
| -------------------------------------- | ------------------------- |
| `baseline_phase_t/**/oof_*.csv`        | v2c / v3 監査 OOF 正本    |
| `baseline_phase_t/**/oof_deploy_*.csv` | deploy 再スコア・校正 CSV |
| `**/l4_milp_purchased_cache/**`        | MILP 購入行キャッシュ     |
| `**/_work_*/`                          | 一時 work ディレクトリ    |

**注意**: `rsync --delete` 使用時は必ず上記 exclude を付与すること（[PSY-V1-1](./stage1_psy_v1_1_baseline_comparison_20260619.md) §2.1 参照）。

---

## 5. Done 条件

| #   | 条件                                     | 判定     |
| --- | ---------------------------------------- | -------- |
| 1   | 堅実 shadow 設計（6〜8% 帯 · ROI 200%+） | ✅       |
| 2   | L4 hybrid 参戦 10% 超検証                | ✅ 11.7% |
| 3   | Jaccard 記録                             | ✅ 0.44% |
| 4   | NAS exclude スクリプト                   | ✅       |

**task**: `uv run task analysis:stage1-preset-p1-lane`

**JSON 正本**: `artifacts/monitoring/stage1_preset_p1_lane/stage1_preset_p1_lane_closure.json`

---

## 6. 次アクション

| 優先 | 内容                                                                                  |
| ---- | ------------------------------------------------------------------------------------- |
| P2   | PSY-V1-5 — 起票保留 — ✅ [PSY-V1-5](./stage1_psy_v1_5_level4_gate_review_20260620.md) |
| P2   | 堅実 · 参戦 UI/参考帯 — ✅ [P2 closure](./stage1_preset_p2_lane_closure_20260620.md)  |
| P2   | L4 参戦 trial manifest — ✅ `stage1_preset_trial_manifest.json`                       |

---

## 7. 更新履歴

| 日付       | 内容                                          |
| ---------- | --------------------------------------------- |
| 2026-06-20 | 初版 — P1 3 件完走 · Jaccard · NAS スクリプト |
