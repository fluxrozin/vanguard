# Doctrine Integration Gate 2 正式判定 — 準備テンプレート — 2026-05-27

## 概要

checklist §3.2.1 の Gate 2 通過条件について、**層 A forward 待ち** vs **層 B 事前計算可能** を整理する。正式判定証跡は `doctrine_integration_gate2_<yyyymmdd>.md` に起票する。

## §3.2.1 通過条件チェックリスト

| #   | 条件                             | 層  | 事前計算              | forward 待ち          | 現状                                                                                                                                                                                                                         |
| --- | -------------------------------- | --- | --------------------- | --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | P3 Cell A- skip が事後不的中     | B   | WF replay + 事後着順  | —                     | rehearsal 証跡あり                                                                                                                                                                                                           |
| 2   | P3 Cell B+ boost が ROI 改善傾向 | B   | 同上                  | —                     | 要再集計                                                                                                                                                                                                                     |
| 3   | P3 Cell C- skip が過剰でない     | B   | zone 集計             | —                     | 要再集計                                                                                                                                                                                                                     |
| 4   | P3 Zone Brier/ECE ≥ 現行         | B   | OOF / calibration CSV | —                     | [P2 zone_share WF](../doctrine_integration_P2_zone_share_wf_20260525.md)                                                                                                                                                     |
| 5   | P3 計算時間 ≤ 現行 × 1.3         | B   | ベンチマーク          | —                     | 未計測                                                                                                                                                                                                                       |
| 6   | P6 SKIP filter 4 週効果          | A+B | replay                | **SKIP 週 DB 未到達** | **2026-05-27 部分合議 案 D waiver 可決** — 配線充足・数値は forward 待ち — [minutes](doctrine_integration_gate2_p6_council_minutes_20260527.md) / [supplement](doctrine_integration_P6_phase2_shadow_supplement_20260527.md) |
| 7   | P6 n_bets ≥ 150                  | A   | 週次集計              | forward 週            | w23 未到達                                                                                                                                                                                                                   |
| 8   | P10 SHAP 方向整合                | B   | Layer1 SHAP           | —                     | 部分完了                                                                                                                                                                                                                     |
| 9   | P12 NO_BET 三発火源透明化        | A   | 週次 JSON             | forward 週            | 配線済み                                                                                                                                                                                                                     |
| 10  | P4 Firm Soft 比 ROI/DD           | B   | portfolio replay      | —                     | Firm 候補 TOML 起票済 [prep](../doctrine_integration_P4_firm_shadow_prep_20260527.md)                                                                                                                                          |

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
  "generated_at": "2026-05-27T03:25:19+00:00",
  "db_ready_count": 0,
  "first_db_ready_week": null,
  "w1_ready": false
}
```

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

**w22 / w23**: DB 0 行 — 層 A weekly (`scripts/run_doctrine_layer_a_weekly.sh`) は **未実行**（データ未到達のため正しい）。

**定期監視**（2026-05-27）: `analysis:monitor-p17-stage5` / `analysis:probe-doctrine-forward-weeks` / `analysis:probe-p6-skip-races` 実行済。P6 SKIP 週は `any_skip=false`。

## Gate 2 合議前タスク

1. [ ] 層 B: `scripts/run_doctrine_gate2_rehearsal.py` で P3/P4 数値を一括再生成
2. [ ] P3 計算時間ベンチマーク（Decision scorer × 代表週）
3. [ ] forward 週到達後: 層 A weekly + P6 SKIP 週再 replay
4. [ ] 本テンプレートを `doctrine_integration_gate2_<判定日>.md` にコピーし判定結果を記入

## 部分合議（2026-05-27）

- P6 SKIP filter — **案 D waiver 可決**（Gate 2 正式は未判定）— [pack](doctrine_integration_gate2_p6_council_pack_20260527.md) / [minutes](doctrine_integration_gate2_p6_council_minutes_20260527.md) / [ballot](doctrine_integration_gate2_council_ballot_20260527.md)

## 参照

- [doctrine-integration-checklist.md](../../../work/plan/doctrine-integration-checklist.md) §3.2.1 / §4.17a
- [gate2 rehearsal 20260527](doctrine_integration_gate2_rehearsal_20260527.md)
