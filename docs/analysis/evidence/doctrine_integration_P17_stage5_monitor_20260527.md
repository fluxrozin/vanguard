# Doctrine Integration P17 Stage 5 — 定期監視ログ — 2026-05-27

## 実行

```bash
uv run task analysis:monitor-p17-stage5
uv run task analysis:probe-doctrine-forward-weeks
```

## 結果（2026-05-27T17:14 JST）

| 項目                     | 結果                                          |
| ------------------------ | --------------------------------------------- |
| PLAY 分離 pytest         | **2 passed**                                  |
| forward probe `w1_ready` | **false**（w23–w26 DB 0 行）                  |
| Legacy API HTTP 410      | **未確認**（API/Frontend 未起動・`HTTP 000`） |
| `/pro` `/play` `/legacy` | **未確認**（同上）                            |

### forward probe JSON

`artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json` を更新済み。

```json
{
  "db_ready_count": 0,
  "first_db_ready_week": null,
  "w1_ready": false
}
```

## 再実行（2026-05-27T17:40 JST）

短スロット一括 [`doctrine_integration_short_slot_batch_20260527.md`](doctrine_integration_short_slot_batch_20260527.md) より。

| 項目                              | 結果                            |
| --------------------------------- | ------------------------------- |
| PLAY 分離 pytest                  | **2 passed**                    |
| forward probe                     | **w1_ready: false**（変更なし） |
| Legacy / `/pro` `/play` `/legacy` | **HTTP 000**（未起動）          |
| P6 SKIP probe（同バッチ）         | `any_skip: false`               |

## Docker 起動直後（2026-05-27T17:42 JST・手動）

`docker compose up -d` 直後の `monitor-p17-stage5` 結果。

| 項目                     | 結果                | 解釈                                                                  |
| ------------------------ | ------------------- | --------------------------------------------------------------------- |
| `/pro` `/play` `/legacy` | **200**             | Frontend は即応答                                                     |
| Legacy API               | **000**             | API の listen 完了前に curl したため **接続失敗**（安定後は **410**） |
| PLAY pytest              | **2 passed**        | —                                                                     |
| forward probe            | **w1_ready: false** | 変更なし                                                              |

**API 安定後の再確認**: `single-race-options` / `single-race-ui-overrides` → **410**、フロント 3 ルート → **200**。

## 安定後 PASS（2026-05-27T17:45 JST・手動）

`sleep 15` 後の `monitor-p17-stage5`。**Stage 5 HTTP 監視はすべて期待どおり**。

| 項目                       | 結果                             |
| -------------------------- | -------------------------------- |
| `single-race-options`      | **410**                          |
| `single-race-ui-overrides` | **410**                          |
| `/pro` `/play` `/legacy`   | **200**                          |
| PLAY 分離 pytest           | **2 passed**                     |
| forward `w1_ready`         | **false**（層 A 待ち・変更なし） |

終了コード **2** は forward probe のみ（HTTP 監視の失敗ではない）。

## 定期再実行（2026-05-27T17:48 JST）

Docker 起動中の一括再確認。**HTTP 監視はすべて PASS**（上表と同様）。forward `w1_ready: false` 継続。

本番未認証 curl は **302**（Cloudflare Access）— 410 ではないが API 未到達。**410 正本**は Access 認証後 smoke — [prod verify](doctrine_integration_P17_prod_legacy_410_verify_20260527.md)。

## レーン2 一括監視（2026-05-28T16:31 JST）

[lane1_lane2 batch](doctrine_integration_lane1_lane2_batch_20260528.md) より。`docker compose up -d` 後 `monitor_p17_stage5.sh`。

| 項目                            | 結果                  |
| ------------------------------- | --------------------- |
| Legacy API 2 本                 | **410**               |
| `/pro` `/play` `/legacy`        | **200**               |
| PLAY pytest                     | **2 passed**          |
| forward `w1_ready` / `p0_ready` | **false** / **false** |

## 所見

- 層 A 週次（`run_doctrine_layer_a_weekly.sh`）は **DB 未到達のため未実行**（正しい待機）。
- Legacy 410 は **`compose up` 後 10〜30 秒待ってから** `monitor-p17-stage5` を実行する（スクリプトは API 向け curl を最大 5 回リトライするよう更新済）。

## 参照

- [Stage 5 kickoff](doctrine_integration_P17_stage5_kickoff_20260527.md)
- [legacy UI 運用方針](doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)
