# Evaluation and Reproducibility Review

対象: `8557b64`（profile=code）。読解した主実装: `profitability_runner.py`（AcceptanceConfig・`_judge_acceptance`・run_meta 出力・CLI overrides）、`doctrine_layer_a_config.py`・`doctrine_gate1_forward.py`、`phase_t_u_production_promotion.py`（全文）、`portfolio_optimizer.py`（Optuna 目的関数・doctrine penalty）、`phase_r0_new_holdout_seal.py`、`p4_holdout_window.py`、`check_rolling_acceptance` 系、`five_presets_performance_audit.py`（lineage 部）、`correction_factor_estimator.py`、spec（methodology §3・feature-selection-protocol §5–6）、関連テスト。**evidence / artifacts / logs 実体は profile=code に含まれず**（`artifacts/openapi/openapi.json` のみ）、レポート実物の数値突合・生成条件検証は不能である。本レビューは「生成する側のコードと spec」が監査可能性を担保する設計かを判定する。

## A. 総合判定

**FAIL**

評価設計の土台（walk-forward、封印 holdout、3% ストレス、rolling 窓ペナルティ、best-of-grid の機構を spec が自己申告して 1x1 再現 TOML を正本指定する規律）は同種プロジェクトとして高水準である。しかし、**本番昇格ツール `phase_t_u_production_promotion.py` が採用ゲートを一切検査せずに Optuna 再最適化の best TOML を本番正本へ書き込める**（EV-B1）。「gate 未達を本番候補扱いしない」という最上位不変条件が、最終工程のツーリングで強制されていない。加えて、run の再現性メタデータに git hash・設定スナップショット・データ母数の記録がなく（EV-M2）、可変 DB に対する過去結果の再現可能性が運用規律頼みである。

## B. Blocker / Major / Minor / Nit

### EV-B1（Blocker）本番昇格ツールが採用ゲート未検査で Optuna best を本番 TOML へ昇格できる

- **該当**: `src/vanguard/analysis/phase_t_u_production_promotion.py` 行 308–324（`run_phase_t_u_production_promotion(promote=True)` → 行 126–155 `promote_standard_toml` が `best_portfolio_config.toml` を `PRODUCTION_TOML` へ上書き）、行 157–210（`build_production_promotion_artifact` の checks = ①戦術 v1 定数の整合 ②`diversify` 封印解除 ③**reopt TOML の存在とサイズ** ④promoted フラグ — **roi_proxy_corrected / max_drawdown / n_bets / p20 のいずれも検査しない**。`grep ADOPTION_GATE` は 0 件）
- **問題の内容**: 昇格元 `best_portfolio_config.toml` は `portfolio_optimizer`（Optuna）の出力であり、目的関数（行 269–313）は `roi_slippage_3pct` 平均 − DD ペナルティ + Sharpe − turnover − doctrine penalty を**多数 trial から最大化した best**である。`slice_u0_oof_for_reopt`（早期/後期 2 窓分割、行 93–124）は存在するが、その「後期窓で検証してから昇格」を強制する消費側コードは ZIP 内に**ない**（実行手順は `scripts/`・operations-guide — ZIP 外・未確認）。つまり promote フラグ 1 つで、多重比較の頂点（in-sample best）が gate 判定なしに本番正本になる構造である。
- **なぜ評価を壊すか**: 「採用ゲート（1.00 / −0.20 / 150）を緩めない」（system-design §3.1.1）の強制点が、最も重要な書き込み操作に存在しない。`doctrine_gate1_forward.evaluate_gate1` は正しく実装されている（§D）が、promotion がそれを**呼ばない**ため、ゲートは運用規律（人間が別途確認する）に格下げされている。Optuna best の昇格は選択バイアスの最大化点を本番に置く操作であり、ライブ ROI の系統的下振れ（採用判定無効化）に直結する。
- **影響範囲**: `analysis:run-phase-t-u-production-promotion --promote` 実行時の本番 `PRODUCTION_TOML`。auto_predict は standard 固定でこの TOML を消費する（artifact の policy 欄）。開発姿勢「本番運用なし」が現在の緩和要因だが、01/02 レビューのとおりその正本は ZIP 外・日付不一致であり、緩和に依存すべきでない。
- **推奨修正**: `build_production_promotion_artifact` に「reopt best を **後期窓（u0_late）で simulate した summary** に対する `evaluate_gate1`（roi_proxy_corrected ≥1.00・DD≥−0.20/複合 −0.30・n_bets≥150・p20≥2.0）」を必須 check として追加し、未達なら `status="blocked"`・`promote_standard_toml` を実行しない。gate 入力の summary パスを artifact に記録する。
- **最小確認テスト**: gate 未達 summary を与えた `run_phase_t_u_production_promotion(promote=True)` が TOML を書き込まず blocked になること（現状は書き込む）。

### EV-M1（Major）採用ゲートが「グリッド best セル」に対して判定される構造（選択後検定）— spec は自認済みだが補正・封印消費の機械強制がない

- **該当**: `profitability_runner.py` 行 986–1004（`_judge_acceptance` は `best`＝`selection_score` 最大セルのみ判定）、行 342–355（`best_selection_*_weight`・`sensitivity_profiles`）、`run_meta.json` の `strategy_scenario_grid`（bet_types × ev_thresholds × slippage_rates）
- **内容**: グリッド探索 → best セル選択 → 同一データで gate 判定、の順であり、選択の自由度ぶん PASS が楽観化する。spec はこの機構を明示し（methodology 行 198–199: 「best 1 セルのみゲート対象」「PASS/FAIL 確定の再現正本は 1x1 TOML」）、緩和策として①重み感度（`enable_weight_sensitivity`）②rolling 窓ペナルティ（`test_rolling_acceptance` で検証済み）③3% ストレス二重系（行 61 で 2 種を峻別）④封印 holdout（R0: `sealed_2026Q2`、「fit・閾値探索・中間採用判断に使用しない」宣言を artifact 化）⑤forward 連続週（`P13_MIN_CONSECUTIVE_WEEKS=2`・shadow 差分 ±5%/±10%）を備える。設計思想は健全だが、**封印窓での最終確認や複数 seed 裏取りは spec の「検討する」(行 213) 止まりで、コードが強制しない**。多重比較の形式的補正（試行数記録・deflation）も無い。
- **なぜ問題か**: 「最良結果」と「再現可能な性能」の距離が、規律遵守度に比例してしまう。FPA001 のような 5 プリセット×複数期間の比較では選択肢数がさらに増え、楽観化が累積する。
- **推奨修正**: run_meta に「同一目的で実行した run 数 / グリッドセル数」を記録し、gate PASS の確定条件に「封印窓 or 後続 forward 週での再確認 evidence へのリンク必須」を `_judge_acceptance` の出力（decision="PASS_PENDING_FORWARD" 等の中間状態）として機械化する。
- **最小確認**: PASS 直後の run_meta に forward 確認フィールドが必須となるスキーマテスト。

### EV-M2（Major）run 再現性メタデータの欠落: git hash・設定スナップショット・データ母数・依存バージョン

- **該当**: `profitability_runner.py` 行 2235–2292（`run_meta.json` の全フィールド: run_name / seed / period / mode / config_path / decision / …）
- **内容**: 記録されるのは **config の「パス」**であり内容ではない。TOML が後から編集されると過去 run の再現条件が失われる（docs-sync の evidence 遡及禁止は docs にしか効かない）。git commit hash・dirty フラグ、`banned_feature_columns.json` のハッシュ、pandas/LightGBM 等のバージョン、入力データ母数（期間別行数・レース数）、DB スナップショット識別子のいずれも無い。JV DB は再取り込みで変わりうるため（03 レビュー DL-M4）、「途中で設定や DB が変わっても過去結果を再現できるか」への答えは現状 **No（運用規律依存）**。seed・有効 period（CLI override 反映後）・override 時の run 名サフィックス付与（行 464）は記録されており部分的には良い。
- **推奨修正**: run_meta に `git_sha`（+dirty）、`config_sha256` と **config 全文の run_dir コピー**、`banned_json_sha256`、`package_versions`、`input_row_counts_by_period` を追加。週次 evidence 側に DB 取り込みバージョン（ETL 実行 ID）を併記。
- **最小確認**: 新 run の run_meta スキーマテスト（必須キー存在）。

### EV-M3（Major）`roi_proxy_corrected` の導出が spec 未定義のまま採用ゲートの第一級指標（02 レビュー SP-M4 の本フェーズ確定）

- **該当**: `correction_factor_estimator.py` 行 295–310（日次 t30/確定 ROI 比ブートストラップ CI 下限 → clip → 確定長期 ROI に乗算）、`doctrine_gate1_forward.py` 行 93–97（summary の `roi_proxy_corrected` を 1.00 と比較）
- **内容**: 補正係数の clip 範囲・CI 水準・推定窓の選び方が methodology に無く、係数推定に使う期間の選択が gate 結果を動かせる（係数を緩める方向の再推定が形式上自由）。層 O「performance preset backtest は係数決定に使わない」という分離宣言は良いが、係数自体の更新手続・凍結条件が spec 化されていない。
- **推奨修正**: methodology §3.1 に定義式・パラメータ・更新条件（四半期ごと等）・凍結 evidence 必須を追記し、gate 入力 summary に使用係数と推定元 evidence へのリンクを必須フィールド化。
- **最小確認**: gate summary スキーマに `correction_factor` / `correction_evidence` 必須のテスト。

### EV-m1（Minor）2 系統のゲート（Stage1 run acceptance と 層 A adoption gate）の対応表が無い

`AcceptanceConfig`（min_roi 1.03 / slip3≥1.00 / DD≥−0.30 / min_bets 1000、rolling 時 150 系 floor）と `doctrine_layer_a_config`（1.00 / −0.20 / −0.30 / 150 / p20 2.0）は役割が違う（モデル研究 run の受理 vs 本番採用）が、語彙が近く（どちらも「採用ゲート」）、レポート読者が混同しうる。glossary に 2 系統の対照表を追加すべき。実装は両者とも spec と整合（§D）。

### EV-m2（Minor）期間依存の機械検査が「regime 判定」と「rolling 窓」止まりで、年次別 ROI の gate 連動がない

2025 良 / 2026 崩れ型の検出は、U0 split（2025-01〜2026-02 を早期/後期分割）・sealed_2026Q1/Q2・rolling ペナルティで運用上カバーされるが、`_judge_acceptance` 自体は全期間集約値で判定する。年次（または半期）別 ROI の最小値条項を acceptance に追加する余地がある（提案であり違反ではない）。

### EV-m3（Minor）evidence 出力パスのタイムスタンプがファイル名固定の定数

例: `phase_r0_new_holdout_seal.py` 行 46–47 の `…_20260605.json/md` がコード内ハードコード。再実行すると同名上書きで「いつの実行か」が失われる（generated_at は中身にあるが、ファイル名と実行時刻が乖離しうる）。出力名へ実行時刻を自動付与すべき。

### EV-n1（Nit）`_judge_acceptance` の理由文字列が日本語フォーマット文字列のみで機械可読コードがない

reasons がフリーテキストのため、ダッシュボード集計・回帰テストが文字列一致に依存する。enum コード併記を推奨。

### EV-n2（Nit）`verify_reopt_output` の検査が「存在とサイズ」のみ

TOML の parse 妥当性・必須キー検査がない（EV-B1 修正時に同時対応で足りる）。

## C. 評価設計レビュー表

| 項目                                | 判定          | 根拠                                                                                                                                                                                                                                                  | 懸念                                                                                | 推奨修正                                          |
| ----------------------------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------- |
| バックテスト期間の切り方            | 条件付き PASS | 外側 walk-forward 日付累積（03 レビューで検証済み）。U0 full（2025-01〜2026-02）+ split 2 窓。封印 holdout sealed_2026Q2（fit・閾値探索・中間判断 禁止を artifact 宣言、phase_r0 行 256）。fold_size_days は TOML 正本・run_meta 記録                 | 窓定義の spec 正本不在（02 レビュー F-3 継続）。split 後期窓の消費強制なし（EV-B1） | methodology に期間分割契約の節を新設              |
| train/valid/test/holdout の役割分離 | PASS          | fit/calib 時系列分割・TE fit 側のみ（protocol §6 行 87 が明文）・封印 holdout は raw OOF スライスとして物理分離（fit 禁止コメント、行 206）                                                                                                           | 小データ fallback（03 DL-m2）                                                       | —                                                 |
| 期間依存（2025→2026）               | 条件付き PASS | regime 判定（lookback 月）・rolling 窓・診断 Q1 / 封印 Q2 の分離                                                                                                                                                                                      | gate 自体は全期間集約（EV-m2）                                                      | 年次別 ROI 床の追加検討                           |
| n_bets の最小性                     | PASS          | 層 A: 150（doctrine_layer_a_config 行 27）。Stage1 run: 1000（rolling 時は比例 floor、`test_resolve_rolling_min_bets_proportional` で検証）。spec が「150 を緩めない」「取り違え禁止」を明文（methodology 行 198–199・216）                           | best セル件数不足で run 全体 FAIL になりうる既知挙動（spec 自認済み）               | —                                                 |
| 指標の使い分けの恣意性              | 条件付き PASS | ROI 系の峻別が spec で厳密（Stage1 一律控除 vs 約定後ストレスの 2 つの「3%」を混同禁止 — methodology 行 61）。drawdown は equity cummax 差で単一定義（runner 行 942–943）。profit factor は gate 指標に**使われていない**（恣意的乗り換えの形跡なし） | hit_rate ベースラインに gamble 欠落（02 SP-M3）                                     | —                                                 |
| 多重比較バイアス                    | **FAIL 寄り** | best-of-grid → gate の順（EV-M1）。Optuna reopt → 無 gate 昇格（EV-B1）。試行数の記録なし                                                                                                                                                             | 封印・forward・感度は実装済みだが強制でない                                         | EV-B1/M1 修正                                     |
| 「再現可能な性能」志向              | 条件付き PASS | 1x1 再現 TOML 正本の指定（methodology 行 199）、L2a 凍結 fixture によるゲート回帰（`tests/fixtures/t2_8_l2a` + `test_t2_8_l2a_gate_check`）、shadow 差分 ±5%/±10%、P13 連続 2 週                                                                      | seed 複数の裏取りが「検討する」止まり（行 213）                                     | PASS の確定に forward/封印確認を機械連結（EV-M1） |

## D. adoption gateレビュー

| 条件                               | 仕様（system-design §9.8）          | 実装/レポート                                                                                                                            | 判定                     | 懸念                                          |
| ---------------------------------- | ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ | --------------------------------------------- |
| roi_proxy_corrected ≥ 1.00         | 明文                                | `ADOPTION_GATE_ROI_MIN = 1.00`（doctrine_layer_a_config 行 24）、`evaluate_gate1` が summary 値と比較（doctrine_gate1_forward 行 93–97） | **一致**                 | 指標定義が spec 未記載（EV-M3）               |
| max_drawdown ≥ −0.20（複合 −0.30） | 明文                                | `−0.20` / `COMPOSITE −0.30`（行 25–26）、複合判定の dd_min 切替実装（gate1_forward 行 72 周辺）                                          | **一致**                 | —                                             |
| n_bets ≥ 150                       | 明文                                | `150`（行 27）                                                                                                                           | **一致**                 | —                                             |
| p20 週次 bets ≥ 2.0                | 明文                                | `2.0`（行 28）、`compute_p20_weekly_bets`、欠損時は None で通過（行 102 — 欠損 fail-open は要検討）                                      | 一致（軽微な fail-open） | p20 欠損 = 判定不能を FAIL 側にすべきか要合議 |
| gate 未達の本番候補化禁止          | 不変条件                            | `doctrine_gate1_forward` 内には違反経路なし。**しかし promotion ツールが gate を呼ばない**（EV-B1）                                      | **FAIL**                 | EV-B1                                         |
| 単一期間・単一偶然への依存         | shadow 差分・連続週・rolling で緩和 | `P1_SHADOW_ROI_DIFF_PCT_MAX=5.0` / `BETS 10.0`、`P13_MIN_CONSECUTIVE_WEEKS=2`、rolling ペナルティ実装+テスト                             | 条件付き PASS            | 封印窓消費の強制なし（EV-M1）                 |

## E. 再現性レビュー

- **記録されるもの**: run_name（override 時サフィックス自動付与）、seed（既定 42・CLI/TOML、`test_profitability_cli_overrides` あり）、有効 period、mode、decision+reasons、戦略グリッド、roi_proxy 重み設定、ranking_aux 設定、開始/終了時刻、config の**パス**。モデル成果物は feature_columns / calibrator / te_maps / ranker / ensemble / stack を一式保存（`save_model_artifacts` 行 1493–1560+）— 推論再現は良好。
- **欠けるもの**: git hash、config 内容スナップショット/ハッシュ、banned JSON バージョン、依存パッケージ版、入力データ母数、DB 取り込み世代。**EV-M2**。
- **乱数**: モデル seed は記録。ruin MC は seed=42 固定（決定的）。Optuna の sampler seed は `portfolio_optimizer` で要確認（本フェーズ未読部 — 未確認）。trial 全行は `portfolio_trials.csv` に保存され、1 行から params を復元する関数（行 140–141）まである — **trial レベルの監査可能性は高い**。
- **設定変更耐性**: TOML は configs/ に Git 管理され、run_meta が path 参照のみのため「同一 path の内容変更」で再現が壊れる。1x1 再現 TOML を正本固定する運用（methodology 行 199・216）が緩和策。
- **過去結果の再現**: コード（git）×TOML（git）×seed（記録）は揃うが、**データ（可変 DB）と config 内容の時点固定が無い**ため完全再現は保証されない。

## F. evidence / artifact 追跡性レビュー

- **生成側の規律（コードから確認できた範囲）**: evidence 生成モジュールは JSON+MD を対で出力し（phase_r0・phase_t_u promotion・FPA001）、`generated_at`・approach_version を埋める。FPA001 は **lineage（モデル版・preset 版・構造化要素）を frontmatter と summary JSON に必須化**し、テストで固定（`test_five_presets_performance_audit_lineage` 2 本）— 追跡性設計として優秀。
- **数値→コード/データの遡及**: methodology が証跡 md の節番号まで指す相互参照様式（例: 行 61・140 の `p42 §5.1.2`・`§E` 参照）で、レポート数値の出所を spec 側から指せる構造。docs-sync ルールが evidence 遡及改訂を禁止。
- **「良く見える部分の切り出し」耐性**: runner の report.md は decision=FAIL でも reasons を必ず記録（行 997–1003）し、感度プロファイル・rolling 結果を併記する設計。**失敗プリセット・期間の記録**は FPA001 の構造（5 プリセット横並び監査）が担うが、実レポート実物は ZIP 外で**未確認**。
- **採用判断と観察判断の分離**: 層 O「係数決定に使わない」、R0 封印宣言、P1 shadow（観察）と gate（採用）の分離は spec・コード双方に痕跡があり明確。
- **残課題**: evidence ファイル名の日付ハードコード（EV-m3）、promotion artifact に gate 入力への参照が無い（EV-B1 と同根）。

## G. 不足テスト

1. **promotion × gate**: gate 未達で `promote_standard_toml` が走らないこと（EV-B1 修正とセット。現状 promotion のテストは `verify_*` 系のみ — `test_phase_t_u*_adoption_review` はプリセット採用レビューであり promotion 書き込みのガードではない）。
2. **`evaluate_gate1` の境界値テスト**: roi=1.00 ちょうど・dd=−0.20 ちょうど・n_bets=150 ちょうど・p20=None の 4 境界（p20 欠損 fail-open の仕様固定を含む）。専用テストファイルが見当たらない（`doctrine_gate1_forward` 直接のテスト不在）。
3. **run_meta スキーマテスト**（EV-M2 の必須キー）。
4. **`_judge_acceptance` の単体テスト**: 4 条件の個別 FAIL 理由生成（現状は rolling 系経由の間接テストのみ）。
5. **correction factor の単調性・clip テスト**: 係数が clip 範囲を逸脱しない・サンプル不足時に保守側へ倒れること。
6. **metrics_utils（drawdown / sharpe）の数値テスト**: 既知系列に対する期待値固定（存在未確認 — `rg "def test" tests/unit | rg metrics` で要確認）。
7. **evidence 上書き防止**: 既存ファイルがあるときの挙動（上書き/連番）固定。

## H. 反証コマンド

1. **EV-B1 の静的確認（即時）**:

```bash
rg -n "ADOPTION_GATE|evaluate_gate1|roi_proxy_corrected|n_bets" src/vanguard/analysis/phase_t_u_production_promotion.py || echo "gate 参照なし(=EV-B1)"
rg -n "def promote_standard_toml" -A 12 src/vanguard/analysis/phase_t_u_production_promotion.py

```

1. **gate 定数と spec の一致（即時）**:

```bash
rg -n "ADOPTION_GATE_" src/vanguard/analysis/doctrine_layer_a_config.py
rg -n "1\.00|−0\.20|-0\.20|150|p20" docs/spec/system-design.md | rg "9\.8|採用ゲート"

```

1. **run_meta の欠落キー確認（即時）**:

```bash
rg -n "git|sha|hash|version" src/vanguard/analysis/profitability_runner.py | rg -v "shap|hash" || true
sed -n '2235,2292p' src/vanguard/analysis/profitability_runner.py

```

1. **best-of-grid 機構と spec 自認の突合（即時）**:

```bash
rg -n "selection_score|best_selection" src/vanguard/analysis/profitability_runner.py | head
rg -n "最良.*1 セル|1x1" docs/spec/methodology-and-metrics.md

```

1. **既存ゲート回帰の実行（即時・凍結 fixture・DB 不要）**:

```bash
uv run pytest tests/unit/test_rolling_acceptance.py tests/unit/test_t2_8_l2a_gate_check.py \
  tests/unit/analysis/test_five_presets_performance_audit_lineage.py -q

```

1. **封印 holdout の宣言確認（即時）**:

```bash
rg -n "封印後|sealed_2026Q2|fit 禁止" src/vanguard/analysis/phase_r0_new_holdout_seal.py

```

1. **evidence 実物との突合（任意・要 evidence/artifacts プロファイル zip）**: `docs/analysis/evidence/phase_t_u_production_promotion_*.md` の checks 欄に gate 数値が含まれているか、`artifacts/reopt/portfolio_trials.csv` の trial 数（=多重比較の規模）を確認する。
2. **Optuna sampler seed（任意・追読）**: `rg -n "sampler|seed" src/vanguard/analysis/portfolio_optimizer.py`

## I. 次フェーズで重点確認すべき点

1. **運用安全性フェーズ**: promotion 実行の権限境界（taskipy から誰でも実行可能か、CI/CD との関係）、`PRODUCTION_TOML` 変更が auto_predict に反映されるまでの経路と監査ログ、circuit breaker が「昇格直後の劣化」を検知する設計か。
2. **API/Frontend フェーズ**: ダッシュボードが表示する ROI 系列（performance-dashboard-design の roi_proxy_corrected 行 543–545）と gate summary の数値源の一致、UI が「観察」と「採用」を視覚的に分けているか。
3. **evidence プロファイル zip での追補**: (a) promotion evidence 実物に gate 数値が手動で添えられているか（EV-B1 の運用緩和の有無）、(b) FPA001 レポートが失敗プリセットを残しているか、(c) reopt の trial 数と早期/後期窓の検証結果。
4. **EV-M2 修正の優先実装**: 週次運用再開（Phase T/U 本番昇格）前に git hash + config スナップショットだけでも先行導入する価値が高い。
5. **p20 欠損 fail-open**（gate1_forward 行 102）の仕様確定。

---

**未確認事項の明示**: evidence / artifacts / logs / `scripts/` / operations-guide は ZIP 外。EV-B1 の運用上の緩和（昇格前に人間が gate evidence を確認する手順の有無）、Optuna sampler の seed、reopt の早期/後期窓検証の実施実態、metrics_utils のテスト有無は未確認である。
