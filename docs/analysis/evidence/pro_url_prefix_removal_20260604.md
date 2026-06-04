# URL `/pro` プレフィックス廃止 — 2026-06-04

Status: **確定**（PLAY 廃止 follow-up）

## 背景

2026-06-04 の PLAY モード廃止（[`play_mode_removal_20260604.md`](play_mode_removal_20260604.md)）後も、本番 UI の URL は **`/pro/*`** プレフィックスを残していた。PRO/PLAY 2 vessel 時代の名残であり、単一 vessel では冗長である。

## 決定事項

| #   | 決定                                                                                   |
| --- | -------------------------------------------------------------------------------------- |
| 1   | 本番 UI を **`/` 根** に移行（`/races` · `/race/[id]` · `/settings` · `/admin/users`） |
| 2   | Dev UI を **`/dev` 根** に移行（`/dev/races` 等）                                      |
| 3   | 旧 **`/pro/*`** · **`/dev/pro/*`** は `next.config.ts` で **`/` 根** へ **301**        |
| 4   | 旧 **`/play/*`** の 301 先を **`/`** に変更（以前は `/pro`）                           |
| 5   | 旧 **`/race/:id` → `/legacy/race/:id`** 301 を撤去（本番 1 レースは `/race/[id]`）     |

## 実装

| 領域       | 変更                                                                    |
| ---------- | ----------------------------------------------------------------------- |
| App Router | `(operator)/pro/*` → `(operator)/*` · `(dev)/dev/pro/*` → `(dev)/dev/*` |
| 定数       | `V2_RACE_LIST_PATH` · `DEV_UI_BASE_PATH` · `dev-pro-path-map.ts`        |
| middleware | Operator 保護パスを `/` 根に再定義                                      |
| スクリプト | `monitor_p17_stage5.sh` · `smoke_multi_user_cutover.py`                 |

## 仕様正本の更新

- [`webui-guide.md`](../../spec/webui-guide.md) §9.1 · §1.1.4
- [`operations-guide.md`](../../guide/operations-guide.md) §5.2.0.3
- [`system-design.md`](../../spec/system-design.md) §7.3
- `.cursor/rules/dashboard-ui-copy.mdc`

## 不変

- API の `session_mode=pro` · `PredictionVessel = "pro"`（内部 vessel 識別子）
- CSS トークン `--vg-pro-*` · コンポーネント名 `Pro*`（UI ブランド用）
