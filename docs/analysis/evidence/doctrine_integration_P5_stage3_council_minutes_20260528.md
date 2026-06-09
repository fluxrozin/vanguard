# Doctrine Integration P5 — Phase 5.D（Stage 3 本番起動）議事録 — 2026-05-28

**準備資料**: [stage3 council pack](./doctrine_integration_P5_stage3_council_pack_20260528.md)  
**決議票**: [stage3 council ballot](./doctrine_integration_P5_stage3_council_ballot_20260528.md)

---

## 開催情報

| 項目       | 内容                                                          |
| ---------- | ------------------------------------------------------------- |
| 合議日時   | 2026-05-28                                                    |
| セッション | **P5 Phase 5.D 合議**（Plan §5.5.4 / runbook §5.3 Phase 5.D） |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議）            |
| 権限       | pack 推奨案（D1 延期・D2/D3 予定値固定）を採用                |
| 正本       | checklist §3.4 / §4.17i、runbook §5.4                         |

**Gate 4 正式判定**: **未実施** — 層 A forward 連続4週 + P17 Stage 5 待ち。

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議

| ID             | 論点                                                    | 結果     |
| -------------- | ------------------------------------------------------- | -------- |
| **G4-P5-D0**   | Phase 5.D 合議パック・overlay 準備完了                  | **可決** |
| **G4-P5-D1**   | 本番 `decision_score_threshold > 0` 反映（**Prod GO**） | **延期** |
| **G4-P5-D2**   | Stage 3 候補閾値 **0.05** を合議予定値に固定            | **可決** |
| **G4-P5-D3**   | 本番モデル **`v0_2`** を Prod 候補に固定                | **可決** |
| **G4-P5-D4**   | Plan §5.5.4 条件 #1（Brier・FNR）層 B 充足を記録        | **可決** |
| **G4-P5-FULL** | Gate 4 正式通過判定                                     | **延期** |

---

## G4-P5-D1 延期 — 補足

| 項目            | 内容                                                                                                                                                                                                                                |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 根拠            | Plan §5.5.4 条件 **#2–4 未充足** — [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md) mid4 gate 未達 / [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md) ROI 付き再解析は層 A 待ち |
| 層 A ブロッカー | w23–w26 DB **0 行**（forward プローブ）                                                                                                                                                                                             |
| 本番 TOML       | **`decision_score_threshold=0` 維持** — overlay は参照用のみ（未マージ）                                                                                                                                                            |
| 再開            | **G4-P5-D1-R1** — w23 到達後 **連続4週** PASS + adoption gate + disagreement 再実行後                                                                                                                                               |
| 加速トラック    | P5 Stage 3 は **4 週短縮不可**（Plan §4.7.6）                                                                                                                                                                                       |

### §5.5.4 四条件 — 本合議での判定

| #   | 条件                        | 本合議判定 | 根拠                                                                          |
| --- | --------------------------- | ---------- | ----------------------------------------------------------------------------- |
| 1   | Brier・ECE 劣化なし         | **PASS**   | [全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md) / FNR 0% |
| 2   | thr 0.05/0.10/0.20 で gate  | **延期**   | mid4 gate 未達 — 層 A 4 週                                                    |
| 3   | ROI/n_bets トレードオフ受容 | **延期**   | forward 週次 + 再合議                                                         |
| 4   | disagreement 思想的妥当性   | **延期**   | 層 B テンプレ完了 — ROI 付き再解析待ち                                        |

---

## G4-P5-D2 / D3 — 補足

| 項目           | 固定値                                                                                                 |
| -------------- | ------------------------------------------------------------------------------------------------------ |
| 閾値           | **0.05**（runbook §5.3 既定。D1-R1 可決時に overlay どおり反映）                                       |
| モデル         | `artifacts/decision_dataset/p5_fnr_shadow_v0_2_20260527/decision_lgbm_v0_2.pkl`                        |
| overlay        | [`portfolio_prod_decision_overlay.toml`](../../configs/portfolio/portfolio_prod_decision_overlay.toml) |
| フォールバック | thr **0.10** へ段階下げは runbook §5.6 に従い **運用中** FNR 悪化時のみ                                |

**v0_2_race_meta** は Brier 僅差改善だが、本合議では **v0_2 を Prod 候補に固定**し、race_meta 版は次クォーター ablation とする。

---

## フォローアップ

1. ~~Phase 5.D 第一合議~~ — 本議事録（D1 延期・D2/D3 固定）
2. 日次 `uv run task analysis:probe-doctrine-forward-weeks` — w23 到達監視
3. w23 到達後: `bash scripts/run_doctrine_layer_a_weekly.sh 2026w23` 起動 → **連続4週**
4. 4 週完了後: `p5-stage2-adoption-gate-report` / `p5-disagreement-shadow-report` 再実行
5. **G4-P5-D1-R1** 合議 — Prod GO 可否（四条件再確認）
6. D1-R1 可決時: `budget_profile_5000_180000.toml` 反映 + Prod GO evidence 起票

---

## 関連リンク

- [HAND-P5-1](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)
- [stage3 pack](./doctrine_integration_P5_stage3_council_pack_20260528.md)
- [gate4 formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)
- [checklist §4.17i](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
