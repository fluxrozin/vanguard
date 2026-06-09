# Doctrine Integration Gate 3 / P9 — 部分合議準備パック — 2026-05-27

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                                          |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **Gate 3 部分合議** — P9 pace_scenario Brier 参考値 waiver（案 A）のみ                                                                                                        |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                                        |
| 正本   | Plan §5.9 / §7.2、checklist §3.3.1、runbook §9                                                                                                                                |
| 本書   | **合議前配布用**。決議は [議事録](./doctrine_integration_gate3_p9_council_minutes_20260527.md) / [ballot](./doctrine_integration_gate3_council_ballot_20260527.md) に記録する |

**スコープ外（本合議では判定しない）**

- Gate 3 **正式通過判定**（P8 / P5 v0.2 / P11 等の全条件）— 層 A forward 週到達後
- Vol.II §06 閾値改訂（案 B/C）— 本合議では **不採用**

**既完了**: P9 Phase 1 学習 — [phase1](./doctrine_integration_P9_phase1_20260527.md) / Brier ablation — [ablation](./doctrine_integration_P9_brier_ablation_20260527.md)

---

## 2. 背景

Phase 1 OOF Brier **0.328**（参考 < 0.20 未達）。ablation では `threshold_relaxed_middle` で Brier **0.160** 達成可能だが、実質 **2 有効クラス**（MIDDLE / HIGH のみ）に収束し、5 値契約（Vol.II §06 / DECISION READ 01/02）との整合が損なわれる。

race-meta は **Decision READ 補助**（per-horse Layer1 入力禁止は [Phase 2 prep](./doctrine_integration_P9_phase2_prep_20260527.md) で担保済み）。

---

## 3. 決議事項 — G3-P9-1: pace_scenario Brier 参考値の扱い

### 3.1 オプション一覧

| 案    | 内容                                                                                                    | 推奨   |
| ----- | ------------------------------------------------------------------------------------------------------- | ------ |
| **A** | **既定 5 値閾値を維持**；Brier < 0.20 は **参考値のみ**（ハードゲートにしない）；Phase 2 配線を proceed | **✅** |
| B     | relaxed 閾値を採用し Vol.II §06 / `race_meta_labels.py` を改訂                                          | —      |
| C     | 3 値分類（FAST/MIDDLE/SLOW）へ契約変更 + Decision READ 閾値再定義                                       | —      |

### 3.2 推奨案 A の根拠

| 項目          | 内容                                                                               |
| ------------- | ---------------------------------------------------------------------------------- |
| Brier 0.328   | 5 値不均衡（SUPER_SLOW 0 件等）下の baseline；class_weight / 3 値 merge は改善せず |
| relaxed 0.160 | 希少クラス消滅による見かけ改善 — 5 値意味が薄れる                                  |
| 役割          | race-meta は Decision READ 01/02 **補助**；Gate 3 本体は P8 / P5 v0.2 / P11        |
| 評価移行      | Phase 2 配線後に Decision 寄与で評価（OOF Brier 単独ハードゲートから卒業）         |

### 3.3 合議用チェックリスト（案 A 可決時）

| #   | 条件                                                       | 状態      |
| --- | ---------------------------------------------------------- | --------- |
| 1   | Phase 1 OOF Brier 記録（0.328）                            | ✅        |
| 2   | Brier ablation 完走（案 A/B/C 比較）                       | ✅        |
| 3   | per-horse Layer1 入力禁止（`banned_feature_columns.json`） | ✅        |
| 4   | Brier < 0.20 を参考値 waiver（ハードゲート除外）           | 📋 本合議 |
| 5   | Phase 2 Decision 配線 proceed                              | 📋 可決後 |
| 6   | Gate 3 正式判定は層 A forward 待ち                         | ⏳        |

---

## 4. 条件・フォローアップ（案 A 可決時）

1. **Vol.II §06 閾値は改訂しない** — 案 B/C は次クォーター再検討
2. **Phase 2 着手**: `decision_race_meta_wiring.py` 配線 + 学習済みモデル接続（[Phase 2 prep](./doctrine_integration_P9_phase2_prep_20260527.md)）
3. **Gate 3 正式**: P9 Brier 行は waiver 充足；P8 / P5 / P11 等は未判定
4. **Phase 2 完了後**: DECISION READ 01/02 スコア寄与を evidence に保存し Gate 3 正式合議材料とする

---

## 5. 反映先

| 決議          | 更新先                                                                                    |
| ------------- | ----------------------------------------------------------------------------------------- |
| G3-P9-1 可決  | checklist §3.3.1 P9 Brier 行、§4 部分合議節、runbook §9.5                                 |
| 議事録        | [gate3_p9_council_minutes](./doctrine_integration_gate3_p9_council_minutes_20260527.md)   |
| ablation 参照 | [P9_brier_ablation](./doctrine_integration_P9_brier_ablation_20260527.md) §合議推奨を確定 |

---

## 6. 参加者・配布物

### 6.1 三者合議

| 役割         | 事前確認事項                                       |
| ------------ | -------------------------------------------------- |
| 運用責任者   | Phase 2 配線後の週次監視負荷                       |
| モデル責任者 | ablation 数値・5 値契約維持の妥当性                |
| 思想責任者   | DECISION READ 補助定位と Tenet iii（σ 管理）の整合 |

### 6.2 添付資料

| #   | 資料             | パス                                                                                                            |
| --- | ---------------- | --------------------------------------------------------------------------------------------------------------- |
| 1   | 本パック         | 本ファイル                                                                                                      |
| 2   | Phase 1 evidence | [P9_phase1](./doctrine_integration_P9_phase1_20260527.md)                                                       |
| 3   | Brier ablation   | [P9_brier_ablation](./doctrine_integration_P9_brier_ablation_20260527.md)                                       |
| 4   | Phase 2 prep     | [P9_phase2_prep](./doctrine_integration_P9_phase2_prep_20260527.md)                                             |
| 5   | checklist §3.3.1 | [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) |
| 6   | runbook §9       | [doctrine-integration-runbook.md](../../history/plans/doctrine-integration/doctrine-integration-runbook.md)     |

---

## 7. 関連コマンド

```bash
uv run task analysis:race-meta-brier-ablation -- --start 2024-01-01 --end 2025-12-31
uv run pytest tests/unit/analysis/test_race_meta.py -v
```
