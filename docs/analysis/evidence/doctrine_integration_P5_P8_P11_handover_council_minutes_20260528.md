# Doctrine Integration P5 / P8 / P11 — 着手判定議事録 — 2026-05-28

**準備資料**: [handover council pack](./doctrine_integration_P5_P8_P11_handover_council_pack_20260528.md)  
**決議票**: [handover council ballot](./doctrine_integration_P5_P8_P11_handover_council_ballot_20260528.md)

---

## 開催情報

| 項目       | 内容                                                         |
| ---------- | ------------------------------------------------------------ |
| 合議日時   | 2026-05-28                                                   |
| セッション | **P5 / P8 / P11 着手判定合議**（G2-P3-4 フォロー）           |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**可決**） |
| 権限       | pack 推奨案 A（3 Phase 一括可決）を採用                      |
| 正本       | checklist §2、runbook §5.2 / §8.2 / §11.2                    |

**Gate 3 正式判定**: **未実施** — 層 A forward 週（W1=2026w23 以降）到達後。

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議

| ID             | 論点                                             | 結果     |
| -------------- | ------------------------------------------------ | -------- |
| **HAND-P5-1**  | P5 本番着手判定 — 層 B Phase 5.A–5.C 完了        | **可決** |
| **HAND-P8-1**  | P8 着手判定 — Phase 8.A–D + vi/vii 低寄与 waiver | **可決** |
| **HAND-P11-1** | P11 着手判定 — Pre-Off 骨格・配線・pre_off 学習  | **可決** |
| **HAND-FULL**  | Gate 3 正式通過判定                              | **延期** |

---

## HAND-P5-1 補足

| 項目                 | 内容                                                                                                                                                                                   |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 根拠                 | Stage 2 replay **16/16** — [sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)；FNR thr≤0.10 全週 <5% — [FNR](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) |
| 採用ゲート mid4      | w10–w13 **gate 未達**（ROI 0.75）— [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md) — **着手判定の block とはしない**、Stage 3 / Gate 4 で層 A 再評価       |
| 不一致解析           | 層 B テンプレ完了 — [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md)                                                                                          |
| **本番 threshold>0** | **本合議では触らない** — Phase 5.D / Gate 4 別合議（Plan §5.5.4 四条件）                                                                                                               |
| 本番 TOML            | `decision_score_threshold=0` **維持**                                                                                                                                                  |

---

## HAND-P8-1 補足

| 項目           | 内容                                                                                                                                                          |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 層 B 実装      | Phase 8.A–D **全完** — [8.D](./doctrine_integration_P8_odds_flow_signed_20260527.md) / [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md) |
| vi/vii         | **低寄与 waiver** — `style_consistency` rank 48/57、`rest_pattern` 52/57 — Layer1 温存・撤回不要                                                              |
| 凍結 iii・iv   | 調教タイム系 **未着手** — Plan §10 #6 遵守                                                                                                                    |
| 四半期フォロー | SHAP 方向監視を四半期合議議題に追加（runbook §8.4）                                                                                                           |

---

## HAND-P11-1 補足

| 項目          | 内容                                                                                                                                    |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 契約・配線    | [skeleton](./doctrine_integration_P11_pre_off_skeleton_20260527.md) / [connect](./doctrine_integration_P11_pre_off_connect_20260527.md) |
| 寄与上限 0.20 | `decision_scorer.apply_pre_off_score_adjustment` + 単体テスト PASS                                                                      |
| pre_off 学習  | Brier v0_1 同等 — [pre_off batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md)                                              |
| パドック報告  | **スコープ外** — Plan §5.11.1 低優先・未実装                                                                                            |
| 本番 Stage 3  | Gate 4 / P5 Stage 3 合議と連動 — forward 待ち                                                                                           |

---

## フォローアップ

1. checklist §2 — P5 / P8 / P11 着手判定 `[x]`
2. [readiness](./doctrine_integration_P8_P11_layer_b_readiness_20260527.md) — 合議完了追記
3. `uv run task analysis:probe-doctrine-forward-weeks` — w23 到達監視（日次）
4. ~~**Phase 5.D 合議パック**~~ — **2026-05-28 起票** — [stage3 pack](./doctrine_integration_P5_stage3_council_pack_20260528.md)（G4-P5-D1 Prod GO は層 A 4 週後）
5. Gate 3 正式 — w23–w24 連続2週 PASS 後

---

## 関連リンク

- [G2-P3-4](./doctrine_integration_gate2_p3_council_minutes_20260527.md)
- [gate3 formal prep](./doctrine_integration_gate3_formal_prep_20260527.md)
- [checklist §2](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
