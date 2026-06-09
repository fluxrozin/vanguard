# Doctrine Integration P5 / P8 / P11 — 着手判定合議準備パック — 2026-05-28

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                      |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **G2-P3-4 解禁後の着手判定合議** — checklist §2 の P5 / P8 / P11 3 行                                                                                     |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                    |
| 正本   | Plan §5.5 / §5.8 / §5.11、runbook §5.2 / §8.2 / §11.2、checklist §2                                                                                       |
| 根拠   | [G2-P3-4 minutes](./doctrine_integration_gate2_p3_council_minutes_20260527.md) / [readiness](./doctrine_integration_P8_P11_layer_b_readiness_20260527.md) |

**スコープ外（本合議では判定しない）**

- Gate 2 / Gate 3 / Gate 4 **正式通過判定**（層 A forward 待ち）
- P5 Phase **5.D** — 本番 `decision_score_threshold > 0` 反映（Gate 4 前提の別合議）
- P8 調教タイム系 iii・iv の解凍（Plan §10 #6 凍結）
- P11 パドック報告テキスト埋め込み（低優先・未実装）

---

## 2. 共通前提（3 制約 PASS）

| 制約 | 確認                                                              |
| ---- | ----------------------------------------------------------------- |
| 質   | Layer1 純粋契約・EV ゲートを緩めない — banned 列追加のみ          |
| 量   | ¼ Kelly / MILP / DD ガードレール維持 — 本合議は TOML 本番変更なし |
| 時間 | 層 B 完走済み — forward 待ち項目は waiver または延期で明示        |

**P3 Prod GO**: [prod go](./doctrine_integration_P3_prod_go_20260527.md) — **充足済**

**層 A ブロッカー**: w23–w26 DB 0 行（2026-05-27 プローブ）— 着手判定は **層 B 完了の記録**であり forward 到達を待たない

---

## 3. P5 — Decision 層段階配線（本番着手判定）

### 3.1 層 B 完了サマリ

| Phase | 状態 | 証跡                                                                                                                                                                                                                                      |
| ----- | ---- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 5.A   | ✅   | [prep](./doctrine_integration_P5_prep_20260527.md)                                                                                                                                                                                        |
| 5.B   | ✅   | [全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md) / [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)                                                                                            |
| 5.C   | ✅   | [stage2 sweep 16/16](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) / [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md) / [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md) |

### 3.2 論点

| #   | 論点                            | 層 B 事実                                                                           |
| --- | ------------------------------- | ----------------------------------------------------------------------------------- |
| 1   | v0.2 列・学習パイプライン       | OOF Brier v0_2 ≥ v0_1 — 全 OOF batch PASS                                           |
| 2   | FNR Shadow thr ≤ 0.10           | 全週 < 5% — [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) |
| 3   | Stage 2 replay                  | 16/16 OK                                                                            |
| 4   | 採用ゲート mid4（w10–w13）      | **gate 未達**（ROI 0.75・DD -1.19）— 記録済・**本番 GO 判定は層 A 待ち**            |
| 5   | 本番 `decision_score_threshold` | **0 のまま** — threshold>0 は Phase 5.D / Gate 4 別合議                             |

### 3.3 決議オプション — HAND-P5-1

| 案  | 内容                                                                                                            | 推奨                                  |
| --- | --------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| A   | **可決** — 層 B Phase 5.A–5.C 完了を着手判定 PASS とする。本番 threshold>0 は **Phase 5.D 延期**（Gate 4 前提） | **✅**                                |
| B   | 否決 — FNR 再検証まで着手判定保留                                                                               | —                                     |
| C   | 可決 + 即 threshold>0 本番反映                                                                                  | **禁止**（G2-P3-4・Plan §5.5.4 違反） |

---

## 4. P8 — 暗黙知 10 特徴量（着手判定）

### 4.1 層 B 完了サマリ

| Phase | 特徴量                       | 状態 | 証跡                                                                          |
| ----- | ---------------------------- | ---- | ----------------------------------------------------------------------------- |
| 8.A   | i `body_weight_z_3runs`      | ✅   | SHAP rank **19/57** top-30                                                    |
| 8.A   | ii `jockey_change_direction` | ✅   | 同上                                                                          |
| 8.B   | v `distance_change_signed`   | ✅   | top-25 SHAP                                                                   |
| 8.B   | vi `style_consistency`       | ✅   | 低寄与 — waiver                                                               |
| 8.B   | vii `rest_pattern`           | ✅   | 低寄与・`interval_days` 冗長 — waiver                                         |
| 8.C   | viii `prev_time_delta`       | ✅   | Brier 改善                                                                    |
| 8.C   | x `form_peak_index`          | ✅   | Brier 改善                                                                    |
| 8.D   | ix `odds_flow_signed`        | ✅   | Decision のみ — [8.D](./doctrine_integration_P8_odds_flow_signed_20260527.md) |
| 凍結  | iii・iv 調教タイム           | ✅   | 未着手 — Plan §10 #6 遵守                                                     |

詳細: [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md) / [gate3 rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md)

### 4.2 決議オプション — HAND-P8-1

| 案  | 内容                                                                                     | 推奨   |
| --- | ---------------------------------------------------------------------------------------- | ------ |
| A   | **可決** — Phase 8.A–D 層 B 完了を着手判定 PASS。vi/vii は **低寄与 waiver**（撤回不要） | **✅** |
| B   | vi/vii を Layer1 から撤回してから可決                                                    | —      |
| C   | 否決 — SHAP 深掘りまで保留                                                               | —      |

**フォロー**: SHAP 方向監視を四半期合議議題に追加（runbook §8.4 残項）

---

## 5. P11 — Pre-Off 情報チャネル（着手判定）

### 5.1 層 B 完了サマリ

| 項目                    | 状態 | 証跡                                                                     |
| ----------------------- | ---- | ------------------------------------------------------------------------ |
| `DecisionInputContract` | ✅   | [skeleton](./doctrine_integration_P11_pre_off_skeleton_20260527.md)      |
| dataset + scorer 配線   | ✅   | [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)        |
| 寄与上限 0.20           | ✅   | 単体テスト PASS                                                          |
| v0_2_pre_off 学習       | ✅   | [pre_off batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md) |
| パドック報告            | ⏸    | 未実装（本 Phase スコープ外）                                            |

### 5.2 決議オプション — HAND-P11-1

| 案  | 内容                                                                              | 推奨   |
| --- | --------------------------------------------------------------------------------- | ------ |
| A   | **可決** — 骨格 + 配線 + pre_off 学習を着手判定 PASS。本番 Stage 3 は Gate 4 待ち | **✅** |
| B   | 否決 — パドック報告実装まで保留                                                   | —      |

---

## 6. 推奨決議（一括）

| ID             | 論点                           | 推奨     |
| -------------- | ------------------------------ | -------- |
| **HAND-P5-1**  | P5 本番着手判定（§5.5 / §5.2） | **可決** |
| **HAND-P8-1**  | P8 着手判定（§5.8 / §8.2）     | **可決** |
| **HAND-P11-1** | P11 着手判定（§5.11 / §11.2）  | **可決** |
| **HAND-FULL**  | Gate 3 正式通過判定            | **延期** |

---

## 7. 事後タスク（可決後）

1. checklist §2 — P5 / P8 / P11 着手判定 `[x]`
2. [readiness](./doctrine_integration_P8_P11_layer_b_readiness_20260527.md) — 合議完了追記
3. gate3 formal prep §16 — 着手判定 `[x]`
4. [x] `execution-backlog.md` — P4 Hard 層 B 完了（gate10 未達・Firm 維持）/ 次優先は forward・G4-P5-D1-R1 — [hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md) / [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)
5. Phase 5.D 合議パック起票 — **Gate 4 前**（別セッション）

---

## 参照

- [G2-P3-4](./doctrine_integration_gate2_p3_council_minutes_20260527.md)
- [gate3 formal prep](./doctrine_integration_gate3_formal_prep_20260527.md)
- [checklist §2](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
