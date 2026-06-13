# M-10 Meta/EV 分離（案 A）— 2026-06-13

- generated_at: `2026-06-13`
- spec: [`meta-score-semantics.md`](../../spec/meta-score-semantics.md)
- v41: [`v41_guide_gaps_and_m10_plan_2026q2.md`](../../plan/active/v41_guide_gaps_and_m10_plan_2026q2.md) **W1**

## 要点

- **目的**: Meta スコアを EV 確率と混同しない（案 A）。
- **結論**: live 経路で **Stage1 確率 = EV**、**Meta = selection_weight（MILP/貪欲順位）** に分離した。
- **本番 TOML 変更**: **なし**（`meta_ev_separation_enabled` 既定 **true**）

---

## 1. 実装

| 項目      | 内容                                                                   |
| --------- | ---------------------------------------------------------------------- |
| 分離 API  | `resolve_meta_ev_separation` — `meta_inference_engine.py`              |
| live EV   | `_build_realtime_candidates` — Stage1 正規化を win_probability に使用  |
| Meta 重み | `PredictionTicket.selection_weight` — 券種候補生成時に付与             |
| MILP/貪欲 | `single_race_optimizer._ticket_selection_rank_weight` — 順位 tie-break |
| 設定      | `PortfolioParams.meta_ev_separation_enabled`（既定 true）              |
| レガシー  | false 時は従来どおり Meta が predictions を置換                        |

---

## 2. テスト

- `tests/unit/test_meta_ev_separation.py`
- 既存: `tests/unit/test_meta_feature_derivation.py`（スコアは確率ではない）

---

## 3. フォローアップ

| 項目                      | 状態                                                                       |
| ------------------------- | -------------------------------------------------------------------------- |
| 案 B（Meta 専用確率写像） | ✅ **2026-06-13** — 温度 softmax · `meta_selection_weights.py`             |
| BT/OOF 経路への Meta 分離 | ✅ **2026-06-13** — `pred_return` 列 + `resolve_oof_meta_weights_by_horse` |

---

## 4. 案 B · OOF 実装

| 項目           | 内容                                                                              |
| -------------- | --------------------------------------------------------------------------------- |
| softmax 写像   | `meta_softmax_probabilities` · `fit_meta_softmax_temperature`                     |
| デプロイ       | `meta_deployment.persist_meta_softmax_temperature` — valid holdout + `target_win` |
| Portfolio 設定 | `meta_selection_weight_mode`: `min_shift`（既定） / `softmax`                     |
| OOF BT         | `performance_dashboard_preset_backtest_milp` · `tactic_preset_v3_oof_analysis`    |
| テスト         | `tests/unit/test_meta_selection_weights.py`                                       |
