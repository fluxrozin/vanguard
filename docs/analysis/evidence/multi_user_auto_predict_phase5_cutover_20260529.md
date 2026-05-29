# マルチユーザー + 自動予測 Phase 5 — 本番切替証跡 — 2026-05-29

## 概要

Phase 5（CF Access 廃止・Google OAuth 一本化）の切替記録である。実装・手順正本は [`operations-guide.md`](../../guide/operations-guide.md) §5.9 / [`webui-guide.md`](../../spec/webui-guide.md) §7.9。

## 実装完了（リポジトリ内）

| 項目                                                    | 状態           |
| ------------------------------------------------------- | -------------- |
| Auth.js + Google OAuth                                  | Phase 1 完了   |
| per-user 予測・自動予測                                 | Phase 3–4 完了 |
| 切替 runbook §5.9                                       | 完了           |
| スモーク `uv run task app:smoke-multi-user-cutover`     | 完了（5 項目） |
| `webui-guide.md` §7.9 改訂                              | 完了           |
| middleware 未認証 API → **401**（307 リダイレクト修正） | 2026-05-29     |
| Dockerfile.api に smoke / export スクリプト同梱         | 2026-05-29     |

## Gate 5 チェックリスト（本番 — 手動）

切替実施者が PASS 時に `[x]` とする。

### 認証

- [ ] 全 active user が `https://keiba-lab.com` で Google ログイン → `/pro` 到達
- [x] CF Access ログイン画面が表示されない — **2026-05-29 外部確認**: `/login` に Google OAuth ボタンのみ（`cloudflareaccess.com` リダイレクトなし）
- [ ] 未認証 `curl https://keiba-lab.com/api/races/dates` → **401**（302 ではない）— **2026-05-29 時点 307**（middleware 修正デプロイ後に再確認）
- [x] 未認証ブラウザ `/pro` → `/login` リダイレクト — **2026-05-29 外部確認**: HTTP 307 → `/login?callbackUrl=%2Fpro`
- [ ] `pending` user は `/pending` のみ（`/pro` 不可）
- [ ] `disabled` user は 403

### 管理・予算

- [ ] admin が `/pro/admin` で user CRUD 可能
- [ ] `/pro/settings` が per-user 予算を反映

### 自動予測

- [x] api ログ: `自動予測スケジューラを開始` — **2026-05-29 ローカル compose** `enabled=True poll_seconds=300`
- [ ] 稼働日: `auto_predict_runs` に success ≥ 1、または t6 retry ログ — **DB 未到着・非開催日のため保留**
- [x] `export_app_data.py --target auto-predict-runs` が CSV を出力 — **2026-05-29 コンテナ内** `count=0`（空 CSV 正常）

### インフラ

- [x] Cloudflare One → Access Application 削除済 — **2026-05-29 外部確認**: OAuth のみ（Access 画面なし）
- [x] Tunnel（`cloudflared`）稼働継続 — **2026-05-29** `https://keiba-lab.com` 応答あり
- [x] NAS ローカル: `docker compose exec api uv run python scripts/smoke_multi_user_cutover.py --api-base http://127.0.0.1:8000 --api-only` PASS — **2026-05-29 WSL dev**

## ローカル smoke 記録

| 日付       | 環境                       | 結果 | 備考                                                                |
| ---------- | -------------------------- | ---- | ------------------------------------------------------------------- |
| 2026-05-29 | `127.0.0.1:8000` / `:3000` | PASS | 5 項目（api health / api 401 / internal 401 / pro→login / api 401） |
| 2026-05-29 | api コンテナ `--api-only`  | PASS | 3 項目                                                              |

## 本番 smoke 記録

| 日付       | 実施者 | Gate 5        | 備考                                                                      |
| ---------- | ------ | ------------- | ------------------------------------------------------------------------- |
| 2026-05-29 | agent  | **部分 PASS** | CF Access 廃止済・OAuth ログイン UI 確認。API 401 は **NAS 再デプロイ後** |

## NAS 再デプロイ手順（残 1 ステップ）

middleware 401 修正を本番へ反映する。

```bash
cd /path/to/vanguard   # NAS 上の clone
git pull --ff-only
bash scripts/deploy/deploy-vanguard.sh "$(pwd)"
docker compose exec api uv run python scripts/smoke_multi_user_cutover.py --api-base http://127.0.0.1:8000 --api-only
curl -s -o /dev/null -w '%{http_code}\n' https://keiba-lab.com/api/races/dates   # 401 期待
uv run task app:smoke-multi-user-cutover -- --frontend-base https://keiba-lab.com --api-base https://keiba-lab.com --api-only
```

## 参照

- [実装計画 Phase 5](../../../work/plan/multi-user-auto-predict-plan.md)
- [詳細設計 §10.4](../../../work/plan/multi-user-auto-predict-design.md)
- [P17 Stage 5 smoke（legacy）](./doctrine_integration_P17_stage5_smoke_20260527.md)
