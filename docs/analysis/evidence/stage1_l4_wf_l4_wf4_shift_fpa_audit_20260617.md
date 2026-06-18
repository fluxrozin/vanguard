# L4-WF-4 — FPA 再監査 — evidence — 2026-06-17

## 要点

- **WP**: L4-WF-4 — 4961 窓 MILP キャッシュ再生成 + FPA 再監査
- **判定**: **完走** — 採用判定 **未達**（想定内 · L4-WF-5 へ）
- **次手**: L4-WF-5（新 OOF 上 MILP/ゲート Tier S 再監査）

| 項目       | 値                                                                         |
| ---------- | -------------------------------------------------------------------------- |
| manifest   | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_shift_wf4_manifest.json`   |
| FPA review | `docs/review/20260617_u4_production_performance_audit_fpa017_l4_wf_shift/` |
| 所要       | ~6.3 分                                                                    |

## 性能窓ゲート

| ゲート         | 結果     |
| -------------- | -------- |
| 4961 レース    | ✅ pass  |
| 再スコア失敗率 | **0.0%** |

## FPA017 サマリ（FPA015 同型 · 新 OOF）

| 系        |  2025 ROI | 2026 YTD |  全体 |
| --------- | --------: | -------: | ----: |
| standard  |     94.7% |        — | 81.5% |
| focus     | **78.9%** |        — | 81.5% |
| defensive |     79.7% |        — | 87.0% |

| FPA ゴール | 結果  |
| ---------- | ----- |
| G-ROI      | ❌    |
| G-YEAR     | ❌    |
| Tier       | **—** |

## L4-WF 採用判定

| 条件                   | 結果          |
| ---------------------- | ------------- |
| 2025 非劣化（Phase 0） | ❌ focus 未達 |
| 全体改善 or +3pt       | ❌            |
| 2026 YTD -5pt 以内     | ❌ standard   |

**解釈**: 予測だけ差し替え（MILP/ゲート固定）では Tier B 正本を上回れない。L4-WF-5 で執行層再監査が必要。

**本番 TOML 自動反映禁止** — Tier B shadow pilot 維持。
