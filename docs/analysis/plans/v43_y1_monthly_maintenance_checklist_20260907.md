# v43 Y1 — 月次保守バッチ checklist — 2026-09-07

Status: **closed** — 施行日 **2026-09-25**（定例 2026-09-07 の遅れ回収） · [batch](../evidence/v43_y1_monthly_maintenance_batch_20260925.md)  
Related: [`execution-backlog.md`](../../guide/execution-backlog.md)「月次保守スケジュール」 · [`v43_maintenance_and_research_plan_2026q3.md`](../../plan/active/v43_maintenance_and_research_plan_2026q3.md) · [scrutiny](../evidence/next_task_scrutiny_20260925.md)

**本番 TOML 自動反映禁止** — shadow · evidence 完走後にのみ採否合議。

---

## 要点

- **この文書の目的**: 2026-09 月次 Y1 バッチ（4 件）の **実行順 · round 番号 · Done 条件** を固定する。
- **読者が取る判断**: 4 件を同一日で完走し、サマリ evidence を 1 枚残す。
- **いま関係あること**: 前回 2026-07-17 完走（R12/R10/R7）— 今回は round **13 / 11 / 8**

---

## 0. スケジュール

| 項目         | 内容                                                                          |
| ------------ | ----------------------------------------------------------------------------- |
| 定例施行日   | **2026-09-07（月）** 第1月曜                                                  |
| 実施日       | **2026-09-25**（18 日遅れ · ユーザ指示）                                      |
| タイムゾーン | **JST**                                                                       |
| 前回バッチ   | [v43 Y1 2026-07-17](../evidence/v43_y1_monthly_maintenance_batch_20260717.md) |

---

## 1. ラウンド対応表

| 順  | 項目                | 今回 round     | 前回正本                                                                    |
| --- | ------------------- | -------------- | --------------------------------------------------------------------------- |
| 1   | preset trial        | **13**         | [R12](../evidence/stage1_preset_trial_observation_20260716_round12.md)      |
| 2   | COMBO-87106         | **11**         | [R10](../evidence/combo87106_observation_20260717_round10.md)               |
| 3   | deploy shadow pilot | **8**          | [R7](../evidence/stage1_deploy_shadow_pilot_observation_20260716_round7.md) |
| 4   | FPA003/FPA004       | **2026-09-25** | [2026-07-17](../evidence/fpa003_fpa004_performance_audit_20260717.md)       |

---

## 2. 実行コマンド（同一日 · 順序固定）

### 2.1 preset trial（round 13）

```bash
uv run python scripts/run_stage1_preset_p3_trial_observation.py --round 13
```

**Done**: 堅実 · 参戦 L4 が manifest 比 ±0.5pp · 参考帯 PASS · **CONTINUE_OBSERVATION**

### 2.2 COMBO-87106（round 11 · OOF バックアップ先）

```bash
uv run task analysis:run-combo87106-observation -- --round 11 --backup-oof-first \
  --previous-json artifacts/monitoring/combo87106_observation_20260717_round10.json \
  --json-path artifacts/monitoring/combo87106_observation_20260925_round11.json \
  --md-path docs/analysis/evidence/combo87106_observation_20260925_round11.md
```

**Done**: 積極 preset が firm_bounded 比 ±5pp · 標準 0 件は **structural_standard_zero** として副記録

### 2.3 deploy shadow pilot（round 8 · cache continuity）

```bash
uv run task analysis:stage1-deploy-shadow-pilot-observation -- --round 8 \
  --prior-observation artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_observation_20260716_round7.json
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

**Done**: 両方 **continue_review** · サマリ `fpa003_fpa004_performance_audit_20260925.md`

---

## 3. サマリ evidence

完走後に [`v43_y1_monthly_maintenance_batch_20260925.md`](../evidence/v43_y1_monthly_maintenance_batch_20260925.md) を起票し、Status を **closed** にする。
