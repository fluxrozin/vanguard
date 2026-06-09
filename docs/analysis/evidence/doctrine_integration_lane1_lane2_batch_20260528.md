# Doctrine Integration — レーン1・2 一括消化 — 2026-05-28

## 目的

[前回整理](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) の **レーン1（クリティカルパス）** と **レーン2（並走）** を、DB 未到達で実行不能な項目を除き一括消化する。

## レーン1 — クリティカルパス

| 項目                   | 結果     | 備考                                                                                 |
| ---------------------- | -------- | ------------------------------------------------------------------------------------ |
| 日次 forward プローブ  | ✅       | `uv run task analysis:probe-doctrine-forward-weeks`（**w22 同梱** — `p0_week` 追加） |
| w22 DB 到達確認        | **0 行** | P0-B.1 **保留**（週末開催後再プローブ）                                              |
| w23 DB 到達確認        | **0 行** | `w1_ready: false` — layer A **未実行**（正しい待機）                                 |
| W1 preflight           | ✅       | `check_doctrine_w1_preflight.py` → `ready: true`                                     |
| layer A dry-run（w23） | ✅       | `run_doctrine_layer_a_weekly.sh 2026w23 --dry-run`                                   |
| P0 w22 全鎖            | ⏸        | DB 0 行のため [wait](doctrine_integration_p0_w22_data_wait_20260526.md) 継続         |
| 層 A 本番週次 w23      | ⏸        | w23 DB 到達後に実行                                                                  |
| Gate 正式合議          | —        | forward PASS まで **着手しない**（延期可決済み）                                     |

### 到達後トリガ（正本）

```bash
# w22 P0（p0_ready=true 後）
WEEK_LABEL=2026w22 TEST_END=2026-05-31 WEEK_PROBE_START=2026-05-25 WEEK_PROBE_END=2026-05-31 \
  bash scripts/ops/p0a_w21_full_chain.sh 2>&1 | tee logs/p0a_w22_$(date +%Y%m%d).log

# w23 Doctrine W1（w1_ready=true 後）
bash scripts/run_doctrine_layer_a_weekly.sh 2026w23
uv run task analysis:export-doctrine-gate1-forward-evidence
```

プローブ JSON: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

## レーン2 — 並走

| 項目                     | 結果    | 備考                                                                           |
| ------------------------ | ------- | ------------------------------------------------------------------------------ |
| P17 Stage 5 監視         | ✅ HTTP | legacy API **410** · `/pro` `/play` `/legacy` **200**                          |
| PLAY 分離 pytest         | ✅      | **2 passed**                                                                   |
| 品質サイクル             | ✅      | `uv run task quality` 全 PASS                                                  |
| origin push              | ✅      | main **11+ コミット** + 本バッチ                                               |
| checklist / backlog 同期 | ✅      | 本書 + [P17 monitor 追記](doctrine_integration_P17_stage5_monitor_20260527.md) |

### P17 Stage 5（2026-05-28T16:31 JST）

`docker compose up -d` → `bash scripts/monitor_p17_stage5.sh`

| 項目                       | 結果                              |
| -------------------------- | --------------------------------- |
| `single-race-options`      | **410**                           |
| `single-race-ui-overrides` | **410**                           |
| `/pro` `/play` `/legacy`   | **200**                           |
| PLAY pytest                | **2 passed**                      |
| forward `w1_ready`         | **false**（exit 2 は probe のみ） |

**未完了（DB/カレンダー依存）**: Gate 4 前提の「新 PRO 統計 1 週蓄積」— w23 週次実行後に再評価。

## 所見

- レーン1の **実行可能分はすべて完了**。残りは **w22/w23 DB 到達** のみがブロッカーである。
- プローブ JSON に **`p0_week` / `p0_ready`** を追加し、日次監視で P0 と Doctrine W1 を同一 JSON で確認できるようにした。

## 参照

- [checklist §0.1](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
- [execution-backlog](../../docs/guide/execution-backlog.md)
- [runbook §0.8.3](../../history/plans/doctrine-integration/doctrine-integration-runbook.md)
