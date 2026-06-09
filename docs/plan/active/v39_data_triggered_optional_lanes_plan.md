# v39 U2 — データ到着トリガ・オプションレーン計画

Status: **waived**（2026-06-09 — U2-A / U2-B **実施不要** · [evidence](../../analysis/evidence/v39_u2_lanes_waived_20260609.md)）  
親計画: [`v39_quarterly_development_plan_2026q3.md`](./v39_quarterly_development_plan_2026q3.md)  
Related: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md) · [`v37_phase_r_l1_pipeline_rebuild.md`](../../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)

---

## 0. 文書の目的

**DB または OOF の到着**をトリガに実行する **2 本のオプションレーン**の手順を固定する。

| レーン   | トリガ         | 目的                          | 採用判断                |
| -------- | -------------- | ----------------------------- | ----------------------- |
| **U2-A** | ~~6月 OOF~~    | ~~R5-final post-close audit~~ | **waived** — 実施しない |
| **U2-B** | ~~2026 Q3 DB~~ | ~~sealed_2026Q3 · 正式 T-G6~~ | **waived** — 実施しない |

**能動レーン再開条件ではない**（[`phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md`](../../../docs/analysis/evidence/phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md)）。

---

## 1. 監視（共通）

### 1.1 forward 週プローブ

```bash
uv run task analysis:probe-doctrine-forward-weeks
```

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

**2026-06-09 時点**: w23 ready · w24–w26 **0 行** · sealed_2026Q3 **DB 0 件**（[`phase_t_t0_release_c_holdout_design_20260609.md`](../../../docs/analysis/evidence/phase_t_t0_release_c_holdout_design_20260609.md)）。

### 1.2 着手条件（レーン別）

| レーン | 着手条件                                    | 確認コマンド / 正本                                            |
| ------ | ------------------------------------------- | -------------------------------------------------------------- |
| U2-A   | `june_oof_pending=False` · holdout 母数更新 | `uv run task analysis:run-phase-r5-final-readiness`            |
| U2-B   | Q3 出走行 > 0 · `proceed_to_seal=True` 可能 | `uv run task analysis:run-phase-t-t0-release-c-holdout-design` |

---

## 2. U2-A — 6月 OOF · R5-final post-close audit

### 2.1 位置づけ

Phase R は **administrative_ng_close** 済み。R5-final は **deferred** — **記録専用**であり、Phase R 再開 · 本番載せ替えの根拠に **しない**。

正本: [`phase_r_r5_final_readiness_20260605.md`](../../../docs/analysis/evidence/phase_r_r5_final_readiness_20260605.md) · [`phase_r_r6_closure_minutes_20260605.md`](../../../docs/analysis/evidence/phase_r_r6_closure_minutes_20260605.md)

### 2.2 手順

| 順  | 工程       | コマンド / 成果物                                                               |
| --- | ---------- | ------------------------------------------------------------------------------- |
| A1  | preflight  | `uv run task analysis:run-phase-r5-final-readiness` → `can_run_final=true` 確認 |
| A2  | final 実行 | `uv run task analysis:run-phase-r5-q-asset-reconnect -- --run-mode final`       |
| A3  | evidence   | `docs/analysis/evidence/phase_r_r5_q_asset_reconnect_final_YYYYMMDD.md`         |
| A4  | 記録       | **採用判断は precheck NG のまま** — §6 結果を表で要約                           |

### 2.3 出力契約（変更不可）

- L1: **c8_baseline** のみ
- R4 新候補（c9/c10/c11）: **不使用**
- 本番 TOML / flag: **変更禁止**

### 2.4 禁止（封印窓汚染）

[`phase_r_r5_final_readiness_20260605.md`](../../../docs/analysis/evidence/phase_r_r5_final_readiness_20260605.md) §6 をそのまま適用する。

- 月別フィルタ追加 · stake 調整 · プリセット再選抜
- sealed_2026Q2 fit · eval 窓 ROI のみでの本番 GO
- **final 結果を理由に Phase R 再開または c8 本番候補化**

### 2.5 完了条件

- A2 `EXIT_CODE=0` · JSON/MD 生成
- evidence に **「post-close audit · 採用判断変更なし」** を明記
- `uv run task quality:backend` PASS

---

## 3. U2-B — sealed_2026Q3 · 正式 T-G6（Release C オプション）

### 3.1 位置づけ

**一般本番採用を再検討するときのみ**実施する。T-G6-proxy 完走は **能動レーン完了の根拠** として既に足りる。

設計正本: [`phase_t_t0_release_c_holdout_design_20260609.md`](../../../docs/analysis/evidence/phase_t_t0_release_c_holdout_design_20260609.md)

| 項目           | 値                                     |
| -------------- | -------------------------------------- |
| window_key     | `sealed_2026Q3`                        |
| 期間           | 2026-07-01 〜 2026-09-30               |
| 母数目安       | 歴史 Q3 中央値 **864**（min gate 500） |
| 最早 Release C | **2026-10+**                           |

### 3.2 手順

| 順  | 工程          | コマンド / 成果物                                                                                                                                                                         |
| --- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| B1  | DB 再プローブ | `uv run task analysis:run-phase-t-t0-release-c-holdout-design` → `db_ready=true`                                                                                                          |
| B2  | 封印          | R0 同型 — `uv run task analysis:run-phase-r0-new-holdout-seal`（window=sealed_2026Q3 · evidence 固定）                                                                                    |
| B3  | T6 正式       | `uv run task analysis:run-phase-t-t6-q-asset-reconnect` 等 — [`phase_t_strong_l1_rebuild_checklist.md`](../../../docs/analysis/checklists/phase_t_strong_l1_rebuild_checklist.md) T-G6 節 |
| B4  | T-G6 判定     | 新 holdout のみ · ROI/月別/DSR/PBO/破産 — validation-only GO **不可**                                                                                                                     |
| B5  | evidence      | `phase_t_t6_sealed_q3_tg6_YYYYMMDD.md`                                                                                                                                                    |

### 3.3 採否

| T-G6 結果 | 開発モードでの扱い                                          |
| --------- | ----------------------------------------------------------- |
| **PASS**  | Release C **候補**として U3 合議に載せる · 本番反映は別決定 |
| **NO-GO** | 記録のみ · L1 再設計は **別 Phase 起票**                    |

**本番運用なしの間は TOML 反映禁止。**

### 3.4 禁止

- sealed_2026Q3 を **fit / 閾値 / 校正** に使ってから T-G6 と称しない
- sealed_2026Q2 を Phase T 調整に使用
- proxy 窓と Q3 holdout の **混同**
- T-G6 PASS を **Release B 実運用** の根拠にしない（別ゲート T-X）

---

## 4. レーン間の優先

1. **U2-A と U2-B は独立** — 同一セッションで holdout を共有しない
2. **U2-A 先** — OOF が先に来ても **短時間**で完走可能（本番変更なし）
3. **U2-B** — Q3 DB 到着後 · 封印完了後のみ T6 formal

---

## 5. doc 同期（各レーン完走後）

| トリガー  | 更新先                                                                                                                                            |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| U2-A 完走 | evidence · [`v37_phase_r_checklist.md`](../../history/plans/phase-remediation/v37_phase_r_checklist.md) R5-final 行 · **§6 不要**（採用変更なし） |
| U2-B 封印 | evidence · [`phase_t_strong_l1_rebuild_checklist.md`](../../../docs/analysis/checklists/phase_t_strong_l1_rebuild_checklist.md)                   |
| U2-B T-G6 | evidence · `strategy-and-roadmap` 現在地 1 行 · U3 合議パック                                                                                     |

---

## 6. 改訂履歴

| 日付       | 内容                                                                                                                                          |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-09 | 初版起票                                                                                                                                      |
| 2026-06-09 | U2-A / U2-B · **正式 T-G6** **waived** — [`v39_u2_lanes_waived_20260609.md`](../../../docs/analysis/evidence/v39_u2_lanes_waived_20260609.md) |
