# Doctrine Integration P17 — 着手合議パック（§10 #18）— 2026-05-25

## 1. 目的

Plan v2.3 §5.17 / §10 **#18** に基づき、**Web UI 全面新設計（P17）** の着手可否を三者で可決する。Gate 1 セッション B とは独立（並行トラック）。

## 2. 前提（v2.3 確定済み・合議で再確認）

| 項目 | 内容 |
| ---- | ---- |
| スコープ | 既存 UI **全面凍結**（`docs/spec/webui-guide.md` §1.1） |
| 廃止 | `single_race_opt` モード |
| 統計 | 新 **PRO mode** 起点でリセット（旧統計との連続性は要求しない） |
| 目標 | **16 週**でリリース（Stage 0a→5） |
| 器分離 | PLAY は `artifacts/play_mode/<session_id>/`、legacy は `artifacts/legacy_single_race/` |

## 3. 配布資料

| # | 資料 |
| - | ---- |
| 1 | Plan §5.17 / §10 #18（`work/plan/doctrine-integration-plan.md`） |
| 2 | `docs/spec/webui-guide.md` v3.0 骨格 |
| 3 | Gate 1 セッション A 議事録 — [minutes](./doctrine_integration_gate1_council_minutes_20260525.md) |
| 4 | 層 A forward 進捗 — [gate1_forward](./doctrine_integration_gate1_forward_20260525.md) |
| 5 | P16 Stage 2–4 凍結（P17 へ移管済み） |

## 4. 決議事項

| ID | 論点 | 推奨 |
| -- | ---- | ---- |
| **P17-18-1** | P17 Stage **0a**（画面棚卸し）を W1 相当タイミングで開始する | **可決** |
| **P17-18-2** | 既存 UI 変更禁止・新規は P17 ブランチ/画面のみ | **可決** |
| **P17-18-3** | Gate 4 は「P17 リリース + 新統計 forward 体制」まで。採用ゲート数値確定は次四半期可 | **可決** |
| **P17-18-4** | Stage 0b 設計凍結は **W4（A2）** まで（別合議） | スケジュール確認 |

## 5. Stage 0a 直後タスク（着手可決後）

1. 画面一覧・ルート棚卸し（現行 Next.js `frontend/app/`）
2. PRO / PLAY 画面マップ草案（webui-guide §3 参照）
3. `execution-backlog.md` に P17 行を追記（正本同期 PR）

## 6. リスク

| リスク | 緩和 |
| ------ | ---- |
| Gate 1 層 A 採用ゲート未達（n_bets） | P17 は UI のみ。数値 Gate とは分離 |
| 専属リソース未確保 | Stage 0a は棚卸しのみ（1–2 人日） |
