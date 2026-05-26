# Doctrine Integration P17 Stage 3b — Frontend 実装記録 — 2026-05-26

**正本要件**: [`doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md`](./doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md) v1.1  
**仕様同期先**: [`webui-guide.md`](../../spec/webui-guide.md) §9.8.8 / §9.8.9

| 項目         | 値                                                                                         |
| ------------ | ------------------------------------------------------------------------------------------ |
| Status       | **実装完了（試用中フォローアップ含む・マージ前）**                                         |
| ブランチ     | `feat/doctrine-P17-stage3b-visual-refresh`                                                 |
| 品質ゲート   | `uv run task quality:frontend` — ESLint / Prettier / TypeScript すべて clean（2026-05-26） |
| Stage 4 前提 | 本記録の PR ①〜④ + 試用中フォローアップがマージ済であること                                |

---

## 1. コミット構成（PR ①〜④）

| コミット  | メッセージ                                                         | 主な変更                                               |
| --------- | ------------------------------------------------------------------ | ------------------------------------------------------ |
| `4f28439` | feat: PR① デザイントークンと .list-edge ユーティリティを追加       | `globals.css` に `--vg-*` トークン + `.list-edge`      |
| `2d0073e` | feat: PR② 共通コンポーネントに vessel 別配色と edge-to-edge を適用 | `RaceNumberBadge` / `V2Nav` / `Button` variant 等      |
| `8dc23ec` | feat: PR③ PRO 画面群に新ビジュアル基調を適用                       | `/v2/pro/*` KPI グリッド・一覧・1 レース・設定         |
| `9bbd07d` | feat: PR④ PLAY 画面群に PLAY コーラル基調と残額バナーを適用        | `/v2/play/*` コーラル基調・sticky 残額・起動ダイアログ |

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

| 項目           | 確定仕様                                                                       |
| -------------- | ------------------------------------------------------------------------------ |
| 枠列           | **必須** — JRA 枠色 8 色を **TableCell 全面背景** に適用                       |
| 馬番列         | **必須** — 通常背景。数値は `font-mono tabular-nums`                           |
| 1 枠白         | `border-x border-neutral-300` で行背景と区別                                   |
| 1 人気行       | 枠色セルは維持。他列のみ `bg-sky-50`。最低オッズ `text-rose-600 font-semibold` |
| a11y           | 「枠」列 `aria-label="枠N番"` / 「馬番」列 `aria-label="馬番N"`                |
| 列構成（共通） | 枠 / 馬番 / 馬名+性齢/騎手/斤量（2 段）/ オッズ / 馬体重 / 着順                |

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

---

## 4. 残課題・Stage 4 前確認

| ID  | 項目                                | 状態       | 備考                                                    |
| --- | ----------------------------------- | ---------- | ------------------------------------------------------- |
| Q-3 | 出馬表モバイル列セット最終決定      | **closed** | 枠/馬番/馬名/オッズ/馬体重/着順で確定（枠列に枠色背景） |
| Q-5 | 1 レース ◀R / R▶ スワイプ           | open       | 矢印ボタンのみ実装済。スワイプは follow-up              |
| Q-6 | PLAY 残額 sticky 位置               | open       | `top-16`（v2 ヘッダ下）で試用中                         |
| Q-7 | Storybook / 視覚回帰自動化          | open       | 手動目視 + §13.5 スクショ比較で代替（延期継続）         |
| —   | §13.5 BEFORE/AFTER スクショ手動撮影 | open       | ユーザー手動                                            |
| —   | `main` マージ + Stage 4 ルート昇格  | open       | checklist §5.14 Stage 4                                 |

---

## 5. 品質ゲート記録

```text
$ uv run task quality:frontend
ESLint: 0 件 / Prettier: All match / TypeScript: 0 件
```

試用中フォローアップ後も同 baseline を維持している（2026-05-26 確認）。
