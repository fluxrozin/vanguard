# ドキュメント同期更新ルール

本書は **「何が起きたら、どの正本を同時に更新するか」** の正本とする。エージェント向け要約は [`.cursor/rules/docs-sync.mdc`](../../.cursor/rules/docs-sync.mdc) を参照すること。

---

## 1. レイヤと役割

| レイヤ       | パス                      | 書く内容                                  | 書かない内容                           |
| ------------ | ------------------------- | ----------------------------------------- | -------------------------------------- |
| **guide**    | `docs/guide/`             | 現在地・直近キュー・運用手順・**本書**    | 長文実験ログ                           |
| **spec**     | `docs/spec/`              | 契約・設計・採用ゲートの**現行**定義      | 過去の試行錯誤の詳細                   |
| **plan**     | `docs/plan/active/`       | **進行中**の複数週計画・checklist         | 完了後の長期保管（→ `history/plans/`） |
| **doctrine** | `docs/doctrine/`          | 思想 **原稿**（Vol.I–VI HTML）            | 採用契約（→ spec / overview）          |
| **history**  | `docs/history/`           | 節目の**要約**（§6 小節）· 計画アーカイブ | 未完タスク・日次コマンド               |
| **review**   | `docs/review/`            | BT 比較・監査 **ドラフト**（確定前）      | 確定証跡（→ evidence）                 |
| **evidence** | `docs/analysis/evidence/` | 再現手順・数値・合議議事録                | 現行判断の正本（guide/spec へ）        |

**`archived-logs.md`**: **2026-04-11 以前のスナップショット**。新規ログは追記しない。

---

## 2. トリガー × 更新先

| トリガー                                  | 必須更新                                                                                                                                                                                                         | 任意・条件付き                                                                                                                        |
| ----------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| **開発姿勢の変更**（本番運用の開始/停止） | [`development-posture.md`](development-posture.md) · `strategy-and-roadmap` · `execution-backlog` 冒頭 · `operations-guide` §1 · `docs/README` · `overview/10` · `docs/plan/README` · `docs-sync.mdc`            | `vanguard_overview.html` · checklist §0.0                                                                                             |
| **P0-A 週次完走**                         | `execution-backlog` P0-B · evidence `p0a_wNN_prep` · **`results-history` §6** · 4 TOML `test_end`                                                                                                                | `strategy-and-roadmap` 現在地（1 行）· **本番運用なし時は §6 不要**（[`development-posture.md`](development-posture.md) §2.2）        |
| **本番 TOML / portfolio / `.env` 採用**   | 該当 `spec` · `operations-guide` § · **`results-history` §6** · checklist（Doctrine 時）                                                                                                                         | `system-design` · OpenAPI export（API 契約変更時）                                                                                    |
| **Doctrine Phase / Gate / 合議 GO**       | `doctrine-integration-checklist` · evidence · **`results-history` §6**                                                                                                                                           | `doctrine-integration-plan` / runbook · `execution-backlog` 冒頭                                                                      |
| **API / データ契約変更**                  | `api-and-data-contract.md` · `uv run task api:export-openapi` · frontend types                                                                                                                                   | `webui-guide` · `system-design`                                                                                                       |
| **Web UI リリース・URL 変更**             | `webui-guide.md` · evidence · **`results-history` §6**（節目時）                                                                                                                                                 | `operations-guide` §5.8 等                                                                                                            |
| **戦術 v3 Operator 本番試用 GO**          | [`tactic_preset_v3_operator_prod_activation_*`](../analysis/evidence/) · **`execution-backlog` AUD-26** · **`results-history` §6** · `tactic-preset-v3-design-plan.md` · `operations-guide` §3.1.2               | `strategy-and-roadmap` · `doctrine-integration-checklist` TP-O3S · spec（`glossary` / `optimization-design` / `portfolio-budget`）    |
| **大規模研究バッチ完了**                  | evidence 1 枚 · **`results-history` §6**（採否確定時）                                                                                                                                                           | `feature-selection-protocol` §11                                                                                                      |
| **開発レーン実装バッチ（Gate 不要）**     | evidence 1 枚 · `execution-backlog` DEV-\* · `development-posture` §5 · `strategy-and-roadmap` · `overview/10` §3/§5.3 · 該当 spec                                                                               | `operations-guide` · `portfolio-budget` · checklist §4.20 · **`results-history` §6 不要**（本番未反映）                               |
| **計画キュー完走 / 横断 doc 同期**        | evidence `doc_cross_sync_post_closure_*` · `development-posture` §5.1 · `execution-backlog` 次アクション節 · `strategy-and-roadmap` 次担当 · `docs/README` · `overview/10` · `docs/plan/README` · checklist §0.2 | **`results-history` §6 不要**（採否変更なし）                                                                                         |
| **層 B+ / DB 待ちルーチン**               | evidence（`layer_b_plus_*`）· `execution-backlog`                                                                                                                                                                | **`results-history` §6 不要**（Gate 非カウント）                                                                                      |
| **strategy 現在地整理**                   | `strategy-and-roadmap.md`                                                                                                                                                                                        | §6 不要（採否変更がなければ）                                                                                                         |
| **総合レビュー完走（節目・Gate 同列）**   | `docs/analysis/evidence/comprehensive_review_*` · 必要なら checklist · **`results-history` §6**                                                                                                                  | [`vanguard_comprehensive_review_prompts.md`](../prompts/vanguard_comprehensive_review_prompts.md) §8 · 層 B+ のみのレビューは §6 不要 |

### T3-5（継続義務）

券種・評価指標・停止条件・ポートフォリオ重み・再学習境界に触れる変更のたびに、[`strategy-and-roadmap.md`](strategy-and-roadmap.md) の採用ゲートと以下を同期する。

- `api-and-data-contract.md` · `optimization-design.md` · `methodology-and-metrics.md`
- 必要に応じ `future-work-track.md` · `system-design.md`

チェック索引: [`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §3

### Doctrine 正本同期（Plan §11.1）

Phase 完了 PR と spec 転記 PR は**分離**する。checklist §5 と [`doctrine-integration-runbook.md`](../history/plans/doctrine-integration/doctrine-integration-runbook.md) Gate 後手順に従う。

---

## 3. `results-history.md` §6 の書き方

- **節目が確定したときだけ** 1 小節追記（採用 TOML · portfolio · P0 完走 · Prod GO · Gate 確定 · 大規模 OTP/研究の採否）
- 形式: `### 6.N タイトル（YYYY-MM-DD）` + 表（5〜10 行）+ evidence リンク
- **目次**の §6 配下に `6.N` 行を追加する
- 長文ログ・コマンド全文は **evidence** へ。§6 と `execution-backlog` の**二重長文化**を避ける
- 週次 P0 の詳細は **`p0a_wNN_prep` evidence が正本**、§6 は要約

Layer1 A2 仮説（H1–H72）の正本: [`a2_prev_research`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md)（**打ち切り**）。`hypothesis-log.md` は使用しない。

---

## 4. 禁止・注意

1. **本番運用なし時** — P0-A · 層 A · Gate 完走を開発ブロッカーにしない。正本は [`development-posture.md`](development-posture.md)。`docs/analysis/evidence/` の過去運用記録は **遡及改訂しない**
2. **`archived-logs.md` に新規追記しない**（参照専用スナップショット）
3. **過去週を Gate 正式 evidence に載せない**（層 B+ は観測のみ — Plan §4.7.1a）
4. **`docs/plan` だけ更新して `docs/spec` を放置しない**
5. **OpenAPI 変更後に frontend 型生成を忘れない**（CI `api-schema-sync`）
6. evidence ファイル名: プロジェクト命名規約（[`docs/README.md`](../README.md) §5）

---

## 5. 編集後の品質ゲート

| 変更領域                 | 最小実行                                                     |
| ------------------------ | ------------------------------------------------------------ |
| `docs/**/*.md` のみ      | `uv run task docs:lint && uv run task docs:format:check`     |
| `docs/plan/**/*.md` 含む | 上記 + 必要なら `docs/README` 読了順                         |
| spec + API               | 上記 + `uv run task api:export-openapi` · frontend typecheck |

---

## 6. 関連正本

| 用途             | パス                                                                                              |
| ---------------- | ------------------------------------------------------------------------------------------------- |
| 直近キュー       | [`execution-backlog.md`](execution-backlog.md)                                                    |
| 進行中計画       | [`docs/plan/README.md`](../plan/README.md)                                                        |
| 思想原稿         | [`docs/doctrine/README.md`](../doctrine/README.md)                                                |
| レビュードラフト | [`docs/review/README.md`](../review/README.md)                                                    |
| 計画アーカイブ   | [`history/plans/README.md`](../history/plans/README.md)                                           |
| 戦略・現在地     | [`strategy-and-roadmap.md`](strategy-and-roadmap.md)                                              |
| 運用手順         | [`operations-guide.md`](operations-guide.md)                                                      |
| 履歴 §6          | [`results-history.md`](../history/results-history.md)                                             |
| アーカイブ       | [`archived-logs.md`](../history/archived-logs.md)                                                 |
| エージェント規約 | [`.cursor/rules/docs-sync.mdc`](../../.cursor/rules/docs-sync.mdc)                                |
| 総合レビュー手順 | [`vanguard_comprehensive_review_prompts.md`](../prompts/vanguard_comprehensive_review_prompts.md) |
