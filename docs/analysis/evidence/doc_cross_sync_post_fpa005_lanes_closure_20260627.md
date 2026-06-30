# ドキュメント横断同期 — FPA005 lanes A/B/C · PATB Phase 2 closed — 2026-06-27

- generated_at: `2026-06-27`
- scope: FPA005 レーン A/B/C 完走 · PATB-4 rejected · 横断 doc 同期

## 1. 同期の背景

2026-06-27 時点で **FPA005 監査付随レーン**（A: PATB-4 / B: L4 窓正規化 / C: 標準→堅実経路）が **すべて closed** となった。Pattern B **Phase 2** は [PATB-4](./stage1_patb4_phase2_adoption_20260627.md) で **rejected**（D1 ROI 87%）· [S1/S2 合議](./stage1_patb_s1s2_council_20260627.md) 確定。

**本番 TOML 自動反映は行わない。**

## 2. 確定事項（正本に載せる内容）

| 領域                     | 状態                                     | 正本 evidence                                                                                                                                |
| ------------------------ | ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| **FPA005 lane A**        | **closed** — PATB-4 rejected             | [`stage1_fpa005_lane_a_closure_20260627.md`](./stage1_fpa005_lane_a_closure_20260627.md)                                                     |
| **FPA005 lane B**        | **closed** — L4 window · holdout proxy   | [`stage1_fpa005_lane_b_closure_20260627.md`](./stage1_fpa005_lane_b_closure_20260627.md)                                                     |
| **FPA005 lane C**        | **closed** — 標準→堅実 · gate #79        | [`stage1_fpa005_lane_c_closure_20260627.md`](./stage1_fpa005_lane_c_closure_20260627.md)                                                     |
| **PATB Phase 2**         | **closed (rejected)**                    | [`stage1_patb4_phase2_adoption_20260627.md`](./stage1_patb4_phase2_adoption_20260627.md)                                                     |
| **PATB-S2**              | **active** — 設計合議完走 · D1/D2 着手可 | [entry](./stage1_patb_s2_bet_type_layer3_redesign_entry_20260627.md) · [design council](./stage1_patb_s2_design_council_minutes_20260627.md) |
| **PATB-5**               | **deferred** — Phase 2 Done 未達         | [plan §3](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)                                                                          |
| **FPA005 review §16/17** | **同期済**                               | [review.md](../../review/20260625_u4_plus_trial_presets_performance_audit_fpa005/review.md)                                                  |

## 3. 更新した正本（本バッチ）

| レイヤ    | ファイル                                          | 主な変更                           |
| --------- | ------------------------------------------------- | ---------------------------------- |
| evidence  | 本書                                              | 横断同期記録                       |
| evidence  | PATB-S2 entry                                     | 券種固定③再設計起票                |
| plans     | `stage1_preset_pattern_b_lineup_plan_20260625.md` | §8 evidence · 変更履歴             |
| guide     | `execution-backlog.md`                            | PATB Phase 2 closed · FPA005 lanes |
| docs/plan | `README.md`                                       | Pattern B 行更新                   |
| review    | FPA005 `review.md`                                | §16/17 再現コマンド                |
| src       | `five_presets_performance_audit.py`               | §16/17 レンダー修正                |

**意図的に development-posture §6 追記なし**: 計画キュー完走 · 本番未反映（[`docs-sync.md`](../../guide/docs-sync.md) §2）。

## 4. 次アクション（未クローズ · 別チケット）

| 優先   | 内容                                   | 正本                                                                  |
| ------ | -------------------------------------- | --------------------------------------------------------------------- |
| **P1** | PATB-S2 Shadow Optuna（S2-D1 / S2-D2） | [design council](./stage1_patb_s2_design_council_minutes_20260627.md) |
| **—**  | PATB-5 manifest/UI                     | Phase 2 Done まで **禁止**                                            |
| **—**  | P0-A w26                               | DB 0 行待ち                                                           |
| **—**  | v43 Y1 月次 batch                      | **2026-07-06** 予定                                                   |
