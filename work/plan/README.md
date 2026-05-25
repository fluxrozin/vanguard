# Vanguard Doctrine Integration — 計画書一式

本ディレクトリは [`work/materials/`](../materials/) 配下の Vanguard 思想書（Doctrine 全 5 巻 + 補巻 Vol.VI 資金編）を、現行 Vanguard システム（`docs/spec/` 正本仕様・`src/vanguard/` 実装・`frontend/` UI）へ段階的に統合するための計画文書群である。

**直近の改訂（2026-05-25 同日内追補・plan.md v2.3 / Web UI 全面新設計への転換）**: 既存 `single_race_opt` の過渡期タブー 4 件を受け、Vol.VI §06–§08 PRO/PLAY 規律と Vol.V §06-a Operator UX Doctrine を両立させるために、**既存 Web UI を全面凍結し白紙再設計**する方針を採用した。

- **P16 を Stage 0–1 に縮小**: 理由ラベル正本・API 配線確定（既完了）まで。UI 具現は P17 へ統合。
- **P17 を「Web UI 全面新設計」へスコープ拡大**: PRO/PLAY 2 vessel + Operator UX Doctrine の UI 具現 + Vol.VI §04 影響プレビュー UI + 既存 `single_race_opt` 廃止 + `frontend/` 全画面の白紙再構築。**本期 16 週でリリース**。
- **Stage 構成（v2.3）**: Stage 0a 画面棚卸し（W1–W2）/ Stage 0b 設計凍結（W3–W4）/ Stage 1 バックエンド配線（W5–W8）/ Stage 2 フロントエンド実装（W9–W13）/ Stage 3 試用（W14）/ Stage 4 リリース（W15）/ Stage 5 観察（W16）。
- **統計連続性方針**: 旧統計は `artifacts/legacy_single_race/<yyyymmdd>/` にスナップショット保存（読み取り専用）、新統計は新 PRO mode 起点でリセット。Gate 4 採用ゲート評価は新統計で行う（信頼性は Stage 5 観察 1 週分に限定的）。
- **Gate 4 通過判定の前提**: 「P17 リリース完了 + 新統計 forward 観察体制確立」を含める（v2.2 の Gate 4 除外規定を撤回）。新統計での採用ゲート PASS / FAIL 確定は次クォーター四半期合議に持ち越し。加速トラック（A1–A10）は P1〜P15 側の実装・層 B・層 A 短縮を指し、P17 の W1–W16 は短縮しない。

なお同日先行で行った plan.md v2.1（Vol.IV/V 追加 6 新節同期・P16 新設）・v2.2（Vol.VI 統合・8 不変条件・資金統治 4 層スタック・P17 新設）も継続反映されている。Vol.VI §02 / §05「ガードレール乗数原理」（不変条件 #8）・§3.0.4「資金統治の階層フレーム」（3 層予算階層 × 4 層スタック）・P1（Vol.VI §03 採用順序）・P7（乗数原理）・§10 合議事項 #16（短窓トリガ採否）は前バージョンから継承。

## 1. 文書構成

| #   | 文書                                                                    | 役割              | 主な利用者                       |
| --- | ----------------------------------------------------------------------- | ----------------- | -------------------------------- |
| 1   | [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)        | 戦略文書（v2.3）  | 全員（最初に読む）               |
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

1. `plan.md` §0〜§4 を読む（30 分）。思想と Vanguard の対応を把握する（**§0.3 不変条件 8 原則・§3.0 受容地図の前提（階層・3 制約・DD 4 視点・資金統治 4 層）を必ず読む**）。
2. `plan.md` §5（P1〜P17）と `plan.md` §7（16 週ロードマップ）を流し読み（30 分）。
3. 担当する Phase Pn について `runbook.md` 該当節を熟読（15 分）。**着手前は必ず `runbook.md` §0.6 3 制約 PASS セルフチェック + §0.7.1 資金統治 4 層スタック設計契約を確認する**。
4. `roadmap.md` で今週の自分の位置と前後の依存を確認（10 分）。
5. 着手前に `checklist.md` の事前条件を確認、完了時に事後条件にチェックを入れる。

なお、**P17 Web UI 全面新設計の担当者**は `docs/spec/webui-guide.md` v3.0 と `frontend/app/v2/` の同時新規構築が必要である。Frontend 専属 / バックエンド専属の責任範囲を `plan.md` §5.17 と `roadmap.md` §7 役割分担で確認すること。**P17 はバックエンドの統計分離（`artifacts/play_mode/`）と影響プレビュー API（preview / commit 2 段階分離）が伴うため、(1) 本格モード統計への混入禁止 (2) プレビュー省略 commit の API レベル拒否 を単体テストで保証する規律を最優先で守る**。既存 UI は v2.3 改訂以降は全面凍結（バグ修正も最小限）であり、新機能追加は P17 Stage 4 リリース後の新 UI に対してのみ受け入れる。

## 4. 改訂・同期の方針

- 戦略レベルの変更（受容項目の追加・棄却、ロードマップ全体の組み換え）は `plan.md` を改訂し、本 README と各文書を同期させる。
- 手順レベルの追補（コマンド変更・追加検証ステップ）は `runbook.md` のみを改訂する。
- スケジュール変更（Gate のずれ・週次配置の変更）は `roadmap.md` のみを改訂する。
- 完了報告・合議結果・Gate 判定は `checklist.md` に追記し、最終的に `docs/analysis/evidence/` にスナップショットを保存する。

## 5. アーカイブ条件

16 週ロードマップが完走（または中止）したら、`plan.md` §11.3 のアーカイブ手順に従い、本ディレクトリの 5 文書を `docs/history/` 配下にまとめて移動する。`work/materials/` 配下の Doctrine 全 5 巻 + 補巻 Vol.VI 資金編は思想素材集として `work/materials/` に残す。**P17 は本期 Stage 0a〜Stage 5 まで完走する想定**であるが、新統計での採用ゲート PASS / FAIL 確定（n_bets ≥ 150 を満たすか）は Stage 5 観察 1 週では足りないため、次クォーター四半期合議に持ち越す。`docs/analysis/evidence/doctrine_integration_P17_next_quarter_handover_<yyyymmdd>.md` に引き継ぎ事項を起票し、次クォーター計画書から参照する。

## 6. 関連正本

- 上位（中長期方針）: [`docs/guide/strategy-and-roadmap.md`](../../docs/guide/strategy-and-roadmap.md)
- 直近キュー: [`docs/guide/execution-backlog.md`](../../docs/guide/execution-backlog.md)
- 仕様正本: [`docs/spec/`](../../docs/spec/) 配下（同期対象は `plan.md` §11.1）
- UI 仕様正本: [`docs/spec/webui-guide.md`](../../docs/spec/webui-guide.md)（P17 Web UI 全面新設計 v3.0 の同期先）
- Frontend 実装: [`frontend/`](../../frontend/)（v2.3 改訂以降は全面凍結 → P17 Stage 2 で `frontend/app/v2/` に新 UI 並走実装 → Stage 4 リリースで `frontend/app/legacy/` に旧 UI 隔離・新 UI 昇格）
- P17 統計分離ストレージ: [`artifacts/play_mode/`](../../artifacts/play_mode/)（本格モード統計に混入させない）
- P17 旧統計スナップショット: `artifacts/legacy_single_race/<yyyymmdd>/`（Stage 4 リリース時点で読み取り専用・Plan §5.17.6.3）
- 入力資料: [`work/materials/`](../materials/) 配下の Doctrine 全 5 巻 + 補巻 Vol.VI 資金編
