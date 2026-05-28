# Doctrine Integration — データ待ち前タスク一括（2・3・4）— 2026-05-28

## 概要

ユーザー依頼に基づき、DB 到達待ち期間の **§2 層 B+**・**§3 研究・合議準備**・**§4 ドキュメント・運用** を一括実行した。

## §2 層 B+

| ID   | タスク                 | 結果 | 証跡                                                                                                                                                                                                                                                  |
| ---- | ---------------------- | ---- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| B+-3 | w18–w21 prod 再 replay | ✅   | [late strata](./doctrine_integration_layer_b_plus_late_strata_w18_w21_20260528.md)                                                                                                                                                                    |
| B+-5 | P5 disagreement / FNR  | ✅   | [P5 reaggregate](./doctrine_integration_P5_layer_b_plus_reaggregate_20260528.md)                                                                                                                                                                      |
| B+-7 | Gate 1–4 正式下書き    | ✅   | [G1](./doctrine_integration_gate1_formal_draft_20260528.md) / [G2](./doctrine_integration_gate2_formal_draft_20260528.md) / [G3](./doctrine_integration_gate3_formal_draft_20260528.md) / [G4](./doctrine_integration_gate4_formal_draft_20260528.md) |

## §3 研究・合議準備

| タスク       | 結果 | 証跡                                                                                               |
| ------------ | ---- | -------------------------------------------------------------------------------------------------- |
| P6 SKIP 週   | ✅   | プローブ再実行・SKIP 0 — [prep](./doctrine_integration_P6_skip_week_prep_20260528.md)              |
| P4 Firm 本番 | ✅   | 方針固定（Gate 2 まで本番 OFF）— [prep](./doctrine_integration_P4_firm_data_wait_prep_20260528.md) |
| §10 #16 短窓 | ✅   | 既決維持 — [closure](./doctrine_integration_s10_16_data_wait_closure_20260528.md)                  |

## §4 ドキュメント・運用

| タスク            | 結果  | 備考                                                                                                                                       |
| ----------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| forward プローブ  | ✅    | `w1_ready=false` `p0_ready=false` — probe **07:55 UTC**                                                                                    |
| P6 skip プローブ  | ✅    | `any_skip=false`                                                                                                                           |
| P17 Stage 5 監視  | ⚠️→✅ | 初回は API 未起動（HTTP 000）· **任意バッチで Docker 後 PASS** — [optional](./doctrine_integration_optional_items_complete_20260528.md) §1 |
| checklist 更新    | ✅    | `doctrine-integration-checklist.md` §0                                                                                                     |
| execution-backlog | ✅    | 冒頭 Doctrine 行更新                                                                                                                       |

## 任意項目（追補・2026-05-28）

| 項目                 | 結果 | 証跡                                                                      |
| -------------------- | ---- | ------------------------------------------------------------------------- |
| P17 HTTP 再監視      | ✅   | [optional](./doctrine_integration_optional_items_complete_20260528.md) §1 |
| B+-4 w10–w13 refresh | ✅   | 同上 §2（`prod_post_p3_go_refresh`）                                      |
| P4-OPT 2>4 再実行    | ✅   | 同上 §3（`replay-id=20260528_optional`）                                  |
| OPT-1/3 回帰         | ✅   | 同上 §3（単体テスト **26 passed**）                                       |

## 到達後の即時トリガ（変更なし）

```bash
uv run task analysis:probe-doctrine-forward-weeks
# p0_ready → P0 w22 全鎖
# w1_ready → bash scripts/run_doctrine_layer_a_weekly.sh 2026w23
```

## 関連

- [P0 data wait](./doctrine_integration_p0_w22_data_wait_20260526.md)
- [lane1_lane2 batch](./doctrine_integration_lane1_lane2_batch_20260528.md)
