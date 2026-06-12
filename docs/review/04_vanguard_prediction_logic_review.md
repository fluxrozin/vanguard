# Prediction Logic Review

対象: `8557b64`（profile=code）。読解した主実装: `services/inference_engine.py`（全 515 行）、`services/prediction_race_inference.py`、`services/prediction_service.py`（推論・fallback・候補生成パス）、`services/meta_inference_engine.py`・`meta_live_features.py`・`analysis/meta_feature_derivation.py`、`analysis/model.py`（calibration fit/保存・rank blend・fold 構成）、`services/realtime_features.py`、関連テスト。モード=read-only、学習・推論の実行なし。学習成果物（`artifacts/models/*.joblib`）は ZIP 外のため、デプロイ実体に依存する判断は未確認と明記する。馬券購入戦略（Kelly・MILP・予算）は本フェーズの対象外とし、確率が EV 計算へ渡る境界までを見る。

## A. 総合判定

**PASS with follow-ups**（Major 3 件・Minor 5 件。Blocker なし）

失敗時の安全設計は優秀である。推論失敗は理由コード付きで NO_BET / 診断に落ち、誤って買い目生成へ進む経路は確認されなかった。Stage1 → Meta → Portfolio の物理分離も保たれている。一方で、(1) Meta live が Stage1 の**校正済み確率**を「リターン回帰スコアの min-shift 正規化」で置き換え、下流がそれを勝率として EV 計算に使う設計（確率と期待値スコアの混同。PL-M1）、(2) ranking_aux 配備時に**保存キャリブレータの学習入力と推論時入力の合成が不一致**（PL-M2）、(3) 推論時の欠損特徴列を**無警告で NaN 充填**して続行するフェイルオープン（PL-M3）が、確率の意味論を静かに歪める。Stage1 リアルタイムエンジンの直接ユニットテストが存在しない点も含め、修正は局所的で済む。

## B. Blocker / Major / Minor / Nit

### PL-M1（Major）Meta live が校正済み勝率を「非負スコア」で置換し、下流が勝率として消費する

- **該当**: `analysis/meta_feature_derivation.py` 行 141–144（`meta_scores_from_pred_return`: `pred_return − min + 1e-6`）、`services/meta_inference_engine.py` 行 93–141（`apply_meta_to_stage1_predictions` が `(馬番, score)` を返す）、`services/prediction_service.py` 行 4264–4271（`predictions = meta_adjusted` で Stage1 確率を置換）・行 4297（置換後を `_normalize_ml_win_probabilities` で正規化）・行 4389 周辺（`win_probability = pred_proba / total_pred` が EV / ERI 計算・Plackett-Luce 強度に使われる）
- **内容**: Meta は `target_return` 回帰（meta_model_runner 行 40）であり、その出力をレース内 min-shift した非負スコアは**確率ではない**（docstring 自身が「Portfolio 用の非負スコア」と明言）。しかし `_build_realtime_candidates` の docstring は「ML 由来の勝率辞書（合計1）」と主張し、正規化後の値を `win_probability` として ERI（= p × odds_adj）、複勝/連系の確率近似（`p_show = p_win × multiplier`）、BET 推奨スコアの PL シミュレーションに渡す。min-shift は順位保存だが**スケールを破壊**する: 全馬の予測リターンが近い場合は擬似一様分布、最下位馬は ~1e-6 になり、isotonic で校正した Stage1 確率の意味論（実測勝率との一致）が失われる。
- **なぜ問題か**: 勝馬予測の確率と購入判断のスコアの混同そのもの。EV ゲート・ERI 閾値は「校正確率 × オッズ」を前提に設計されており（optimization-design §9.3）、リターン回帰スコア正規化値で計算した ERI は同じ閾値と意味が変わる。Meta 未配置時（model ファイルなし → None → Stage1 維持）と配置時で確率の意味が断絶する。
- **影響範囲**: Meta live モデルを配置した環境のリアルタイム経路全体。配置の有無は artifacts 依存で**未確認**。
- **推奨修正**: Meta 出力を確率調整に使うなら、(a) Stage1 確率を保持し Meta スコアは Portfolio 選抜の順位/重みのみに使う（命名から `win_probability` を外す）、(b) または Meta 出力を確率空間へ写像する校正器（per-race softmax 温度をオフラインで固定）を別途学習し、その妥当性を OOF で確認する。最低限、`_build_realtime_candidates` の docstring と変数名から「勝率」を撤去する。
- **最小確認テスト**: 合成 pred_return（例: [0.1, 0.1, 0.1]）に対し meta 経由 `win_probability` が一様化することを示し、Stage1 校正確率と乖離するケースを固定するテスト。

### PL-M2（Major）ranking_aux 配備時、保存キャリブレータの fit 入力と推論時の適用入力が不一致

- **該当**: `analysis/model.py` 行 2602–2603（fold 評価用 `calib_pred` は rank blend **込み**）vs 行 2755–2797（保存用 `calib_for_save` は LGBM/blend/stack のみで **rank blend を含まない**）、`services/inference_engine.py` 行 470–484（推論は rank blend **後**に `_apply_calibration`）
- **内容**: 学習時の fold 指標は「blend 込み生確率で fit した一時キャリブレータ」で計測されるが、デプロイされる `last_calibrator` は blend 抜きの生確率で fit される。推論はその blend 抜き fit の isotonic を blend 込みの入力へ適用する。`ranking_aux_mode="blend"` かつ weight>0.01 のモデルを配備した場合、(a) オフライン報告値と本番校正のずれ、(b) isotonic の入力分布シフトによる系統的な確率歪みが生じる。
- **影響範囲**: `stage1_ranking_aux.json` + `stage1_ranker.joblib` を同梱したデプロイのみ。現行デプロイ実体は **未確認**（artifacts ZIP 外）。
- **推奨修正**: `calib_for_save` の合成に `use_ranking_aux and ranking_calib_arr is not None` 分岐を追加し、評価用 `calib_pred`（行 2602）と同一式にする。
- **最小確認テスト**: ranking_aux 有効の小規模 WF で、保存キャリブレータの `predict(blended_calib)` と fold 評価の calibrated 値が一致することを assert。

### PL-M3（Major）推論時の欠損特徴列を無警告で NaN 充填し続行する（フェイルオープン）

- **該当**: `services/inference_engine.py` 行 423–428（`missing_cols` を NaN 充填、**ログ出力なし**・閾値なし）
- **内容**: デプロイモデルの `feature_columns` に対し実行時フレームに無い列はすべて NaN で埋めて推論する。LightGBM は NaN を許容するため予測は「成功」するが、列が系統的に欠ける場合（例: 軌道特徴つきモデルを配備したが `build_single_race_features` は軌道列を生成しない — 同関数のシグネチャは `layer1_t6_market_stage` のみで、`infer_layer1_t6_market_stage_from_feature_columns` は i2 系しか検出しない）、**全レースで劣化した予測が無警告で本番に流れる**。`compute_race_feature_missing_rate` による FEATURE_MISSING_SKIP ゲートは下流に存在するが、この充填自体は観測されない。
- **推奨修正**: missing_cols 発生時に warning（列名・件数）を必ず出し、欠損列比率が閾値（例: 5%）超なら `failure_code="feature_contract_mismatch"` で推論を失敗させる。軌道特徴列が feature_columns に含まれる場合はロード時点でエラーにする（realtime 未対応の明示）。
- **最小確認テスト**: feature_columns に存在しない列を 1 つ含むエンジンで `predict_race` 相当を呼び、warning 発火（および閾値超で失敗）を assert。

### PL-m1（Minor）TE アーティファクト欠如時に te\_\* が全て 0.0 で無警告続行

`inference_engine.py` 行 176–181（te ファイル無しでも `global_mean=0.0` 既定でロード成功）・行 495–506（`_apply_target_encoding` は te_maps 不在キーを global_mean で充填）。学習時 TE は勝率ベース（≈0.05–0.1 帯）であり、0.0 充填は系統的バイアス。ロード時に te ファイル欠如を warning し、`global_mean==0.0 かつ te_maps 空` をエラー化すべき。

### PL-m2（Minor）オッズ欠損馬の `9999.0` センチネルがペア系価格に間接混入しうる

`prediction_service.py` 行 4283–4287（odds 不明 → 9999.0）。単勝/複勝は `min_odds ≤ x ≤ max_odds` ゲート（行 1949–1965 相当）で排除されるが、ワイド/馬連系のペア近似は `min(o_i, o_j) × multiplier` で**相手側オッズだけで価格付け**されるため、9999 馬の正規化勝率（本物の確率）を持ったペアが市場情報ゼロのまま候補化しうる。センチネルではなく「オッズ欠損馬はペア生成から除外」を明示する方が安全。

### PL-m3（Minor）パイプライン fallback 候補の鮮度ゲートが見当たらない

`_resolve_primary_candidate_tickets_for_payload`（行 3328–3431）の fallback は `_build_pipeline_candidates`（predictions_meta.csv 由来）へ落ちるが、CSV の生成時刻・race_date 整合の鮮度検査は確認できなかった（行 2275 以降の冒頭部に該当ロジックなし — 深部未読のため**断定はしない**）。runtime 補正（odds_factor / slippage バケット）は適用されるが、古い run の予測確率が現在オッズと組み合わさるリスクの明示的ガードは fallback circuit（既定 **無効**: `_fallback_circuit_config` 行 973 `default=False`）のみ。fallback circuit の既定 ON 化、または fallback 時の予測鮮度チェック追加を推奨。

### PL-m4（Minor）`feature_columns.json` とモデル内部特徴名の不一致を warning で吸収しモデル側採用

`inference_engine.py` 行 189–199。安全側（モデル実体優先）の解決で方向は正しいが、アーティファクト整合性破れの検知が warning 止まり。デプロイ検証（`app:verify-*`）での fail 化を推奨。

### PL-m5（Minor）キャリブレーション適用失敗時に生確率へ無音降格

`inference_engine.py` 行 509–515（`_apply_calibration` 例外 → warning + raw 返却）。予測は続行され、EV ゲートには未校正確率が流れる。warning は出るが diagnostics（`RealtimeMlDiagnostics`）に載らないため、スナップショット監査から校正有無が判別できない。`calibration_applied: bool` を診断へ追加すべき。

### PL-n1（Nit）`_build_realtime_candidates` の上位 10 頭打ち切り

行 4302（`sorted_preds[:10]`）。多頭数レースで 11 番手以下が連系候補から構造的に消える。仕様か実装都合かが文書化されていない（optimization-design に該当記述を見つけられなかった — 未確認）。

### PL-n2（Nit）`min(p, 0.999)` 系の確率上限は isotonic（y_min=0.001, y_max=0.999, clip）で構造的に保証

`model.py` 行 1718・3212。明示クランプテストはないが範囲逸脱の経路は見当たらない。境界テスト追加は任意。

## C. レイヤー責務レビュー表

| レイヤー                                      | 入力                                                       | 出力                                                         | 責務                                            | 判定                     | 懸念                                                                                                 |
| --------------------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------ | ----------------------------------------------- | ------------------------ | ---------------------------------------------------------------------------------------------------- |
| Stage1（`inference_engine` / `model.py`）     | 競技情報特徴（保存済み feature_columns、TE 適用後）        | 校正済み勝率近接確率 (horse_number, pred_proba)              | 能力予測。オッズ不使用（pure 配備時）           | **PASS**                 | 欠損列 NaN 充填の無警告続行（PL-M3）、TE 欠如時 0.0（PL-m1）                                         |
| Meta live（`meta_inference_engine`）          | Stage1 確率 + t30 オッズ・人気・派生（市場可・設計どおり） | `pred_return` 回帰 → min-shift 非負スコア                    | 確率の処理・市場対峙の入口                      | **PASS with follow-ups** | 出力が確率でないのに下流が勝率扱い（PL-M1）。学習側 `popularity`（確定人気）混入は 03 レビュー DL-M1 |
| 確率→候補境界（`_build_realtime_candidates`） | (馬番, スコア) + 当該時点オッズ                            | runners（win_probability, odds）→ `_build_ticket_candidates` | 正規化と候補構成。EV 計算はここから先（戦略層） | **PASS with follow-ups** | 勝率と Meta スコアの混同（PL-M1）、9999 センチネル（PL-m2）、上位 10 頭打ち切り（PL-n1）             |
| Portfolio / Decision                          | 本フェーズ対象外                                           | —                                                            | —                                               | —（次フェーズ）          | `decision_score_threshold` は本番 0 維持の運用判断（system-design §4.4）— 戦略フェーズで配線確認     |

入出力契約の破綻は確認されなかった。Stage1 → Meta の受け渡しは `(horse_number, pred_proba)` のタプルリストで型一貫、Meta 失敗時は None で Stage1 維持（fail-safe 方向）である。

## D. 確率・キャリブレーションレビュー

- **[0,1] 範囲**: 構造的に保証。predict_proba ∈[0,1]、凸結合（tree blend は重み合計 1.0 を 1e-4 で検証 — inference_engine 行 270–277）、softmax、isotonic（y_min/y_max + clip — model.py 1718）、platt はロジスティック。範囲逸脱経路なし。明示テストは無い（§G）。
- **確率合計・券種前提**: レース内正規化（`p/Σp`）で周辺勝率 Σ=1 を構成し、複勝・連系は spec §9.3 の近似式（cap・multiplier・clip）で派生 — prediction_service 行 716–895 の fallback 系数群が PortfolioParams から供給され、バックテスト側と同一推定式の宣言（spec §9.3 冒頭）と整合する。ただし Meta 配置時は正規化の母体が確率でなくなる（PL-M1）。
- **train/valid/test 分離**: fit / calib は時系列分割（`_split_train_calib`、03 レビューで PASS 済み）。fold 評価用キャリブレータと**保存用**キャリブレータが別物で、rank blend 時のみ合成不一致（PL-M2）。小データ fallback（calib=fit）は 03 レビュー DL-m2。
- **保存・読込・適用順序**: 保存は最終 fold の model / calibrator / te_maps / feature_columns / ranking_aux / tree_ensemble / stack_meta 一式。読込は整合検証つき（ranker 列名完全一致必須・blend 重み合計検証・stack 依存モデル欠如で無効化 — いずれも fail-safe 方向で良）。適用順序は「TE → 主分類器（+stack/blend）→ rank blend → calibration」で、訓練時の test 予測経路（行 2553–2554 → `_apply_calibration`）と**rank blend 込みで一致**。不一致は保存キャリブレータの fit 入力のみ（PL-M2）。
- **fallback が静かに誤った予測を返すか**: 校正失敗→raw 降格（PL-m5）と TE 欠如→0.0（PL-m1）が「静かな劣化」の 2 経路。確率そのものを捏造する経路はない。

## E. 特徴量契約レビュー

- **学習/推論の列一致**: 推論は `stage1_feature_columns.json` を正とし、モデル内部特徴名と突合（不一致はモデル側採用 + warning — PL-m4）。補助 ranker は**完全一致必須**（列数一致では不十分、と docstring 明記 — 良）。`infer_layer1_t6_market_stage_from_feature_columns` により i2 拡張 stage を保存列から逆引きし realtime ビルドへ伝搬（feature_quality テストで検証あり）。
- **欠損・型・順序への安全失敗**: 型は `pd.to_numeric(errors="coerce")`（build_features 検証部・meta 推論 fill）で数値化。順序は `x = feat_df[engine.feature_columns]` の列選択で保証。**欠損列のみフェイルオープン**（PL-M3）。
- **banned guard の Stage1/Meta 適用**: Stage1 学習側は `layer1_pure=true` 経路で適用（03 レビューのとおり穴あり = DL-B1）。**推論側に guard は無い** — 保存列をそのまま信頼するため、ガード破りの列で学習されたモデルは推論でも素通りする。Meta は設計上市場可で guard 対象外だが、時点契約（t30）の機械検査が学習・推論とも無い（DL-M1 と同根）。推論ロード時に banned JSON と feature_columns を突合する軽量チェックの追加を推奨（pure 配備の運用前提を機械化できる）。

## F. fallback 安全性レビュー

| 失敗点                          | 挙動                                                                                                  | 買い目生成へ進むか                                                      | 判定                                                                                                                                                                |
| ------------------------------- | ----------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| モデル未配置/ロード失敗         | `engine_unavailable` + メッセージ（期待パス案内）                                                     | 進まない（realtime None → pipeline へ。両方空なら NO_BET/NO_CANDIDATE） | PASS                                                                                                                                                                |
| 特徴量生成失敗 / 空             | `feature_build_failed` / `empty_features`（detail_code 付き）                                         | 進まない                                                                | PASS                                                                                                                                                                |
| predict_proba 失敗              | `inference_failed`                                                                                    | 進まない                                                                | PASS                                                                                                                                                                |
| stack 依存モデル欠如            | 推論時も `engine_unavailable` で停止（行 433–447）                                                    | 進まない                                                                | PASS                                                                                                                                                                |
| 推論成功・確率合計 ≤0           | `prediction_sum_non_positive`                                                                         | 進まない                                                                | PASS                                                                                                                                                                |
| 候補 0 件（ゲート全落ち）       | `empty_ticket_candidates` + `[]` 返却 → NO_BET 系 reason                                              | 進まない                                                                | PASS                                                                                                                                                                |
| realtime↔pipeline 相互 fallback | `fallback_used=true` を記録、fallback circuit（窓 10/件 3/連続 2）で `FALLBACK_CIRCUIT_OPEN` → NO_BET | 進む（fallback 候補で）                                                 | **条件付き PASS** — circuit の既定が **無効**（env default False、prediction_service 行 973）。`.env.example` での既定値は要確認（未確認）。鮮度ゲート不在（PL-m3） |
| Meta 失敗                       | None → Stage1 維持 + warning                                                                          | 進む（Stage1 で）                                                       | PASS（設計どおり）                                                                                                                                                  |
| 校正適用失敗                    | raw 確率で続行                                                                                        | 進む                                                                    | **条件付き PASS**（PL-m5: 診断未記録）                                                                                                                              |

NO_BET 理由体系（`NoBetReasonCode` 27 値、models/prediction.py 行 34–61）に `NO_CANDIDATE`・`FEATURE_MISSING_SKIP`・`FALLBACK_CIRCUIT_OPEN`・`ODDS_UNAVAILABLE` が揃っており、失敗を黙って BET に変換する経路は確認されなかった。

## G. 不足テスト

1. **Stage1 リアルタイムエンジンの直接ユニットテストが存在しない**（`tests/unit/` に test_inference_engine.py 相当なし — services 配下にも無いことを確認）。最重要: ロード fallback 群（ranker 列不一致→無効化、blend 重み≠1→無効化、stack 依存欠如→無効化）、欠損列充填、校正適用、TE 適用の各分岐。
2. **確率範囲・確率合計のプロパティテスト**: blend/stack/rank/calibration を通した出力が [0,1]、正規化後 Σ=1。
3. **欠損特徴列・型不一致での安全失敗テスト**（PL-M3 修正とセット）。
4. **キャリブレーションのリーク防止テスト**: `_split_train_calib` の calib 日付 > fit 日付の直接 assert、および保存キャリブレータ fit 入力 = 推論時合成の一致テスト（PL-M2）。現状リーク防止は 03 レビューの inner-split テスト 2 本のみで calibration 固有のものが無い。
5. **Meta スコア意味論テスト**: `meta_scores_from_pred_return` の min-shift が確率でないことの明示（PL-M1 の設計判断を固定）。
6. **fallback circuit のシナリオテスト**: 既定 OFF の確認、連続 fallback → OPEN → NO_BET 遷移（`test_prediction_race_inference.py` にキャッシュ系はあるが circuit 遷移の直接テストは未確認）。
7. **9999 センチネルのペア系混入テスト**（PL-m2）。

## H. 反証コマンド

1. **PL-M1 の経路確認（即時）**:

```bash
rg -n "meta_adjusted|meta_scores_from_pred_return|win_probability = pred_proba" src/vanguard/services/prediction_service.py src/vanguard/analysis/meta_feature_derivation.py

```

1. **PL-M2 の不一致確認（即時）**:

```bash
rg -n "calib_for_save|ranking_calib_arr" src/vanguard/analysis/model.py
# calib_for_save ブロック (2755–2797) に ranking 項が無いこと、評価側 2602–2603 に有ることを目視

```

1. **PL-M3 無警告充填の確認（即時）**:

```bash
sed -n '420,430p' src/vanguard/services/inference_engine.py   # logger 呼び出しが無いこと

```

1. **fallback circuit 既定値（即時）**:

```bash
rg -n "_FALLBACK_CIRCUIT.*ENV_KEY|_fallback_circuit_config" src/vanguard/services/prediction_service.py
rg -n "FALLBACK_CIRCUIT" .env.example || echo ".env.example に未記載"

```

1. **既存テストの実行（即時・DB 不要分）**:

```bash
uv run pytest tests/unit/test_meta_inference_engine.py tests/unit/test_meta_feature_derivation.py tests/unit/services/test_prediction_race_inference.py tests/unit/services/test_feature_quality.py -q

```

1. **デプロイ実体の構成確認（任意・要 artifacts）**: `artifacts/models/` に `stage1_ranking_aux.json` / `meta_model.joblib` が存在するか（PL-M1 / PL-M2 の実害有無が確定する）:

```bash
ls artifacts/models/

```

1. **バッチ vs リアルタイム数値突合（任意・要DB + 要 artifacts）**:

```bash
uv run pytest -m integration tests/integration/test_batch_vs_realtime_regression.py -q

```

## I. 次フェーズで重点確認すべき点

1. **EV/ERI 計算の系統**（戦略フェーズ）: `_build_ticket_candidates` の ERI（= p × odds_adj）と spec §9.3 の `ev = p × o_adj − 1` の閾値整合、03 レビュー SP-M2（capped×alpha 系統との関係）の確定。Meta スコア由来の「p」が ERI に入る経路（PL-M1）の実害評価。
2. **runtime 補正（odds_factor / slippage バケット）の妥当性**: `_resolve_runtime_adjustments` の分前バケットが、学習時 t6 固定とどの程度乖離を吸収しているか（odds-time-pipeline-design の既知残差の定量）。
3. **`bet_type_calibrator`（券種別校正）の fit データと適用先**: `get_bet_type_calibrators` の中身は本フェーズ未読。確率近似（show/quinella 等）への校正がリーク無く fit されているか。
4. **pipeline fallback の鮮度**: `_build_pipeline_candidates` 深部の predictions_meta.csv 解決と race_date / run 鮮度検査の有無（PL-m3 の断定化）。
5. **fallback circuit の本番設定**: env 既定 OFF が運用上 ON にされているか（`.env` は ZIP 外・未確認）。circuit OPEN 時の UI 表示（FALLBACK_CIRCUIT_OPEN ラベル）の整合は frontend フェーズで。
6. **デプロイ検証タスク**: `app:verify-*` 系（pyproject）にエンジン整合チェック（PL-m4 の fail 化、banned JSON × feature_columns 突合）を組み込めるかの検討。

---

**未確認事項の明示**: `artifacts/models/` のデプロイ実体（ranking_aux / meta model / 軌道特徴つきモデルの有無）、`.env` の fallback circuit 設定、`_build_pipeline_candidates` 深部（2275–3327 行の全量）は未読・未確認。PL-M1 / PL-M2 / PL-M3 の実害有無はデプロイ構成に依存するため、artifacts を含むプロファイルでの追補を推奨する。
