# Doctrine Integration P17 — 本番 legacy API 410 確認 — 2026-05-27

## 概要

Stage 5 完了条件 #4「旧 `single-race-*` API が **410 のみ**」のうち、**挙動確認**を再整理する。週次「アクセスログでゼロ件」は観察週継続（本書では完了としない）。

## 確認結果サマリ

| 経路                                    | 結果                                      | 判定                                                                                   |
| --------------------------------------- | ----------------------------------------- | -------------------------------------------------------------------------------------- |
| **本番・Access 認証後**（手動スモーク） | `GET .../single-race-options` → **410**   | **PASS**（正本）                                                                       |
| **本番・未認証 curl**（本日 CLI）       | **302** → Cloudflare Access ログイン HTML | **410 未検証**（認証壁・API 未到達）                                                   |
| **ローカル Docker**（2026-05-27 日中）  | **410** ×2                                | **PASS**（[monitor](./doctrine_integration_P17_stage5_monitor_20260527.md) 17:45 JST） |
| **ローカル Docker**（本日 18:59）       | **000**                                   | コンテナ **停止中** — 再確認は `docker compose up -d` 後                               |

## 本番 CLI 再確認（2026-05-27T18:59 JST）

```bash
curl -sS -o /dev/null -w "%{http_code}" https://keiba-lab.com/api/predictions/single-race-options
# → 302（Cloudflare）

curl -sS -L -o /dev/null -w "%{http_code}" https://keiba-lab.com/api/predictions/single-race-options
# → 200（Access ログインページ HTML）
```

**解釈**: 公衆インターネットからの無認証 curl では API バックエンドに到達しない。410 の正本確認は **Access 認証後の同一オリジン `/api`**（ブラウザまたは認証済みセッション）とする。

## 正本: 手動スモーク（2026-05-27）

[Stage 5 smoke](./doctrine_integration_P17_stage5_smoke_20260527.md) §5.4:

| エンドポイント                                  | HTTP    | 本文                      |
| ----------------------------------------------- | ------- | ------------------------- |
| `GET /api/predictions/single-race-options`      | **410** | `SINGLE_RACE_OPT_RETIRED` |
| `GET /api/predictions/single-race-ui-overrides` | **410** | 同上                      |

環境: `https://keiba-lab.com`（Cloudflare Access ログイン後・push + 再デプロイ済）。

## コード・単体テスト（継続有効）

| 層     | 確認                                                                  |
| ------ | --------------------------------------------------------------------- |
| API    | `src/vanguard/api/routes/predictions.py` — `raise_single_race_gone()` |
| テスト | `tests/unit/.../test_prediction_api.py` — 410 期待                    |

## Stage 5 #4 の分解

| サブ条件                                                   | 状態                                     |
| ---------------------------------------------------------- | ---------------------------------------- |
| 4a. エンドポイントが 410 を返す（認証後）                  | [x] smoke 20260527                       |
| 4b. 観察週中のクライアント再試行・非 410 アクセス **ゼロ** | [ ] API ログ集計（ダッシュボード未構築） |

kickoff #4 は **4a 完了・4b 観察中** と checklist に記録する。

## 運用者向け再確認手順

1. `https://keiba-lab.com` に Access ログイン
2. ブラウザ DevTools → Network → `GET /api/predictions/single-race-options` → **410**
3. またはローカル: `docker compose up -d` → `uv run task analysis:monitor-p17-stage5`（legacy **410** 行）

## 参照

- [Stage 5 kickoff](./doctrine_integration_P17_stage5_kickoff_20260527.md)
- [legacy UI 運用方針 §5](./doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)
