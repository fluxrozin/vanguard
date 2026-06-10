# Phase T U2 — 分散 v1 accumulate 監視 baseline

## 要点

- **この文書の目的**: 分散 v1 採用後の live/shadow 監視の起点を固定する。
- **読者が取る判断**: 購入が溜まったら checkpoint ごとに BT baseline と比較する。
- **結論**: 監視を **登録済み** とし、live データ待ちである。

- generated_at: `2026-06-09T19:26:42.349508+00:00`
- status: **`monitoring_registered_pending_live_data`**
- candidate: **`compound_mow_2_5_ev_0_10`**
- evaluation_set: **`full_202501_202602`**

## 1. BT baseline (固定)

| 指標             | 値                       |
| ---------------- | ------------------------ |
| ROI              | **105.22172567892747%**  |
| 純利益           | **15190 円**             |
| 購入率           | **0.09743334163967107**  |
| 購入レース       | **391**                  |
| 最大DD           | **-0.23041432130663467** |
| 月次プラス率     | **0.5714285714285714**   |
| S04 購入 ROI     | **105.22172567892747%**  |
| S04 見送り ROI   | **97.5800193986421%**    |
| 標準との収益相関 | **0.017036793825416337** |
| 10〜20倍帯 ROI   | **137.30848861283644%**  |

## 2. accumulate checkpoint

| 購入レース目標 | status          | live ROI |
| -------------- | --------------- | -------- |
| 100            | `pending`       | None     |
| 200            | `pending`       | None     |
| 300            | `pending`       | None     |
| 500            | `pending`       | None     |
| 1000           | `pending_final` | None     |

- 最終確認目標: **1000** 購入レース

## 3. live 状態 (初期)

| 項目                      | 値                       |
| ------------------------- | ------------------------ |
| cumulative_purchase_races | **0**                    |
| cumulative_profit_jpy     | **0**                    |
| live_or_shadow_roi_pct    | **None**                 |
| data_source               | `pending_shadow_or_prod` |

## 4. アラート条件

- cumulative_purchase_races >= 100 and live_roi < 90%
- cumulative_purchase_races >= 200 and live_roi < 95%
- cumulative_purchase_races >= 300 and live_roi < 100%
- s04_margin <= 0
- rolling_max_drawdown_worse_than_baseline_candidate (-0.2304)
- standard_profit_correlation > 0.30
- 10_to_20_band_roi < 95%
- L1_model_changed_without_re_review

## 5. 参照

- unseal review: `artifacts/monitoring/phase_t_u2_diversified_preset_unseal_review_20260610.json`

## Next

- BT baseline は U2 unseal 正本 (compound_mow_2_5_ev_0_10) から固定。
- live/shadow データ到着後、checkpoint ごとに live_state を更新する。
- bootstrap CI 下限 < 1.0 のため accumulate 監視は必須である。

- shadow または本番運用で購入レースが蓄積されたら checkpoint 100 で初回評価
- alert_conditions 発火時は U2 adoption / unseal evidence を再参照
- fallback: e_favorite_penalty_0_95 (unseal review §8)

JSON 正本: `artifacts/monitoring/phase_t_u2_diversified_v1_accumulate_monitor_20260610.json`
