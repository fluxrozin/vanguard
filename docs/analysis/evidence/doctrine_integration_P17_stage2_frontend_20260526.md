# Doctrine Integration P17 — Stage 2 フロントエンド — 2026-05-26

## 概要

P17 Stage 2（Plan §5.17 / checklist §5.14）の v2 UI を `frontend/src/app/v2/` 配下に並走実装し、increment 1–4 で機能面をクローズした。legacy UI（`/`, `/monitoring`）は凍結のまま、ヘッダーから `/v2` への試用導線を追加した。

## 実装ルート

| パス                     | 役割                                                                   |
| ------------------------ | ---------------------------------------------------------------------- |
| `/v2`                    | セッション宣言（PRO / PLAY モード選択）                                |
| `/v2/pro`                | PRO ダッシュボード（週次 progress・shrink・auto-halt・recent actions） |
| `/v2/pro/races`          | PRO レース一覧                                                         |
| `/v2/pro/race/[raceId]`  | PRO 1 レース（理由ラベル・予測結果・**予測履歴**・PAT）                |
| `/v2/pro/settings`       | 設定（影響プレビュー 2 段階ガード・一時調整期限必須）                  |
| `/v2/play`               | PLAY セッション（残額表示・自動終了）                                  |
| `/v2/play/races`         | PLAY レース選択                                                        |
| `/v2/play/race/[raceId]` | PLAY 1 レース（**予測履歴**・PAT・購入確定/見送り）                    |
| `/v2/play/settings`      | PLAY 設定（読み取り専用系）                                            |

> **2026-05-26 UX 第 2 弾で改定**（Stage 3b follow-up）: `/v2/play` は `/v2/play/races` へリダイレクト、`/v2/play/settings` は廃止。残額はサイトヘッダ `V2PlayBalanceBar`（§9.2.1a）。正本は [`webui-guide.md`](../../spec/webui-guide.md) および [Stage 3b frontend evidence §6](./doctrine_integration_P17_stage3b_frontend_20260526.md)。

## 主要コンポーネント

| コンポーネント             | ファイル                                      | 備考                                     |
| -------------------------- | --------------------------------------------- | ---------------------------------------- |
| 理由ラベル Badge + Tooltip | `components/v2/reason-label-badge.tsx`        | 数値非表示・`no_bet_reason_code` 解決    |
| shrink フェーズ            | `components/v2/shrink-phase-indicator.tsx`    | フェーズ名のみ                           |
| 影響プレビュー             | `components/v2/v2-portfolio-settings.tsx`     | preview → AlertDialog commit             |
| vessel 切替確認            | `components/v2/v2-nav.tsx`                    | AlertDialog                              |
| auto-halt カード           | `components/v2/v2-auto-halt-card.tsx`         | `mvp_weekly` latest から抽出             |
| セッション保持             | `lib/v2-session.ts`                           | PRO / PLAY vessel                        |
| 予測履歴（Timeline）       | `components/v2/prediction-timeline-panel.tsx` | PRO/PLAY 同等 UX（2026-05-26 follow-up） |
| PAT 買い方                 | `components/pat-instruction-panel.tsx`        | legacy と v3 共通 compact 表記           |
| 予測 API アダプタ          | `lib/prediction-snapshot-client.ts`           | vessel 別 snapshots/latest/version       |
| PLAY 購入確定              | `components/v2/v2-play-purchase-panel.tsx`    | 分析と購入分離・残額控除は確定時のみ     |

## バックエンド follow-up（Stage 1 残）

| 項目                 | 状態 | 備考                                                         |
| -------------------- | ---- | ------------------------------------------------------------ |
| PLAY 週次集計除外    | ✅   | `scripts/mvp_weekly_summary.py` + `pro_mode_stats_filter.py` |
| T2-8f periodic smoke | ✅   | increment 3 で PASS（本 increment では再実行しない）         |

## 品質ゲート

```bash
uv run task quality:frontend
```

increment 4 時点で lint / format check / typecheck を PASS すること（本 evidence 起票時に実行）。

## discoverability（increment 4）

legacy ルートレイアウト `frontend/src/app/layout.tsx` ヘッダーに **「v2 UI（試用）」** → `/v2` リンクを追加。既存ナビ（予測・週次状況）は変更なし。

## Storybook（延期）

| 項目                          | 状態                                                                                                                                                         |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| プロジェクト内 Storybook 設定 | ❌ 未導入（`.storybook/`・`*.stories.*` なし）                                                                                                               |
| Plan §5.17 Stage 2 完了条件   | Storybook 個別表示が列挙されている                                                                                                                           |
| 判断                          | **Stage 2 機能クロージャ時点では延期**。Next.js 16 + Tailwind CSS v4 + shadcn の初期 toolchain 追加が必要であり、UI 実装本体とは独立した follow-up PR とする |
| 対象コンポーネント（将来）    | `reason-label-badge`, `shrink-phase-indicator`, セッション宣言（`/v2` モード選択）                                                                           |

## 未着手（明示的スコープ外）

| 項目                              | 理由                                                                             |
| --------------------------------- | -------------------------------------------------------------------------------- |
| P17 Stage 4 legacy 昇格           | Plan A10/W15 で実施。`app/` → `legacy/` リネームは本 increment 対象外            |
| Gate 1 forward / Doctrine W1 週次 | DB 出走 0 件（[data wait](./doctrine_integration_p0_w22_data_wait_20260526.md)） |
| P17 Stage 3 試用                  | Stage 2 クロージャ後の次フェーズ                                                 |

## マージ

| 項目      | 値                                                              |
| --------- | --------------------------------------------------------------- |
| PR        | [#4](https://github.com/fluxrozin/vanguard/pull/4)              |
| マージ日  | 2026-05-26                                                      |
| merge SHA | `26ec025d756d5c959b4c5463c72672e8aa2f492e`（CI fix: `198219b`） |
| ブランチ  | `feat/doctrine-P17-stage2-frontend` → `main`                    |

## 次手

1. **Stage 3**: 内部試用・フィードバック収集（[kickoff](./doctrine_integration_P17_stage3_trial_kickoff_20260526.md)・Plan W14）
2. **データ到達後**: P0 w22 / Doctrine W1 `2026w23` 週次
3. **任意 follow-up**: Storybook 最小導入（3 コンポーネント）
