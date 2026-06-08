# P17 Stage 5 — w23 週次監視（4b）— 2026-06-08

## 概要

**2026w23** P0-A 完走後、`scripts/monitor_p17_stage5.sh` を開発ホストで実行した（AUD-3 · Stage 5 **4b**）。

| 項目           | 状態                           |
| -------------- | ------------------------------ |
| 実行日         | **2026-06-08**                 |
| ログ           | `/tmp/p17_stage5_20260608.log` |
| スクリプト終了 | **exit 0**                     |

---

## 結果

### Legacy 単レース API（410 期待）

| パス                                        | HTTP（開発ホスト） | 備考                                           |
| ------------------------------------------- | ------------------ | ---------------------------------------------- |
| `/api/predictions/single-race-options`      | **401**            | Google OAuth 必須のため 410 到達前に認証ゲート |
| `/api/predictions/single-race-ui-overrides` | **401**            | 同上                                           |

**410 契約の確認**: `tests/unit/test_prediction_api.py` の single-race 系 **11 件 PASS**（認証なし TestClient で 410 を検証）。

**NAS 本番**: 410 応答ログは本番 API（keiba-lab.com）で別途確認すること（開発ホストでは OAuth により 401）。

### フロントエンドルート

| パス                 | HTTP | 期待 |
| -------------------- | ---- | ---- |
| `/`                  | 307  | ✅   |
| `/legacy`            | 308  | ✅   |
| `/legacy/monitoring` | 308  | ✅   |
| `/play`              | 308  | ✅   |

### 週次集計フィルタ（PLAY 除外）

- `test_weekly_scripts.py -k play_mode` — **3 PASS**
- `test_auto_halt.py -k excludes_play_mode` — **1 PASS**

### Doctrine forward プローブ

- `w1_ready=true` · **2026w23** rows=687

---

## 判定

- **開発ホスト監視完走** — pytest · ルート · プローブは PASS。
- **本番 410 follow-up クローズ** — [410 closure](./p17_prod_410_closure_20260608.md)（2026-06-08 · pytest 11 PASS · 本番未認証 401 は正常）。

---

## 参照

- [`monitor_p17_stage5.sh`](../../../scripts/monitor_p17_stage5.sh)
- [legacy UI 削除](./doctrine_integration_P17_legacy_ui_removal_20260604.md)
- [`execution-backlog.md`](../../guide/execution-backlog.md) AUD-3
