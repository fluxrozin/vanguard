# v43 Y1 — 月次保守バッチ checklist — 2026-08-03

Status: **closed** — 施行日 **2026-07-17 前倒し完走**（定例は 2026-08-03 第1月曜）  
Related: [`execution-backlog.md`](../../guide/execution-backlog.md)「月次保守スケジュール」 · [`v43_maintenance_and_research_plan_2026q3.md`](../../plan/active/v43_maintenance_and_research_plan_2026q3.md)

**本番 TOML 自動反映禁止** — shadow · evidence 完走後にのみ採否合議。

---

## 要点

- **この文書の目的**: 2026-08 月次 Y1 バッチ（4 件）の **実行順 · round 番号 · Done 条件** を固定する。
- **読者が取る判断**: 4 件を同一日で完走し、サマリ evidence を 1 枚残す。
- **いま関係あること**: 前回 2026-07-08 完走（R11/R9/R6）— 今回は round **12 / 10 / 7**

---

## 0. スケジュール

| 項目         | 内容                                                                          |
| ------------ | ----------------------------------------------------------------------------- |
| 定例施行日   | **2026-08-03（月）** 第1月曜                                                  |
| 前倒し実施日 | **2026-07-16**（運用キャッチアップ · ユーザ指示）                             |
| タイムゾーン | **JST**                                                                       |
| 前回バッチ   | [v43 Y1 2026-07-08](../evidence/v43_y1_monthly_maintenance_batch_20260706.md) |

---

## 1. ラウンド対応表

| 順  | 項目                | 今回 round     | 前回正本                                                                    |
| --- | ------------------- | -------------- | --------------------------------------------------------------------------- |
| 1   | preset trial        | **12**         | [R11](../evidence/stage1_preset_trial_observation_20260708_round11.md)      |
| 2   | COMBO-87106         | **10**         | [R9](../evidence/combo87106_observation_20260706_round9.md)                 |
| 3   | deploy shadow pilot | **7**          | [R6](../evidence/stage1_deploy_shadow_pilot_observation_20260708_round6.md) |
| 4   | FPA003/FPA004       | **2026-07-16** | [2026-07-08](../evidence/fpa003_fpa004_performance_audit_20260708.md)       |

---

## 2. 実行コマンド（同一日 · 順序固定）

### 2.1 preset trial（round 12）

```bash
uv run python scripts/run_stage1_preset_p3_trial_observation.py --round 12
```

**Done**: 堅実 · 参戦 L4 が manifest 比 ±0.5pp · 参考帯 PASS · **CONTINUE_OBSERVATION**

### 2.2 COMBO-87106（round 10 · OOF バックアップ先）

```bash
uv run task analysis:run-combo87106-observation -- --round 10 --backup-oof-first \
  --previous-json artifacts/monitoring/combo87106_observation_20260706_round9.json \
  --json-path artifacts/monitoring/combo87106_observation_20260716_round10.json \
  --md-path docs/analysis/evidence/combo87106_observation_20260716_round10.md
```

**Done**: 積極 preset が firm_bounded 比 ±5pp · 標準 0 件は **structural_standard_zero** として副記録

### 2.3 deploy shadow pilot（round 7 · cache continuity）

```bash
uv run task analysis:stage1-deploy-shadow-pilot-observation -- --round 7 \
  --prior-observation artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_observation_20260708_round6.json
```

**Done**: 標準 · 利益最大とも前回比 ±0.5pp · **CONTINUE_OBSERVATION**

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

**Done**: 両方 **continue_review** · サマリ `fpa003_fpa004_performance_audit_20260716.md`（実施後起票）

---

## 3. サマリ evidence

完走後に [`v43_y1_monthly_maintenance_batch_20260716.md`](../evidence/v43_y1_monthly_maintenance_batch_20260716.md) を起票し、Status を **closed** にする。
