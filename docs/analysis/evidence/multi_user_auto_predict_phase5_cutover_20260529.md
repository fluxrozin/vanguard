# マルチユーザー + 自動予測 Phase 5 — 本番切替証跡 — 2026-05-29

## 概要

Phase 5（CF Access 廃止・Google OAuth 一本化）の切替記録である。実装・手順正本は [`operations-guide.md`](../../guide/operations-guide.md) §5.9 / [`webui-guide.md`](../../spec/webui-guide.md) §7.9。

## 実装完了（リポジトリ内）

| 項目                                                | 状態           |
| --------------------------------------------------- | -------------- |
| Auth.js + Google OAuth                              | Phase 1 完了   |
| per-user 予測・自動予測                             | Phase 3–4 完了 |
| 切替 runbook §5.9                                   | 本 PR          |
| スモーク `uv run task app:smoke-multi-user-cutover` | 本 PR          |
| `webui-guide.md` §7.9 改訂                          | 本 PR          |

## Gate 5 チェックリスト（本番 — 手動）

切替実施者が PASS 時に `[x]` とする。

### 認証

- [ ] 全 active user が `https://keiba-lab.com` で Google ログイン → `/pro` 到達
- [ ] CF Access ログイン画面が表示されない
- [ ] 未認証 `curl https://keiba-lab.com/api/races/dates` → **401**（302 ではない）
- [ ] 未認証ブラウザ `/pro` → `/login` リダイレクト
- [ ] `pending` user は `/pending` のみ（`/pro` 不可）
- [ ] `disabled` user は 403

### 管理・予算

- [ ] admin が `/pro/admin` で user CRUD 可能
- [ ] `/pro/settings` が per-user 予算を反映

### 自動予測

- [ ] api ログ: `自動予測スケジューラを開始`
- [ ] 稼働日: `auto_predict_runs` に success ≥ 1、または t6 retry ログ
- [ ] `uv run task app:export-auto-predict-runs` が CSV を出力

### インフラ

- [ ] Cloudflare One → Access Application 削除済
- [ ] Tunnel（`cloudflared`）稼働継続
- [ ] NAS ローカル: `docker compose exec api uv run task app:smoke-multi-user-cutover -- --api-base http://127.0.0.1:8000` PASS

## ローカル smoke 記録

| 日付 | 環境                       | 結果 | 備考         |
| ---- | -------------------------- | ---- | ------------ |
| —    | `127.0.0.1:8000` / `:3000` | —    | 切替前に記入 |

## 本番 smoke 記録

| 日付 | 実施者 | Gate 5 | 備考                   |
| ---- | ------ | ------ | ---------------------- |
| —    | —      | —      | CF Access 削除後に記入 |

## 参照

- [実装計画 Phase 5](../../../work/plan/multi-user-auto-predict-plan.md)
- [詳細設計 §10.4](../../../work/plan/multi-user-auto-predict-design.md)
- [P17 Stage 5 smoke（legacy）](./doctrine_integration_P17_stage5_smoke_20260527.md)
