# Phase T Release B — 週次運用監査 — 2026-07-29

## 要点

- **目的**: Release B 手動購入ログの継続確認と dry-run 監査ゲートの健全性確認。
- **結果**: 6/8 手動購入アーカイブ review **PASS** · dry-run ログ再 soak 後 review **PASS** · live micro readiness **ready**。
- **新開催の購入提出**: **0 件**（前回提出は 2026-06-08 · アーカイブ保全）— 追記待ち継続。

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

`purchase_submitted` はアーカイブ内の 2026-06-08（race `202606080511`）が最新。現行 `experimental_events.jsonl` に新規提出は無い。

---

## 2. dry-run ログ整理

週次チェックポイント日付が混入し `observation_period` が NG（span≈1329h · synthetic_fraction=0.75）となったため、soak でローテーションした。

| #   | 対応                     | 結果                                                          |
| --- | ------------------------ | ------------------------------------------------------------- |
| 1   | 汚染ログをアーカイブ     | `var/release_b/experimental_events.20260729_145633.bak.jsonl` |
| 2   | dry-run soak（span 26h） | 55 件相当のクリーンログ                                       |
| 3   | dry-run ログ再監査       | **PASS**                                                      |
| 4   | live micro readiness     | **ready** · activation **PASS**                               |

```bash
uv run task analysis:run-phase-t-release-b-dry-run-soak -- --span-hours 26
uv run task analysis:run-phase-t-release-b-dry-run-log-review
uv run task analysis:run-phase-t-release-b-live-micro-readiness
```

---

## 3. 運用メモ

- **現行監査ログ**: `var/release_b/experimental_events.jsonl`（soak 生成 · dry-run のみ）
- **6/8 手動購入**: アーカイブに保全 · 次の実開催日は **追記** で記録（B 継続）
- **本番 TOML**: **変更なし**（baseline `afc09623…` 維持）

---

## 4. 更新履歴

| 日付       | 内容                                           |
| ---------- | ---------------------------------------------- |
| 2026-07-29 | 週次 review · dry-run 再 soak · readiness PASS |
