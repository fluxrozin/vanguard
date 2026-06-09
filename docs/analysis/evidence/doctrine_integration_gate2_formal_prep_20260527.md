# Doctrine Integration Gate 2 正式判定 — 準備テンプレート — 2026-05-27

## 概要

checklist §3.2.1 の Gate 2 通過条件について、**層 A forward 待ち** vs **層 B 事前計算可能** を整理する。正式判定証跡は `doctrine_integration_gate2_<yyyymmdd>.md` に起票する。

## §3.2.1 通過条件チェックリスト

| #   | 条件                             | 層  | 事前計算              | forward 待ち          | 現状                                                                                                                                                                                                                                                                                                                                                                                |
| --- | -------------------------------- | --- | --------------------- | --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | P3 Cell A- skip が事後不的中     | B   | WF replay + 事後着順  | forward 再評価        | **G2-P3-2 waiver 可決** — forward W1–W4 — [P3 minutes](doctrine_integration_gate2_p3_council_minutes_20260527.md)                                                                                                                                                                                                                                                                   |
| 2   | P3 Cell B+ boost が ROI 改善傾向 | B   | 同上                  | —                     | **層 B 補完済** — mid4 で 1/4 週が P3>B+ ROI・平均 delta +0.003（参考）— [supplement](doctrine_integration_gate2_p3_layer_b_supplement_20260527.md) / [rehearsal](doctrine_integration_gate2_rehearsal_20260527.md)                                                                                                                                                                 |
| 3   | P3 Cell C- skip が過剰でない     | B   | zone 集計             | —                     | rehearsal **w06–w14**: Cell C- 相当 skip **6–8→0/週**・過剰 skip の兆候なし（正式は層 A 待ち）— 同上                                                                                                                                                                                                                                                                                |
| 4   | P3 Zone Brier/ECE ≥ 現行         | B   | OOF / calibration CSV | forward 週次          | **G2-P3-3 waiver 可決** — P2 WF 層 B 参考 — [P3 minutes](doctrine_integration_gate2_p3_council_minutes_20260527.md)                                                                                                                                                                                                                                                                 |
| 5   | P3 計算時間 ≤ 現行 × 1.3         | B   | ベンチマーク          | —                     | **層 B PASS** — w10: prod 2.72s / P3 KL 2.77s（比 1.02）— [supplement](doctrine_integration_gate2_p3_layer_b_supplement_20260527.md)                                                                                                                                                                                                                                                |
| 6   | P6 SKIP filter 4 週効果          | A+B | replay                | **SKIP 週 DB 未到達** | **2026-05-27 部分合議 案 D waiver 可決** — 配線充足・数値は forward 待ち — [minutes](doctrine_integration_gate2_p6_council_minutes_20260527.md) / [supplement](doctrine_integration_P6_phase2_shadow_supplement_20260527.md)                                                                                                                                                        |
| 7   | P6 n_bets ≥ 150                  | A   | 週次集計              | forward 週            | w23 未到達                                                                                                                                                                                                                                                                                                                                                                          |
| 8   | P10 SHAP 方向整合                | B   | Layer1 SHAP           | —                     | **2026-05-27 部分合議 案 B 可決** — #8 **部分充足**（counts のみ Layer1；one-hot 除外）— [minutes](doctrine_integration_gate2_p10_council_minutes_20260527.md) / [batch](doctrine_integration_P10_prev_loss_ablation_batch_20260527.md) / [counts-only 採用案](doctrine_integration_P10_counts_only_layer1_adoption_20260527.md) / **実装** `eaba4bd`（母艦 TOML counts-only 反映） |
| 9   | P12 NO_BET 三発火源透明化        | A   | 週次 JSON             | forward 週            | 配線済み                                                                                                                                                                                                                                                                                                                                                                            |
| 10  | P4 Firm Soft 比 ROI/DD           | B   | portfolio replay      | —                     | Firm 候補 TOML 起票済 [prep](../doctrine_integration_P4_firm_shadow_prep_20260527.md)                                                                                                                                                                                                                                                                                               |

## 層 A forward データが必要な項目

- **層 A 週次**: W1–W4（2026w23–w26）の DB 出走 + `artifacts/monitoring/mvp_weekly/<week>.json`
- **P6 n_bets / SKIP 効果**: SKIP 含有週または forward 4 週
- **P12 週次レポート**: `doctrine_alignment` / NO_BET 内訳の実週次
- **P17 新 PRO 統計 1 週**: Stage 5 完了条件 #2（w23 到達後）

## 層 B で事前計算可能な項目

- P3 Zone × KL Cell 別 skip/boost 件数・事後 ROI（過去週 replay）
- P3 Brier/ECE（OOF 予測 + calibration）
- P4 Firm vs Soft portfolio sim（`run_doctrine_gate2_rehearsal`）
- P10 敗因特徴量 SHAP（Layer1 学習行列）
- P6 配線確認（単体テスト + Shadow TOML merge）

## 2026-05-27 プローブ状況

```json
{
  "db_ready_count": 0,
  "first_db_ready_week": null,
  "w1_ready": false
}
```

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（**2026-05-27T19:13 JST** 再プローブ・変更なし）

**w22 / w23**: DB 0 行 — 層 A weekly (`scripts/run_doctrine_layer_a_weekly.sh`) は **未実行**（データ未到達のため正しい）。

**P10 母艦 counts-only**: 合議案 B に基づき Layer1 母艦 TOML へ counts 3 列のみ反映 — commit **`eaba4bd`**（`feat: P10 前走敗因 counts-only を Layer1 母艦に反映する`）。one-hot 6 列は Layer1 から除外済。`loss_trouble_count_3runs` 符号は Gate 3 で再 ablation。

**定期監視**（2026-05-27）: 短スロット一括で `monitor-p17-stage5` / `probe-doctrine-forward-weeks` / `probe-p6-skip-races` を再実行 — [batch evidence](doctrine_integration_short_slot_batch_20260527.md)。P6 SKIP 週は `any_skip=false`。P17 HTTP は API 未起動で **000**（Docker 停止時）。

## Gate 2 合議前タスク

1. [x] 層 B: `scripts/run_doctrine_gate2_rehearsal.py` で P3/P4 数値を一括再生成 — [rehearsal](doctrine_integration_gate2_rehearsal_20260527.md)
2. [x] P3 計算時間ベンチマーク（portfolio audit × w10）— [supplement](doctrine_integration_gate2_p3_layer_b_supplement_20260527.md)
3. [x] P3 Cell B+ ROI 層 B 集計 — 同上（正式は forward 前の参考）
4. [ ] forward 週到達後: 層 A weekly + P6 SKIP 週再 replay
5. [ ] 本テンプレートを `doctrine_integration_gate2_<判定日>.md` にコピーし判定結果を記入

## 部分合議（2026-05-27）

- P6 SKIP filter — **案 D waiver 可決**（Gate 2 正式は未判定）— [pack](doctrine_integration_gate2_p6_council_pack_20260527.md) / [minutes](doctrine_integration_gate2_p6_council_minutes_20260527.md) / [ballot](doctrine_integration_gate2_council_ballot_20260527.md)
- P10 SHAP #8 — **案 B 可決**（#8 部分充足・counts のみ Layer1）— [minutes](doctrine_integration_gate2_p10_council_minutes_20260527.md) / [pack](doctrine_integration_gate2_p10_council_pack_20260527.md)
- **P3 Prod GO** — **2026-05-27 可決**（G2-P3-1 本番 ON + #1/#4 forward waiver）— [minutes](doctrine_integration_gate2_p3_council_minutes_20260527.md) / [prod go](doctrine_integration_P3_prod_go_20260527.md) / [pack](doctrine_integration_P3_prod_go_council_pack_20260527.md)

## 参照

- [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §3.2.1 / §4.17a
- [gate2 rehearsal 20260527](doctrine_integration_gate2_rehearsal_20260527.md)
