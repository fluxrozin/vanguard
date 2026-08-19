# Phase T Release B — 週次運用監査 — 2026-08-19

## 要点

- **目的**: Release B 手動購入ログの継続確認と dry-run 監査ゲートの健全性確認。
- **結果**: 6/8 手動購入アーカイブ review **PASS** · dry-run soak 後 review **PASS** · live micro readiness **ready**。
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

## 2. dry-run ログ整理

週次チェックポイント混入で dry-run review が NG となったため、soak でローテーションした（w33 完走後に再実施）。

初回 review: `events=101` · `span_hours=1808` · `synthetic_fraction=0.47` → **NG**（`observation_period`）。本番 TOML ハッシュは不変（`afc09623e3e9b14c`）。

| #   | 対応                     | 結果                                                          |
| --- | ------------------------ | ------------------------------------------------------------- |
| 1   | 汚染ログをアーカイブ     | `var/release_b/experimental_events.20260819_003353.bak.jsonl` |
| 2   | dry-run soak（span 26h） | クリーンログ再生成（evaluate 27 · 監査 55 件）                |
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
- **6/8 手動購入**: アーカイブ保全 · 次の実開催日は **追記** で記録
- **本番 TOML**: **変更なし**

---

## 4. 更新履歴

| 日付       | 内容                                                         |
| ---------- | ------------------------------------------------------------ |
| 2026-08-19 | 週次 review · dry-run 再 soak · readiness PASS（w33 完走後） |
