# Perf-5 — 性能ダッシュボード拡張 — クローズ — 2026-06-20

## 要点

- **この文書の目的**: 2026-05-28 合議で Perf-5 に延期した 3 項目の実装完了を確定する。
- **読者が取る判断**: **Perf-5 closed** — 競馬場×距離 · 4 プリセット BT · Recharts は実装済み。Forward Ops チケットが空の環境では venue 系スライスは 0 件となる。
- **本番 TOML 変更**: **なし**

---

## 1. 合議スコープ（再掲）

| 項目                 | Perf-4 時  | Perf-5 完了判定                                           |
| -------------------- | ---------- | --------------------------------------------------------- |
| 競馬場×距離条件別    | 延期       | `compute_conditional_slices` · dimension=`venue_distance` |
| 4 プリセット BT 比較 | スコープ外 | MILP artifact → `presets` 表 · `preset_streak_reference`  |
| Recharts グラフ      | CSS+SVG    | `performance-equity-charts.tsx`（累積収支 · 月次収支）    |

正本: [`doctrine_integration_Perf4_council_minutes_20260528.md`](./doctrine_integration_Perf4_council_minutes_20260528.md) §3

---

## 2. 実装正本

| 領域                  | パス                                   | 内容                                                                          |
| --------------------- | -------------------------------------- | ----------------------------------------------------------------------------- |
| 条件別（競馬場×距離） | `performance_dashboard_perf4.py`       | `_attach_race_context_columns` · `venue` / `distance_band` / `venue_distance` |
| Builder 配線          | `performance_dashboard_builder.py`     | `load_race_course_meta_for_race_ids` → conditional_analysis                   |
| Dev UI                | `v2-performance-perf4-cards.tsx`       | `CONDITION_DIMENSION_ORDER` に venue 系 · 条件別表                            |
| 4 プリセット比較      | `v2-performance-forward-ops-cards.tsx` | 標準行 + Forward Ops 2 行表示                                                 |
| MILP BT artifact      | `preset_backtest_milp.json`            | 5 プリセット（標準〜勝負）available                                           |
| テスト                | `test_performance_dashboard_perf4.py`  | `test_compute_conditional_slices_venue_distance`                              |

---

## 3. 検証（2026-06-20）

```bash
uv run pytest tests/unit/analysis/test_performance_dashboard_perf4.py \
  tests/unit/analysis/test_performance_dashboard_builder.py -q
# 12 passed

uv run task analysis:build-performance-dashboard
```

| チェック                | 結果                                                                        |
| ----------------------- | --------------------------------------------------------------------------- |
| ユニットテスト          | **12 passed**                                                               |
| JSON 再生成             | **OK** — `artifacts/monitoring/performance_dashboard.json`                  |
| 4 プリセット MILP       | **available** — standard / conservative / diversified / aggressive / gamble |
| preset_streak_reference | **available: true**                                                         |
| venue_distance スライス | **0**（Forward Ops n_bets=0 · 本番運用なしモード想定内）                    |

**注**: venue 系スライスは CG1 `portfolio_bets` が存在するときにのみ母数が付く。単体テスト `test_compute_conditional_slices_venue_distance` でロジックは固定済み。

---

## 4. レーン状態

| 項目       | 状態                                            |
| ---------- | ----------------------------------------------- |
| Perf-1〜4  | **closed**（2026-05-28）                        |
| **Perf-5** | **closed**（本 doc）                            |
| 次拡張     | 多軸クロス（競馬場×距離×券種）等 — **起票なし** |

---

## 5. 更新履歴

| 日付       | 内容                            |
| ---------- | ------------------------------- |
| 2026-06-20 | 初版 — 実装確認 · レーン closed |
