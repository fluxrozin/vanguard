# Doctrine Integration P17 — Stage 0b 設計凍結草案 — 2026-05-26

## 概要

Plan §5.17 Stage 0b（W3–W4 / 加速 A2）の**合議前草案**である。PRO/PLAY 2 vessel フロー・影響プレビュー UX・Operator UX 表示・`single_race_opt` 廃止・統計連続性を `docs/spec/webui-guide.md` **§9** に凍結案として転記した。

## 正本転記

- [`docs/spec/webui-guide.md`](../../spec/webui-guide.md) §9.1–§9.7

## Stage 0a からの差分

| 項目           | Stage 0a          | Stage 0b（本草案）             |
| -------------- | ----------------- | ------------------------------ |
| ルート         | 現行 3 本の棚卸し | v3.0 新ルート 8 本 + legacy    |
| フロー         | マップ草案        | mermaid + セッション規律の凍結 |
| 影響プレビュー | 言及のみ          | preview/commit API + UI 3 段   |
| 統計           | —                 | §9.6 で Gate 4 射程を明示      |

## 合議

- パック: [`doctrine_integration_P17_stage0b_council_pack_20260526.md`](./doctrine_integration_P17_stage0b_council_pack_20260526.md)
- 期限目安: A2 / W4（Plan §7.5）
- 判定者: 運用 + モデル + 思想（§10 #18）

## 完了判定（合議後に更新）

- [x] 凍結草案 PR 起票（webui-guide §9）
- [x] 三者合議承認 — [minutes](./doctrine_integration_P17_stage0b_council_minutes_20260526.md)
- [x] webui-guide §9 Status → **Frozen**
- [x] checklist §5.13 Stage 0b `[x]`
- [ ] Stage 1 起票（`session_mode`・mutation preview API）
