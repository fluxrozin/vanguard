# PSY-V1-1 — ベースライン横並び比較 — 2026-06-19

## 要点

- **この文書の目的**: 標準(堅実) **psych_v1** を、同じ監査窓で他ベースラインと横並び比較する。
- **読者が取る判断**: remediation **あり**で標準が動くか。psych の純増分は B3 で確定済み（**差なし**）。
- **いま関係あること**:
  - **B1〜B5b 完走** — 標準スロットは **B2以降すべて同一**（6.3% / 235%）
  - **PR-ROI パイプライン完走**（108 グリッド → 2 結果 · Optuna success 0 · Shadow BT も B5 同一）— [別 doc](./stage1_pr_roi_balance_pipeline_20260620.md)
  - **参戦 10% 超は未達** — preset 設計 plan 起票済み

---

## 1. 監査条件

| 項目           | 内容                                                 |
| -------------- | ---------------------------------------------------- |
| レーン         | PSY-V1 — 標準 psych_v1 採用                          |
| WP             | PSY-V1-1                                             |
| 監査窓         | 4961 レース · 2025-01-01〜2026-06-07                 |
| BT フレーム    | `u4_triple_preset_shadow_bt` · budget 3000 JPY       |
| 母 TOML        | `artifacts/portfolio_opt/best_portfolio_config.toml` |
| 本番 TOML 反映 | **禁止**                                             |

---

## 2. PSY-V1-1 比較表（標準スロット）

### 2.1 同一フレーム（u4_triple_preset_shadow_bt）

| ID  | ラベル                      | psych | remediation              | 状態     | 標準 ROI | 購入率 | n_bets | 的中率 | 最大DD | 最大連敗 |
| --- | --------------------------- | ----- | ------------------------ | -------- | -------- | ------ | ------ | ------ | ------ | -------- |
| B1  | psych_v1 · remediation なし | v1    | なし                     | **完走** | **0%**   | 0.02%  | 2      | 0%     | 0%     | 2        |
| B2  | psych_v1 · remediation あり | v1    | FPA016 正本              | **完走** | **235%** | 6.3%   | 315    | 17.1%  | −28.0% | 32       |
| B3  | FPA016 · psych なし         | off   | FPA016 正本              | **完走** | **235%** | 6.3%   | 315    | 17.1%  | −28.0% | 32       |
| B4  | deploy pilot · psych なし   | off   | PG-9 #7                  | **完走** | **235%** | 6.3%   | 315    | 17.1%  | −28.0% | 32       |
| B5  | psych v2 · 参戦 remediation | v2    | psy_v2_participation     | **完走** | **235%** | 6.3%   | 315    | 17.1%  | −28.0% | 32       |
| B5b | psych v2 · 強緩和           | v2    | psy_v2_participation_b5b | **完走** | **235%** | 6.3%   | 315    | 17.1%  | −28.0% | 32       |

**解釈（2026-06-19）**: B2〜B5b の標準スロットが **完全一致**（315 点 · +339,680 円）。`u4_triple_preset_shadow_bt` + PG-8 参戦 4 レバーでは psych ON/OFF · 緩和強度を変えても購入集合が動かない。

**成果物**

| ID  | run_id                           | JSON                                                                                  |
| --- | -------------------------------- | ------------------------------------------------------------------------------------- |
| B1  | `psych_v1_20260618`              | `artifacts/monitoring/u4_triple_preset_shadow_bt_psych_v1_20260618.json`              |
| B2  | `psych_v1_remediation_20260618`  | `artifacts/monitoring/u4_triple_preset_shadow_bt_psych_v1_remediation_20260618.json`  |
| B3  | `psy_v1_1_b3_fpa016`             | `artifacts/monitoring/u4_triple_preset_shadow_bt_psy_v1_1_b3_fpa016.json`             |
| B4  | `psy_v1_1_b4_deploy_pilot`       | `artifacts/monitoring/u4_triple_preset_shadow_bt_psy_v1_1_b4_deploy_pilot.json`       |
| B5  | `psy_v1_1b_v2_participation`     | `artifacts/monitoring/u4_triple_preset_shadow_bt_psy_v1_1b_v2_participation.json`     |
| B5b | `psy_v1_1b_v2_participation_b5b` | `artifacts/monitoring/u4_triple_preset_shadow_bt_psy_v1_1b_v2_participation_b5b.json` |

**OOF 復元（2026-06-19）**: NAS 上も空のため DB 再学習 → v2c 延伸。正本 `t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv`（4961R 窓）。

**NAS rsync 注意**: `rsync --delete` で OOF / MILP キャッシュが消える。**正本**: `scripts/ops/rsync_dev_artifacts_to_nas.sh`（`--exclude` 付き）

### 2.2 参考横並び（別フレーム · 直接比較不可）

| 参照                | フレーム           | 標準 ROI（全体） | 2025   | 2026 YTD | 購入率 | 根拠                                                                                                         |
| ------------------- | ------------------ | ---------------- | ------ | -------- | ------ | ------------------------------------------------------------------------------------------------------------ |
| FPA016 ハイブリッド | L4 combo audit     | 101.7%           | 105.2% | 97.1%    | 11.3%  | `artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo/focus69_gate7d21_hybrid_combo_audit.json`      |
| deploy pilot #7     | FPA014 shadow 観測 | 101.9%           | 104.1% | 98.2%    | 12.9%  | `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_observation_20260615_round3.json` |

---

## 3. B2 深掘り（PSY-V1-2 先行 · 標準のみ）

B2（psych_v1 + remediation）の年次・封印窓スライス。

| スライス            | ROI  | 純利益（円） | 備考                         |
| ------------------- | ---- | ------------ | ---------------------------- |
| 全体                | 235% | 339,680      | n_bets=315                   |
| 2025 通年           | 222% | 233,720      | 月次合算                     |
| 2026 YTD            | 278% | 105,960      | 2026-01〜06-07               |
| 封印窓（2026-05〜） | 810% | 51,100       | **母数小** · PG-5 封印窓近似 |

**連敗・リスク（B2 標準）**

| 指標                  | 値    | 意味                                    |
| --------------------- | ----- | --------------------------------------- |
| max_losing_streak     | 32 点 | 連続不的中が長い — 心理耐性の検討が必要 |
| max_drawdown          | −28%  | ピーク比の下落幅                        |
| monthly_positive_rate | 72%   | 月の 7 割超がプラス                     |

**他枠（B2 · 変更なし · 参考）**

| 枠       | ROI | 購入率 | n_bets |
| -------- | --- | ------ | ------ |
| 利益最大 | 68% | 0.1%   | 6      |
| 守備     | —   | —      | —      |

利益最大・守備は **本レーンでは変更しない**（FPA016 維持）。

---

## 4. 解釈

1. **psych_v1 単体では参戦しない** — B1 は購入率 0.02%（2 点のみ）。**deploy remediation が前提**。
2. **remediation で標準が動く** — B2 は ROI 235% · 購入率 6.3%。B1 との差は remediation 効果が主因。
3. **psych_v1 の純増分は 0** — B3（psych off）= B2。**PSY-V1-4 で psych 単体採用理由は弱い**。
4. **B5/B5b 参戦チューニングは未達** — min_eri −0.25 · ev_relief 0.28 でも購入集合不変。
5. **Tier B 参照（11.3%）は別フレーム** — L4 combo audit。10% 超は別ルートが必要。

---

## 5. PSY-V1-3 / PSY-V1-4 暫定（B3 完走後）

| 項目       | 暫定                                                            |
| ---------- | --------------------------------------------------------------- |
| 3 枠方針   | **標準のみ** psych_v1 検討 · 利益最大・別券種は FPA016 維持     |
| psych 純増 | **なし**（B2=B3）— 採用理由は remediation 前提の運用整理に寄る  |
| 参戦 10%   | **PSY-V1-1b 未達** — 次は PG-8 再探索 or L4 hybrid フレーム参照 |
| 採用判定   | **保留** — 参戦目標と psych 価値の再定義後に PSY-V1-4           |
| 暫定リスク | 連敗 32 · 封印窓母数小 · remediation 依存                       |

---

## 6. コード変更（B3/B4/B5 実行準備）

| 変更                              | パス                                                                                                                                  |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `--no-standard-psych-v1` CLI 追加 | `scripts/run_u4_triple_preset_shadow_bt.py`                                                                                           |
| `--psych-profile {v1,v2,off}`     | 同上 · v2=参戦重視（PSY-V1-1b）                                                                                                       |
| `--standard-force-milp`           | 同上 · MILP/greedy 比較用                                                                                                             |
| `standard_force_milp` 配線        | `u4_production_lineup_audit.py` · `standard_spec_with_participation`（既定 greedy）                                                   |
| `standard_psych_profile` 引数配線 | `u4_production_lineup_audit.py` · `stage1_deploy_preset_participation_alignment.py` · `performance_dashboard_preset_backtest_milp.py` |
| psych v2 オーバーレイ             | `src/vanguard/services/tactic_profile.py` — `standard_psych_v2_participation_overrides`                                               |
| 参戦 remediation JSON             | `artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json`                                  |
| unit test                         | `tests/unit/analysis/test_performance_dashboard_preset_backtest_milp.py` · `tests/unit/services/test_tactic_profile.py`               |

---

## 7. PSY-V1-1b — 参戦率 10% 超チューニング（2026-06-19 起票）

**ユーザー目標**: 購入率 **>10%** · 回収率 **~150% まで許容**（現 B2: 6.3% / 235%）。

### 7.1 ボトルネック（B5 完走後に更新）

| 要因                               | 当初想定          | 実測                                                  |
| ---------------------------------- | ----------------- | ----------------------------------------------------- |
| psych `gate_min`                   | v1=2 が効いている | remediation が **gate=1 で上書き** — psych 差は出ない |
| PG-8 `min_eri_delta` / `ev_relief` | 緩和で参戦増      | B2=B5b — **購入集合不変**                             |
| psych ON/OFF                       | B2 vs B3 で差     | **完全一致** — 選抜に未寄与                           |

参照: FPA016 ハイブリッドは **購入率 11.3%**（**L4 combo audit · 別フレーム**）。再現調査: [stage1_l4_hybrid_reproduction_investigation_20260619.md](./stage1_l4_hybrid_reproduction_investigation_20260619.md) — v3 OOF 欠損のため数値再現は未完了 · v2c 感度では **3.3%**。

### 7.2 psych v2（参戦重視 · shadow のみ · 本番未適用）

正本: `src/vanguard/services/tactic_profile.py` — `standard_psych_v2_participation_overrides`

| パラメータ                | v1 (B2)        | v2 (参戦)     | 意図                         |
| ------------------------- | -------------- | ------------- | ---------------------------- |
| `or_hit_weight`           | 0.20           | **0.10**      | 的中限界を緩めて点数を増やす |
| `ticket_count_weight`     | 0.12           | **0.22**      | greedy 目的で多点化を優先    |
| `gate_min_ticket_count`   | max(·,2)=**2** | **1**（固定） | 1 点ゲート通過を許可         |
| `max_tickets_total` floor | 8              | **10**        | レースあたり上限を引き上げ   |

### 7.3 remediation 緩和（PSY-V1-1b 専用 JSON）

正本: `artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json`

| レバー                  | FPA016 正本 | v2 参戦   |
| ----------------------- | ----------- | --------- |
| `min_eri_delta`         | −0.117      | **−0.19** |
| `ev_threshold_relief`   | 0.12        | **0.20**  |
| `gate_min_ticket_count` | 1           | 1（維持） |

### 7.4 BT コマンド（OOF 復元後）

```bash
# B5 — psych v2 + 参戦 remediation（PSY-V1-1b 主判定）
uv run python scripts/run_u4_triple_preset_shadow_bt.py \
  --run-id psy_v1_1b_v2_participation \
  --psych-profile v2 \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json
```

**Done 条件（PSY-V1-1b）**: **未達**（B5/B5b とも購入率 6.3% · ROI 235%）。

---

## 8. 参戦×回収探索パイプライン（2026-06-20 追記）

**正本 evidence**: [stage1_pr_roi_balance_pipeline_20260620.md](./stage1_pr_roi_balance_pipeline_20260620.md)

| 段階 | 内容                                             | 標準スロット結果                                                   |
| ---- | ------------------------------------------------ | ------------------------------------------------------------------ |
| 1    | v2c 108 通りグリッド（PG-8 4 レバー + selector） | **2 結果のみ** — 6.3%/235% または 0.04%                            |
| —    | v3 OOF 復元                                      | ✅ 136,962 行                                                      |
| 2    | v3 volume_v2 Optuna 40 試行                      | success **0** · 監査窓 best utility = trial **#3**（1.45% / 200%） |
| 3    | grid / Optuna 選定 → Shadow BT                   | **B5 と完全一致**（315 · 235% · +339,680 円）                      |

**追加 run_id**

| run_id                       | JSON                                                                              |
| ---------------------------- | --------------------------------------------------------------------------------- |
| `pr_roi_balance_grid_pick`   | `artifacts/monitoring/u4_triple_preset_shadow_bt_pr_roi_balance_grid_pick.json`   |
| `pr_roi_balance_optuna_pick` | `artifacts/monitoring/u4_triple_preset_shadow_bt_pr_roi_balance_optuna_pick.json` |

**解釈**: v2c shadow 上では PG-8 拡張探索 **飽和**。v3 Optuna は監査窓では参戦を動かすが、Shadow BT 契約では **volume_v2 / OOF 差が効かず B5 同一**。

---

## 9. プリセット設計 · モデル vs BT（2026-06-20 起票）

**設計 plan**: [stage1_preset_design_and_execution_layers_20260620.md](../plans/stage1_preset_design_and_execution_layers_20260620.md)

| 論点                           | 結論                                                                         |
| ------------------------------ | ---------------------------------------------------------------------------- |
| 券種（単勝・連系バランス等）   | プリセット **身分として固定（③）** — 標準内 Optuna 禁止                      |
| 参戦 · 回収 · 点数             | **帯内探索（②）** — ERI/EV · gate · psych 参戦ノブ                           |
| モデル AUC ~0.75 · BT 伸び悩み | **校正(ECE) · ゲート · 券種 · フレーム** がボトルネック — モデル単体ではない |
| 4 プリセット案                 | 標準 / 堅実 / 利益最大 / 別券種 — ③ で独立 · ② で帯調整                      |

---

## 10. 次アクション

| 優先 | 内容                                                                                                                               |
| ---- | ---------------------------------------------------------------------------------------------------------------------------------- |
| P0   | **L4 hybrid 数値再現** — ✅ 2026-06-20 — [L4 調査 doc](./stage1_l4_hybrid_reproduction_investigation_20260619.md)                  |
| P0   | **フレーム統一** — ✅ [frame_unified](./stage1_pr_roi_balance_frame_unified_20260620.md)                                           |
| P0   | **プリセット ②③ 固定方針** — ✅ [合議](./stage1_preset_design_council_minutes_20260620.md)                                         |
| P0   | **PSY-V1-4 論点整理** — ✅ [現行維持](./stage1_psy_v1_4_adoption_review_20260620.md)                                               |
| P1   | NAS rsync 保護 — ✅ `scripts/ops/rsync_dev_artifacts_to_nas.sh`                                                                    |
| P2   | preset P2 完走 — ✅ [P2 closure](./stage1_preset_p2_lane_closure_20260620.md)                                                      |
| —    | **PSY-V1 レーン** — ✅ **closed** — [PSY-V1-4](./stage1_psy_v1_4_adoption_review_20260620.md) · 参戦目標は preset trial へ引き継ぎ |

---

## 11. 更新履歴

| 日付       | 内容                                                                      |
| ---------- | ------------------------------------------------------------------------- |
| 2026-06-19 | 初版 — B1/B2 取り込み · B3/B4 待ち · CLI 追加                             |
| 2026-06-19 | §7 PSY-V1-1b — psych v2 · 参戦 remediation · B5 コマンド                  |
| 2026-06-19 | OOF 復元 · B3/B4/B5/B5b 完走 · 標準スロット完全一致 · 1b 未達             |
| 2026-06-19 | L4 hybrid 再現調査 — v2c 感度 3.3% · v3 欠損で 11.3% 未再現 · 別 doc 起票 |
| 2026-06-20 | §8 PR-ROI パイプライン完走 · §9 preset 設計 plan 起票 · 次アクション更新  |
| 2026-06-20 | P0 4 件完走 · L4 再現 · フレーム統一 · preset 合議 · PSY-V1-4 現行維持    |
| 2026-06-20 | P1 完走 — 堅実 shadow · L4 参戦 · Jaccard · NAS 保護                      |
| 2026-06-20 | §10 PSY-V1 closed 追記 · §9 P1 横断同期は PR-ROI doc と guide に反映済み  |
