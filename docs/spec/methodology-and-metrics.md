# 手法と評価指標（統合版）

## 1. 文書の目的

本書はモデル運用規約、特徴量辞書、評価指標の正本である。実行手順は `docs/guide/execution-backlog.md` を参照すること。

## 2. モデル運用規約

### 2.1 入力と前提

- 実行時点で利用可能な情報のみを使用する
- 長期評価では補正方針を固定し、比較可能性を維持する

### 2.2 候補モデルと選定

1. 候補モデル集合を定義する
2. キャリブレーションを選定する
3. 探索空間を明示して検証する

### 2.3 評価プロトコル

- Stage A: 予測品質スクリーニング
- Stage B: 戦略差し戻し評価
- 追加プロトコル（E2E、メタモデル、研究トラック）は証跡を併記する
- **P4-1 多モデル合成比率（LGBM+CatBoost+任意で XGB）**: 探索は **Stage A** で `mean_logloss_calibrated` 等により候補を絞り、**採否は Stage B**（§3.1・`selection_score`）を主とする。手順・チャネル優先の正本は [`docs/analysis/evidence/p41_t1_4_ratio_optimization_20260411.md`](../analysis/evidence/p41_t1_4_ratio_optimization_20260411.md) とする。**P4-1 トラック完了**（オフライン探索まで）の定義は [`docs/analysis/evidence/p41_p4_1_track_closure_20260411.md`](../analysis/evidence/p41_p4_1_track_closure_20260411.md) および `future-work-track.md` §3.3 とする

## 3. 評価指標

### 3.1 採用判定指標

- `roi_proxy_corrected`
- `max_drawdown`
- `n_bets`
- 下位分位指標（p10 系）
- 安定性（seed / 期間差分）

### 3.2 運用監査指標

- `recommended_action`
- `rollback_reason`
- `no_bet_rate`
- runtime 補正監査（`runtime_minute_bucket`, `late_ratio`）

## 4. 特徴量辞書

### 4.1 特徴量グループ

- horse stats
- jockey / trainer
- previous race
- race condition
- physical
- DM / discourse / interactions
- synthetic

### 4.2 オプション特徴量

- odds
- expanded stats
- tier2
- structured comment（統合版 / 分離版）
- burden
- mining
- sire stats

### 4.3 生成根拠

- `get_feature_columns()` 系の実装契約を正本とする
- 追加特徴量はアブレーション結果と証跡を必須とする
- 採否は運用指標と再現性で判定する
- Stage1 + メタを横断する**全面見直し**の手順・実験格子・P4-4 との並行方針は `docs/spec/feature-selection-protocol.md`（バックログ **P4-5**）を正本とする
- **P4-5 Step 4（2026-04-09 確定）**: 格子の採用正本は **`configs/backtest/unified_opt_best_t67_fsd21.toml`（セル A / A0）**である。`[model]` の `include_odds`・`include_expanded` 等は当該 TOML に従い、`get_feature_columns()` のオプションと対応させる。証跡: `docs/analysis/evidence/p45_step4_adoption_checklist.md`
- **P4-4 c02 本番反映（2026-04-11）**: 構造化コメントは **`structured_comment_ablation = "custom"`** と **`structured_comment_keep_features`**（**`sc_prev_excuse`・`sc_prev_excuse_type_ord` を含まない**）を **`configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml`** に従う（他の `[model]`・`[period]` は Trial 67 系本番 TOML と整合。戦略グリッドは当該 TOML の **1x1（EV 0.30・スリッページ 3%）**）。週次 primary メタの **`[data] input_path`** は同証跡 §E。証跡: `docs/analysis/evidence/p44_c02_adoption_section34_20260411.md`・[`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) **§4**
- DB 物理列とローダ・モデル正本のギャップ棚卸しは同書 §2.1 および `uv run task analysis:report-feature-inventory-loader-gap` を参照する
- **当該レースの事後列・前走の意味・拡張時の注意**は `docs/spec/feature-pipeline-leak-and-prev-race.md` を参照する

## 5. テキスト特徴量規約

### 5.1 評価プロトコル

1. アブレーション順序を固定する
2. 判定基準を事前定義する
3. 重要度監査と時点監査を実施する

### 5.2 運用判定

- テキスト特徴は運用指標悪化時に即時ロールバック可能であること
- 文書同期ルールに従って正本反映すること

### 5.3 列単位採否（中長期・P4-4）

**意図**: テキスト関連特徴を `include_structured_comment` 等の**グループ一括**ではなく、**可能な限り 1 列ずつ**有効・無効を判断する運用へ移行する。ここでいう「独立」は**統計的な列間独立の仮定**ではなく、**採否の単位を列に下げる**ことである。

実装タスク ID の正本は `docs/spec/future-work-track.md` §6 とする。**探索順序・証跡・受入**は以下 **§5.3.2〜5.3.4** を正本とする。

#### 5.3.1 `structured_comment_keep_features` (TOML 正本)

- **設定場所**: `profitability_runner` の `[model]`。`ModelConfig.structured_comment_keep_features` (文字列配列) および `structured_comment_ablation` と組み合わせる。
- **`structured_comment_ablation = "custom"`** のときのみ、`structured_comment_keep_features` が有効である。リストに含まれる列名のみが DataFrame に残り、`_apply_structured_comment_ablation` が `sc_*` / `kb_sc_*` / `nk_sc_*` / `ta_*` / `gap_confidence_vs_training` の検出結果と**積集合**を取る（`profitability_runner.py`）。
- **本番 `sc_only` の実効列**（段階 1 単列 ablation の母集団）のコード正本: `src/vanguard/analysis/structured_comment_ablation_toml.py` の `STRUCTURED_COMMENT_SC_ONLY_BASELINE`（`features.py` の `_STRUCTURED_COMMENT_COLS` 内 `sc_*` と一致させる）。
- **単列落とし TOML の生成**: `uv run task analysis:generate-p44-structured-comment-ablation-configs`。出力は `configs/backtest/generated_p44_sc_ablation/`（`*.toml` は `.gitignore` 対象。`manifest.csv` は再生成で復元する）。
- **実行**: 各生成 TOML に対し `uv run python -m vanguard.analysis.profitability_runner --config <path> --output-root artifacts/backtest`（DB 要・長時間）。採否は §3.1 に従う。
- **メタデータセット**: `build_meta_dataset` は同一 `ModelConfig` 相当で `_apply_structured_comment_ablation_local` を呼ぶため、メタ側の列削減も同じ意味を持つ。

#### 5.3.2 探索順序（T4-4）

列数が多いため、次の**固定順**とする。組み合わせ爆発を避ける。

1. **段階 0（母集団）**: DB 候補は `artifacts/feature_exploration/feature_column_inventory*.csv` を参照する。**学習に入る派生特徴名の固定リスト**は `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md` §3（本番 `sc_only` 時は §3.3 の 11 列。コード正本は `features.py` の `_STRUCTURED_COMMENT_COLS` 等）とする。
2. **段階 1（単列スクリーニング）**: `uv run task analysis:generate-p44-structured-comment-ablation-configs` で **1 列ずつ落とした** TOML を生成し、各ファイルに `profitability_runner` を掛ける（§5.3.1・`future-work-track.md` T4-3）。判定は **§3.1**（ROI 代理・DD・`n_bets` 等）および §5.1 の手順に準拠する。**logloss 単独**での最終採否は行わない。
3. **段階 1b（本番近似・メタ鎖・任意）**: 段階 1 の各 `predictions.csv` を入力に、`build_meta_dataset`（**同一 ablation TOML** 付き）と `meta_model_runner`（本番主レーン meta TOML を複製し `[data] input_path` のみ差し替え）を実行する。コマンド正本は `uv run task analysis:p44-ablation-meta-chain`。**8 券種ポートフォリオ・週次パイプライン相当は含まない**。`--fair-compare` 時は週次推奨をオフにするため、既存の A0 メタ Run（`fair_compare=false`）との数値は**直接比較しない**（単列間の相対比較用）。**A0 ベースラインを同条件で 1 本足す**場合は `scripts/p44_run_ablation_meta_chain.py` に **`--include-baseline`** を付ける（`unified_opt_best_t67_fsd21` の最新 `predictions` を先にメタ化）。証跡: [`p44_sc_ablation_meta_proximate_20260411.md`](../analysis/evidence/p44_sc_ablation_meta_proximate_20260411.md)、段階 2 とポートフォリオ プロキシの横断は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)。
4. **段階 2（組み合わせ）**: 段階 1 で**相対的に上位数列**に絞ったうえで、少数の組み合わせ（ペア・三重まで等）のみを追加検証する。探索候補は事前に枚数上限を決め、証跡に書く。TOML 生成の例: `uv run task analysis:generate-p44-stage2-combination-configs`（出力は `configs/backtest/generated_p44_sc_ablation_stage2/`、`manifest.csv` 正本）。
   - **フルグリッドと `min_bets`**: `profitability_runner` はグリッド全セルを評価したうえで **`selection_score` が最大の 1 セルだけ**をゲート対象とする。よって **他セルが `min_bets` を満たしても、当該「最良」セルが件数不足なら Run 全体は FAIL** となりうる（メカニズム・数値例は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) §1.5）。
   - **Stage1 ゲート正本（固定 3 組・`min_bets=150` 維持）**: **`min_bets` 閾値は 150 のまま緩和しない**方針とする場合、上記の取り違えを避けるため、受理の再現に用いる TOML の正本は **`configs/backtest/p44_stage2_high_n_cell/`** の 3 本（`ev_thresholds = [0.30]`、`odds_slippage_rates = [0.03]` の **1x1**）とする。ジェネレータ出力のフルグリッド TOML は探索・相関・ポートフォリオ プロキシ等の文脈で用い、**§3.1 系の PASS/FAIL を 150 で確定させる再現**は **`p44_stage2_high_n_cell`** を指す。
5. **段階 2b（8 券種ポートフォリオ プロキシ・任意）**: 段階 1 / 2 の **`predictions.csv`** を入力に、本番に近い **`portfolio_simulator`（8 券種・`best_portfolio_config.toml`）** で窓別集計する。コマンド例: `uv run task analysis:p44-portfolio-from-predictions -- --predictions <path> --output-dir <dir>`。週次パイプライン全体は含まない。証跡例: 上記 [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) §3。

#### 5.3.3 証跡テンプレ必須行（T4-5）

単列 ablation の証跡（新規 Markdown または既存計画書への節追加）には、**次の 1 行を必須**とする。

> **相関注意**: テキスト由来列の間に強い相関がある場合、単列 ablation は**相互作用を過小評価**しうる。段階 2 の結果を優先し、単列結果のみで本番採否しないこと。

雛形: [`docs/analysis/evidence/p44_t4_ablation_screening_template_20260410.md`](../analysis/evidence/p44_t4_ablation_screening_template_20260410.md)。

#### 5.3.4 受入・ゲート（T4-6）

1. **評価窓**: 原則 **2 窓以上**（または本番 TOML と同一の `train_start` / `test_end`）で比較可能なときは、その旨を証跡に書く。単窓のみの場合は**限定的結論**であることを明記する。
2. **seed / 感度**: 採用判断に効く変更では、`p45_t5_acceptance_criteria.md` §5 系および `execution-backlog.md` の感度・seed 方針に沿って**複数 seed またはシナリオ固定**の裏取りを検討する。
3. **運用ゲート**: 本番載せ替え後は `execution-backlog.md` の **P0-A**（`recommended_action` / `rollback_reason`）および `feature-selection-protocol.md` §3.4 を正とする。
4. **§5.1 との関係**: 本節の列単位採否は、§5.1 の評価プロトコル（アブレーション順序・判定基準の事前定義）を**上書きしない**。§5.1 の番号付き手順と矛盾する場合は **§5.1 を先に更新**し、本節を同期する。
5. **P4-4 段階 2・`min_bets=150`**: **`min_bets` は 150 を維持**する。固定 3 組み合わせ（`c01` / `c02` / `c03`）について、Stage1 採用ゲート相当の**再現コマンドに用いる TOML 正本**は **`configs/backtest/p44_stage2_high_n_cell/*_ev030_slip003.toml`** とする（証跡 [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) §1.5）。フルグリッド Run が FAIL のみを根拠に「組み合わせ不採用」と断定しないこと（§5.3.2 項 4 の補足）。

### 5.4 sklearn 参照選択子 (補助・任意)

**意図**: L1 ロジスティック・RFE (RandomForest 基準)・Permutation Importance (`sklearn.inspection.permutation_importance`, RandomForest ベース) を **同一学習窓**で走らせ、列ごとの **投票数 (0〜3)** を出力する。Walk-Forward や単列 ablation の **優先度付け・証跡の裏取り**に使う。

**禁止**: 参照選択子のみを理由に列を本番から **拒否**しない (線形・木の帰納バイアスが LightGBM 本体と異なるため)。

**推奨**: `vote_count == 3` は「複数視点で残った」**参考ラベル**とし、最終採否は既存の WF / ablation / 運用ゲートに従う。

**実装**: `src/vanguard/analysis/sklearn_reference_selection.py`、実行例は `scripts/screening_sklearn_reference_selectors.py`。`race_date <= train_end_date` の行のみで学習し、カットオフ以降は評価に使わない。

## 6. 研究トラック管理

- 研究結果は `docs/history/results-history.md` に要約し、詳細は `docs/analysis/evidence` へ保持する
- 採用/非採用の理由は再現コマンドとともに記録する

## 7. 変更管理

本番での特徴量選択の**一貫反映**（コード・Stage1・メタ・推論・文書）の手順チェックは **`docs/spec/feature-selection-protocol.md` §3.4** を正本とする。

以下を変更した場合は同時更新を必須とする。

1. 評価指標
2. 特徴量定義
3. テキスト特徴量規約
4. 採用判定ルール

同時更新先:

- `docs/spec/system-design.md`
- `docs/spec/optimization-design.md`
- `docs/spec/future-work-track.md`（列単位テキスト採否の進捗反映時）
- `docs/guide/strategy-and-roadmap.md`
- `docs/README.md`

## 8. 履歴・実験ログ・完全一覧（転記統合）

### 8.1 手法運用履歴（要約）

- Phase4.5 の評価系は Stage A（予測品質）→ Stage B（戦略差し戻し）→ 拡張 E2E 最適化の順で確立した
- 採用判定は `roi_proxy_corrected` / `max_drawdown` / `n_bets` の同時充足を必須とし、単指標で採用しない
- M3 同期で **多券種（当時 7 `BetType`）**運用への接続条件を確定し、`recommended_action` とガードレール監査を運用判定へ接続した（**本番は 2026-04-11 以降 8 `BetType`（枠連含む）**）

### 8.2 実験ログ要点（運用判断に必要な範囲）

#### 8.2.1 P3-5 蒸留・単一モデル化

- `pure_student` 系は再現性不足で No-Go とした（5 seed で `n_pass=3/5`）
- `teacher_aux_blend` 系は可変重みを含む再現で `n_pass=5/5` を確認した
- 週単位 `n_bets` 監査を導入し、運用下限を `min_weekly_n_bets_ratio=0.5` として固定した
- **運用正本（2026-04-11）**: 週次接続・監査は **P3-6 完了**に含める。当初定義の「単一モデルで primary を全面置換」は未達とし、補助依存の追加削減は任意の研究ペンディングとする（`docs/guide/execution-backlog.md` の **P3-5**）

#### 8.2.2 P3-6 可変重み + 監査強化

- 可変重みセレクタと監査 JSON 出力を実装し、週次パイプラインへ接続した
- shadow 複数週比較で `additional_stop_weeks<=0` を満たすことを確認した
- 導入週判定は `dynamic_blend_monitoring` と `selector_mode` の一致監査を必須とする

#### 8.2.3 テキスト特徴量プロトコル

- 評価順序は「単列/グループ ablation -> 重要度監査 -> 時点監査」を固定する
- テキスト特徴量変更時は、運用指標悪化で即ロールバック可能な状態を維持する
- `kb/nk` 分離は研究トラック候補として保持し、現行正本は運用安定性を優先する

### 8.3 特徴量列の完全一覧（正本管理）

本節を特徴量列管理の一次正本とする。完全一覧は次の成果物で管理する。

- `artifacts/feature_exploration/feature_column_inventory.csv`（全列棚卸）
- `artifacts/feature_exploration/feature_column_inventory_shortlist.csv`（候補短縮）

再生成コマンド:

```bash
uv run python scripts/build_feature_column_inventory.py
```

### 8.4 特徴量グループ詳細（転記）

#### 8.4.1 ベース特徴量（`get_feature_columns()`）

- horse stats
- jockey
- trainer
- previous race
- race condition
- physical
- DM / discourse / interactions
- synthetic（2026-03-30 新設）

#### 8.4.2 オプション特徴量

- odds（`include_odds=True`）
- expanded stats（`expanded=True`）
- Tier2（`tier2=True`）
- structured comment（統合版 / 分離版）
- burden
- mining
- sire stats（`include_sire_stats=True`）

#### 8.4.3 生成契約

1. 特徴量生成は `build_features()` と `get_feature_columns()` を実装正本とする
2. 追加特徴量は ablation 結果と採否理由を必須記録とする
3. 採否は再現性（seed/期間）と運用指標（ROI/DD/n_bets）で判定する

### 8.5 変更時チェック（追加）

1. 追加・削除した特徴量が `feature_column_inventory.csv` に反映されていること
2. `P3-5/P3-6` 監査テンプレートで回帰劣化がないこと
3. 本書 `3`（評価指標）と `4`（特徴量辞書）に矛盾がないこと
4. 本番反映の完了定義は **`feature-selection-protocol.md` §3.4** を満たしていること

### 8.6 評価プロトコル詳細（Stage A/B/A'/B'）

#### Stage A（予測品質スクリーニング）

- 目的関数: `mean_logloss_calibrated`
- 窓統合スコア:
  - `score = 0.6*ll_2024_2025 + 0.4*ll_2023_2024 + 0.2*abs(ll_2024_2025-ll_2023_2024)`
- 成果物:
  - `artifacts/model_opt/model_trials.csv`
  - `artifacts/model_opt/best_model_config.toml`

#### Stage B（戦略差し戻し評価）

- Stage A 上位候補を `profitability_runner` へ反映して評価する
- 判定指標:
  - `roi_slippage_3pct`
  - `max_drawdown`
  - `n_bets`
  - `sharpe_ratio`
- 2窓同時成立しない候補は不採用とする

#### Stage A'（ROI Proxy 学習）

- 目的: logloss 単独最適化で失われる収益エッジを保持する
- 重み基本形:
  - `weight_i = y_i * (sqrt(odds_i) - 1) + (1 - y_i)`
- 安定化:
  - 高オッズ側クリップ
  - fold 内標準化
  - 期間偏在監査
- 判定:
  - Stage A の悪化を許容し得るが、Stage B の ROI 改善を必須とする

#### Stage B'（Optuna 内 2段 E2E）

- 1 trial で `OOF生成 -> 固定戦略差し戻し -> selection_score返却` を実行する
- `selection_score` は ROI/DD/bets の合成指標を用いる
- Fail-Fast では pruning 無効、本格探索で `MedianPruner` を段階導入する
- 制約:
  - 2窓で DD/bets 違反は即棄却
  - `none/platt/isotonic` を固定せず探索する

### 8.7 採用判定ルールと実装タスク（転記）

採用判定ルール:

1. Stage A 上位でも Stage B で ROI 悪化なら不採用
2. 2窓の片側成立のみは不採用
3. `max_drawdown` / `min_bets` 制約違反は即棄却
4. 多目的最適化は可視化用途とし、最終採用は単一ゲートで決定する

実装タスク（T4.5 系）:

- `T4.5-01` ROI Proxy 重み付き学習
  - 受入: 2窓で ROI が基準線以上、DD/bets 制約充足
- `T4.5-02` E2E 2段最適化
  - 受入: 2窓方向再現、最終 `roi_slippage_3pct >= 1.00`
- `T4.5-03` 執行判定メタモデル
  - 受入: 既存比 `selection_score` 改善、2窓同時成立

### 8.8 データソース契約・Target Encoding（転記）

主要データソース契約:

- 出走馬基盤: `race_entries` + `races`
- 払戻: `payouts`
- 時点統計: `race_entry_stats`
- 前走履歴: `v_horse_previous_races`
- 補助評価: `race_entries_extra`
- コメント特徴: `race_comments_features`
- 時点オッズ: `race_entries.odds_anomaly.snapshots.t6`

Target Encoding:

1. 学習 fold 内でのみ fit し、リークを禁止する
2. 未知カテゴリは全体平均へフォールバックする
3. マッピングと適用範囲を成果物に保存する

### 8.9 研究系再現コマンド（転記補完）

評価プロトコル変更時は、以下の研究系コマンドで再現確認すること。

```bash
uv run task analysis:embedding-pca-sweep -- --config <base_config> --baseline-run-meta <run_meta.json> --include-no-sc-variant
uv run task analysis:embedding-seed-validation -- --config <base_config> --baseline-run-meta <run_meta.json>
uv run python -m vanguard.analysis.build_meta_dataset --predictions-path <long_oof_predictions.csv> --output-path artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.csv --summary-path artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.summary.json --config <config.toml> --force-predictions-odds-fallback
uv run python -m vanguard.analysis.meta_model_optimizer --config <meta_model_optimizer.toml>
uv run python -m vanguard.analysis.meta_model_runner --config <meta_model_runner.toml>
```

### 8.10 T4.5-03 Trial #63 固定判断（転記）

執行判定メタモデルの固定候補は `Trial #63` とし、以下を基準値として扱う。

- `threshold=-0.7894`
- `min_odds=3.5`
- `max_odds=75.0`
- `trigger_mode=race_top1`

固定判断時の安定性実測（5 seed）:

- `stability_verdict=STABLE`
- `roi.cv=0.0103`
- `selection_score.cv=0.0178`

上記閾値・指標を変更する場合は、同一条件で再評価し本節を同時更新すること。

固定時の LGBM ハイパーパラメータ（転記）:

- `n_estimators=742`
- `learning_rate=0.03455485537351089`
- `max_depth=2`
- `num_leaves=17`
- `min_child_samples=82`
- `subsample=0.9754309624729287`
- `colsample_bytree=0.7122890644247533`
- `reg_alpha=2.07391923377825`
- `reg_lambda=1.446985533110019`

### 8.11 補足実測値ログ（転記）

運用判定時に参照した補足実測値を以下に保持する。

- `roi_proxy_corrected` が `1.0656 -> 1.1821` に改善（DM/TM + burden 統合 + HP 再最適化）
- `max_drawdown=-0.0162`
- `n_bets=1538`
- `n_bets_long=1426`（件数ゲート達成）
- `max_drawdown=-0.2555`
- `roi_proxy_corrected=0.9359`（`0.8299 * 1.1277`）
- `best_n_bets=931`
- `best_max_drawdown=-0.1513`
- `n_bets=340`
- `max_drawdown=-0.0230`
- `n_bets: 317 .. 340`
- `max_drawdown: -0.0230 .. -0.0197`
- 現状 `n_bets=152` は下限達成だが余裕が小さい
- 直近8週 `max_drawdown>=-0.05`
- `Go`: 15.1-15.4 の必須項目を満たし、正本間で矛盾がない
