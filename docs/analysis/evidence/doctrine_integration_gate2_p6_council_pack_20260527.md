# Doctrine Integration Gate 2 / P6 — 部分合議準備パック — 2026-05-27

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                                          |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **Gate 2 部分合議** — P6 SKIP filter 数値条件 waiver（案 D）のみ                                                                                                              |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                                        |
| 正本   | Plan §5.6 / §7.2、checklist §3.2.1、runbook §6                                                                                                                                |
| 本書   | **合議前配布用**。決議は [議事録](./doctrine_integration_gate2_p6_council_minutes_20260527.md) / [ballot](./doctrine_integration_gate2_council_ballot_20260527.md) に記録する |

**スコープ外（本合議では判定しない）**

- Gate 2 **正式通過判定**（P3 / P4 Firm / P10 / P12 等の全条件）— 層 A forward 週到達後
- P6 Prod GO — SKIP 含有週の Shadow replay 完了まで **延期**

**既完了の関連合議**: Gate 1 セッション A（2026-05-25）— [minutes](./doctrine_integration_gate1_council_minutes_20260525.md)

---

## 2. 背景

P6 `race_type_filter_enabled=true` Phase 2 Shadow は層 B replay（w06–w14）で **配線 PASS** 済み。しかし SKIP（障害 `track_cd` 30–49・地方 `jra_track=false`）レースが **DB 全期間 0 件** のため、Gate 2 §3.2.1「SKIP filter 4 週効果」の数値検証が不可能である。

拡張プローブ: [P6 Phase 2 Shadow supplement](./doctrine_integration_P6_phase2_shadow_supplement_20260527.md)

---

## 3. 決議事項 — G2-P6-1: SKIP filter 数値条件 waiver

### 3.1 オプション一覧

| 案    | 内容                                                                                         | 推奨   |
| ----- | -------------------------------------------------------------------------------------------- | ------ |
| A     | Gate 2 不通過扱い — SKIP 週 DB 到達まで P6 ブロック                                          | —      |
| B     | 合成データ / モックで 4 週効果を擬似検証                                                     | —      |
| C     | SKIP filter を Gate 2 条件から **恒久除外**（思想改訂）                                      | —      |
| **D** | **waiver**: 配線確認済みを Gate 2 条件充足とみなし、数値効果は **次クォーター forward 待ち** | **✅** |

### 3.2 推奨案 D の根拠

| 項目       | 内容                                                                                                  |
| ---------- | ----------------------------------------------------------------------------------------------------- |
| 配線       | Merge GO 単体テスト + [Phase 2 Shadow](./doctrine_integration_P6_phase2_shadow_20260527.md) 層 B PASS |
| DB 状況    | `probe-p6-skip-races` 全期間スキャン 0 件；`jra_track` 列なし（JV JRA 正本 DB）                       |
| 先例       | P17 Stage 5 — DB 未到達で数値ゲート不可 → 次クォーター合議持ち越し                                    |
| リスク緩和 | 週次 `probe-p6-skip-races` で SKIP 週到達を検知 → 到達週 Shadow replay → Prod GO 再合議               |

### 3.3 合議用チェックリスト（案 D 可決時）

| #   | 条件                                           | 状態                      |
| --- | ---------------------------------------------- | ------------------------- |
| 1   | P6 `classify_race_type` 実装 + 単体テスト PASS | ✅                        |
| 2   | Phase 2 Shadow 層 B replay PASS                | ✅                        |
| 3   | SKIP 含有週の ROI/DD 数値効果                  | ⏳ DB 未到達 — **waiver** |
| 4   | 再評価トリガ（probe 週次）を runbook §6 に明記 | 📋 本合議後               |
| 5   | Gate 2 正式判定は層 A forward 待ち             | ⏳                        |

---

## 4. 条件・フォローアップ（案 D 可決時）

1. **P6 Prod GO は延期** — SKIP 含有週で Shadow replay + 三者再合議まで本番 `race_type_filter_enabled=true` は不可
2. **週次プローブ**: `uv run task analysis:probe-p6-skip-races`（`track_cd` 30–49 出現検知）
3. **到達週アクション**: 層 B replay → 効果 evidence 起票 → Prod GO 合議
4. **Gate 2 正式**: waiver は §3.2.1 の **1 行のみ** 充足。他条件（P3 / n_bets / P12 等）は層 A forward 後に判定

---

## 5. 反映先

| 決議         | 更新先                                                                                  |
| ------------ | --------------------------------------------------------------------------------------- |
| G2-P6-1 可決 | checklist §3.2.1 P6 SKIP 行、§4 部分合議節、runbook §6.5–§6.6                           |
| 議事録       | [gate2_p6_council_minutes](./doctrine_integration_gate2_p6_council_minutes_20260527.md) |
| Gate 2 準備  | [gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md) §6 行         |

---

## 6. 参加者・配布物

### 6.1 三者合議

| 役割         | 事前確認事項                                      |
| ------------ | ------------------------------------------------- |
| 運用責任者   | probe 週次実行権限・SKIP 週到達時の Shadow 手順   |
| モデル責任者 | supplement プローブ数値・配線 PASS 証跡の妥当性   |
| 思想責任者   | SKIP 除外が Tenet（機会損失受容 #16）と整合するか |

### 6.2 添付資料

| #   | 資料              | パス                                                                                                            |
| --- | ----------------- | --------------------------------------------------------------------------------------------------------------- |
| 1   | 本パック          | 本ファイル                                                                                                      |
| 2   | P6 Merge GO       | [P6_merge_go](./doctrine_integration_P6_merge_go_20260525.md)                                                   |
| 3   | Phase 2 Shadow    | [P6_phase2_shadow](./doctrine_integration_P6_phase2_shadow_20260527.md)                                         |
| 4   | SKIP 拡張プローブ | [P6_supplement](./doctrine_integration_P6_phase2_shadow_supplement_20260527.md)                                 |
| 5   | Gate 2 rehearsal  | [gate2_rehearsal](./doctrine_integration_gate2_rehearsal_20260527.md)                                           |
| 6   | Gate 2 正式準備   | [gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md)                                       |
| 7   | checklist §3.2.1  | [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) |

---

## 7. 関連コマンド

```bash
uv run task analysis:probe-p6-skip-races
uv run task analysis:probe-doctrine-forward-weeks
uv run pytest tests/unit/analysis/test_classify_race_type.py -v
```
