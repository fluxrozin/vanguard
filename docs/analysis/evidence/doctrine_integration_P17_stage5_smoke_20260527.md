# Doctrine Integration P17 — Stage 5 手動スモーク完了 — 2026-05-27

## 概要

[運用方針 §5](doctrine_integration_P17_legacy_ui_ops_policy_20260527.md#5-手動確認チェックリストpr-6-マージ本番デプロイ後) の手動確認を、**ローカル Docker** および **本番 `https://keiba-lab.com`**（Cloudflare Access ログイン後）の両方で実施し、すべて PASS とした。

## 確認環境

| 環境     | フロント                | API                     | 備考                                        |
| -------- | ----------------------- | ----------------------- | ------------------------------------------- |
| ローカル | `http://127.0.0.1:3000` | `http://127.0.0.1:8000` | Docker 再ビルド後（`039f209` ナビ修正含む） |
| 本番     | `https://keiba-lab.com` | 同一オリジン `/api`     | Access 認証後。push + 再デプロイ済          |

## §5.1 リダイレクト

- [x] `/` → `/pro`（クライアント側 `redirectAppRoot`）
- [x] `/v2/pro/races` → `/pro/races`（308/301）
- [x] `/play` → `/play/races`（クライアント側 `router.replace`）
- [x] `/monitoring` → `/legacy/monitoring`（308/301）
- [x] `/race/{id}` → `/legacy/race/{id}`（308/301）

## §5.2 新 UI スモーク

- [x] `/pro` ダッシュボード表示（ホーム / レース一覧 / 設定 / 遊びモード）
- [x] ナビに **「従来 UI」リンクなし**（`039f209`）
- [x] `/pro/races` → `/pro/race/{id}` → 予測 1 回成功（410 ではない）
- [x] PLAY 開始 → `/play/races` → 予測 1 回成功

## §5.3 レガシー（参照用）

- [x] `/legacy` 一覧表示
- [x] レース行クリック → URL が **`/legacy/race/...`** のまま（`/pro` に飛ばない）
- [x] 「レース一覧に戻る」→ **`/legacy`**

## §5.4 API

- [x] `GET /api/predictions/single-race-options` → **410**（`SINGLE_RACE_OPT_RETIRED`）
- [x] `GET /api/predictions/single-race-ui-overrides` → **410**
- [x] `POST /api/races/{id}/predict` → **202**（PRO / PLAY 各 1 回）

## Stage 5 観察（未完了）

手動スモーク PASS は **デプロイ直後のゲート**である。以下は観察週（〜2026-06-03 目安）で継続確認する。

- [ ] 新 PRO mode 統計 1 週分蓄積
- [ ] PLAY 混入ゼロ（`mvp_weekly`）
- [ ] 旧 `single-race-*` API アクセスゼロ（ログ）
- [ ] `/legacy` アクセス実質ゼロ（ログ）

## 参照

- [Stage 5 kickoff](doctrine_integration_P17_stage5_kickoff_20260527.md)
- [legacy UI 運用方針 §5–§6](doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)
