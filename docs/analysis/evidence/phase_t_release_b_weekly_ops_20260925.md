# Phase T Release B — 週次運用監査 — 2026-09-25

## 要点

- **目的**: Release B 手動購入ログの継続確認と dry-run 監査ゲートの健全性確認（w34〜w38 埋め戻し後）。
- **結果**: 6/8 手動購入アーカイブ review **PASS** · dry-run ログ review **PASS** · live micro readiness **ready**。
- **新開催の購入提出**: **0 件**（前回提出は 2026-06-08）— 追記待ち継続。

---

## 1. 手動購入ログ（review）

```bash
uv run task analysis:run-phase-t-release-b-live-micro-ops -- \
  --mode review --race-date 2026-06-08 \
  --log-path var/release_b/experimental_events.20260625_083658.bak.jsonl
```

| 項目                              | 結果      |
| --------------------------------- | --------- |
| **release_b_manual_purchase_ops** | **PASS**  |
| **live_micro_ops_readiness**      | **ready** |

---

## 2. dry-run ログ監査

前回（2026-08-19）soak 済みのクリーンログを再監査。追加 soak は不要。

```bash
uv run task analysis:run-phase-t-release-b-dry-run-log-review
uv run task analysis:run-phase-t-release-b-live-micro-readiness
```

| 項目                 | 結果                                                              |
| -------------------- | ----------------------------------------------------------------- |
| dry-run log review   | **PASS**（events=57 · live_readiness=allowed）                    |
| live micro readiness | **ready** · activation **PASS**                                   |
| 現行ログ             | `var/release_b/experimental_events.jsonl`（2026-08-19 soak 生成） |

---

## 3. 運用メモ

- **6/8 手動購入**: アーカイブ保全 · 次の実開催日は **追記** で記録
- **本番 TOML**: **変更なし**
- **本番 API コンテナ**: 本ホストでは未起動（監査はログ・readiness 正本）

---

## 4. 更新履歴

| 日付       | 内容                                              |
| ---------- | ------------------------------------------------- |
| 2026-09-25 | w34〜w38 埋め戻し後の週次 review · readiness PASS |
