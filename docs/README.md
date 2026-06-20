# Vanguard ドキュメントハブ

本ディレクトリは Vanguard の正本ドキュメントを `overview` / `guide` / `plan` / `doctrine` / `review` / `spec` / `history` / `prompts` に分離して管理する。  
実験証跡は `docs/analysis/evidence/` に保持し、現行判断は正本側へ集約する。

## 1. 正本ディレクトリ

| ディレクトリ              | 役割                                                                                          |
| ------------------------- | --------------------------------------------------------------------------------------------- |
| `docs/overview/`          | **入門カタログ（独立文書）** — 第 1〜10 章。目次は [`overview/README.md`](overview/README.md) |
| `docs/guide/`             | 実行導線、運用手順、戦略ロードマップ                                                          |
| `docs/plan/`              | **進行中**の複数週開発計画（`active/`）。アーカイブは `history/plans/`                        |
| `docs/doctrine/`          | **思想原稿**（Vol.I–VI HTML）。契約正本は spec / overview                                     |
| `docs/prompts/`           | LLM レビュー用プロンプト正本                                                                  |
| `docs/spec/`              | システム設計、API/データ契約、最適化設計、手法規約                                            |
| `docs/history/`           | 過去結果と採否履歴の参照専用レイヤ（設計ドラフトアーカイブ含む）                              |
| `docs/review/`            | **レビュー作業用ドラフト**（BT 比較等）。確定後は evidence へ                                 |
| `docs/analysis/evidence/` | 実験ログ、再現証跡、詳細レポート                                                              |

## 2. 正本ファイル一覧（evidence除外）

### 2.0 overview（入門カタログ — 独立文書）

[`docs/overview/README.md`](overview/README.md) — **単独の入門書**（第 1〜10 章）。`docs/doctrine/` 思想体系の **実装一致部分** を横断同期（2026-06 時点）。

執筆規約: [`.cursor/rules/overview-docs.mdc`](../.cursor/rules/overview-docs.mdc)

### 2.1 guide（6 本）

- `docs/guide/development-posture.md`（**開発姿勢 — 本番運用なしモードの正本** · 2026-06-08）
- `docs/guide/execution-backlog.md`
- `docs/guide/operations-guide.md`
- `docs/guide/strategy-and-roadmap.md`
- `docs/guide/docs-sync.md`（ドキュメント同期 — トリガー × 更新先の正本）
- `docs/guide/external-review-package-guide.md`（外部 LLM 向け zip パッケージ — 使い方と仕様）

### 2.2 prompts（2 本）

- `docs/prompts/vanguard_comprehensive_review_prompts.md`（**監査レビュープロンプト正本** — §3 監査基準 · §10 外部 full 手順 · §4 Cursor/部分）
- `docs/prompts/vanguard_paper_benchmark_review_prompts.md`（**論文ベンチマーク照合** — 学術手法と現行実装の比較・実験計画）

### 2.3 spec（12 本）

- `docs/spec/system-design.md`
- `docs/spec/api-and-data-contract.md`
- `docs/spec/optimization-design.md`
- `docs/spec/methodology-and-metrics.md`
- `docs/spec/feature-selection-protocol.md`（特徴量選択プロトコル・P4-5 正本。§11 にリーク境界・前走データを統合）
- `docs/spec/layer1-decision-layer-spec.md`（Layer1 / Decision 分離仕様）
- `docs/spec/future-work-track.md`（中長期タスク分解・P4 正本。§8.6 に異種スタック診断ガイドを統合）
- `docs/spec/webui-guide.md`（P17 v3.0 Stable — PRO 単一 vessel 正本 UI）
- `docs/spec/performance-dashboard-design.md`（性能ダッシュボード — **Implemented** Perf-1〜4）
- `docs/spec/odds-time-pipeline-design.md`（オッズ時点パイプライン C→D→E。段階 0–3 完了・E Sprint 3 No-Go）
- `docs/spec/glossary.md`（8 券種順序・戦術用語・Doctrine 翻訳）
- `docs/spec/portfolio-budget.md`（ポートフォリオ予算・Kelly 契約）

### 2.5 plan（進行中 + アーカイブ索引）

- [`docs/plan/README.md`](plan/README.md) — plan レイヤの索引
- [`docs/plan/active/`](plan/active/) — **v41 active** · **preset trial active** · PSY-V1 は **closed**（[`analysis/plans/`](analysis/plans/)）
- [`docs/history/plans/quarterly/`](history/plans/quarterly/) — v39 · v40（**closed**）
- [`docs/history/plans/README.md`](history/plans/README.md) — クローズ済み計画（思想統合 · Phase Q/R/T 等）

### 2.6 doctrine（思想原稿 HTML）

- [`docs/doctrine/README.md`](doctrine/README.md) — Vol.I–VI 索引
- [`docs/doctrine/vanguard_doctrine_vol*.html`](doctrine/) — 認識 · 計量 · 手段 · 規律 · 統合 · 資金

### 2.7 review（作業用ドラフト）

- [`docs/review/README.md`](review/README.md) — BT 比較・監査ドラフト（確定後は evidence へ）

### 2.8 history（2 本 + plans / design アーカイブ）

- `docs/history/results-history.md`
- `docs/history/archived-logs.md`（正本から分離した過去ログ統合版）
- [`docs/history/design/README.md`](history/design/README.md) — 設計ドラフトアーカイブ（契約正本は `spec/`）

## 3. 推奨読了順

**初参加・全体像:** [`docs/overview/README.md`](overview/README.md)（入門カタログ。第 1 章から順読）

1. **開発姿勢**: `docs/guide/development-posture.md`（**本番運用なし** · 読み替えの正本）
2. 直近作業: `docs/guide/execution-backlog.md`（開発優先キュー）
3. 運用手順: `docs/guide/operations-guide.md`（**本番再開時に有効化**）
4. 戦略判断: `docs/guide/strategy-and-roadmap.md`（**現在地 2026-06-20** · preset trial active）
5. ドキュメント同期: `docs/guide/docs-sync.md`（正本更新トリガー一覧）
6. 設計仕様: `docs/spec/system-design.md`
7. Layer1/Decision: `docs/spec/layer1-decision-layer-spec.md`
8. 契約仕様: `docs/spec/api-and-data-contract.md`
9. 戦略設計: `docs/spec/optimization-design.md`
10. 手法規約: `docs/spec/methodology-and-metrics.md`
11. 特徴選択: `docs/spec/feature-selection-protocol.md`（§11: リーク境界・前走データ）
12. 中長期タスク: `docs/spec/future-work-track.md`（§8.6: 異種スタック診断）
13. UI 仕様: `docs/spec/webui-guide.md`
14. オッズ時点パイプライン: `docs/spec/odds-time-pipeline-design.md`（C/D 本番配線済・E は研究 No-Go）
15. 履歴参照: `docs/history/results-history.md`（§6 — **過去運用の節目要約**）
16. 詳細証跡: `docs/analysis/evidence/`（**遡及改訂しない**）
17. **開発計画**: [`docs/plan/README.md`](plan/README.md) — 進行中は `active/` + `analysis/plans/`、四半期アーカイブは `history/plans/quarterly/`
18. **思想原稿**: [`docs/doctrine/README.md`](doctrine/README.md) — Vol.I–VI HTML（overview は実装一致部分の要約）
19. **v41 指南書ギャップ · M-10**（現行）: [`v41_guide_gaps_and_m10_plan_2026q2.md`](plan/active/v41_guide_gaps_and_m10_plan_2026q2.md) — **active** · W5 封印窓待ち
20. **preset 試験スロット**（現行）: [`stage1_preset_trial_observation_20260620_round5.md`](analysis/evidence/stage1_preset_trial_observation_20260620_round5.md) — **active**
21. **PSY-V1 標準 psych_v1 採用**（参照）: [`stage1_standard_psych_v1_adoption_plan_20260618.md`](analysis/plans/stage1_standard_psych_v1_adoption_plan_20260618.md) — **closed**
22. **四半期計画アーカイブ**（v39 · v40）: [`history/plans/quarterly/README.md`](history/plans/quarterly/README.md)
23. Phase T 履歴: [`v38_phase_t_strong_l1_rebuild.md`](history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)（**能動レーン 2026-06-09 完走** · **U4 ラインアップ 2026-06-11 完走**）
24. 横断同期: [`doc_cross_sync_post_psy_v1_preset_closure_20260620.md`](analysis/evidence/doc_cross_sync_post_psy_v1_preset_closure_20260620.md) · [`doc_cross_sync_post_stage1_deploy_remediation_closure_20260615.md`](analysis/evidence/doc_cross_sync_post_stage1_deploy_remediation_closure_20260615.md) · [`doc_cross_sync_post_u4_closure_20260611.md`](analysis/evidence/doc_cross_sync_post_u4_closure_20260611.md) · [`doc_cross_sync_post_closure_20260609.md`](analysis/evidence/doc_cross_sync_post_closure_20260609.md)
25. **Stage1 deploy 是正探索**: [`stage1_deploy_remediation_lane_closure_20260615.md`](analysis/evidence/stage1_deploy_remediation_lane_closure_20260615.md) — **2026-06-15 exploration_lane_closed** · shadow pilot 継続
26. 思想統合計画: [`doctrine-integration-plan.md`](history/plans/doctrine-integration/doctrine-integration-plan.md)（Gate / 層 A は **本番再開時に再開**）
27. **外部段階レビュー**: [`09_vanguard_integrated_final_review.md`](review/09_vanguard_integrated_final_review.md) — P0/P1 **完走**（2026-06-12）· P2 **2026-06-13 完走**
28. 総合レビュー: [`comprehensive_review_repo_head_20260619.md`](review/comprehensive_review_repo_head_20260619.md) — Major 3件 **2026-06-20 解消**

## 4. 移行中ドキュメントの扱い

- 旧文書は `docs/analysis/evidence/archive/*.md` に履歴参照として保持する
- これらの旧文書には移行先注記を付与し、最新の正本は `guide/spec/history` を参照する
- 旧文書を更新する場合は、同内容を正本側へ同時反映すること

## 5. 更新ルール

正本を更新したときの**トリガー × 更新先**は [`docs/guide/docs-sync.md`](guide/docs-sync.md) を正本とする。エージェント向け要約は [`.cursor/rules/docs-sync.mdc`](../.cursor/rules/docs-sync.mdc)。

1. 証跡を追加したら `docs/analysis/evidence/` に配置する
2. ファイル名は命名規約（かな・ローマ字禁止、日付付与禁止）に従う
3. 変更後は `uv run task docs:lint && uv run task docs:format:check` を実行する

## 6. `artifacts/` と Git

- `artifacts/**/*.csv` などの大型再現ファイルは `.gitignore` 方針に従う
- `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/` は実行IDごとに増えるため、原則コミット対象外とする
- 意図的に管理する成果物のみパスを選択してコミットする

## 7. Doctrine 用語翻訳（Plan §11.4・§10 #1 合議 2026-05-25）

Vanguard 正本命名は **Stage1 / Meta / Portfolio** である。Doctrine 資料の Track A/B/C は以下の対応表でのみ使用する。

| Doctrine 側     | Vanguard 正本              | 備考                                         |
| --------------- | -------------------------- | -------------------------------------------- |
| Layer1（純粋）  | Stage1 / Layer1 純粋レーン |                                              |
| Meta（中継）    | Meta（Stage2）             |                                              |
| Decision        | Decision 層                | Shadow / 段階配線（Plan §5.5）               |
| Track A / B / C | Stage1 / Meta / Portfolio  | **コード・運用 doc では Track 語を使わない** |
| Track D         | —                          | 不採用（Tenet ii）                           |
| rank_ratio      | `popularity / n_horses`    | Portfolio 観測専用。Layer1 禁止列            |
| Zone A / B / C  | 同名                       | 境界 0.25 / 0.60（§10 #2 合議確定）          |

**Vol.VI 付録 C — 7 用語**（Plan §11.4 追補）:

| Doctrine / 資金編       | Vanguard 正本                                                                         | 備考                                                                                     |
| ----------------------- | ------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| 主軸（Sovereign Layer） | 1 レース比率（`kelly_fraction` × `kelly_max_bet_per_ticket`）                         | §3.0.4 資金統治                                                                          |
| 4 層スタック            | パラメータ・賭け金・券種配分・ガードレール                                            | [`optimization-design.md`](spec/optimization-design.md) §10.6                            |
| 乗数原理                | ガードレールは stake に乗算のみ                                                       | P7 auto-halt                                                                             |
| 本格モード / Pro Mode   | 本格運用（PRO）— 本番 `/` のみ                                                        | P17 §9 · §1.1.6                                                                          |
| 遊びモード / Play Mode  | **廃止（2026-06-04）** — 旧 `session_mode=play`・`var/play_mode/`                     | 証跡: [`play_mode_removal_20260604.md`](analysis/evidence/play_mode_removal_20260604.md) |
| 影響プレビュー          | `POST .../mutation/preview` → `preview_hash`・書込 `var/portfolio_mutation_previews/` | [`api-and-data-contract.md`](spec/api-and-data-contract.md) §6.3                         |
| セッション宣言          | **PRO 単一 vessel**（モード切替 UI なし）                                             | [`webui-guide.md`](spec/webui-guide.md) §1.1.6                                           |

詳細は [`doctrine-integration-plan.md`](history/plans/doctrine-integration/doctrine-integration-plan.md) §11.4 を参照する。**8 券種正本順序・採用券種マトリクス・v2.7 用語**は [`spec/glossary.md`](spec/glossary.md) を正本とする。
