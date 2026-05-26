# Doctrine Integration P17 — Stage 3 試用 kickoff — 2026-05-26

## 概要

Plan §5.17 Stage 3 / runbook §17 Stage 3 に基づく **内部試用**の着手準備である。DB 到達・週次パイプラインは不要。Stage 2 PR マージ後、`/v2` UI を Docker 上で 1 週間試用する。

## 前提

- [x] Stage 2 frontend PR が `main` にマージ済 — **PR #4** @ `26ec025`（2026-05-26）
- [ ] `docker compose up` で Web UI が起動可能
- [x] Stage 1 API（session_mode / play sessions / mutation preview）が稼働 — PR #3 マージ済

**UX 仕様追補（2026-05-26）**: [`doctrine_integration_P17_mode_ux_pro_default_20260526.md`](doctrine_integration_P17_mode_ux_pro_default_20260526.md) — 起動は本格既定・遊びは例外導線（`webui-guide.md` §9.2.1）。§9.2.1 実装 follow-up 完了後、下表のルート期待値を更新すること。

## PRO フロー確認項目

| #   | 確認内容                                                               | ルート                                |
| --- | ---------------------------------------------------------------------- | ------------------------------------- |
| 1   | 起動後本格ホームへ入り、PRO vessel が保持される（暗黙宣言可）          | `/v2` → `/v2/pro`（§9.2.1 準拠後）    |
| 2   | 週次 progress・shrink フェーズ・auto-halt が表示される                 | `/v2/pro`                             |
| 3   | レース一覧から 1 レース詳細へ遷移できる                                | `/v2/pro/races` → `/v2/pro/race/[id]` |
| 4   | 理由ラベル（数値非表示）・Tooltip が表示される                         | レース詳細                            |
| 5   | **予測履歴**（Timeline）で過去 run を選択でき PAT 表示が切り替わる     | `/v2/pro/race/[id]`（§9.10）          |
| 6   | 設定で mutation preview → AlertDialog commit の 2 段階ガードが動作する | `/v2/pro/settings`                    |
| 7   | 本格↔遊び切替時に確認ダイアログが出る（一般ユーザー向け文言 §9.2.2）   | 本格ホーム等の二次導線 / `v2-nav`     |

## PLAY フロー確認項目

| #   | 確認内容                                                              | ルート                              |
| --- | --------------------------------------------------------------------- | ----------------------------------- |
| 1   | 本格から遊びモード開始（予算入力+確認）・残額表示・自動終了           | 本格ホーム等 → `/v2/play`（§9.2.1） |
| 2   | PLAY レース選択・1 レース予測が session_mode=play で動作する          | `/v2/play/races` → race detail      |
| 3   | **予測履歴**・PAT・購入確定/見送りが PRO と同等 UX で動作する         | `/v2/play/race/[id]`（§9.10）       |
| 4   | **Docker 再起動後**も PLAY 予測履歴が `var/play_mode/` から復元される | `docker compose restart api` 後     |
| 5   | PLAY 設定が読み取り専用系として表示される                             | `/v2/play/settings`                 |
| 6   | PRO/PLAY 統計分離（PLAY が週次集計に混入しない）をコード上確認済      | `mvp_weekly_summary.py` + unit test |

- [x] 自動テスト（試用前）: `uv run pytest tests/unit/test_play_session_isolation.py -v` — 2026-05-26
- [x] 自動テスト（試用前）: `uv run task quality:frontend` — 2026-05-26

## 試用完了後の証跡

- `docs/analysis/evidence/P17_ux_review_<yyyymmdd>.md` に Vol.V §06-a 4 論点・Vol.VI §04 影響プレビュー・§06–§08 PRO/PLAY 規律の UI レビュー結果を記録する
- 改善要望があれば Stage 2 へ差し戻し（W13 まで未完了なら Plan §10 #18 合議）

## DB プローブ（参考・2026-05-26 再確認）

| 週      | 期間              | 出走行 | 備考                        |
| ------- | ----------------- | ------ | --------------------------- |
| 2026w22 | 2026-05-25〜05-31 | **0**  | P0 保留（Stage 3 とは独立） |
| 2026w23 | 2026-06-01〜06-07 | **0**  | Doctrine W1 保留            |
