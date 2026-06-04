# Phase Q Q4 — プリセット · selector 再設計

- generated_at: `2026-06-04T16:25:59.934944+00:00`
- Q3 baseline BT: `artifacts/monitoring/phase_q_q3_pro_quint_bt_c8_race_wise_popularity_band_20260604.json`
- Q4 BT JSON: `artifacts/monitoring/phase_q_q4_pro_quint_bt_c8_race_wise_popularity_band_20260604.json`
- **G-Q4**: **PASS**

## 1. プロファイル変更

| 戦術         | 変更                                                   |
| ------------ | ------------------------------------------------------ |
| conservative | show 中心 · 購入率削減 · DD ≤ 標準                     |
| aggressive   | win/quinella/exacta · 保守との券種差別化               |
| diversify    | **封印** — 見送り逆転 (S04) · Q6 まで再設計待ち        |
| gamble       | 変更なし — 単勝 sensitivity のみ · Q6 まで採用判断禁止 |

## 2. G-Q4 構造ゲート

| 条件                     | 結果          | 値                                                  |
| ------------------------ | ------------- | --------------------------------------------------- |
| 保守 Max DD ≤ 標準       | PASS          | 保守 -1.0588293162813576 / 標準 -1.236959158916296  |
| 分散 見送り < 購入 (S04) | SEALED_WAIVER | 見送り 84.28925246316551% / 購入 80.72252832934817% |
| 積極 vs 保守 重複 < 50%  | PASS          | 0.0%                                                |

## 3. チェック一覧

- ✅ `conservative_max_dd_lte_standard`
- ✅ `diversify_skip_recovery_lt_purchase`
- ✅ `aggressive_vs_conservative_overlap_lt_50pct`

## 4. 再現

```bash
uv run task analysis:run-phase-q4-preset-batch
```

- L1=c8 固定 · L3=Q3 済 · L4=プリセット/selector 再設計
- eval 窓 ROI は採用根拠にしない (Q6 holdout 待ち)
- 分散は BT 参照用にプロファイル維持 · 本番参戦は封印
