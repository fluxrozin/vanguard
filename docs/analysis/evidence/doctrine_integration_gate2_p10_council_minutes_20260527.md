# Doctrine Integration Gate 2 / P10 — 部分合議 議事録 — 2026-05-27

**準備資料**: [gate2_p10_council_pack](./doctrine_integration_gate2_p10_council_pack_20260527.md)  
**決議票**: [gate2_p10_council_ballot](./doctrine_integration_gate2_p10_council_ballot_20260527.md)

---

## 開催情報

| 項目       | 内容                                                         |
| ---------- | ------------------------------------------------------------ |
| 合議日時   | 2026-05-27                                                   |
| セッション | **Gate 2 部分合議**（P10 SHAP / checklist §3.2.1 #8 のみ）   |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**可決**） |
| 権限       | ユーザー指示により推奨案 B を採用して合議を実施              |
| 正本       | Plan §5.10 / §5.8.3、checklist §3.2.1 #8、runbook §10.6      |

**Gate 2 正式判定**: **未実施** — 層 A forward 週（W1=2026w23 以降）到達後。本議事録は **#8 の部分合議** のみを扱う。

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議

| ID           | 論点                                           | 結果     |
| ------------ | ---------------------------------------------- | -------- |
| **G2-P10-1** | P10 Gate 2 #8 — **案 B（counts のみ Layer1）** | **可決** |
| G2-FULL      | Gate 2 正式通過                                | **延期** |

### G2-P10-1 補足

| 項目                       | 内容                                                                                                                                                                                                                                      |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 根拠                       | 7 本 Layer1 ablation 完走 — [batch](./doctrine_integration_P10_prev_loss_ablation_batch_20260527.md)。one-hot 6 値は符号付き SHAP **すべてプラス**（思想と不一致）。`loss_pace_count_3runs` / `loss_position_count_3runs` は **マイナス** |
| 可決内容                   | Gate 2 #8 を **部分充足** とする — Layer1 学習列は **counts 3 列のみ**採用。one-hot 6 列は **Layer1 から除外**（`loss_reason_taxonomy` 実装・Decision READ 用コードは温存）                                                               |
| one-hot SHAP               | 6 値の符号検査は Layer1 導入の **ゲートから除外**（再導入時は SHAP マイナス確認 + 1 列 ablation + 再合議）                                                                                                                                |
| `loss_trouble_count_3runs` | 符号わずかにプラス — **Gate 3** で再 ablation または Decision 寄せを判定（本合議では Layer1 採用は維持）                                                                                                                                  |
| 本番反映                   | 母艦 TOML / デフォルトフラグの PR 完了まで prod Layer1 に counts を載せない                                                                                                                                                               |
| 実装 PR 期限               | **2026-06-10** 目安（母艦 `layer1_pure` 既定・runbook §10.3 同期）                                                                                                                                                                        |

### 否決案の整理

| 案    | 不採用理由                                                                          |
| ----- | ----------------------------------------------------------------------------------- |
| A     | counts は思想方向と整合；実装投資を無駄にする                                       |
| C     | 符号問題を先送りにし、同じ論点が四半期ごとに再発する                                |
| D     | one-hot の逆符号を見逃し、§5.8.3 SHAP 監視原則と矛盾                                |
| E単独 | #8 が宙吊りになる；taxonomy 再設計は B と独立フォローでよい                         |
| B+E   | 本合議では **B のみ可決**；taxonomy 再設計は次クォーター follow-up として別途起票可 |

---

## 条件・フォローアップ

1. [ ] 母艦 TOML / `include_prev_loss_*` 既定を案 B に合わせる PR（期限 2026-06-10 目安）
2. [ ] `loss_trouble_count_3runs` — Gate 3 evidence で符号再確認
3. [ ] one-hot を Layer1 に戻す場合は禁止（再合議 + ablation 必須）
4. [ ] 四半期 SHAP 監視に counts 3 列を追加（Plan §5.8.3）
5. [ ] Gate 2 正式: 層 A forward 到達後 [gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md) で全条件判定
6. [x] waiver は §3.2.1 #8 行 **のみ** 部分充足；他行は未判定のまま

---

## 事後反映

- [x] checklist §3.2.1 #8 — 部分充足 + 議事録リンク
- [x] checklist §4.17e — 合議実施・案 B 可決
- [x] [gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md) — 行 #8 更新
- [x] runbook §10.6 — 案 B 追記
- [x] counts-only 採用案メモ — [adoption](doctrine_integration_P10_counts_only_layer1_adoption_20260527.md)
- [ ] 母艦 TOML PR
- [ ] Gate 2 正式判定（層 A forward 待ち）
