# Doctrine Integration §10 #15 — DD 期間・回復時間 閾値ブリーフ — 2026-05-27

## 概要

合議事項 **#15**（Plan §9.1.2 / §10 #15）向けの **2026-08-04 週**四半期合議用ドラフトである。DD 4 視点の「長さ」「回復速度」閾値を walk-forward 証跡と併読し、合議パックの入力とする。

**再開日程**: [deferred schedule](./doctrine_integration_s10_deferred_council_schedule_20260525.md) — 暫定 **2026-08-04 週**（Gate 2 前 WF 集計完了をトリガ）

## 現行暫定値（Plan §9.1.2 / checklist §5.15）

| 視点         | 閾値（暫定）                              | 計測源                                  |
| ------------ | ----------------------------------------- | --------------------------------------- |
| 深さ         | 単券種 maxDD −0.20 / 複合 −0.30           | 採用ゲート・`mvp_weekly`                |
| **長さ**     | DD 期間 **連続 8 週**（≒ ½ ロードマップ） | §5.13 `doctrine_alignment` 週次レポート |
| **回復速度** | 回復まで **DD 発生から 3 倍** の週数超過  | 同上 — 高値更新までの週数               |
| 閾値緩和     | 採用ゲート閾値緩和提案                    | §10 合議経由のみ（Vol.IV §02-a 4 視点） |

**ロールバック規律**: 四視点の **いずれか一つ** の違反では即時撤回しない。**二つ以上同時発火**でロールバック手続開始（Plan §9.1.2）。

## WF 入力 — P2 zone_share（層 B 10 週）

正本: [P2 zone_share WF](./doctrine_integration_P2_zone_share_wf_20260525.md)

| 項目                        | 値                                                                                     |
| --------------------------- | -------------------------------------------------------------------------------------- |
| データレンジ                | Gate 1 層 B w06–w20（10 週 prod replay）                                               |
| anchor 内                   | **7 / 10 週**（w07–w08, w10, w12–w13, w18, w20）                                       |
| anchor 外                   | **3 / 10 週**（w06 C 上限、w11 B 上限、w19 A 偏重）                                    |
| w09–w14 再集計（Gate 2 前） | **8 内 / 4 外** — [anchor review](./doctrine_integration_P2_anchor_review_20260525.md) |

**#15 との関係**: zone_share anchor 外れは **警報のみ**（観測期 `zone_filter_enabled=false`）。DD **長さ/回復**の週次系列は `doctrine_alignment.max_drawdown` + 週次 ROI 系列から別途集計する（本 WF では zone 配分のみ）。

## DD 長さ・回復の観測メモ（層 B 参考）

Gate 1 層 B 中期（w10–w13）で P7 auto-halt が w12/w13 で **halt** を返す週がある（[gate1 rehearsal](./doctrine_integration_gate1_rehearsal_20260525.md)）。これは **深さ/状態**のシグナルであり、8 週連続 DD 期間の直接計測ではない。

| 週  | auto_halt | 解釈（#15 向け）                                      |
| --- | --------- | ----------------------------------------------------- |
| w12 | halt      | 短窓トリガ発火 — 長さ 8 週閾値とは独立に監視          |
| w13 | halt      | 同上                                                  |
| w19 | warn      | 後期レジーム — 回復速度評価の代表週候補（要 forward） |

**所見**: 層 B だけでは **回復 3 倍ルール**の数値確定は不十分。forward 週次 JSON が揃い次第、`doctrine_alignment` から DD 期間・回復週数を自動集計するスクリプト追加を Gate 2 前タスクとする。

## 合議で決める論点（2026-08 週）

| #   | 論点                                         | 選択肢（案）                                                                                                      |
| --- | -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| 1   | 8 週 / 3 倍を **維持**するか                 | A: 維持（Plan 初期値） / B: 加速トラックで 6 週+2.5 倍に短縮                                                      |
| 2   | 計測起点                                     | A: 採用ゲート baseline から / B: ローリング 52 週ピークから                                                       |
| 3   | zone_share anchor 外れとの **連動警報**      | A: 独立 / B: anchor 外 2 週連続で DD 長さレビューを自動起票                                                       |
| 4   | `methodology-and-metrics.md` §5 への正本反映 | 合議可決後に [checklist §5.15](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) を更新 |

## 推奨（ドラフト — 合議前）

- **案 A（維持）**を第一案とする: Plan §9.1.2 の 8 週 / 3 倍は Vol.IV §02-a と整合しており、加速トラックでも **層 A forward 4 週短縮は P5 Stage 3 のみ**（Gate 4）である。
- WF 再集計（w06–w14）で anchor 外 4 週が観測されたことは、#15 閾値変更の根拠には **ならない**（P2 観測専用）。#15 は **DD 時系列**の証跡が不足 — forward 到達後に週次 JSON バックフィルで補完する。

## 参照

- [P2 zone_share WF](./doctrine_integration_P2_zone_share_wf_20260525.md)
- [P13 layer B streak](./doctrine_integration_P13_layer_b_streak_20260526.md)
- [deferred schedule §10 #15](./doctrine_integration_s10_deferred_council_schedule_20260525.md)
- Plan §9.1.2 / §10 #15
