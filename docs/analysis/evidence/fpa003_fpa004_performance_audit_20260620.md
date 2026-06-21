# 完成品プリセット長期性能監査 — FPA003 / FPA004 — 2026-06-20

- generated_at: `2026-06-20`
- git_sha: `714fce6`（dirty）
- 指南書: [`backtest_reporting_guide.md`](../../guide/backtest_reporting_guide.md) vNext-2 · `review_type: performance_audit`

## 要点

- **目的**: U4 本番3系（FPA004）と旧5プリセット（FPA003）の完成品性能を、同一 OOF 窓（4961 レース · 2025-01-01〜2026-06-07）で再測定する。
- **結論**: 両監査とも **継続監視（continue_review）**。採用判定ではない。本番 TOML 変更なし。
- **前回比**: 集中/勝負 **205.17%** は 6/13 と同型。標準・守備・保守・分散は **購入極小**で回収率は参考値。

---

## 1. 監査一覧

| ID     | ラインアップ    | 回収率最大       | 判定            | 正本                                                                                  |
| ------ | --------------- | ---------------- | --------------- | ------------------------------------------------------------------------------------- |
| FPA004 | `u4_production` | **集中 205.17%** | continue_review | [`review.md`](../../review/20260620_u4_production_performance_audit_fpa004/review.md) |
| FPA003 | `legacy_five`   | **勝負 205.17%** | continue_review | [`review.md`](../../review/20260620_five_presets_performance_audit_fpa003/review.md)  |

---

## 2. FPA004 — U4 本番3系

| 系   |      回収率 | 購入数 | 備考     |
| ---- | ----------: | -----: | -------- |
| 標準 |       0.00% |      2 | 参考値   |
| 集中 | **205.17%** |    412 | 実用強い |
| 守備 |       0.00% |      2 | 参考値   |

verdict: **continue_review**

---

## 3. FPA003 — 旧5プリセット

| 系   |      回収率 | 購入数 | 備考     |
| ---- | ----------: | -----: | -------- |
| 標準 |       0.00% |      2 | 参考値   |
| 保守 |       0.00% |      1 | 参考値   |
| 分散 |       0.00% |      0 | 参考値   |
| 積極 |     175.01% |    612 | 強い     |
| 勝負 | **205.17%** |    412 | 実用強い |

verdict: **continue_review**

---

## 4. 再現コマンド

```bash
# U4 本番3系（FPA004）
uv run task analysis:run-five-presets-performance-audit

# 旧5プリセット（FPA003）
uv run python scripts/run_five_presets_performance_audit.py \
  --lineup legacy_five \
  --normalize-budget-jpy 3000 \
  --max-races-per-window 0 \
  --run-id fpa003
```

---

## 5. 更新履歴

| 日付       | 内容                   |
| ---------- | ---------------------- |
| 2026-06-20 | 初版 — v42 X3 FPA 完走 |
