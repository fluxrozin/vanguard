# Doctrine Integration P17 — レガシー UI 運用・削除方針 — 2026-05-27

## 概要

P17 Stage 4 リリース（[Stage 4 証跡](doctrine_integration_P17_stage4_release_20260527.md)）と運用責任者の意思決定に基づき、**本番運用の正本**と **レガシー UI の扱い**・**コード削除のタイミング**を記録する。

**関連 PR**: [#6](https://github.com/fluxrozin/vanguard/pull/6)（`feat/p17-stage4-route-promotion`）— `41a4191` / `1664517`（CI）/ `1c2b721`（レガシーリンク修正）

## 1. 本番運用の正本（採用済み・選択肢 A）

| 用途                       | 正本                                             | 備考                                                            |
| -------------------------- | ------------------------------------------------ | --------------------------------------------------------------- |
| 日常（予測・設定・PLAY）   | **`/pro`** / **`/play`**                         | ブックマーク・ホーム画面はここに統一する                        |
| 旧週次統計の参照           | **`artifacts/legacy_single_race/20260527/`**     | UI 削除後も JSON で参照可能                                     |
| 旧画面の確認（必要時のみ） | **`/legacy`**                                    | **長期運用**モードのみ。単体最適化 UI は API 410 のため実質不可 |
| 使わない                   | 旧 `single_race_opt` REST、日常の `/legacy` 依存 | `POST .../predict` 内のエンジン利用は維持                       |

**`single_race_opt` は機能として廃止済み**とみなす（REST は 410、新 UI は戦術 4 択・PRO/PLAY vessel）。

## 2. URL 正本（Stage 4）

| URL                                               | 挙動                                                                                                                                                                          |
| ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `/`                                               | `/pro` へ（遊びセッション中のみ `/play/races`）                                                                                                                               |
| `/pro`・`/play/*`                                 | 新 UI 正本                                                                                                                                                                    |
| `/v2`・`/v2/*`                                    | `/pro`・`/:path*` へ 301（`next.config.ts`）                                                                                                                                  |
| `/legacy`・`/legacy/monitoring`・`/legacy/race/*` | 旧 UI（参照用）。週次監視の**実装正本は Dev `/dev/pro` 週次タブ**（2026-05-28 · [monitoring 統合](./doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md)） |
| `/monitoring`                                     | `/legacy/monitoring` へ 301                                                                                                                                                   |
| `/race/:raceId`                                   | `/legacy/race/:raceId` へ 301（クエリ維持）                                                                                                                                   |

実装配置: 新 UI `frontend/src/app/(operator)/`、旧 UI `frontend/src/app/legacy/`。

## 3. フォローアップ: レガシー内リンクが `/pro` に飛ぶ問題（`1c2b721`）

### 3.1 症状

Stage 4 初回実装後、レガシー UI 内の「レース一覧」「戻る」が **`/` または `/race/*`** を指しており、ルート `/` が **`redirectAppRoot` → `/pro`** になるため、旧 UI から本格 UI に誤遷移した。

### 3.2 修正

| 対象                            | 変更                                                                              |
| ------------------------------- | --------------------------------------------------------------------------------- |
| `race-list.tsx`                 | レースリンク接頭辞を `/legacy/race`（prop `raceBasePath`、既定値 `/legacy/race`） |
| `legacy/race/[raceId]/page.tsx` | `backHref` → `/legacy`、URL 同期 → `/legacy/race/...`                             |
| `next.config.ts`                | `/monitoring`・`/race/:raceId` → `/legacy/*` へ 301                               |

## 4. レガシー UI のコード削除 — タイミング

**2026-06-04 完走（AUD-11）** — [削除証跡](doctrine_integration_P17_legacy_ui_removal_20260604.md)。以下 §4.1 は当時の GO 条件の記録である。

**2026-05-27 時点の方針（履歴）**: 即時削除は行わず、Stage 5 観察後に別 PR で削除 GO を合議する — 2026-05-28 延期可決後、観察継続のまま 2026-06-04 に実施した。

### 4.1 削除 GO の条件（すべて満たすこと）

| #   | 条件                                                                         |
| --- | ---------------------------------------------------------------------------- |
| 1   | PR #6（Stage 4）が `main` にマージ済みで本番再デプロイ済み                   |
| 2   | Stage 5: 新 PRO 統計が **1 週分**蓄積、PLAY 混入ゼロ                         |
| 3   | アクセスログで **`/legacy` ヒットが実質ゼロ**（目安: 観察週 + 追加 1〜2 週） |
| 4   | 旧 `single-race-*` API へのヒットが **410 のみ**（クライアント再試行なし）   |
| 5   | `/pro`・`/play` で運用上のロールバック要因がない                             |

### 4.2 削除 PR の想定スコープ（GO 時）

- `frontend/src/app/legacy/` および legacy 専用コンポーネントの整理
- `next.config.ts`: `/legacy/*` を `/pro` へ誘導（または 404 + 案内）
- **`artifacts/legacy_single_race/` は残す**
- `webui-guide.md` の `/legacy` 記述を「廃止済み」に更新

### 4.3 削除しないもの

- 旧統計スナップショット（`artifacts/legacy_single_race/`）
- `410 Gone` の API 挙動
- `/v2/*` → `/pro` の恒久リダイレクト
- ~~Plan 想定の緊急ロールバック用に `legacy/` ソースを残す~~ — **2026-06-04 削除済**。ロールバックは git revert（[削除証跡](doctrine_integration_P17_legacy_ui_removal_20260604.md) §4）

### 4.4 削除実施（2026-06-04）

| 項目                           | 状態                                                                                                             |
| ------------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| `frontend/src/app/legacy/`     | **削除**                                                                                                         |
| `race-list.tsx`（legacy 専用） | **削除**                                                                                                         |
| `/legacy/*`                    | **301** で正本 UI へ                                                                                             |
| 証跡                           | [doctrine_integration_P17_legacy_ui_removal_20260604.md](doctrine_integration_P17_legacy_ui_removal_20260604.md) |

## 5. 手動確認チェックリスト（PR #6 マージ・本番デプロイ後）

確認先: ローカル Docker（`127.0.0.1:3000` / `:8000`）および本番 **`https://keiba-lab.com`**（Cloudflare Access ログイン後）。

**結果**: 2026-05-27 運用者確認 — **すべて PASS** — [smoke 証跡](doctrine_integration_P17_stage5_smoke_20260527.md)

### 5.1 リダイレクト

- [x] `/` → `/pro`（シークレットウィンドウ推奨）
- [x] `/v2/pro/races` → `/pro/races`（301）
- [x] `/play` → `/play/races`
- [x] `/monitoring` → `/legacy/monitoring`
- [x] `/race/{id}` → `/legacy/race/{id}`

### 5.2 新 UI スモーク（DB 接続環境）

- [x] `/pro` ダッシュボード表示
- [x] `/pro/races` → `/pro/race/{id}` → 予測 1 回成功（410 ではない）
- [x] PLAY 開始 → `/play/races` → 予測 1 回成功

### 5.3 レガシー（参照用）

- [x] `/legacy` 一覧表示
- [x] レース行クリック → URL が **`/legacy/race/...`** のまま（`/pro` に飛ばない）
- [x] 「レース一覧に戻る」→ **`/legacy`**

### 5.4 API

```bash
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/api/predictions/single-race-options
# 期待: 410 — 本番も同一（/api リバプロ経由）
```

- [x] 旧 `single-race-*` GET → **410**
- [x] `POST .../predict` → **202**（410 ではない）

## 6. Stage 5 観察（進行中）

**kickoff**: [doctrine_integration_P17_stage5_kickoff_20260527.md](doctrine_integration_P17_stage5_kickoff_20260527.md)（2026-05-27、PR #6 マージ @ `9711d3f`）

- [x] PR #6 `main` マージ
- [x] 本番再デプロイ + §5 手動スモーク — [smoke 証跡](doctrine_integration_P17_stage5_smoke_20260527.md)（2026-05-27、`https://keiba-lab.com` 含む）
- [ ] 新 PRO mode 統計 1 週分蓄積
- [ ] PLAY 混入ゼロ（`mvp_weekly`）
- [ ] 旧 `single-race-*` API アクセスゼロ（ログ）
- [x] §4 削除 GO 判定 — **2026-06-04 実施**（[removal](doctrine_integration_P17_legacy_ui_removal_20260604.md)）

## 7. 参照

- [webui-guide.md §1.1.4](../../spec/webui-guide.md#114-レガシー-ui-運用削除方針stage-4-以降)
- [operations-guide.md §5.2.0.3](../../guide/operations-guide.md#5203-p17-stage-4-以降の-web-ui-運用)（観察期間は §5.2.0.4）
- [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §3.4.1 / §5.14
- [doctrine-integration-runbook.md](../../history/plans/doctrine-integration/doctrine-integration-runbook.md) §17.3 Stage 4–5
