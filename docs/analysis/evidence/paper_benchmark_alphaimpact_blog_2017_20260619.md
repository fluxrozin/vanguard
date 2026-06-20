# 論文ベンチマーク照合 — AlphaImpact 開発者ブログ（2016–2017）

## 要点

- **この文書の目的**: [AlphaImpact 開発者ブログ](https://alphaimpact.co.jp/blog/)（2016–2017 年・競馬×機械学習シリーズ）と Vanguard 現行パイプラインの**公平な照合**結果を記録する。
- **読者が取る判断**: 総合判定は **`レーン完了 · 採用見送り`** — §G の再現実験 4 本はすべて完走し、Layer1 採用基準は **未達**。本番 TOML への反映は **不要**。
- **いま関係あること**:
  - PageRank · NMF · 降級馬 shadow は **実装・検証済み · FAIL** — 数値再現は不可だが、**ブログ独自手法の優位は証明されなかった**
  - 木モデル（RF 相当）・NN（MLP）は Vanguard **既存 evidence（P5-1）が優先** — ブログ NN 系列は **研究参照のみ（P2 以下）**
  - ブログの ROI 数値（例: 降級馬 142%）は**確定オッズ前提** — `roi_proxy_corrected` とは直接比較不可

---

## レビュー条件

| 項目           | 内容                                                                                                           |
| -------------- | -------------------------------------------------------------------------------------------------------------- |
| 比較対象       | AlphaImpact 開発者ブログ（2016–2017）— 理論シリーズ + 応用記事                                                 |
| 正本 URL       | [開発者ブログ](https://alphaimpact.co.jp/blog/) · [理論カテゴリ](https://alphaimpact.co.jp/categories/theory/) |
| Vanguard 範囲  | Stage1 + Meta + 校正 + 戦略（full）                                                                            |
| 深度           | 深掘り（§3.4 実装入口 Read · BENCH-1〜8 · §7 G 必須）                                                          |
| モード         | evidence-write（本ファイルのみ新規作成）                                                                       |
| データ前提     | 双方 JRA 系。ブログは JRA-VAN DataLab 言及 · Vanguard は同一 LAN PostgreSQL（JRA-VAN 由来）                    |
| 実行           | **§G 実験 4 本完走**（2026-06-19 · ユーザー許可 BT）— PR / NMF / DEG shadow / EVAL 定義差表                    |
| プロンプト正本 | `docs/prompts/vanguard_paper_benchmark_review_prompts.md` §3 · §8                                              |
| Git ref        | 照合時点 `HEAD`（2026-06-19 作業ツリー）                                                                       |

### 照合対象記事（代表）

| 略称     | タイトル                                           | URL                                                                               | 主題                                    |
| -------- | -------------------------------------------------- | --------------------------------------------------------------------------------- | --------------------------------------- |
| AI-SUM   | 第10.5回（総集編）競馬予測と機械学習               | [リンク](https://alphaimpact.co.jp/2017/04/27/horse-racing-theory-summary/)       | パイプライン概観 · モデル比較表         |
| AI-EVAL  | 第7回 競馬予測を機械学習で解くための方法と評価方法 | [リンク](https://alphaimpact.co.jp/2017/03/02/classification-and-regression/)     | race-wise 評価 · Top-N · 確定オッズ基準 |
| AI-DT-RF | 第10回 決定木とランダムフォレスト                  | [リンク](https://alphaimpact.co.jp/2017/03/30/decision-tree/)                     | RF · グリッドサーチ · 特徴重要度        |
| AI-DEG   | 機械学習で『買い』の降級馬を発掘する               | [リンク](https://alphaimpact.co.jp/2017/06/08/degraded-horses/)                   | LR · 降級馬 · 回収率閾値                |
| AI-NMF   | NMF による2017年宝塚記念のコース適性分析           | [リンク](https://alphaimpact.co.jp/2017/06/22/non-negative-matrix-factorization/) | NMF · 馬×コース複勝率行列               |
| AI-PR    | PageRank による対戦ネットワークの分析              | [リンク](https://alphaimpact.co.jp/2017/07/13/pagerank/)                          | 対戦グラフ · 馬の強さスコア             |
| AI-NN    | 第11–13回 競馬で学ぶニューラルネットワーク         | [perceptron](https://alphaimpact.co.jp/2017/05/04/perceptron/) ほか               | MLP · 特徴抽出 + SVM/SVR                |
| AI-DERBY | 人工知能で東京芝2400mを攻略する                    | [リンク](https://alphaimpact.co.jp/2017/05/25/random-forest-derby-knowledge/)     | RF 木解釈 · コース条件特化              |

---

## A. エグゼクティブサマリー（5 行以内）

- **比較対象**: AlphaImpact 開発者ブログ（2016–2017）— 教師あり学習の入門から PageRank / NMF 応用まで
- **Vanguard 範囲**: Stage1 → Meta → 校正 → Portfolio / MILP / 層 A ゲート
- **総合判定**: **`レーン完了 · 採用見送り`** — §G 実験は全件 FAIL · 本番反映なし
- **BENCH 要約**: BENCH-2（市場・結果リーク境界）· BENCH-6（再現性）が **FAIL** — 他は PASS / 部分 / N/A
- **次の一手**: **なし（本レーンクローズ）** — NN 系は P5-1 研究トラック参照 · 層 A Gate 再計算は **不要**

---

## B. 外部ベンチマーク概要

| 項目     | 内容                                                                                                                                                                                                    |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| タイトル | AlphaImpact「開発者ブログ」競馬×機械学習シリーズ（2016–2017）                                                                                                                                           |
| 出典     | 株式会社 AlphaImpact — [開発者ブログ](https://alphaimpact.co.jp/blog/)                                                                                                                                  |
| 問題設定 | 教師あり: 二値分類（1着 / 複勝）· 回帰（走破タイム）· 多クラス着順 · 教師なし: NMF · グラフ: PageRank。評価は **レース内** Top-N 順位付け                                                               |
| データ   | JRA-VAN DataLab 等（総集編で言及）。記事例: 中山芝2000m 181+50 レース · NMF 15165 頭×50 コース（2013–2017 芝1600m+）· 降級馬分析はクラス条件付き全レース                                                |
| 手法     | k-NN · LR · SVM · 決定木 / RF · MLP（+ SVM/SVR 特徴抽出）· NMF（sklearn, K=5）· PageRank（d=0.85, 負けエッジ）                                                                                          |
| 主指標   | レース内 Top-N **的中率 (hit)** · **回収率 (ret)** · **回収率標準偏差 (std_ret)** · ベースライン = **確定単勝オッズ** Top-N。分類補助: Accuracy · NMI（典ポツン記事）                                   |
| 報告結果 | 弥生賞例: 複勝二値 k-NN Top-3 ワイド box 回収率 117%（2016 テスト50R）· 降級馬 LR 予測複勝率≥40% で回収率 142%（567 頭中143）· PageRank/NMF は単レース（2017 宝塚）定性成功 — **公式コード・seed なし** |
| 信頼度   | **低〜中** — 二次情報ではないが、技術ブログ · 再現パッケージなし · 単レース/短期間デモが多い（§5 信頼度下げ条件に該当）                                                                                 |

---

## C. BENCH チェックリスト

§3.5 BENCH-1〜8 をブログ系列全体に適用した。

| ID      | 項目               | 判定     | 根拠（要約）                                                                                                                                                           |
| ------- | ------------------ | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| BENCH-1 | 問題設定の一致     | **PASS** | 勝率/複勝分類 → Stage1 · レース内順位 → LambdaRank 補助 · 回収率評価 → Stage B / 層 A。PageRank/NMF は **Stage1 特徴エンジニアリング** として部分適用可                |
| BENCH-2 | データ・リーク     | **FAIL** | 評価ベースラインに **確定単勝オッズ**（AI-EVAL）。Layer1 純粋契約（I1）と矛盾する入力は参考値のみ。Vanguard `layer1_pure` / `feature-selection-protocol.md` §11 は厳守 |
| BENCH-3 | 指標の写像         | **部分** | hit/ret → hit rate / ROI 近似写像可。std_ret → `max_drawdown` 近似。**logloss / NDCG との直接比較は不可**（§6）。3% ストレス `roi_proxy_corrected` とは定義不一致      |
| BENCH-4 | ベースライン       | **部分** | RF/LR/SVM は LGBM/XGB **同クラス**（木/線形）。PageRank/NMF は **別系統** — Vanguard 主軸 LGBM との数値優劣は未検証                                                    |
| BENCH-5 | 計算・運用制約     | **PASS** | PageRank/NMF はオフライン特徴生成なら締切前推論に載せ可能。Vanguard 既存 MILP/週次 WF は heavier — 新特徴追加は Stage1 学習コスト増のみ                                |
| BENCH-6 | 再現性             | **FAIL** | 公式コード・seed・完全分割表なし。ハイパラは記事ごとに断片的（例: NMF K=5, PageRank d=0.85）                                                                           |
| BENCH-7 | 採用ゲートとの関係 | **PASS** | ブログ ROI 改善は **層 A Gate 代替にならない**（`methodology-and-metrics.md` §3.7 · `doctrine_layer_a_config.py`）                                                     |
| BENCH-8 | 既存 Vanguard 証跡 | **PASS** | PageRank/NMF 系 evidence **なし**（重複なし）。NN/RF 系は P5-1 で **Gate FAIL** 記録あり — 本照合と矛盾せず                                                            |

---

## D. Vanguard 実装マッピング

| 外部コンポーネント              | Vanguard モジュール / spec                                            | 状態                   | 根拠                                                                                                       |
| ------------------------------- | --------------------------------------------------------------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------- |
| 馬柱 + 特徴量生成               | `build_training_dataset.py` · `features.py` · `data_loader.py`        | **一致**               | DB 由来列 + `get_feature_columns()` ホワイトリスト                                                         |
| 二値分類（1着 / 複勝）          | `model.py` `run_walk_forward` · `target_win` / `target_show`          | **一致**               | LightGBM binary · `eval_metric=logloss`                                                                    |
| ランダムフォレスト              | `model.py` LGBM 主軸 · ExtraTrees（P5-1 脚）                          | **部分**               | sklearn RF ではなく LGBM/CatBoost/XGB。RF 相当の木アンサンブルは **検証済みだが Gate 未達**                |
| ロジスティック回帰              | OOF スタッキングメタ · `meta_model_optimizer.py`                      | **部分**               | Stage1 単体 LR は P5-1 Ridge 脚。降級馬専用 LR 戦略は **未実装**                                           |
| SVM / k-NN                      | —                                                                     | **未実装**             | 監査 PRED-F 候補だが本番経路なし                                                                           |
| MLP / NN 特徴抽出               | `diverse_ensemble_research_plan_20260419.md` · `model.py` MLP 脚      | **部分**               | P5-1 Phase B/C で logloss 横ばい · adoption **FAIL**（`p51_phase_b_run_order_and_toml_index_20260419.md`） |
| LambdaRank / レース内順位       | `model.py` `_build_lgbm_ranker` · `ranking_aux_mode=blend`            | **部分**               | NDCG 補助 · 主目的は logloss。AlphaImpact の race-wise Top-N 評価とは指標軸が異なる                        |
| 券種別確率校正                  | `bet_type_calibrator.py` Isotonic                                     | **一致**               | 複勝/馬連等を OOF から校正 — ブログの place 分類より **後段で精緻**                                        |
| race-wise ROI / Top-N 評価      | `portfolio_simulator.py` · `doctrine_gate1_forward.py`                | **部分**               | 8 券種 · MILP · `roi_proxy_corrected` — 控除率・3% ストレス・100 円丸めあり                                |
| PageRank 対戦ネットワーク       | `horse_pagerank.py` · `features.py` `include_horse_pagerank`          | **実装済 · FAIL**      | EXP-AI-PR-01: logloss rel **0.04%** · 採用見送り                                                           |
| NMF コース適性                  | `horse_course_nmf.py` · `features.py` `include_horse_nmf`             | **実装済 · FAIL**      | EXP-AI-NMF-01: logloss **−0.15%** · 採用見送り                                                             |
| 降級馬（クラス降格）特徴        | `features.py` `class_change` · shadow preset `entry_class_change_max` | **部分 · shadow FAIL** | EXP-AI-DEG-01: subset ROI 微改善 · Gate 未達 · 専用モデルなし                                              |
| 確定オッズベースライン          | Meta/戦略側のみ（I1 外）· `correction_factor_estimator.py`            | **部分**               | ブログは **評価と特徴の両方**にオッズ — Vanguard は Layer1 分離                                            |
| 100 円単位 · 控除率 · auto_halt | `milp_selector.py` · `ev_strategy.py` · `auto_halt.py`                | **一致**               | ブログは単純 box シミュレーション — JRA 執行制約は Vanguard が **上回る**                                  |

---

## E. ギャップ分析

### E.1 外部優位（Vanguard にない / 弱い点）

| 項目                         | 説明                                                                            | 根拠                                                                         |
| ---------------------------- | ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| PageRank 馬強度              | 対戦グラフのみで初対決馬の間接比較 — 単レースデモで実力馬上位化（AI-PR）        | **EXP-AI-PR-01 FAIL** — logloss 改善 **0.04%**（検出限界以下）               |
| NMF コース適性               | 未出走コースへの内積スコア — 芝1600m+ 15165×50 行列（AI-NMF）                   | **EXP-AI-NMF-01 FAIL** — logloss **悪化 0.15%** · 芝長距離 slice も未達      |
| 降級馬ルール + LR 閾値買い   | 予測複勝率≥40% で回収率 142% 報告 — クラス降格パターンの **戦術特化**（AI-DEG） | **EXP-AI-DEG-01 shadow FAIL** — ROI 微改善 · Gate/n_bets 未達 · 定義不一致   |
| race-wise 評価の平易な定式化 | sample-wise 精度批判 · Top-N box ROI — 教育価値高（AI-EVAL）                    | Vanguard は spec 分散 — 思想は `methodology-and-metrics.md` Stage A/B に相当 |
| RF 木ルール解釈              | 東京2400m 向け「内枠先行」「前走2000m+」等の **読みやすい規則**（AI-DERBY）     | LGBM SHAP/重要度はあるが **記事同等の公開解説パイプラインなし**              |

### E.2 Vanguard 優位（外部にない / 弱い点）

| 項目                       | 説明                                                                                                    | 根拠                                                                                              |
| -------------------------- | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Walk-Forward + OOF 校正    | 時系列分割 · Isotonic 券種別校正 · Meta 二段 — リーク対策が体系化                                       | `feature-selection-protocol.md` §11 · `bet_type_calibrator.py`                                    |
| 層 A 採用ゲート            | `roi_proxy_corrected ≥ 1.00` · `max_drawdown ≥ -0.20` · `n_bets ≥ 150` — ブログの短期 ROI より **厳格** | `methodology-and-metrics.md` §3.7 · `doctrine_layer_a_config.py`                                  |
| 8 券種 MILP ポートフォリオ | EV · 予算 · 券種 cap · 100 円 — 単純 Top-N box 超え                                                     | `portfolio_optimizer.py` · `milp_selector.py` · `optimization-design.md`                          |
| 多モデル + Meta 実走       | LGBM/CB/XGB · OOF stack · 週次運用 — ブログの sklearn デモより **本番規模**                             | `future-work-track.md` §3 · `meta_model_optimizer.py`                                             |
| I1 Layer1 純粋             | 市場列を学習から排除 — ブログの確定オッズ越え主張は **I1 下では再検証必須**                             | `layer1-decision-layer-spec.md` §2 · `layer1_pure_guard.py`                                       |
| NN 系の実証的否定データ    | MLP/TabNet/NODE/FT Phase B/C — logloss 横ばい · Gate FAIL — ブログ MLP 優位主張を **上書き**            | `p51_phase_b_run_order_and_toml_index_20260419.md` · `diverse_ensemble_research_plan_20260419.md` |

### E.3 そのまま不適用

| 項目                       | 理由                                              |
| -------------------------- | ------------------------------------------------- |
| 確定オッズを Layer1 特徴に | I1 違反 — `banned_feature_columns.json`           |
| ブログ ROI を Gate 根拠に  | 期間・券種・スリッページ未定義 · BENCH-3 写像不能 |
| 単レース PageRank/NMF 順位 | 過学習デモ — WF 全体効果未証明                    |
| SVM/k-NN 主軸化            | 運用コスト対効果不明 · 既存 LGBM 主軸と重複       |

---

## F. 採用ゲートとの関係

AlphaImpact ブログが報告する回収率（117% · 142% 等）は、**確定オッズ・単純 box・短期テスト**に依存する。Vanguard の層 A 採用ゲート（`roi_proxy_corrected ≥ 1.00` · `max_drawdown ≥ -0.20`（複合 -0.30）· `n_bets ≥ 150`）は **3% ストレス払戻**・複合ポートフォリオ · 最低賭け数を要求する（`methodology-and-metrics.md` §3.7）。

したがって、ブログ上の hit/ret 改善は **Stage A の logloss / NDCG 参考** または **Stage B の探索動機** に留め、**Gate PASS の代替根拠にはならない**。逆に、P5-1 で NN 脚が Gate FAIL である事実は、ブログ NN 系列の性能主張より **Vanguard 側 evidence を優先** する。

---

## G. 最小再現実験計画（深度=深掘り · **2026-06-19 完走**）

| 実験 ID        | 仮説                                                                      | 状態            | 結果サマリー                                                             | evidence                                                                                                               |
| -------------- | ------------------------------------------------------------------------- | --------------- | ------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------- |
| EXP-AI-PR-01   | PageRank 馬強度列を Layer1 に足すと `mean_logloss_calibrated` が改善      | **完走**        | logloss rel **0.04%** · NDCG 非悪化 · **FAIL** · 本番反映なし            | [`paper_benchmark_exp_ai_pr01_20260619.md`](paper_benchmark_exp_ai_pr01_20260619.md)                                   |
| EXP-AI-NMF-01  | NMF コース適性スコア（K=5）が距離/コース交互作用を補う                    | **完走**        | logloss **−0.15%** · 芝長距離 slice **−0.03%** · **FAIL** · 本番反映なし | [`paper_benchmark_exp_ai_nmf01_20260619.md`](paper_benchmark_exp_ai_nmf01_20260619.md)                                 |
| EXP-AI-DEG-01  | 降級馬向け `class_change<0` サブセットで AlphaImpact 型特徴が有効         | **shadow 完走** | post-hoc · place ROI 0.758（subset）· Gate **FAIL** · 夏 holdout 未評価  | [`paper_benchmark_exp_ai_deg01_20260619.md`](paper_benchmark_exp_ai_deg01_20260619.md)                                 |
| EXP-AI-EVAL-01 | race-wise Top-3 box 指標を既存 OOF に post-hoc 算出しブログと定義差を量化 | **完走**        | 定義差表 · Top-3 的中 56.6% · ROI 0.74 — 採用判断不要                    | [`paper_benchmark_exp_ai_eval01_definition_map_20260619.md`](paper_benchmark_exp_ai_eval01_definition_map_20260619.md) |

**共通前提**: `layer1_pure=true` · `feature-selection-protocol.md` §11 遵守 · 本番 TOML 自動反映 **禁止**（全実験）。

---

## H. 既存 evidence 突合

| evidence パス                                                                                                            | 外部主張との関係                                      | 判定                                                   |
| ------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------- | ------------------------------------------------------ |
| [`diverse_ensemble_research_plan_20260419.md`](diverse_ensemble_research_plan_20260419.md)                               | MLP/NN 脚で logloss 改善仮説 — ブログ NN 優位と同方向 | **P2 以下 · 研究参照** — Phase B/C FAIL · §J 整理      |
| [`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md)                   | TabNet/NODE/FT/MLP — Gate FAIL · logloss 横ばい       | **反証優先** — ブログ NN 主張より本 evidence 優先      |
| [`feature_exploration_c02_20260419.md`](feature_exploration_c02_20260419.md)                                             | P5-1 起票 — 異種アンサンブル                          | **整合** — RF/MLP 系は探索済み                         |
| [`layer1_t6_i3_calibration_20260603.md`](layer1_t6_i3_calibration_20260603.md)                                           | NDCG/ECE 校正 — ランキング+校正軸                     | **整合** — LambdaRank+校正は Vanguard 先行             |
| [`meta_popularity_column_audit_20260612.md`](meta_popularity_column_audit_20260612.md)                                   | 人気列 — I1/Meta 境界                                 | **整合** — ブログのオッズ利用より厳格                  |
| [`paper_benchmark_exp_ai_pr01_20260619.md`](paper_benchmark_exp_ai_pr01_20260619.md)                                     | PageRank                                              | **EXP-AI-PR-01 完走** — logloss FAIL · NDCG 非悪化     |
| [`paper_benchmark_exp_ai_nmf01_20260619.md`](paper_benchmark_exp_ai_nmf01_20260619.md)                                   | NMF コース適性                                        | **EXP-AI-NMF-01 完走** — logloss **−0.15%** · **FAIL** |
| [`paper_benchmark_exp_ai_nmf01_course_key_audit_20260619.md`](paper_benchmark_exp_ai_nmf01_course_key_audit_20260619.md) | NMF コースキー                                        | **監査完了** — `(course_cd, track_cd, distance)` 正本  |
| [`paper_benchmark_exp_ai_deg01_20260619.md`](paper_benchmark_exp_ai_deg01_20260619.md)                                   | 降級馬 shadow                                         | **§I-4 完了** — post-hoc · Gate **FAIL**               |
| [`paper_benchmark_exp_ai_eval01_definition_map_20260619.md`](paper_benchmark_exp_ai_eval01_definition_map_20260619.md)   | hit/ret 写像                                          | **定義差表** — post-hoc テンプレート                   |

---

## I. 推奨次アクション（**2026-06-19 全件処理済**）

- [x] **EXP-AI-PR-01** ablation 完走 → [`paper_benchmark_exp_ai_pr01_20260619.md`](paper_benchmark_exp_ai_pr01_20260619.md)（logloss rel **0.04%** · **FAIL**）
- [x] PageRank 実装後 `layer1_pure/banned_feature_columns.json` 違反チェックを `uv run task ci:layer1-pure-guard` で確認した（列追加後 · 2026-06-19 PASS）
- [x] NMF は **コース ID 正規化**（阪神内2200 vs 外2200）を `data_loader.py` キーと突合した → [`paper_benchmark_exp_ai_nmf01_course_key_audit_20260619.md`](paper_benchmark_exp_ai_nmf01_course_key_audit_20260619.md)（正本キー `(course_cd, track_cd, distance)` · naive 23 衝突）
- [x] **EXP-AI-NMF-01** ablation 完走 → [`paper_benchmark_exp_ai_nmf01_20260619.md`](paper_benchmark_exp_ai_nmf01_20260619.md)（logloss rel **−0.15%** · slice **−0.03%** · **FAIL**）
- [x] 降級馬分析は **`class_change<0` フィルタ preset** を shadow BT で試した → [`paper_benchmark_exp_ai_deg01_20260619.md`](paper_benchmark_exp_ai_deg01_20260619.md)（post-hoc · Gate **FAIL**）
- [x] EXP-AI-EVAL-01 でブログ hit/ret と `roi_proxy_corrected` の **定義差表** を作成した → [`paper_benchmark_exp_ai_eval01_definition_map_20260619.md`](paper_benchmark_exp_ai_eval01_definition_map_20260619.md)
- [x] P5-1 / ブログ NN 系列の再優先度を **P2 以下 · 研究トラック参照のみ** に固定した → §J · [`future-work-track.md`](../spec/future-work-track.md) §8.5
- [x] 層 A Gate 再計算の要否を整理 — **不要**（§G 全 FAIL · 本番変更なし · 閾値緩和提案なし）→ §J

---

## J. レーン完了整理（2026-06-19）

### J.1 実験結果一覧

| 実験 ID        | Stage A（logloss）        | Stage B（ROI 参考）                | Layer1 採用 | 本番 TOML          |
| -------------- | ------------------------- | ---------------------------------- | ----------- | ------------------ |
| EXP-AI-PR-01   | **FAIL**（+0.04%）        | 0.737→0.707                        | **見送り**  | 反映なし           |
| EXP-AI-NMF-01  | **FAIL**（−0.15%）        | 0.737→0.709                        | **見送り**  | 反映なし           |
| EXP-AI-DEG-01  | —（subset logloss 0.254） | 0.737→0.770（win）· 0.758（place） | **見送り**  | shadow preset のみ |
| EXP-AI-EVAL-01 | —                         | Top-3 的中 56.6%                   | **不要**    | —                  |

**母 TOML 窓**: train 2023-04〜2024-10 · test 2025-01〜03 · fold 21 日 · `layer1_pure=true`。

### J.2 コード資産（ablation 専用 · 本番 OFF 既定）

| モジュール                                      | フラグ                         | guard   |
| ----------------------------------------------- | ------------------------------ | ------- |
| `src/vanguard/analysis/horse_pagerank.py`       | `include_horse_pagerank=false` | I1 PASS |
| `src/vanguard/analysis/horse_course_nmf.py`     | `include_horse_nmf=false`      | I1 PASS |
| `profitability_runner` `entry_class_change_max` | shadow preset のみ             | —       |

### J.3 バックログ整理

| 項目                        | 整理後の位置づけ                   | 根拠                                                                                                                                                                                                              |
| --------------------------- | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **ブログ NN 系列（AI-NN）** | **P2 以下 · 研究トラック参照のみ** | P5-1 Phase B/C で logloss 横ばい · Gate FAIL（[`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md)）。AlphaImpact ベンチマークから **新規 NN 実験を起票しない** |
| **層 A Gate 再計算**        | **不要 · 実施しない**              | §G 実験はすべて Layer1 採用 FAIL。本番モデル・TOML 変更なし。Gate 再計算は **合議 + 本番変更 intent** がある場合のみ（`methodology-and-metrics.md` §3.7）                                                         |
| **PageRank / NMF 再試行**   | **任意 · 低優先**                  | キャッシュ設計 · K 変更 · 共線 ablation 等は個別 evidence に記載。本レーンの **必須アクションではない**                                                                                                           |
| **降級馬 夏 holdout**       | **任意 · 低優先**                  | test 窓が Q1 のみのため未評価。6–8 月窓拡張時に [`paper_benchmark_exp_ai_deg01_20260619.md`](paper_benchmark_exp_ai_deg01_20260619.md) §7 再試行条件を参照                                                        |

### J.4 レーン判定

| 項目           | 内容                                                                                            |
| -------------- | ----------------------------------------------------------------------------------------------- |
| **レーン状態** | **クローズ** — §G · §I 完了                                                                     |
| **総合結論**   | AlphaImpact 独自手法（PageRank / NMF / 降級馬 shadow）は **Vanguard Layer1 主軸を上書きしない** |
| **残タスク**   | **なし**（本 evidence スコープ内）                                                              |

---

## 付録: 指標写像（§6 抜粋）

| ブログ指標        | Vanguard 対応                          | 写像                                   |
| ----------------- | -------------------------------------- | -------------------------------------- |
| hit (Top-N)       | hit rate @k · `doctrine_alignment`     | 券種・preset 条件を一致させる必要あり  |
| ret (回収率)      | `roi_proxy_corrected` · Stage1 min_roi | 控除率 · 3% slip · 100 円 — **不一致** |
| std_ret           | `max_drawdown` · ROI 分散              | 近似 — 週次分布の見方が異なる          |
| 確定オッズ Top-N  | 市場ベースライン（Meta/参考）          | Layer1 入力不可（I1）                  |
| Accuracy / NMI    | Stage A logloss / PR-AUC               | 問題設定が異なる — 直接比較不可        |
| NMF / PageRank 順 | —                                      | 特徴列化後に NDCG/logloss で間接評価   |

---

## 更新履歴

| 日付       | 内容                                 |
| ---------- | ------------------------------------ |
| 2026-06-19 | 初版 — BENCH 照合 · §G 計画起票      |
| 2026-06-19 | §G 実験 4 本完走 · §J レーン完了整理 |
