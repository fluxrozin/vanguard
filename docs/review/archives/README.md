# レビューアーカイブ

## 要点

- **この文書の目的**: 過去の五プリセット長期BTレビューを保管する
- **読者が取る判断**: 数値の正本は [`pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md`](../pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md)（2026-06-10 再生成版）を参照する
- **いま関係あること**: **現行**の性能監査正本は `docs/review/` 直下の FPA003 / FPA004。本ディレクトリは過去スナップショット（FPA001/FPA002 等）

---

## 1. 保管方針

| 種別     | 扱い                                                                                                         |
| -------- | ------------------------------------------------------------------------------------------------------------ |
| 現行正本 | `docs/review/` 直下 — 性能監査 **FPA003** · **FPA004**（2026-06-13）· BT 比較 `phase_t_adjusted_20260609` 系 |
| 過去BT   | 本ディレクトリへ移動済み                                                                                     |
| 確定証跡 | 採否確定後は [`docs/analysis/evidence/`](../../analysis/evidence/) へ移す                                    |

---

## 2. アーカイブ一覧（2026-06-09 時点）

| スナップショット                                                  | 内容                                               |
| ----------------------------------------------------------------- | -------------------------------------------------- |
| `pro_preset_quint_backtest_review_20260604`                       | Phase Q 系・調整前                                 |
| `pro_preset_quint_backtest_review_20260609`                       | 初回 Phase T 再計測                                |
| `pro_preset_quint_backtest_review_phase_t_20260609`               | Phase T 5プリセット比較                            |
| `pro_preset_quint_backtest_review_phase_t_tuned_20260609`         | 保守・積極 Optuna 反映後                           |
| `pro_preset_quint_backtest_review_phase_t_participation_20260609` | 積極参戦率最大化試行                               |
| `pro_preset_quint_backtest_review_phase_t_adjusted_20260609`      | 調整正本・2026-06-09 版（2026-06-10 再BT前に退避） |

## 3. アーカイブ一覧（2026-06-10 追加分）

| スナップショット                                                        | 内容                                                    |
| ----------------------------------------------------------------------- | ------------------------------------------------------- |
| `pro_preset_quint_backtest_review_phase_t_u0_three_model_202501_202602` | Phase T U0 三モデル × 五プリセット比較（付録 SVG 含む） |

## 4. アーカイブ一覧（2026-06-13 追加分 · 五プリセット性能監査）

| ディレクトリ                                      | 内容                                                                  |
| ------------------------------------------------- | --------------------------------------------------------------------- |
| `20260610_five_presets_performance_audit_fpa001/` | 完成済み五プリセット長期性能監査 FPA001（4013 レース · v2c OOF 終端） |
| `20260613_five_presets_performance_audit_fpa002/` | 完成済み五プリセット長期性能監査 FPA002（4961 レース · OOF 延伸後）   |

再生成時は `--output-root docs/review/archives` を付ける。
