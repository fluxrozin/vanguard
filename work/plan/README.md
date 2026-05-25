# Vanguard Doctrine Integration — 計画書一式

本ディレクトリは [`work/materials/`](../materials/) 配下の Vanguard 思想書（Doctrine 全 5 巻）を、現行 Vanguard システム（`docs/spec/` 正本仕様・`src/vanguard/` 実装・`frontend/` UI）へ段階的に統合するための計画文書群である。

**直近の改訂（2026-05-25）**: Doctrine Vol.IV / Vol.V に追加された 6 つの新節（Vol.IV §02-a DD 4 視点・§02-b 期待値選別・§04-a 3 制約／Vol.V §00-a 階層構造・§06-a Operator UX Doctrine・§07-a 現在地トレース）を計画書 4 文書に同期反映し、新規 Phase P16 Operator UX Doctrine を追加した（plan.md v2.1）。

## 1. 文書構成

| #   | 文書                                                                    | 役割              | 主な利用者                       |
| --- | ----------------------------------------------------------------------- | ----------------- | -------------------------------- |
| 1   | [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)        | 戦略文書（v2.0）  | 全員（最初に読む）               |
| 2   | [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md)  | 実施手順書        | 実装担当（日次）                 |
| 3   | [`doctrine-integration-roadmap.md`](./doctrine-integration-roadmap.md)  | ロードマップ      | PM / 運用責任者（週次）          |
| 4   | [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) | チェックリスト | Gate 判定者・合議参加者（節目）  |

## 2. 文書間の責務分担

```text
   plan.md           runbook.md         roadmap.md          checklist.md
  ┌──────┐          ┌─────────┐        ┌──────────┐        ┌─────────────┐
  │ Why  │  ──→  │  How   │  ──→  │  When  │  ──→  │  Did we?   │
  │ What │          │ (steps) │        │ (calendar)│        │ (gates)     │
  └──────┘          └─────────┘        └──────────┘        └─────────────┘
   思想               手順               時間              判定証跡
```

- `plan.md` は **なぜ何を採るのか**を記す（戦略・受容地図・和解パターン）。
- `runbook.md` は **どう実装するのか**を記す（手順・コマンド・差分・完了基準）。
- `roadmap.md` は **いつ動かすのか**を記す（カレンダー・依存・Gate 配置）。
- `checklist.md` は **何を確認したのか**を記す（Gate 通過証跡・合議結果・正本同期）。

## 3. 読み順（初見の場合）

1. `plan.md` §0〜§4 を読む（30 分）。思想と Vanguard の対応を把握する（**§0.3 不変条件 7 原則・§3.0 受容地図の前提（階層・3 制約・DD 4 視点）を必ず読む**）。
2. `plan.md` §5（P1〜P16）と `plan.md` §7（16 週ロードマップ）を流し読み（30 分）。
3. 担当する Phase Pn について `runbook.md` 該当節を熟読（15 分）。**着手前は必ず `runbook.md` §0.6 3 制約 PASS セルフチェックを実施する**。
4. `roadmap.md` で今週の自分の位置と前後の依存を確認（10 分）。
5. 着手前に `checklist.md` の事前条件を確認、完了時に事後条件にチェックを入れる。

なお、P16 Operator UX Doctrine の担当者は `docs/spec/webui-guide.md` と `frontend/` の同時更新が必要である。Frontend / バックエンド双方の責任範囲を `plan.md` §5.16 と `roadmap.md` §7 役割分担で確認すること。

## 4. 改訂・同期の方針

- 戦略レベルの変更（受容項目の追加・棄却、ロードマップ全体の組み換え）は `plan.md` を改訂し、本 README と各文書を同期させる。
- 手順レベルの追補（コマンド変更・追加検証ステップ）は `runbook.md` のみを改訂する。
- スケジュール変更（Gate のずれ・週次配置の変更）は `roadmap.md` のみを改訂する。
- 完了報告・合議結果・Gate 判定は `checklist.md` に追記し、最終的に `docs/analysis/evidence/` にスナップショットを保存する。

## 5. アーカイブ条件

16 週ロードマップが完走（または中止）したら、`plan.md` §11.3 のアーカイブ手順に従い、本ディレクトリの 4 文書を `docs/history/` 配下にまとめて移動する。`work/materials/` 配下の Doctrine 全 5 巻は思想素材集として `work/materials/` に残す。

## 6. 関連正本

- 上位（中長期方針）: [`docs/guide/strategy-and-roadmap.md`](../../docs/guide/strategy-and-roadmap.md)
- 直近キュー: [`docs/guide/execution-backlog.md`](../../docs/guide/execution-backlog.md)
- 仕様正本: [`docs/spec/`](../../docs/spec/) 配下（同期対象は `plan.md` §11.1）
- UI 仕様正本: [`docs/spec/webui-guide.md`](../../docs/spec/webui-guide.md)（P16 Operator UX Doctrine の同期先）
- Frontend 実装: [`frontend/`](../../frontend/)（P16 Stage 2 以降の改修対象）
- 入力資料: [`work/materials/`](../materials/) 配下の Doctrine 全 5 巻
