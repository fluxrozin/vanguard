# 完成品プリセット長期性能監査 — FPA003 / FPA004 — 2026-06-13

- generated_at: `2026-06-13`
- git_sha: `2f6a351`（パイプライン仕上げコミット）
- 指南書: [`backtest_reporting_guide.md`](../../guide/backtest_reporting_guide.md) vNext-2 · `review_type: performance_audit`

## 要点

- **目的**: U4 本番3系（FPA004）と旧5プリセット（FPA003）の完成品性能を、同一 OOF 窓（4961 レース · 2025-01-01〜2026-06-07）で測定する。
- **結論**: 両監査とも **継続監視（continue_review）**。採用判定ではない。本番 TOML 変更なし。
- **次**: 月次またはデータ更新時に再実行。封印テスト窓（W5）はデータ待ち。

---

## 1. 監査一覧

| ID     | ラインアップ    | 系統                     | 回収率最大                         | 判定            | 正本                                                                                  |
| ------ | --------------- | ------------------------ | ---------------------------------- | --------------- | ------------------------------------------------------------------------------------- |
| FPA004 | `u4_production` | 標準/集中/守備           | **守備 159.38%**                   | continue_review | [`review.md`](../../review/20260613_u4_production_performance_audit_fpa004/review.md) |
| FPA003 | `legacy_five`   | 標準/保守/分散/積極/勝負 | **分散 343.64%**（購入16件・参考） | continue_review | [`review.md`](../../review/20260613_five_presets_performance_audit_fpa003/review.md)  |

**注意**: FPA003 分散・保守は購入数が極小のため、回収率は参考値である。

---

## 2. 再現コマンド

```bash
# U4 本番3系（FPA004）
uv run python scripts/run_five_presets_performance_audit.py \
  --lineup u4_production \
  --review-id 20260613_u4_production_performance_audit_fpa004

# 旧5プリセット（FPA003）
uv run python scripts/run_five_presets_performance_audit.py \
  --lineup legacy_five \
  --review-id 20260613_five_presets_performance_audit_fpa003
```

---

## 3. パイプライン変更（2026-06-13）

| 変更                   | 内容                                                                              |
| ---------------------- | --------------------------------------------------------------------------------- |
| ラインアップ分岐       | `pro_preset_quint_full_report` が U4 / legacy_five で §3.3 戦略表・K 系統数を切替 |
| 識別子注入             | §0.4 コンポーネント識別子を review.md に自動挿入（見出し `(指南書 §10.3)` 保持）  |
| 再現コマンド           | `format_performance_audit_command()` で `uv run python ...` 正本化                |
| エグゼクティブサマリー | 小母数注記の重複除去                                                              |

テスト: `tests/unit/analysis/test_pro_preset_quint_full_report.py` · `test_five_presets_performance_audit_lineage.py`

---

## 4. 指南書チェックリスト（2026-06-13 再生成後）

| 項目                     | 状態                                                                                     |
| ------------------------ | ---------------------------------------------------------------------------------------- |
| 封印テスト / 後半窓感度  | 未設定（W5 · データ待ち）                                                                |
| DSR / PBSR               | ✅ **2026-06-13 反映** — review §DSR/PBSR · `metrics/selection_bias_metrics.csv`         |
| CLV (`odds_at_decision`) | ✅ **2026-06-13 反映** — FPA003 n=10936 · FPA004 n=4414 · `metrics/clv_metrics.csv`      |
| PNG 図表                 | ✅ **2026-06-13 反映** — `figures/equity_curve_*.png`（matplotlib · rolling ROI は SVG） |

---

## 5. 保管

| 種別       | パス                                                                    |
| ---------- | ----------------------------------------------------------------------- |
| 現行正本   | `docs/review/20260613_*_fpa00{3,4}/`                                    |
| アーカイブ | FPA001/FPA002 — [`docs/review/archives/`](../review/archives/README.md) |
