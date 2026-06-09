# Doctrine Integration P17 — 次クォーター handover 骨格 — 2026-05-27

## 概要

Plan §5.17.6.3 / checklist §6 に基づき、**新 PRO mode 統計の採用ゲート PASS / FAIL 確定**を次クォーター四半期合議へ引き継ぐための handover 骨格である。Gate 4 通過判定では「P17 リリース完了 + 新統計 forward 観察体制確立」までを射程とし、統計採用ゲートの数値確定は本書のフォローアップで行う。

## 引き継ぎ理由

| 項目         | 内容                                                                                                                                                                 |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Stage 5 観察 | 1 週のみでは n_bets ≥ 150 を満たさない可能性が高い — [kickoff](./doctrine_integration_P17_stage5_kickoff_20260527.md)                                                |
| forward 週   | 層 A W1=2026w23（2026-06-01）— DB 未到達のため PRO 週次 JSON 未生成                                                                                                  |
| Gate 4 合議  | 新統計採用ゲート確定を **次クォーター持ち越し** と明記 — [stats deferral minutes](./doctrine_integration_gate4_p17_stats_deferral_minutes_20260528.md)（2026-05-28） |

## 本期完了済み（引き継ぎ不要）

| 項目             | 証跡                                                                                 |
| ---------------- | ------------------------------------------------------------------------------------ |
| Stage 4 リリース | [Stage 4](./doctrine_integration_P17_stage4_release_20260527.md) — PR #6 @ `9711d3f` |
| Legacy 410       | [prod verify](./doctrine_integration_P17_prod_legacy_410_verify_20260527.md)         |
| HTTP 監視        | [monitor](./doctrine_integration_P17_stage5_monitor_20260527.md)                     |
| 運用方針         | [legacy UI ops](./doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)         |
| PRO/PLAY 分離    | pytest 2 passed — kickoff §Stage 5                                                   |

## 次クォーターで確定する項目

| #   | 項目                             | 完了条件                                         | 担当            |
| --- | -------------------------------- | ------------------------------------------------ | --------------- |
| 1   | 新 PRO 統計 n_bets ≥ 150         | `artifacts/monitoring/mvp_weekly/<week>.json`    | 運用 + Backend  |
| 2   | PLAY mode 混入ゼロ               | 週次 JSON + `pro_mode_stats_filter`              | Backend         |
| 3   | 旧 API アクセス 0 件（410 のみ） | API アクセスログ 4 週連続                        | 運用            |
| 4   | `/legacy` アクセス実質ゼロ       | フロントログ — 削除 GO 判定                      | 運用 + Frontend |
| 5   | 採用ゲート PASS / FAIL           | `operations-guide.md` §5.2.0.2 項 5 — 四半期合議 | 三者合議        |
| 6   | Storybook 導入（Stage 2 延期分） | Stage 3 follow-up PR — checklist §5.5            | Frontend        |

## 再開トリガ

1. **層 A forward 週到達** — `uv run task analysis:probe-doctrine-forward-weeks` で `w1_ready=true`
2. **最初の PRO 週次 JSON 生成** — `artifacts/monitoring/mvp_weekly/2026w23*.json`（週ラベルは probe 正本に従う）
3. **4 週連続観察完了** — Stage 5 条件 #2–#5 を週次で `[x]` 化

## 次クォーター合議アジェンダ（草案）

1. 新 PRO 統計 — 採用ゲート PASS / FAIL 確定
2. `/legacy` ルート削除 GO / NO-GO
3. Storybook follow-up 優先度
4. 合議事項 #19（最大連敗事前開示）— Stage 2 follow-up 組込み可否
5. 合議事項 #20（第 3 vessel）— 1 四半期安定運用後の再検討

## 正本・監視コマンド

```bash
# forward 週プローブ（日次）
uv run task analysis:probe-doctrine-forward-weeks

# Stage 5 HTTP 監視（デプロイ後）
uv run task quality:frontend  # PLAY 分離 pytest 含む
```

正本 probe: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

## checklist 反映

- [x] §6 P17 next_quarter handover 起票 — 本書
- [x] §3.4.1 #10 Gate 4 議事録明記 — [stats deferral minutes](./doctrine_integration_gate4_p17_stats_deferral_minutes_20260528.md)（2026-05-28）
- [x] §4.17j Gate 4 部分合議節 — 同上
- [ ] §6 P17 Stage 5 観察完了 — forward 週到達後
- [ ] §6 P17 採用ゲート PASS/FAIL — 次クォーター四半期合議（暫定 2026-09）

## 参照

- [P17 kickoff pack](./doctrine_integration_P17_kickoff_pack_20260525.md)
- [Stage 5 kickoff](./doctrine_integration_P17_stage5_kickoff_20260527.md)
- [gate4 formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)
- [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §6
