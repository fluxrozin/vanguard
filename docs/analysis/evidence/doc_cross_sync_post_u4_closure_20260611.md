# ドキュメント横断同期 — Phase T U4 完走後 — 2026-06-11

- generated_at: `2026-06-11`
- scope: U4 プリセットラインアップ完走 · 開発反映 · 計画キュー空の横断同期

## 1. 同期の背景

2026-06-11 時点で **Phase T U4 プリセットラインアップ再設計** が完走した。採用ラインアップは **標準（ワイド除外）+ 集中 + 守備** である。本番 TOML 自動反映は **行わない**。

v39 Q3 傘計画（U1–U3）は **2026-06-09 closed** のまま。計画上の必須開発キューは **空** である。

## 2. 実装・合議の確定事項（正本に載せる内容）

| 領域                      | 状態                                                        | 正本 evidence                                                                                                              |
| ------------------------- | ----------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| U4 プリセットラインアップ | **closed** · 標準ワイド除外 · ablation · 封印窓 **adopted** | [`phase_t_u4_lane_closure_20260611.md`](./phase_t_u4_lane_closure_20260611.md)                                             |
| U4 CB monitor_only        | **operationally_accepted** · 自動切替 OFF                   | [`phase_t_u4_circuit_breaker_monitor_only_close_20260611.md`](./phase_t_u4_circuit_breaker_monitor_only_close_20260611.md) |
| U4 開発反映               | **2026-06-11** — `tactic_profile.py` · API · UI 守備追加    | 本書 §3                                                                                                                    |
| COMBO-87106               | **継続観察** — 開発 Shadow のみ                             | [`combo87106_shadow_deepening_20260609.md`](./combo87106_shadow_deepening_20260609.md) · 本日再 BT 記録                    |

## 3. 更新した正本（本バッチ）

| レイヤ    | ファイル                          | 主な変更                                |
| --------- | --------------------------------- | --------------------------------------- |
| guide     | `development-posture.md`          | §5.1 U4 完走 · 開発反映                 |
| guide     | `strategy-and-roadmap.md`         | U4 完走 · 次担当導線                    |
| guide     | `execution-backlog.md`            | U4 開発反映済み（既存 U4 完走表に整合） |
| guide     | `docs/README.md`                  | 横断同期リンク · U4 完走                |
| overview  | `10-safety-limits-and-roadmap.md` | §5.5 U4 完走表                          |
| docs/plan | `README.md`                       | Phase T U4 追記                         |
| evidence  | 本書                              | 横断同期記録                            |

**意図的に §6 追記なし**: 開発レーン完走 · 本番未反映（[`docs-sync.md`](../../guide/docs-sync.md) §2「開発レーン実装バッチ」）。

## 4. 次アクション（U4 完走後）

| 優先 | 内容                         | 正本 / トリガ                                                                          |
| ---- | ---------------------------- | -------------------------------------------------------------------------------------- |
| 継続 | COMBO-87106 開発 Shadow 観察 | [`combo87106_shadow_deepening_20260609.md`](./combo87106_shadow_deepening_20260609.md) |
| 任意 | CB 自動切替フェーズ          | monitor_only 完了後 · 別テーマ合議                                                     |
| 任意 | v40 Q4 計画                  | 2026-09 以降合議                                                                       |
| 常時 | 品質サイクル                 | コード編集時                                                                           |
| 保留 | 本番運用 · Gate · Release B  | **本番再開合議まで**                                                                   |

## 5. evidence 遡及改訂

**実施しない**。過去 evidence は当時の履歴として残す。
