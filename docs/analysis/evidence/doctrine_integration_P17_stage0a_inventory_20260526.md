# Doctrine Integration P17 — Stage 0a 画面棚卸し — 2026-05-26

## 概要

Plan §5.17 Stage 0a（W1–W2 / 加速 A1）の完了 evidence である。既存 Next.js UI（v2.x 凍結）のルート・機能・API・コンポーネント階層を棚卸しし、`docs/spec/webui-guide.md` **§8** に v3.0 Draft 付録として転記した。

## スコープ

| 項目            | 値                                               |
| --------------- | ------------------------------------------------ |
| 対象            | `frontend/src/app/` 配下 3 ルート + `layout.tsx` |
| 凍結方針        | §1.1（新規機能追加不可・バグ修正のみ）           |
| Stage 0b 引継ぎ | §8.5 PRO/PLAY マップ草案 → 三者合議で凍結 PR     |

## 棚卸しサマリ

| ルート           | 画面             | API 本数（ユニーク） | 主要永続化                          |
| ---------------- | ---------------- | -------------------- | ----------------------------------- |
| `/`              | レース一覧       | 2                    | URL クエリ                          |
| `/race/[raceId]` | レース詳細・予測 | 12                   | localStorage + 任意サーバ overrides |
| `/monitoring`    | 週次運用         | 4                    | なし（artifacts 読取のみ）          |

## 正本転記先

- [`docs/spec/webui-guide.md`](../../spec/webui-guide.md) §8.1–§8.6

## 所見（Stage 0b への入力）

1. **`single_race_opt` はレース詳細 1 画面に集約** — PRO 1 レース画面への統合が自然である。
2. **週次監視は PRO 専属** — PLAY は `artifacts/play_mode/<session_id>/` 分離（Plan §5.17.6）。
3. **数値入力 9 項目 + プリセット 5 種** — Vol.VI §04 影響プレビュー必須化の対象。即時 `PUT` は Stage 1 で preview/commit 2 段に置換する。
4. **ヘッダーナビ 2 リンクのみ** — v3.0 では vessel 宣言後にナビセットを切替える設計が必要である。

## 完了判定

- [x] 画面一覧 PR 相当の仕様追記（webui-guide §8）
- [x] 遷移図（mermaid）
- [x] PRO/PLAY マップ草案
- [ ] Stage 0b 設計凍結合議（A2 / W4 まで）
