# Phase R R6 — クローズ合議（FINAL）

- **document_status**: **FINAL**
- **closure_type**: **`administrative_ng_close`**
- **r5_final_status**: **`deferred_due_to_june_oof_pending`**
- council_at: **2026-06-05**
- plan: [`v37_phase_r_l1_pipeline_rebuild.md`](../../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)
- R5-precheck 正本: [`phase_r_r5_q_asset_reconnect_precheck_20260605.md`](./phase_r_r5_q_asset_reconnect_precheck_20260605.md)
- R5-final readiness: [`phase_r_r5_final_readiness_20260605.md`](./phase_r_r5_final_readiness_20260605.md)
- R5-final evidence（**deferred**）: `phase_r_r5_q_asset_reconnect_final_YYYYMMDD.md`（6 月 OOF 到着後 · post-close audit）
- 次 Phase: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)

## 1. 合議の目的

Phase R **R-G5 採用 NO-GO**（R5-precheck · R4 NG を根拠）を承認し、**Phase R を administrative NG クローズ**する。  
**R5-final は本日実行しない**。6 月 OOF 到着後に **post-close audit** として deferred 実行する。  
同時に **c8 research baseline 降格** · **Phase S 起票不要** · **Phase T conditional active** を確定する。

## 2. 対象と判定

| 項目             | 記載内容                                                                    |
| ---------------- | --------------------------------------------------------------------------- |
| **対象**         | Phase R — L1 · t6-native データ管線再設計                                   |
| **closure_type** | **`administrative_ng_close`**                                               |
| **verdict**      | **`phase_r_closed_ng`**                                                     |
| **G-R5（採用）** | **NG** — R5-precheck `proceed_provisional: False` を正式根拠とする          |
| **R5-final**     | **`deferred_due_to_june_oof_pending`** — 6 月 OOF 到着後に post-close audit |

### 2.1 R5-precheck サマリ（正式根拠）

| 指標             |    値 | 評価 |
| ---------------- | ----: | ---- |
| 標準 holdout ROI | 96.3% | NG   |
| 4 月 ROI         | 87.3% | NG   |
| DSR              |  0.61 | NG   |
| PBO              |  0.20 | PASS |
| 標準破産なし     | False | NG   |

### 2.2 6 月 OOF と R5-final deferred（2026-06-05）

| 項目                    | 値                                                                            |
| ----------------------- | ----------------------------------------------------------------------------- |
| holdout OOF（c8 slice） | 4–5 月のみ · **600 レース**                                                   |
| 6 月 OOF                | **pending** · `june_oof_pending=True`                                         |
| **方針**                | 4–5 月のみで R5-final と呼ばない · 6 月到着後に **非適応**で post-close audit |

**post-close audit コマンド**（OOF 到着後のみ）:

```bash
uv run task analysis:run-phase-r5-q-asset-reconnect -- --run-mode final
```

## 3. Phase R の位置づけ

| 読み方                                             | 判定   |
| -------------------------------------------------- | ------ |
| 本番採用に成功した Phase                           | **否** |
| 診断 · 管線監査 · 封印窓検証として成功した Phase   | **是** |
| 最短リリースのため administrative close した Phase | **是** |

## 4. R5-final の二段階扱い

| 段階                 | タイミング      | 役割                                                          |
| -------------------- | --------------- | ------------------------------------------------------------- |
| **本クローズ**       | 2026-06-05      | R5-precheck + R4 NG で **administrative NG close**            |
| **post-close audit** | 6 月 OOF 到着後 | sealed_2026Q2 **全体**の形式上記録 · **採用判断は変更しない** |

**禁止**: post-close audit の結果で閾値 · stake · 校正 · c9–c11 復活 · Phase T の sealed_2026Q2 チューニング。

## 5. c8 の扱い

| 項目                 | 扱い                        |
| -------------------- | --------------------------- |
| ラベル               | **research baseline**       |
| production candidate | **否**                      |
| Release B 比較対象   | **可**                      |
| 正式 Release C 候補  | **否**（T-G6 未 PASS まで） |

## 6. Phase S

**起票不要** — Phase T + Release B（admin-only experimental）で対応する。

## 7. 次レーン — Phase T

| 項目     | 内容                                                                         |
| -------- | ---------------------------------------------------------------------------- |
| status   | **`conditional_active`**（2026-06-05 〜 R5-final post-close audit 完走まで） |
| 着手     | **T0 即時可**（最短リリーストラック）                                        |
| 正式採用 | **Release C**（新 sealed holdout · 2026-10 以降想定）まで不可                |

正本: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)

## 8. リリース種別（最短化の正本）

| 種別          | 目標                                                 | 目安               |
| ------------- | ---------------------------------------------------- | ------------------ |
| **Release A** | 管理者限定 shadow / research release                 | 2026-06 中旬〜下旬 |
| **Release B** | 管理者1人 · 小額 · 固定上限 **experimental release** | 2026-07 中旬前後   |
| **Release C** | 新 holdout 通過後の**正式リリース**                  | 2026-10 以降       |

**最短リリースの狙い**: **Release B**（一般ユーザー本番は 6–7 月では不可）。

## 9. 禁止事項の継承（Post-R）

1. **holdout adaptation**（sealed_2026Q2 を Phase T 調整に使用しない）
2. **validation-only GO**
3. **2026 Q1** を採用 GO/NO-GO に使用
4. R4 新候補の復活採用
5. 本番 TOML / flag 正式採用扱いの変更
6. 一般ユーザーへの「本番モデル」表示
7. Phase Q §Q7 Post-Q 禁止の継承

## 10. backlog 更新（本合議で確定）

| ID         | 状態                                                                                                                                                             |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **AUD-28** | **closed / NG / R5-final deferred**                                                                                                                              |
| **AUD-29** | **conditional_active** — T0 着手可                                                                                                                               |
| **AUD-26** | **Operator 本番観察**（2026-06-08 試用 GO — [`tactic_preset_v3_operator_prod_activation_20260608.md`](./tactic_preset_v3_operator_prod_activation_20260608.md)） |

## 11. R6 決定事項

| ID   | 決定                 | 内容                                            |
| ---- | -------------------- | ----------------------------------------------- |
| R6-1 | **R-G5 NG**          | R5-precheck を採用判定の正式根拠とする          |
| R6-2 | **Phase R クローズ** | `phase_r_closed_ng` · `administrative_ng_close` |
| R6-3 | **R5-final**         | deferred · post-close audit                     |
| R6-4 | **c8**               | research baseline                               |
| R6-5 | **Phase S**          | 起票不要                                        |
| R6-6 | **Phase T**          | **conditional_active** · T0 着手                |
| R6-7 | **本番**             | flag / TOML 据え置き                            |
| R6-8 | **sealed_2026Q2**    | R5-final / post-close 専用 · Phase T fit 禁止   |

## 12. 正式判定

| 項目                | 結果                                   |
| ------------------- | -------------------------------------- |
| **verdict**         | **`phase_r_closed_ng`**                |
| **closure_type**    | **`administrative_ng_close`**          |
| **r5_final_status** | **`deferred_due_to_june_oof_pending`** |
| Phase R             | **クローズ**                           |
| 本番採用            | **見送り**                             |
| 次 Phase            | **Phase T conditional_active**         |

JSON 正本: [`artifacts/monitoring/phase_r_r6_closure_minutes_20260605.json`](../../../artifacts/monitoring/phase_r_r6_closure_minutes_20260605.json)
