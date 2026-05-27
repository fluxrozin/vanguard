# Doctrine Integration P17 — Storybook 導入 — 2026-05-27

## 概要

Next.js 16 + Tailwind v4 環境向けに Storybook 10.4.1（`@storybook/nextjs-vite`）を導入し、V2 共通コンポーネント 3 件の stories を追加した。

## 構成

| 項目    | 内容                                                                           |
| ------- | ------------------------------------------------------------------------------ |
| 設定    | `frontend/.storybook/main.ts` · `preview.ts`                                   |
| 依存    | `storybook@10.4.1` · `@storybook/nextjs-vite@10.4.1` · `@storybook/addon-a11y` |
| ESLint  | `eslint-plugin-storybook` flat recommended                                     |
| taskipy | `web:storybook` · `web:storybook:build`                                        |

## Stories

| コンポーネント         | ファイル                             |
| ---------------------- | ------------------------------------ |
| `ReasonLabelBadge`     | `reason-label-badge.stories.tsx`     |
| `V2AutoHaltCard`       | `v2-auto-halt-card.stories.tsx`      |
| `ShrinkPhaseIndicator` | `shrink-phase-indicator.stories.tsx` |

## 起動

```bash
uv run task web:storybook
# http://localhost:6006
```

```bash
uv run task web:storybook:build
```

## 備考

- `tsc --noEmit` から `.storybook/**` と `**/*.stories.tsx` を exclude（Storybook 専用型は SB ビルドで検証）。
- P17 Stage 2 クロージャ時点の「Storybook 延期」は本 PR で解消。
