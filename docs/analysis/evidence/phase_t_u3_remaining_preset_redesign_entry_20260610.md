# Phase T U3 — 標準・積極・勝負プリセット再設計起票

## 要点

- **この文書の目的**: U1/U2 完走後に残る 3 プリセットの扱いを記録する。
- **読者が取る判断**: **U4 に置き換え済み**（2026-06-10）。本書は履歴として残す。
- **結論（当時）**: **shelved_on_demand** — 積極・勝負は棚上げ、標準は維持。
- **現在の status**: **`superseded_by_u4`** — 正本は [U4 起票](./phase_t_u4_preset_lineup_redesign_entry_20260610.md)。

- generated_at: `2026-06-09T19:26:42.353043+00:00`
- status: **`shelved_on_demand`**
- evaluation_set: **`full_202501_202602`** · race_count: **4013**

## 1. U0 正本に基づく評価

| UI ラベル | preset_key   |    最高 ROI | モデル         | 優先度       | レーン              |
| --------- | ------------ | ----------: | -------------- | ------------ | ------------------- |
| 標準      | `standard`   | **172.16%** | `v2e_baseline` | **low**      | `maintain_baseline` |
| 積極      | `aggressive` | **104.44%** | `v2e_baseline` | **optional** | `shelved_on_demand` |
| 勝負      | `gamble`     | **141.89%** | `v2e_baseline` | **optional** | `shelved_on_demand` |

## 2. 再起票トリガー

- standard_roi_sustained_below_120pct_in_live
- aggressive_purchase_rate_or_roi_degrades_vs_u0_baseline
- gamble_s04_margin_turns_negative_in_live
- l1_model_promoted_to_v2e_or_new_candidate
- operator_requests_preset_tuning_session

## 3. 棚上げ対象

- **`aggressive`, `gamble`**

## 4. U レーン文脈

| 項目       | 値                                                                               |
| ---------- | -------------------------------------------------------------------------------- |
| U0 正本    | `artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json` |
| U1 保守 v1 | `2026-06-10`                                                                     |
| U2 分散 v1 | `2026-06-10`                                                                     |

## Next

- U0 で保守・分散が主問題だったため U1/U2 を優先完走した。
- 標準は維持。積極・勝負は U0 正本 BT が黒字のため即時 ablation は不要。
- 本起票は execution-backlog P1 任意項の証跡である。

- 分散 v1 accumulate 監視を優先 (U2 monitor)
- L1 切替時は standard/aggressive/gamble の S04 を再確認
- 再設計再開時は U0 正本 4013 レース窓を踏襲

JSON 正本: `artifacts/monitoring/phase_t_u3_remaining_preset_redesign_entry_20260610.json`
