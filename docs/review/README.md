# レビュー作業用ドラフト（非正本）

## 要点

- **この文書の目的**: 確定前のレビュー・BT 比較レポートの置き場を示す
- **読者が取る判断**: 採否が決まったら [`docs/analysis/evidence/`](../analysis/evidence/) へ移す。guide からリンクするのは evidence のみ
- **いま関係あること**: **性能監査**の現行正本は [FPA004（U4 3系）](20260613_u4_production_performance_audit_fpa004/review.md) · [FPA003（旧5系）](20260613_five_presets_performance_audit_fpa003/review.md)。採用 BT 比較は [`pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md`](pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md)

---

## 1. 正本の保存先

**総合レビュー・Phase 完了判定**の確定証跡は次に置く。

- `docs/analysis/evidence/comprehensive_review_[topic]_YYYYMMDD.md`
- 起票手順: [`vanguard_comprehensive_review_prompts.md`](../prompts/vanguard_comprehensive_review_prompts.md) §8

---

## 2. 本ディレクトリの用途

| 種別               | 例                                              | 生成コマンド                                                                            |
| ------------------ | ----------------------------------------------- | --------------------------------------------------------------------------------------- |
| 実装進捗監査       | `plan_implementation_audit_YYYYMMDD.md`         | 手動 · 未完了は [`execution-backlog.md`](../guide/execution-backlog.md) §未完了キューへ |
| 標準 vs v3 BT      | `standard_v3_longterm_backtest_review_*.md`     | `uv run task analysis:build-standard-v3-backtest-review`                                |
| 4 者統合 BT        | `standard_v3_unified_quad_backtest_review_*.md` | `uv run task analysis:build-standard-v3-unified-backtest-review`                        |
| 5 preset 比較      | `pro_preset_quint_backtest_review_*.md`         | `uv run task analysis:build-pro-preset-quint-backtest-review`                           |
| 性能監査（完成品） | `20260613_*_fpa00*/review.md`                   | `uv run python scripts/run_five_presets_performance_audit.py --lineup … --review-id …`  |

過去の五プリセットBTレビュー・性能監査（**FPA001/FPA002**）は [`archives/`](archives/README.md) に保管する。現行 FPA003/FPA004 は本ディレクトリ直下。

---

## 3. 関連正本

- ドキュメントハブ: [`docs/README.md`](../README.md)
- 外部レビュー zip: [`external-review-package-guide.md`](../guide/external-review-package-guide.md)

---

## 4. 移行（2026-06-09）

2026-06-09 に `work/review/` から本ディレクトリへ移した。同日、調整前・中間BTレビューを `archives/` へ移した。同日夕方、再BT前の `phase_t_adjusted` スナップショットを `archives/` へ退避し、現行正本を再生成した。

## 5. 再現・更新

2026-06-10 に U0 三モデル比較レビューを `archives/` へ退避し、現行正本（`phase_t_adjusted` · c8 4198 レース窓）を再生成した。

**窓の読み分け**: 本レビュー（4198 レース · c8 OOF）は **参考 BT**。Phase T U0–U2 プリセット採用の数値正本は **4013 レース · full_202501_202602**（[U0 evidence](../analysis/evidence/phase_t_u0_three_model_full_comparison_202501_202602.md)）。
