# 戦術プリセット v3 — 設計計画（Phase O0）

Status: **Phase O0–O3 完了 · AUD-12 完了 · Operator 試用 GO（2026-06-08）· AUD-26 本番観察は本番運用再開時**（[`development-posture.md`](../../../guide/development-posture.md)）  
Doctrine 正本: [`docs/doctrine/vanguard_doctrine_vol3_means.html`](../../../doctrine/vanguard_doctrine_vol3_means.html) §07（**四プリセット + 標準** · 積極/勝負 分離）  
**Operator 試用**: [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md)  
詳細設計: [`tactic-preset-v3-design.md`](../tactic-preset/tactic-preset-v3-design.md)  
O2 証跡: [`tactic_preset_v3_o2_oof_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o2_oof_20260603.md)  
Post-O2 証跡: [`tactic_preset_v3_post_o2_gate_20260603.md`](../../../analysis/evidence/tactic_preset_v3_post_o2_gate_20260603.md)  
**O3 合議**: [`tactic_preset_v3_o3_council_minutes_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o3_council_minutes_20260603.md)  
前版: [`tactic-preset-redesign-plan.md`](../tactic-preset/tactic-preset-redesign-plan.md) **v2.1 完了** · [`tactic-preset-redesign-design.md`](../tactic-preset/tactic-preset-redesign-design.md)

> **PLAY 廃止（2026-06-04）**: 本書の「PLAY × 勝負非表示」要件は **obsolete**。PLAY モード自体を製品から削除済 — 勝負は PRO `pro_race_tactic=gamble` のみ（[`play_mode_removal_20260604.md`](../../../analysis/evidence/play_mode_removal_20260604.md)）。

---

## 0. 文書の目的

PRO 戦術プリセットを **Doctrine Vol.III §07（2026-06-03 改訂）** に整合させる。**設計（O0）のみ**を本書のスコープとし、コード・本番 TOML・OOF 採用は **O1 以降**とする。

### 0.1 本書が答える問い

1. **v2 → v3 で何が変わるか** — `aggressive` の名称再配置（勝負化）と新 `aggressive`（積極）の追加
2. **標準と 4 戦術の関係** — `StandardRuntimeProfile` + `TacticDelta` の継承ルール
3. **selector との境界** — プリセット単体では決まらない項目（O1 で同梱実装）
4. **O0 の完了条件** — 合議可能な design 凍結 · evidence 不要（実装前）

### 0.2 関連正本

| 文書                                                                                                          | 関係                                                      |
| ------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| [`tactic-preset-v3-design.md`](../tactic-preset/tactic-preset-v3-design.md)                                   | O0 詳細（数値方針・写像表・禁止事項）                     |
| [`tactic-preset-redesign-design.md`](../tactic-preset/tactic-preset-redesign-design.md)                       | v2 A–D パイプライン（O1 で継承 · 数値は v3 正本が上書き） |
| [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)                                              | R#19 戦術プリセット · 不変 4 要素 · C#21 切替規律         |
| [`v35_phase_n_strategy_layer_remediation.md`](../phase-remediation/v35_phase_n_strategy_layer_remediation.md) | v31 D6 採用 NG — **本 Phase とは別レーン**                |
| [`docs/spec/webui-guide.md`](../../../spec/webui-guide.md) §9.4.5                                             | PRO 戦術 UI（O1 で 5 表示 → 実質 4 択）                   |
| [`docs/spec/api-and-data-contract.md`](../../../spec/api-and-data-contract.md)                                | `pro_race_tactic` 列挙（O1 で OpenAPI 同期）              |

---

## 1. 背景

### 1.1 v2 の到達点（2026-05-30）

- `TacticProfile` 正本 + 戦術選抜 + 賭け金ポリシー — Gate 2 **条件付き GO（staging）**
- PRO UI: **標準 + 保守 / 分散 / 積極** の 3 戦術（`aggressive` = 期待利益最大化 · MILP · 単勝/馬単中心）
- 標準（`pro_race_tactic=null`）と戦術は **別経路**（`long_horizon` vs params 上書き）— v2 設計どおり

### 1.2 Doctrine §07 改訂（2026-06-03）

Vol.III §07 を **五束（標準 + 四戦術）** に再定義した。

| UI ラベル      | 目的関数（差別化軸）       | v2 実装との対応                                       |
| -------------- | -------------------------- | ----------------------------------------------------- |
| 標準           | システム推奨（戦術選択外） | 変更なし                                              |
| 保守           | ドローダウン最小化         | ほぼ維持                                              |
| 分散           | 的中頻度最大化             | ほぼ維持                                              |
| **積極（新）** | **参戦機会最大化**         | **新規** — Zone A–B · 単勝/馬連/ワイド · 見送り最小化 |
| **勝負**       | 期待値最大化               | **v2 `aggressive` の思想を継承**（名称変更）          |

**決定**: コード上の v2 `aggressive` プロファイルは **v3 では `gamble`（勝負）へリネーム移行**する。`aggressive` キーは **新積極プリセット**用に再定義する。

### 1.3 設計上の論点（O0 で固定）

議論で確定した方針:

1. **selector が決まらないと preset 数値だけでは本番意味が決まらない** — O0 は契約固定、O1 で selector 配線とセット実装
2. **戦術は標準からの差分（`TacticDelta`）として記述する** — 絶対定数のみの v2 正本を廃止方向
3. **v31 Phase N / E5 とは独立** — PRO 戦術 v3 は Doctrine 整合が目的。D6 ゲート回復はスコープ外

---

## 2. スコープ

### In scope（O0）

- [`tactic-preset-v3-design.md`](../tactic-preset/tactic-preset-v3-design.md) 起票 — 四プリセット定義 · 継承表 · API キー · 移行表
- 本 plan · [`README.md`](./README.md) 索引更新
- v2 plan への後継参照（実装ステータスは v2 **完了のまま**）

### Out of scope（O0）

- `src/vanguard/` · `frontend/` の変更
- OOF BT · 本番 flag · OpenAPI export
- `StandardRuntimeProfile` の週次 TOML 自動同期実装
- v31 `standard/v3/D3/D6` 研究 preset

### O1 以降（本 plan では未詳細化 · design §6 参照）

- `TacticDelta` 解決 · `gamble` リネーム · 新 `aggressive` 定数
- PRO 本線: `single_race_opt` + `select_tactic_race_tickets` 整合（v2 設計 §B）
- UI 5 束表示（標準 + 4 戦術）· **遊びモードで勝負非表示**（Vol.VI §06）
- OOF 4 戦術比較 · Gate（層 O / `T_preset` 層 C との関係は別合議）

---

## 3. Phase O 計画

```text
O0 設計凍結（本書） ──→ O1 最小縦切り（Delta 解決 + selector 配線） ──→ O2 OOF + 合議
```

### Phase O0 — 設計凍結（**完了 · 2026-06-03 合議チェックリスト確定**）

| ID   | 内容                                                | 状態 | 成果物                                                                                                                        |
| ---- | --------------------------------------------------- | ---- | ----------------------------------------------------------------------------------------------------------------------------- |
| O0-1 | Doctrine §07 → 四プリセット要件転記                 | ✅   | [`tactic-preset-v3-design.md`](../tactic-preset/tactic-preset-v3-design.md) §2–§4                                             |
| O0-2 | v2 `aggressive` → v3 `gamble` 移行表                | ✅   | design §3                                                                                                                     |
| O0-3 | 新 `aggressive`（積極）要件                         | ✅   | design §4                                                                                                                     |
| O0-4 | `StandardRuntimeProfile` + `TacticDelta` 継承ルール | ✅   | design §5                                                                                                                     |
| O0-5 | selector 契約（標準正本 · 戦術 Delta 適用点）       | ✅   | design §6                                                                                                                     |
| O0-6 | 合議チェックリスト（O0 完了判定）                   | ✅   | 本書 §4 · [`tactic_preset_v3_o0_consensus_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o0_consensus_20260603.md) |

**O0 完了条件**

- [x] design §1–§6 を設計正本として凍結（関係者レビュー待ち · 実装前）
- [x] R#19 / §5.17.6.5 との差分一覧 — §4.1 · evidence §5（**plan.md 本文同期は O1**）
- [x] C#21 = 中間案 (C) 維持 · PLAY × 勝負非表示 — §4.2 · design §4.4
- [x] O1 = selector 配線 + Delta 解決 + UI/API 同時リリース — §4.3

**Non-goal（O0）**: 数値の grid 最適化 · 本番 TOML 変更 · v2 フラグ削除（TP-O5 は O1 後）

### Phase O1 — 最小実装（**完了 · 2026-06-03**）

実装証跡: [`tactic_preset_v3_o1_implementation_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o1_implementation_20260603.md)  
計画: [`tactic-preset-v3-o1-plan.md`](../tactic-preset/tactic-preset-v3-o1-plan.md)

- Gate O1 **PASS** — O2 OOF 着手可
- smoke BT · v2 baseline 退避 · docs R#19 同期

### Phase O2 — 検証・合議（**完了 · 2026-06-03 · Gate O2 NO_GO 確定**）

計画: [`tactic-preset-v3-o2-plan.md`](../tactic-preset/tactic-preset-v3-o2-plan.md)  
証跡: [`tactic_preset_v3_o2_oof_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o2_oof_20260603.md)

| Phase | 内容                     | 判定     |
| ----- | ------------------------ | -------- |
| O2-a  | §6.1 構造分析            | **完了** |
| O2-b  | H2 drift · gamble 再 BT  | **完了** |
| O2-c  | AC 13/13 · §6.3 分母合議 | **完了** |
| O2-d  | Gate O2 確定 · 引き渡し  | **完了** |

**Gate O2 確定判定**

| 項目                | 結果                                                    |
| ------------------- | ------------------------------------------------------- |
| 総合                | **NO_GO** — staging / 本番 GO 不可                      |
| 達成                | H1 積極参戦最大 · AC 13/13 · G2 drift 文書化            |
| monitoring 持ち越し | §6.1 **2/6**（v2 3/6 から後退）· S63-03 · H2 historical |
| 凍結                | 本番 flag ON · TP-O5 · 層 C · Delta 数値 PR             |

**artifact 正本**

| 用途        | パス                                                                  |
| ----------- | --------------------------------------------------------------------- |
| §6.1        | `artifacts/monitoring/tactic_preset_v3_o2_structure.json`             |
| H2 drift    | `artifacts/monitoring/tactic_preset_v3_o2_drift.json`                 |
| AC · §6.3   | `artifacts/monitoring/tactic_preset_v3_o2_ac_gates.json`              |
| v3 BT       | `artifacts/monitoring/preset_backtest_milp.json`                      |
| v2 baseline | `artifacts/monitoring/preset_backtest_milp_v2_baseline_20260530.json` |

層 C（`T_preset`）との関係は [`doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md`](./doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md) を参照 — **Gate O2 GO まで凍結**。

### Phase Post-O2 — §6.1 合議 · drift · Delta · Gate 再評価（**完了 · 2026-06-03**）

| ID   | 内容                         | 状態 | 成果物                                                                                                                                                                               |
| ---- | ---------------------------- | ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| P2-1 | §6.1 設計トレードオフ合議    | ✅   | [`tactic_preset_v3_post_o2_consensus_20260603.md`](../../../analysis/evidence/tactic_preset_v3_post_o2_consensus_20260603.md) · `tactic_preset_v3_post_o2_section61.py`              |
| P2-2 | pipeline drift 調査（M5）    | ✅   | [`tactic_preset_v3_post_o2_pipeline_20260603.md`](../../../analysis/evidence/tactic_preset_v3_post_o2_pipeline_20260603.md) · `tactic_preset_v3_post_o2_pipeline_investigation.json` |
| P2-3 | 積極 Delta チューニング      | ✅   | `tactic_profile.py` `_AGGRESSIVE`                                                                                                                                                    |
| P2-4 | Gate O2 再評価（OOF 再集計） | ✅   | [`tactic_preset_v3_post_o2_gate_20260603.md`](../../../analysis/evidence/tactic_preset_v3_post_o2_gate_20260603.md)                                                                  |

**Gate O2 再評価（Post-O2）**

| 項目                     | O2（2026-06-03 初回） | Post-O2 再評価                                                                         |
| ------------------------ | --------------------- | -------------------------------------------------------------------------------------- |
| §6.1（v2 式）            | 2/6                   | **3/6**（参考）                                                                        |
| §6.1（Post-O2 合議式）   | —                     | **6/6**                                                                                |
| 総合                     | **NO_GO**             | 機械: `go_candidate`                                                                   |
| **O3 合議（正式）**      | —                     | **`条件付き staging GO`**（2026-06-03）                                                |
| 本番 flag / TP-O5 / 層 C | 凍結                  | **TP-O5 完了（AUD-12）** · **Operator 試用 GO** · 層 C / prod TOML 差替は **凍結継続** |

合議正本: [`tactic_preset_v3_o3_council_minutes_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o3_council_minutes_20260603.md)

**staging 環境（O3 確定）**: **ローカル dev（WSL2）** + **NAS** — 手順は議事録 §6.1–§6.2。本番トラフィックへの無断切替は含まない。

**staging 観察（2026-06-04）**: **初回 smoke 完走**（ローカル dev + NAS · 機械 + 手動 `/race/[id]`）— [`tactic_preset_v3_staging_observation_20260604.md`](../../../analysis/evidence/tactic_preset_v3_staging_observation_20260604.md) · CLI `uv run task app:smoke-tactic-preset-v3-staging`

**Operator 本番試用（2026-06-08）**: **AUD-26 観察再開** — 管理者限定 NAS 本番 · Phase Q 正式 GO は未了 — [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · `uv run task ops:tactic-v3-operator-prod-activation`

**O2 フォロー（2026-06-04）**: **M6 完走** — v2 baseline rerun + v3 BT 同期 + H2 historical **PASS** — [`tactic_preset_v3_o2_followup_20260604.md`](../../../analysis/evidence/tactic_preset_v3_o2_followup_20260604.md) · CLI `uv run task analysis:build-tactic-preset-v3-o2-followup`

CLI: `uv run task analysis:build-tactic-preset-v3-post-o2-gate` · `analysis:build-tactic-preset-v3-post-o2-gate-full`

---

## 4. O0 合議チェックリスト

証跡: [`tactic_preset_v3_o0_consensus_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o0_consensus_20260603.md)

| #   | 確認項目                                | 判定     | 合議結果（要約）                                                   | 参照               |
| --- | --------------------------------------- | -------- | ------------------------------------------------------------------ | ------------------ |
| 1   | 四プリセット目的関数 = doctrine §07     | **PASS** | 保守=DD最小 · 分散=的中頻度 · **積極=参戦機会** · **勝負=期待値**  | design §2          |
| 2   | v2 `aggressive` → `gamble` 後方互換     | **PASS** | snapshot=v2勝負表示 · API `aggressive`=新積極（同時リリース）      | §4.3 · design §3.3 |
| 3   | 新 `aggressive` ≠ v2 aggressive         | **PASS** | `max_participation` · greedy · 単勝/馬連/ワイド · v2 数値流用禁止  | design §4          |
| 4   | 不変 4 要素を Delta が触らない          | **PASS** | EV · Kelly · ガードレール · Layer1 — delta 禁止                    | design §1.1 · §5.2 |
| 5   | 標準 = 戦術選択外 · Delta は 4 戦術のみ | **PASS** | `null` → `StandardRuntimeProfile` のみ                             | design §5          |
| 6   | O1 で selector を preset と同時実装     | **PASS** | `single_race_opt` + `select_tactic_race_tickets` · preset 単独禁止 | design §6          |
| 7   | PLAY × 勝負非表示                       | **PASS** | PRO のみ `gamble` · PLAY は `play_race_stance` のみ                | design §4.4        |
| 8   | v31 E5 / Phase N 禁止                   | **PASS** | D6 gate / E5 再開なし · 別レーン                                   | design §8          |

**O0 総合**: **設計凍結** — O1/O2 完了。**Gate O2 NO_GO** — 本番反映・flag 切替は **Gate O2 GO 後**。

### 4.1 R#19 / §5.17.6.5 差分（plan.md 同期は O1）

| 項目                        | doctrine-integration-plan（現行）  | v3 O0 正本                                          |
| --------------------------- | ---------------------------------- | --------------------------------------------------- |
| 戦術束                      | 保守 · 分散 · **積極**（期待値系） | 保守 · 分散 · **積極**（参戦） · **勝負**（期待値） |
| v2.7 券種マトリクス「積極」 | 単勝 · 馬単                        | → **勝負**。積極 = 単勝 · 馬連 · ワイド             |
| PLAY 制約                   | PLAY × 積極禁止（構造担保）        | **PLAY × 勝負 UI 非表示**（Vol.VI §06 改訂）        |
| 正本化                      | `TacticProfile` 絶対定数           | **StandardRuntimeProfile + TacticDelta**            |

### 4.2 C#21（切替タイミング）

| 選択肢                                 | O0 合議                                                        |
| -------------------------------------- | -------------------------------------------------------------- |
| (A) doctrine 厳格（セッション/週固定） | **不採用**（O0）                                               |
| (B) 実装どおりレース毎自由             | 機能として維持                                                 |
| **(C) 中間案**                         | **採用** — 自由切替可 · UX で開始時固定を推奨 · 頻度は監視のみ |

### 4.3 後方互換（O0 確定）

| 入力                                       | O0 合議                                                                       |
| ------------------------------------------ | ----------------------------------------------------------------------------- |
| 保存 snapshot `pro_race_tactic=aggressive` | **v2 意味 = 勝負**として表示（ラベル「勝負（旧:積極）」可）。再予測は v3 キー |
| v3 以降 API/UI `aggressive`                | **新積極** — breaking change · UI/API **同一リリース必須**                    |
| PRO `gamble`                               | 第 4 戦術 **勝負**（v2 `_AGGRESSIVE` 実体の改称）                             |
| PLAY 内部 `gamble`                         | **変更なし**（all-in · doctrine 外）                                          |

### 4.4 O1 着手条件（O0 後）

1. 本 §4 + evidence の関係者レビュー（コメントのみ · 設計変更は O0 再合議）
2. O1 PR 系列: `extract_standard` · `TacticDelta` · `_GAMBLE` リネーム · 新 `_AGGRESSIVE` · PRO UI 4 戦術 · `strategy_mode` 配線
3. OpenAPI + frontend types · `PRO_RACE_TACTIC_HINTS` 更新
4. **O2 まで**: ~~`VANGUARD_TACTIC_PROFILE_V2` 維持~~ → **AUD-12 完了（2026-06-08）** · Operator 試用は [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md)

---

## 5. v2 計画との関係

| 項目         | v2（完了）               | v3（O0）                                            |
| ------------ | ------------------------ | --------------------------------------------------- |
| 戦術数       | 3（保守/分散/積極）      | **4**（保守/分散/積極/勝負）+ 標準                  |
| 正本         | `TacticProfile` 絶対定数 | **Standard + `TacticDelta`**（方針）                |
| `aggressive` | 期待値最大化             | **`gamble` へ移行** · `aggressive` は参戦機会最大化 |
| 実装         | 2026-05-30 staging GO    | **O0 設計のみ** — v2 コードは O1 まで維持           |

v2 の Gate 2 staging 判定は **v2 定義のまま有効**。v3 採用は **O2 合議後の別 GO** とする。

---

## 6. リスク（O0 時点）

| リスク                                            | 緩和                                                          |
| ------------------------------------------------- | ------------------------------------------------------------- |
| 名称変更で API クライアント・保存 snapshot が混乱 | design §3.3 移行期間 · OpenAPI deprecation 方針（O1）         |
| 新積極と v2 積極の混同                            | UI ラベル · `objective_mode` 分離 · evidence 命名 `v3_active` |
| preset だけ O1 先行                               | **禁止** — O1 計画で selector 同梱を必須化（§1.3）            |
| doctrine 5 束 vs UI 4 択                          | 標準は null · 実質 4 戦術（doctrine 本文どおり）              |

---

## 改訂履歴

| 日付       | 内容                                                                                                                                                                                                     |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-03 | 初版 — O0 起票 · Vol.III §07 積極/勝負分離 · Standard+Delta 方針                                                                                                                                         |
| 2026-06-03 | §4 合議チェックリスト確定 · evidence `tactic_preset_v3_o0_consensus_20260603.md`                                                                                                                         |
| 2026-06-03 | O1 完了 · O2 計画起票                                                                                                                                                                                    |
| 2026-06-03 | **O2 完了** — Gate O2 NO_GO 確定 · evidence [`tactic_preset_v3_o2_oof_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o2_oof_20260603.md)                                                      |
| 2026-06-03 | **Post-O2 完了** — §6.1 合議 · drift · Delta · Gate 再評価 `go_candidate` · evidence [`tactic_preset_v3_post_o2_gate_20260603.md`](../../../analysis/evidence/tactic_preset_v3_post_o2_gate_20260603.md) |
| 2026-06-03 | **O3 合議** — Gate O2 **条件付き staging GO** 確定 · evidence [`tactic_preset_v3_o3_council_minutes_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o3_council_minutes_20260603.md)            |
