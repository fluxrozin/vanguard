# v43 Y1 — 月次保守バッチ checklist — 2026-07-06

Status: **scheduled** — 施行日 **2026-07-06（第1月曜）**  
Related: [`execution-backlog.md`](../../guide/execution-backlog.md)「月次保守スケジュール」 · [`v43_maintenance_and_research_plan_2026q3.md`](../../plan/active/v43_maintenance_and_research_plan_2026q3.md)

**本番 TOML 自動反映禁止** — shadow · evidence 完走後にのみ採否合議。

---

## 要点

- **この文書の目的**: 2026-07 月次 Y1 バッチ（4 件）の **実行順 · round 番号 · Done 条件** を固定する。
- **読者が取る判断**: **2026-07-06 第1月曜** に 1〜4 を同一日で完走し、サマリ evidence を 1 枚残す。
- **いま関係あること**: 2026-06 は ad hoc 完走済み — **本 checklist が初の定例施行**

---

## 0. スケジュール

| 項目         | 内容                                                                          |
| ------------ | ----------------------------------------------------------------------------- |
| 施行日       | **2026-07-06（月）** 第1月曜                                                  |
| タイムゾーン | **JST**                                                                       |
| 前回バッチ   | [v42 X3 2026-06-20](../evidence/v42_x3_monthly_maintenance_batch_20260620.md) |

---

## 1. ラウンド対応表

| 順  | 項目                | 今回 round     | 前回正本                                                                    |
| --- | ------------------- | -------------- | --------------------------------------------------------------------------- |
| 1   | preset trial        | **10**         | [R9](../evidence/stage1_preset_trial_observation_20260621_round9.md)        |
| 2   | COMBO-87106         | **8**          | [R7](../evidence/combo87106_observation_20260621_round7.md)                 |
| 3   | deploy shadow pilot | **5**          | [R4](../evidence/stage1_deploy_shadow_pilot_observation_20260620_round4.md) |
| 4   | FPA003/FPA004       | **2026-07-06** | [2026-06-20](../evidence/fpa003_fpa004_performance_audit_20260620.md)       |

---

## 2. 実行コマンド（同一日 · 順序固定）

### 2.1 preset trial（round 10）

```bash
uv run python scripts/run_stage1_preset_p3_trial_observation.py --round 10
```

**Done**: 堅実 · 参戦 L4 が manifest 比 ±0.5pp · 参考帯 PASS · **CONTINUE_OBSERVATION**

**出力（目安）**:

- `artifacts/monitoring/stage1_preset_p3_lane/stage1_preset_trial_observation_20260706_round10.json`
- `docs/analysis/evidence/stage1_preset_trial_observation_20260706_round10.md`

### 2.2 COMBO-87106（round 8 · OOF バックアップ先）

```bash
uv run task analysis:run-combo87106-observation -- --round 8 --backup-oof-first \
  --previous-json artifacts/monitoring/combo87106_observation_20260621_round7.json \
  --json-path artifacts/monitoring/combo87106_observation_20260706_round8.json \
  --md-path docs/analysis/evidence/combo87106_observation_20260706_round8.md
```

**Done**: 積極 preset が firm_bounded 比 ±5pp · 標準 0 件は **structural_standard_zero** として副記録

### 2.3 deploy shadow pilot（round 5 · cache continuity）

```bash
uv run task analysis:stage1-deploy-shadow-pilot-observation -- --round 5 \
  --prior-observation artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_observation_20260620_round4.json
```

**Done**: 標準 · 利益最大とも前回比 ±0.5pp · **CONTINUE_OBSERVATION**

**出力（目安）**:

- `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_observation_20260706_round5.json`
- `docs/analysis/evidence/stage1_deploy_shadow_pilot_observation_20260706_round5.md`

### 2.4 FPA 性能監査

```bash
# FPA004 — U4 本番3系
uv run task analysis:run-five-presets-performance-audit

# FPA003 — legacy_five
uv run python scripts/run_five_presets_performance_audit.py \
  --lineup legacy_five \
  --normalize-budget-jpy 3000 \
  --max-races-per-window 0 \
  --run-id fpa003
```

**Done**: 両方 **continue_review** · サマリ [`fpa003_fpa004_performance_audit_20260706.md`](../evidence/fpa003_fpa004_performance_audit_20260706.md)（実施後起票）

---

## 3. バッチ完了後

1. サマリ evidence 1 枚 — `docs/analysis/evidence/v43_y1_monthly_maintenance_batch_20260706.md`
2. [`execution-backlog.md`](../../guide/execution-backlog.md) 次アクション表の round 番号を更新
3. 本 checklist の Status を **closed** に更新

---

## 4. 判定早見表

| 項目   | PASS 条件                                 | REVIEW 条件           |
| ------ | ----------------------------------------- | --------------------- |
| preset | 再現 ±0.5pp · 参考帯 in_band · Jaccard 低 | いずれか FAIL         |
| COMBO  | 積極 ±5pp（firm_bounded 比）              | 積極が帯外            |
| deploy | 標準/利益最大 ±0.5pp（cache continuity）  | 監査 JSON 欠落/乖離   |
| FPA    | continue_review 記録                      | 採用判定は **しない** |

---

## 5. 更新履歴

| 日付       | 内容                                     |
| ---------- | ---------------------------------------- |
| 2026-06-21 | 初版 — 2026-07-06 第1月曜 checklist 起票 |
