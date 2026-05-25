# Doctrine Integration P17 — v3.0 ビジュアル方針 意思決定 — 2026-05-26

**正本**: [`webui-guide.md`](../../spec/webui-guide.md) §9.8

---

## 背景

P17 Stage 2（`frontend/src/app/v2/`）で機能実装（PRO/PLAY 2 vessel・影響プレビュー・理由ラベル等）が先行完了した。Stage 3 内部試用に向け、**ビジュアル設計の方向性**をユーザー意思で確定する必要があった。

Stage 0b 合議（2026-05-26）で §9.1–§9.7 の**機能凍結**は可決済である。本 decision は機能層を変更せず、**ビジュアル層の Frozen supplement** として §9.8 に追記する。

---

## 意思決定（2026-05-26）

| ID        | 論点               | 決定                                                                                 |
| --------- | ------------------ | ------------------------------------------------------------------------------------ |
| P17-VIS-1 | 設計起点           | **ゼロベース** — legacy v2.x / Stage 2 既存ビジュアルを引き継がない                  |
| P17-VIS-2 | レスポンシブ       | **モバイルファースト** + Tailwind デフォルトブレークポイントで PC 適応               |
| P17-VIS-3 | 外部参考           | **netkeiba レース一覧**を視覚/UX 参考（色遣い・余白・配置密度）。データ/API 結合禁止 |
| P17-VIS-4 | §9.1–§9.7 との関係 | 機能凍結は**不変更**。本決定はビジュアル層の追加規範のみ                             |
| P17-VIS-5 | 既存 `/v2/*` 実装  | 機能は維持。**ビジュアルリフレッシュ PR**を follow-up で起票                         |

---

## netkeiba 参考の境界

| 許容                                                 | 禁止                                         |
| ---------------------------------------------------- | -------------------------------------------- |
| 競馬場タブ・日付ピッカー・レースカードの UX パターン | netkeiba ロゴ・商標・ブランド配色の模倣      |
| 一覧画面の情報階層・スペーシング                     | netkeiba データ API / 表示データへの UI 結合 |
| 参考パターンとしての配置密度                         | ピクセルパーフェクトなクローン               |

コードベース内の netkeiba 参照は **データ層**（JV-Data 等）に限定され、UI 層から netkeiba 表示データを直接引かない。

---

## 事後反映

- [x] `webui-guide.md` §9.8 追記（Frozen supplement）
- [x] `webui-guide.md` §1.1.4 追記（変更履歴）
- [x] `doctrine-integration-checklist.md` §5.13 同期
- [x] `execution-backlog.md` P17 次 PR 候補にビジュアルリフレッシュ追記
- [ ] follow-up PR: `/v2/*` ビジュアルリフレッシュ（Stage 3 試用中または Stage 4 前）

---

## 関連 evidence

- Stage 0b 機能凍結: [doctrine_integration_P17_stage0b_council_minutes_20260526.md](./doctrine_integration_P17_stage0b_council_minutes_20260526.md)
- Stage 2 frontend: [doctrine_integration_P17_stage2_frontend_20260526.md](./doctrine_integration_P17_stage2_frontend_20260526.md)
