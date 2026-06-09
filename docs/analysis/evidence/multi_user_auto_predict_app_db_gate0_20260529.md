# マルチユーザー Phase 0 — app-db Gate 0 証跡 — 2026-05-29

## 概要

Phase 0 Gate 0（`app-db` 基盤）の検証記録である。手順正本は [`operations-guide.md`](../../guide/operations-guide.md) §5.10 / [`multi-user-auto-predict-plan.md`](../../history/plans/multi-user-auto-predict/multi-user-auto-predict-plan.md) Phase 0。

## Gate 0 チェックリスト

| #   | 項目                             | 結果 | 備考                                                                                              |
| --- | -------------------------------- | ---- | ------------------------------------------------------------------------------------------------- |
| 1   | `VANGUARD_APP_DATABASE_URL` 設定 | PASS | host=`127.0.0.1` db=`vanguard_app`                                                                |
| 2   | DB 接続 (`SELECT 1`)             | PASS | `docker-compose.dev.yml` `:15433`                                                                 |
| 3   | Alembic head                     | PASS | `001_initial_schema`                                                                              |
| 4   | 必須テーブル 5 件                | PASS | `users`, `user_daily_spend`, `race_inference_cache`, `auto_predict_runs`, `user_race_manual_lock` |
| 5   | JVStable 分離                    | PASS | app=`127.0.0.1:15433/vanguard_app` ≠ jv=`192.168.1.10:15132/jvstable_db`                          |
| 6   | マイグレーション冪等             | PASS | `run_app_db_migrations` x2                                                                        |
| 7   | export users                     | PASS | JSON 出力                                                                                         |
| 8   | export auto_predict_runs         | PASS | CSV 出力（`count=0`）                                                                             |

## 実行コマンド

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d app-db api --wait

VANGUARD_APP_DATABASE_URL="postgresql://${VANGUARD_APP_DB_USER}:${VANGUARD_APP_DB_PASSWORD}@127.0.0.1:15433/vanguard_app" \
  uv run task app:verify-app-db
```

## 実行結果（2026-05-29）

**ホスト**（`127.0.0.1:15433`）:

```
app-db 基盤検証 PASS count=8
```

**api コンテナ内**（`host=app-db`・`--skip-migration-rerun`）:

```
app-db 基盤検証 PASS count=7
```

JVStable 分離（コンテナ）: `app=app-db:5432/vanguard_app` ≠ `jv=192.168.1.10:15132/jvstable_db`

api lifespan ログ（マイグレーション）:

```
app-db マイグレーション開始
app-db マイグレーション完了
```

## Gate 0 判定

**PASS** — `docker compose up app-db api` でマイグレーション適用可能。JVStable（`DB_*`）と `app-db` は接続設定上完全分離されている。

## 参照

- 検証スクリプト: `scripts/verify_app_db.py`（`uv run task app:verify-app-db`）
- 実装計画 Phase 0: [`multi-user-auto-predict-plan.md`](../../history/plans/multi-user-auto-predict/multi-user-auto-predict-plan.md)
- Phase 5 切替（同一プロジェクト）: [`multi_user_auto_predict_phase5_cutover_20260529.md`](./multi_user_auto_predict_phase5_cutover_20260529.md)

## 更新履歴

| 日付       | 内容                                           |
| ---------- | ---------------------------------------------- |
| 2026-05-29 | 初版（ホスト 8/8 · api コンテナ 7/7 PASS）     |
| 2026-05-29 | 正本 doc 同期（plan §5.10 / operations §5.10） |
