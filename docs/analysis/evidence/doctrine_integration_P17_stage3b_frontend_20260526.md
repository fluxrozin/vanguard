# Doctrine Integration P17 Stage 3b — Frontend 実装記録 — 2026-05-26

**正本要件**: [`doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md`](./doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md) v1.1  
**仕様同期先**: [`webui-guide.md`](../../spec/webui-guide.md) §9.2.1a / §9.4.5.1 / §9.4.6 / §9.8.9 / §9.10 / §9.10.2

| 項目         | 値                                                                                         |
| ------------ | ------------------------------------------------------------------------------------------ |
| Status       | **実装完了（試用中フォローアップ含む・マージ前）**                                         |
| ブランチ     | `feat/doctrine-P17-stage3b-visual-refresh`                                                 |
| 品質ゲート   | `uv run task quality:frontend` — ESLint / Prettier / TypeScript すべて clean（2026-05-26） |
| Stage 4 前提 | 本記録の PR ①〜④ + 試用中フォローアップがマージ済であること                                |

---

## 1. コミット構成（PR ①〜④）

| コミット  | メッセージ                                                             | 主な変更                                               |
| --------- | ---------------------------------------------------------------------- | ------------------------------------------------------ |
| `4f28439` | feat: PR① デザイントークンと .list-edge ユーティリティを追加           | `globals.css` に `--vg-*` トークン + `.list-edge`      |
| `2d0073e` | feat: PR② 共通コンポーネントに vessel 別配色と edge-to-edge を適用     | `RaceNumberBadge` / `V2Nav` / `Button` variant 等      |
| `8dc23ec` | feat: PR③ PRO 画面群に新ビジュアル基調を適用                           | `/v2/pro/*` KPI グリッド・一覧・1 レース・設定         |
| `9bbd07d` | feat: PR④ PLAY 画面群に PLAY コーラル基調と残額バナーを適用            | `/v2/play/*` コーラル基調・sticky 残額・起動ダイアログ |
| `0757dcb` | feat: v2 UX フォローアップ（PLAY 残額ヘッダ統合・レース一覧/詳細改善） | §6 UX 第 2 弾（残額ヘッダ・予想列・ルート整理 等）     |

---

## 2. 試用中フォローアップ（目視確認に基づく修正）

PR ①〜④ マージ後の目視確認で、edge-to-edge 全幅と出馬表枠色表示に不足が判明した。以下を追加実装した（**単独コミット前・作業ツリー上**）。

### 2.1 edge-to-edge 全幅（`/v2/*` ヘッダ帯含む）

**問題**: ルート `app/layout.tsx` の `<main className="container mx-auto px-4">` が `/v2/*` も包み、v2 ヘッダ帯（紺/コーラル）およびリスト系コンポーネントが画面端まで届かなかった。子コンポーネントの `-mx-4` 相殺では不十分であった。

**解決**:

| 変更                       | ファイル                                                               |
| -------------------------- | ---------------------------------------------------------------------- |
| ルート layout 簡素化       | `frontend/src/app/layout.tsx` — `html` / `body` / フォントのみ         |
| 従来 UI 専用 layout 新設   | `frontend/src/app/(legacy)/layout.tsx` — 従来ヘッダ + `container px-4` |
| 従来ページ移動             | `page.tsx` / `monitoring/` / `race/` → `(legacy)/` 配下                |
| v2 shell 全幅化            | `v2-layout-shell.tsx` — ヘッダ `w-full`、本体モバイル `px-0`           |
| `-mx-4` ハック削除         | `v2-race-list.tsx` / `pat-instruction-panel.tsx` / play 各 page 等     |
| ダッシュボード KPI edge 化 | `Card variant="edge"`（モバイル `border-b` のみ、PC で角丸復帰）       |

**副次効果**: `/v2/*` から従来 UI の二重ヘッダ（「予測 / 週次状況 / v2 UI（試用）」）が除去される。

### 2.2 出馬表 — 枠色はセル全面背景（netkeiba 参考）

**問題**: `RaceCardTable` の枠番が角丸バッジ表示であり、netkeiba 出馬表（モバイル/PC）の「左端カラーブロック + 馬番」パターンと不一致であった。

**解決**（`frontend/src/components/race-card-table.tsx`）:

| 項目           | 確定仕様                                                                                       |
| -------------- | ---------------------------------------------------------------------------------------------- |
| 枠列           | **必須** — JRA 枠色 8 色を **TableCell 全面背景** に適用                                       |
| 馬番列         | **必須** — 通常背景。数値は `font-mono tabular-nums`                                           |
| 1 枠白         | `border-x border-neutral-300` で行背景と区別                                                   |
| 1 人気行       | 枠色セルは維持。他列のみ `bg-sky-50`。最低オッズ `text-rose-600 font-semibold`                 |
| a11y           | 「枠」列 `aria-label="枠N番"` / 「馬番」列 `aria-label="馬番N"`                                |
| 列構成（共通） | 枠 / 馬番 / 馬名+性齢/騎手/斤量（2 段）/ **予想**（§9.10.2 / §9.10.3）/ オッズ / 馬体重 / 着順 |

---

## 3. 主要ファイル一覧

### PR ①

- `frontend/src/app/globals.css`

### PR ②

- `frontend/src/components/v2/race-number-badge.tsx`（新規）
- `frontend/src/components/icons/index.ts`（新規）
- `frontend/src/components/ui/button.tsx` / `card.tsx`
- `frontend/src/components/v2/v2-nav.tsx` / `v2-layout-shell.tsx` / `v2-race-detail-layout.tsx`
- `frontend/src/components/race-card-table.tsx` / `pat-instruction-panel.tsx`
- `frontend/src/components/v2/prediction-timeline-panel.tsx` / `reason-label-badge.tsx` / `shrink-phase-indicator.tsx` / `prediction-source-audit.tsx`

### PR ③

- `frontend/src/app/v2/pro/page.tsx` / `races/page.tsx` / `race/[raceId]/page.tsx` / `settings/page.tsx`
- `frontend/src/components/v2/v2-portfolio-settings.tsx` / `v2-auto-halt-card.tsx` / `v2-hit-rate-context-card.tsx`
- `frontend/src/components/v2/v2-race-list.tsx` / `v2-race-list-page.tsx`

### PR ④

- `frontend/src/app/v2/play/page.tsx` / `races/page.tsx` / `race/[raceId]/page.tsx` / `settings/page.tsx`
- `frontend/src/components/v2/play-mode-start-dialog.tsx` / `v2-play-purchase-panel.tsx` / `play-race-stance-field.tsx`

### 試用中フォローアップ

- `frontend/src/app/layout.tsx` / `(legacy)/layout.tsx` + ページ移動
- `frontend/src/components/race-card-table.tsx`（枠列に枠色セル全面背景・馬番列は通常背景）
- 上記 §2.1 参照ファイル

### UX フォローアップ第 2 弾（`0757dcb`）

- `frontend/src/components/v2/v2-play-balance-bar.tsx` / `v2-play-session-context.tsx` / `race-prediction-marks.ts`
- `frontend/src/lib/v2-route-guards.ts` / `v2-race-sticky-header.tsx` / `v2-race-list.tsx`
- `frontend/src/app/v2/play/page.tsx` / `settings/page.tsx` — 詳細は §6

---

## 6. UX フォローアップ第 2 弾（2026-05-26）

コミット `0757dcb`。`webui-guide.md` §9.2.1a / §9.10.2 等に同期済。

### 6.1 PLAY 残額 — サイトヘッダ常時表示

| 項目           | 確定仕様                                                                                  |
| -------------- | ----------------------------------------------------------------------------------------- |
| コンポーネント | `V2PlayBalanceBar` + `V2PlaySessionProvider`（`v2-play-session-context.tsx`）             |
| 配置           | `V2LayoutShell` サブナビ直下。PLAY セッション中は全 PLAY 画面で常時                       |
| 表示           | `{残額} 円 / {開始時予算} 円`（開始時予算は薄色・小さめ）                                 |
| 廃止           | `/v2/play` 残額ハブ、`/v2/play/settings`、一覧 `headerExtra` 残額、1 レース sticky 内残額 |

### 6.2 ルート・ナビ

| 変更                | 内容                                                                  |
| ------------------- | --------------------------------------------------------------------- |
| `/v2/play`          | `/v2/play/races` へリダイレクト（`V2_PLAY_HOME_PATH`）                |
| `/v2/play/settings` | `/v2/play/races` へリダイレクト（画面廃止）                           |
| PLAY サブナビ       | **レース選択** + **本格運用モードに戻る**（「残額」「設定」タブ削除） |

### 6.3 レース一覧・詳細

| 変更                      | 内容                                                                 |
| ------------------------- | -------------------------------------------------------------------- |
| `V2RaceList`              | 行全体クリックで出馬表へ。R バッジ `md`                              |
| `V2RaceStickyHeader`      | PLAY 残額帯除去。モバイル前後レースは番号のみ（`< md` で矢印非表示） |
| `PredictionTimelinePanel` | 履歴 0 件時はパネル非表示                                            |
| 予測実行 UI               | `Card` → `<section aria-label="予測実行">`（PRO/PLAY 共通）          |
| 戦術/買い方               | ボタン内 **上限 {n} 円** 表示。下部補足文削除                        |

### 6.4 出馬表「予想」列（現行・予算後印）

| 項目   | 内容                                                                  |
| ------ | --------------------------------------------------------------------- |
| 実装   | `race-prediction-marks.ts` + `RaceCardTable` `prediction` prop        |
| 印     | ◎ 本推奨軸 / ○ 本推奨相手 / △ 参考（見送り reference のみ）/ ― 未登場 |
| 根拠   | `mark_basis=budget_tickets`（§9.10.2 legacy）                         |
| 非表示 | ML 勝率・推奨額・netkeiba 印・ERI 数値                                |

**正本**: §7 / [`webui-guide.md` §9.10.3](../../spec/webui-guide.md#9103-出馬表予想列--予算執行前-ev-印正本実装済)（新規予測は `entry_marks` 優先。本節ロジックは旧スナップショット向けフォールバック）

---

## 7. 予算執行前 EV 印（`pre_budget_ev_win`）

Status: **実装済**（2026-05-27）。

### 7.1 背景

現行 §6.4 は `prediction.tickets`（MILP・予算上限後）から印を導出する。出馬表では **EV 閾値通過後・予算執行前** の単勝 ERI 強さを示す方が、PAT パネル（実際の購入券）と役割分担できる。

### 7.2 仕様サマリ

| 項目           | 内容                                                                                                |
| -------------- | --------------------------------------------------------------------------------------------------- |
| 正本           | [`webui-guide.md` §9.10.3](../../spec/webui-guide.md#9103-出馬表予想列--予算執行前-ev-印正本実装済) |
| `mark_basis`   | `pre_budget_ev_win`                                                                                 |
| データソース   | `executable_candidates` の `bet_type=win` のみ。馬番ごと `max(expected_return_index)`               |
| ◎              | win ERI 1 位（tie-break: `horse_number` 昇順）                                                      |
| ○              | 2 位以降で閾値通過（暫定: 通過全頭で ◎ 以外は ○）                                                   |
| △              | `reference_candidates` のみに含まれる馬                                                             |
| API            | `entry_marks: dict[int, honmei\|aite\|sankou]` / `mark_basis`                                       |
| フォールバック | `entry_marks` 無し → §6.4 `buildLegacyVanguardPredictionMarksByHorse`（§9.10.2）                    |
| 制約           | 戦術/買い方変更のみでは印不変（再予測必要）。複式券は印に不使用                                     |

### 7.3 実装記録（完了）

| レイヤ       | 変更                                                                                                                         |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------- |
| バックエンド | `prediction_service.py` — `_build_entry_marks_from_candidates` + `PredictionResultPayload` / `LatestPredictionResponse` 拡張 |
| API スキーマ | OpenAPI エクスポート + `frontend/src/lib/types.generated.ts` 型生成                                                          |
| フロント     | `race-prediction-marks.ts` — `entry_marks` 優先表示、`RaceCardTable` 経由で配線                                              |
| テスト       | `tests/unit/services/test_entry_marks.py` — tie-break / max ERI / △ / executable 優先 / 非 win 除外 / 空候補                 |

---

## 4. 残課題・Stage 4 前確認

| ID  | 項目                                | 状態       | 備考                                                          |
| --- | ----------------------------------- | ---------- | ------------------------------------------------------------- |
| Q-3 | 出馬表モバイル列セット最終決定      | **closed** | 枠/馬番/馬名/**予想**/オッズ/馬体重/着順（§9.10.2 / §9.10.3） |
| Q-5 | 1 レース ◀R / R▶ スワイプ           | open       | 矢印ボタンのみ実装済。スワイプは follow-up                    |
| Q-6 | PLAY 残額表示位置                   | **closed** | サイトヘッダ `V2PlayBalanceBar` に統合（§6.1）                |
| Q-7 | Storybook / 視覚回帰自動化          | open       | 手動目視 + §13.5 スクショ比較で代替（延期継続）               |
| —   | §13.5 BEFORE/AFTER スクショ手動撮影 | open       | ユーザー手動                                                  |
| —   | `main` マージ + Stage 4 ルート昇格  | open       | checklist §5.14 Stage 4                                       |

---

## 5. 品質ゲート記録

```text
$ uv run task quality:frontend
ESLint: 0 件 / Prettier: All match / TypeScript: 0 件
```

試用中フォローアップ後も同 baseline を維持している（2026-05-26 確認）。
