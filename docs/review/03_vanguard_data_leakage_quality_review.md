# Data Leakage and Data Quality Review

対象: `8557b64`（profile=code）。`model.py`・`features.py`・`data_loader.py`・`layer1_pure_guard.py`・`build_meta_dataset.py`・`meta_model_runner.py`・`oof_odds_contract.py`・`odds_trajectory_features.py`・`layer1_t6_market_features.py`・`realtime_features.py`・`meta_live_features.py`・`settlement_refund.py`・関連テストを読解し、禁止 JSON との突合はローカル再現スクリプトで検証した（学習・バックテストは未実行）。DB 実体・`artifacts/` の学習成果物・`scripts/` は ZIP 外であり、依存する判断は「未確認・要DB」と明記する。

## A. 総合判定

**FAIL**

時点整合の設計（walk-forward 日付分割、fold 内 Target Encoding、t6 オッズ契約、決済オッズと購入判断オッズの分離）は水準が高い。しかし、(1) Layer1 純粋レーンの生命線である banned feature guard が、現行世代の市場列命名（`*_t6` 接尾辞・軌道特徴）を**素通しする**うえ、spec に存在しない `allowed_exact` 例外機構で市場列 2 本を既に許可しており、「禁止列は増やすのみ」の不変条件が実装側で破られている（DL-B1）。(2) 本番主レーンの Meta 学習特徴に**確定人気** `popularity` が混入しうる構成で、T-30 時点契約に違反する（DL-M1、要追加確認で Blocker 昇格可能性）。ガードが守るべきものを守れていない状態であるため、現状の pure レーン由来の評価・採用判定は「ガードにより純粋性が保証された」とは言えない。

## B. Blocker / Major / Minor / Nit

### DL-B1（Blocker）banned feature guard が現行世代の市場列を素通しし、spec 外の許可リストで純粋性を緩和している

- **該当**: `configs/layer1_pure/banned_feature_columns.json`（`allowed_exact` ブロック）、`src/vanguard/analysis/layer1_pure_guard.py` 行 23・38–40（`allowed_exact` 読込と先頭スキップ）、`src/vanguard/analysis/features.py` 行 445–457（`LAYER1_PURE_CODE_EXCLUDED_FEATURES` がレガシー名 9 個のみ）・行 620–627（市場 stage / 軌道列の追加は `layer1_pure` フィルタより前だが、フィルタ集合に `_t6` 系が無い）、`src/vanguard/analysis/layer1_t6_market_features.py` 行 57–71（`T6_NATIVE_MARKET_FEATURE_NAMES` 12 列）、`src/vanguard/analysis/odds_trajectory_features.py` 行 50–66（軌道 15 列）、`src/vanguard/analysis/profitability_runner.py` 行 245–250（`layer1_pure` と `layer1_t6_market_stage` の併用を禁止する validator が**ない**）
- **内容**（ローカル再現済み・§E コマンド 1）:
  - t6-native 市場列 12 本のうち guard が検出するのは `implied_prob_t6`（prefix）**1 本のみ**。`popularity_t6`・`odds_rank_ratio_t6`・`ability_vs_market_t6`・`log_odds_t6`・`t6_market_entropy` 等 11 本は **PASSES**。
  - 軌道 15 列のうち `implied_prob_delta_t2_t6` / `t5_t6` は **`allowed_exact` で明示許可**、残り 13 本（`log_odds_delta_*`・`rank_delta_*`・`odds_log_volatility_t2_t6` 等）は **PASSES**。
  - したがって `layer1_pure = true` + `include_odds_trajectory_t2_to_t6 = true`（または `layer1_t6_market_stage = "i2_2".."i2_4"` + `use_pre_race_odds_t6_for_layer1 = true`）の TOML は、市場由来列を最大 26 本含んだまま**エラーなく** guard を通過する。Pydantic validator はこの組み合わせを禁止していない。
  - さらに `allowed_exact` というスキーマ自体が正本未記載である。`layer1-decision-layer-spec.md` §5 の JSON スキーマは「`exact` / `prefixes`」のみを定義し、例外許可の存在・合議手続を規定していない。「禁止列は増やすのみ」（system-design §3.1.1）に対し、**許可を増やせる**機構が静かに追加された形である。
- **なぜ評価を壊すか**: t2〜t6 列は時点整合（t6=T-30 以前の観測のみ、`_valid_points_for_tau` 行 116–137 で確認）であり未来リークではない。しかし Layer1 純粋性は「時点」ではなく「市場情報の不使用」を保証する契約であり（layer1-spec §2「原則見ない」）、pure ラベルの run に市場列が混ざれば、(a) 純粋レーン同士の比較・U0 三模型比較・FPA001 の前提（pure=市場なし）が崩れ、(b)「市場を見ない能力予測」としての採用判定が無効化される。ガードを信じて TOML を量産する運用（参照テンプレ複製）では、命名規約のずれ 1 つで防壁が消える。
- **影響範囲**: `layer1_pure=true` を掲げる全 walk-forward / 比較 / 昇格判定。同梱の t6*native TOML 群（`profitability_t6_native_wf_eval*_*i2*_.toml`）は `layer1_pure` を設定しておらず、矛盾 run は現状未検出（§E コマンド 2 で確認済み）。防壁としては既に破られている。
- **推奨修正**: ① `prefixes` に `log_odds`・`rank_delta_`・`num_odds_`・`max_log_odds_`・`missing_snapshot_`・`t6_` 系を追加し、suffix 検査（例: `_t6`）を guard に追加する。② `allowed_exact` を spec §5 に正式定義し（合議 evidence 必須・許可列の時点契約明記）、許可の追加は禁止列の削除と同じ承認レベルとする。③ ModelConfig に「`layer1_pure=true` と `layer1_t6_market_stage != i2_0` / `include_odds_trajectory_t2_to_t6=true` の同時指定は明示 opt-in なしで不可」の validator を追加。
- **最小確認テスト**: `collect_layer1_pure_violations(T6_NATIVE_MARKET_FEATURE_NAMES + ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS, banned_path=リポジトリ既定JSON)` が `allowed_exact` 分を除く**全列**を検出することを assert する回帰テスト（実関数で再確認済み: 検出は 27 本中 1 本 `implied_prob_t6` のみ。allowed_exact の 2 本は許可として消化され violation にすら現れない）。

### DL-M1（Major・確認次第 Blocker）本番主レーン Meta の学習特徴に確定人気 `popularity` が混入しうる

- **該当**: `src/vanguard/analysis/build_meta_dataset.py` 行 196–205（`base_keep` に `popularity`）・行 575（output optional_cols に `popularity`）・行 511–517（確定人気を使う `loss_domain_odds5to10_pop4to6` 生成）、`src/vanguard/analysis/meta_model_runner.py` 行 224–239（特徴選択が**ブラックリスト方式**で `popularity` を除外していない）、`configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` 行 84（primary 週次の `drop_columns = []`）、`src/vanguard/analysis/data_loader.py` 行 52（`re.popularity` を `data_division='7'` 行から取得 = **確定人気**）
- **内容**: meta CSV の `popularity` は確定成績区分由来で、締切時点（≈発走時）に確定する値である。Meta の特徴時点契約は t30 スナップショット（`odds_t30`、odds-time-pipeline-design「Meta（オフライン）= snapshots.t6 固定」行 244–251）だが、確定人気は T-30 以後の票の動きを含む。meta_model_runner は数値列を全採用するため、primary 設定（drop_columns 空）では `popularity` がそのまま学習特徴になる。ライブ側（`meta_live_features.py` 行 40・61）は実行時点の人気を渡すため、学習（確定）と推論（実行時）の分布も不一致。
- **なぜ評価を壊すか**: T-30 判断に対する微小な未来情報（締切までのオッズ変動の写像）が Meta スコアへ漏れ、オフライン評価・採用ゲートの ROI を上振れさせる。`odds_confirmed` は明示除外しながら `popularity` を除外していない非対称が、ブラックリスト方式の脆さを示す。
- **影響範囲**: `--config` で optional 特徴を結合した meta CSV を使う全 Meta 学習（primary w13 系を含む可能性）。週次パイプライン実体（`scripts/run_weekly_pipeline.py`）は ZIP 外のため、**primary の実 CSV に popularity 列が載るかは未確認**（§E コマンド 4・要 artifacts）。
- **推奨修正**: `_build_feature_columns` の exclude に `popularity` を追加（または t30 人気 `pre_race_popularity_t6` へ置換）。`loss_domain_odds5to10_pop4to6` も t30 人気で再定義。恒久策はブラックリスト→ホワイトリスト転換。
- **最小確認テスト**: `popularity` 列入り DataFrame を `_build_feature_columns` に渡し、戻り値に含まれないことを assert（現状は含まれて fail するはず）。

### DL-M2（Major）レガシー確定オッズ学習レーンが warning のみで存続（fail-open）

- **該当**: `src/vanguard/analysis/profitability_runner.py` 行 235–241（`layer1_pure=false` + `include_odds=true` は structlog **warning のみ**）、`src/vanguard/analysis/data_loader.py` 行 51・69（`re.odds`、`data_division='7'` = 確定オッズ）、`src/vanguard/analysis/oof_odds_contract.py` 行 1–24（「レガシー `odds` 列は購入判断経路で使用禁止」= 同列が決済参照側であることの設計上の自認）
- **内容**: 確定オッズを特徴に含む学習が config 次第で今も実行可能で、エラーにならない。spec（02 レビュー SP-M5）も warning 容認を明記しており実装は spec どおりだが、「全学習経路で guard を通す」不変条件は満たさない。
- **なぜ評価を壊すか**: 確定オッズは最強の結果代理であり、このレーンの成績を pure レーンと比較・混在させた瞬間に評価が無効化する。防壁は `run.name` を混ぜない運用規約のみ。
- **推奨修正**: `include_odds=true` に `allow_legacy_odds_lane=true` の明示 opt-in を必須化し、run 名へ `LEGACY_ODDS` を強制付与。
- **最小確認テスト**: opt-in なし `include_odds=true` の ModelConfig ロードが ValueError になること（修正後）。

### DL-M3（Major）確定オッズ proxy 行の除外フィルタが旧形式 CSV に対して無音でフェイルオープン

- **該当**: `src/vanguard/analysis/meta_model_runner.py` 行 208–212（`odds_t30_source` 列が無ければ**無加工・ログなしで返す**）、`tests/unit/test_meta_model_odds_leak_filter.py`（`noop_without_column` がこの挙動を仕様として固定）
- **内容**: 旧形式（`odds_t30_source` 導入前）の meta CSV では、`odds_t30` に `predictions.odds`（確定オッズ）を代用した fallback 行が除外されずに学習母集団へ残る。新旧形式の混在がそのままリーク混在になる。build_meta_dataset 側の partial fallback ERROR 閾値（行 29）はあるが、runner 側の最終防壁が列の存在に依存する。
- **推奨修正**: 列欠如時は `strict_odds_source`（既定 true）で ValueError、旧 CSV は明示フラグでのみ通す。
- **最小確認テスト**: 列なし DataFrame で strict 時に例外、明示フラグ時のみ通過。

### DL-M4（Major）特徴量基盤（race_entry_stats）の PiT 正しさが外部 ETL への信頼に依存し、リポジトリ内で未検証

- **該当**: `src/vanguard/analysis/data_loader.py` 行 130–137（コメント「出走時点スナップショット = リーク防止済み」と宣言のみ）、`src/vanguard/db/jv_data_division.py` 行 1–6（「ETL 定義との突合を正本とする」）
- **内容**: 馬・騎手・調教師の通算/年次/コース別成績は `race_entry_stats` の JSONB をそのまま信頼している。JV-Data の SE 系は出走時点スナップショットであり設計意図は正しいが、取り込み側が再取り込みで最新値に上書きしていれば全期間統計リークになる。「同一馬の時系列で starts が単調非減少」等の整合監査・テストがリポジトリ内に無い。
- **なぜ評価を壊すか**: ここが崩れると Layer1 主特徴群すべてが結果由来になり、列名ベースの guard では検出不能。
- **影響範囲**: 全学習・全評価。**未確認・要DB**。
- **推奨修正**: PiT 監査スクリプト（馬ごと race_date 昇順で `horse_total_starts` 非減少・直前走比 +1 整合のサンプル検査）の追加と定例実行。
- **最小確認テスト**: §E コマンド 5（要DB）。

### DL-m1（Minor）Target Encoding が学習行自身のラベルを含む（LOO なし）

`features.py` 行 1087–1124: `compute_target_encoding(fit_raw, fit_raw, ...)` は自行ラベルを自行 TE 値に含める（smoothing=20 で緩和）。calib/test へは fit 統計のみ適用でリークなし（`model.py` 行 2275–2283、inner stack 行 488–489 も正しい）。学習側の軽微な楽観化のみ。leave-one-out 化は任意改善。

### DL-m2（Minor）キャリブレーション小データ fallback で calib=fit=full_train

`model.py` 行 2284–2290: fit 行 <100 のとき `fit_df = full_train_df; calib_df = full_train_df`。test への直接リークではないが校正の楽観バイアス源。fallback 発動を fold メタデータへ記録し監査可能にすべき。

### DL-m3（Minor）学習行フィルタ `re.odds > 0`（data_loader 行 69）

単勝オッズ未存在行の除外は市場の存在に条件付くサンプル選択であり、「市場を見ない」原則と微妙に緊張する。推論時もオッズは存在するため train/serve 差は小さい。除外条件の正本表（02 レビュー F-6）へ明記すべき。

### DL-m4（Minor）realtime 補完デフォルトとバッチ COALESCE の同期テストなし

`realtime_features.py` 行 128–160 の defaults 辞書（`horse_race_count: 1` 等）とバッチ SQL の COALESCE 既定（多くは 0）の対応関係を固定するテストが無い。ズレた場合は学習/推論不一致として現れる。

### DL-n1（Nit）`_bf_stage_flags_targets_validate` が `post_final_position` 列の存在を前提

`features.py` 行 997。推論経路では `_supplement_missing_columns` での供給に依存する構造。防御的に欠損許容化を推奨。

### DL-n2（Nit）win 払戻 dedup `keep="first"` と place 合算の方針非対称

`data_loader.py` 行 2107–2108（win: 先頭採用）vs 行 2133–2134（place: 合算）。実害は薄いが方針コメントの統一を推奨。

## C. データリーク監査表

| 経路                         | 確認内容                               | 判定                                  | 根拠                                                                                                                                                                                                                     | 懸念                                                                                                                                                                                                  |
| ---------------------------- | -------------------------------------- | ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Layer1 学習列（pure レーン） | 市場・確定・払戻・人気・結果由来の混入 | **条件付き PASS**                     | `get_feature_columns(layer1_pure=True)` がレガシー市場 9 列を除外（features.py 445–457・627）。guard は `all_feature_cols`（TE 込み）へ適用（model.py 1795・2929 = layer1-spec §4.2 どおり）                             | **ガード自体に穴**（DL-B1）。`allowed_exact` で市場列 2 本が pure 適格化済み                                                                                                                          |
| banned guard の全経路網羅    | 全学習経路で呼ばれるか                 | **FAIL**                              | 呼出は `layer1_pure=true` 経路のみ（model.py + phase_t 系 9 ファイル）。レガシー `include_odds=true` は warning（profitability_runner 235–241）。Meta/Decision は対象外（Meta は市場可の設計だが時点契約の機械検査なし） | DL-M1・DL-M2                                                                                                                                                                                          |
| OOF / walk-forward 分割      | 未来情報・同一レース混入               | **PASS**                              | 外側 fold は `race_date` 累積分割（model.py 2230–2262: train=過去日付、test=次の fold_size_days 日）。レースは日付単位で同一側。inner stack も日付チャンク walk-forward（418–435、先頭 val 除外）                        | embargo なし（競馬では概ね妥当）。外側 fold の回帰テストなし                                                                                                                                          |
| キャリブレーション分割       | train/valid/test 混同                  | **PASS（fallback 例外）**             | `_split_train_calib` は学習末尾日付を calib に時系列分割（400–415）。TE は fit 統計のみを calib/test に適用（2275–2283）                                                                                                 | 小データ fallback（DL-m2）                                                                                                                                                                            |
| Target Encoding              | fold 外統計                            | **PASS**                              | fold 内 train 統計のみ（488–489・1380–1381）                                                                                                                                                                             | 自己エンコード（DL-m1）                                                                                                                                                                               |
| 欠損補完・スケーリング       | 全期間統計                             | **PASS**                              | `_impute_missing_as_train_mean(x, train_ref)`（565・1415–1416・1560–1561）は train 参照のみ                                                                                                                              | —                                                                                                                                                                                                     |
| バッチ vs リアルタイム特徴   | 生成順序・型・欠損の一致               | **条件付き PASS**                     | 同一 `build_features` 共用（realtime_features.py 14）。推論は保存済み `stage1_feature_columns.json` に整列、列名不一致で補助 ranker 無効化（inference_engine 107–114・191）                                              | 突合は integration 1 本のみで DB/artifacts 必須・skip され易い（HARD 許容差 0.30 は粗い）。realtime の data_division 優先が '7' 先頭（race_repository 100–110）— 事後再予測では確定区分の行集合になる |
| 結果確定後情報の推論時混入   | post\_\* / 払戻 / 確定オッズ           | **PASS（Stage1）/ FAIL 疑い（Meta）** | Stage1 白リストに post\_\* なし。`win_payout`/`place_payout` はターゲット・決済専用。oof_odds_contract が購入判断=pre_race_odds_t6 / 決済=settlement_odds を分離                                                         | Meta の確定人気（DL-M1）。Meta live の odds が「名前のみ t30」= 実行時 τ オッズ（odds-time-pipeline-design 行 245 に**文書化済みの既知残差**）                                                        |
| Decision 層                  | post-race 列の入力混入                 | **PASS**                              | `DecisionInputContract.assert_legal_input` が POST_RACE を ValueError で拒否（layer1-spec §3.1）                                                                                                                         | —                                                                                                                                                                                                     |
| 軌道特徴の時点整合           | t6 より後の観測混入                    | **PASS**                              | `_valid_points_for_tau` が `minutes_before < tau` を除外（odds_trajectory_features.py 116–137）。冒頭に T-30 契約明記                                                                                                    | 列名が guard を素通り（DL-B1 に包含）                                                                                                                                                                 |

## D. データ品質監査表

| 項目                          | 判定           | 根拠                                                                                                                                                                                 | 懸念                                                                                                                                                                                                   | 追加テスト                                                       |
| ----------------------------- | -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------- |
| 欠損値の偏り                  | 条件付き PASS  | 観測可否フラグ `has_prev_scalar_features` / `has_expanded_condition_stats`（features.py 986–994）で欠損を特徴化。COALESCE→0 は「データなし」と「成績 0」を混同するがフラグで部分補償 | 券種・場・距離別の欠損率監査は artifacts 側（ZIP 外）。オッズスナップ DB 格納開始日（odds_trajectory_features.py 行 32）以前のレースは軌道特徴が系統的欠損 → `missing_snapshot_count_t2_t6` で明示済み | 期間×場別 null_rate 集計（任意・要DB）                           |
| 除外レース条件                | PASS           | `data_division='7'`・`is_cancelled=false`・`exception_cd='0'`・`odds>0`（data_loader 66–69）。race_type SKIP は hard filter→NO_BET（layer1-spec §5A）                                | `odds>0` の選択効果（DL-m3）。除外集合の一覧正本なし（02 レビュー F-6）                                                                                                                                | —                                                                |
| オッズ・払戻・人気の扱い      | 条件付き PASS  | 購入判断=t6 / 決済=確定の分離（oof_odds_contract）。win/place 払戻は実額結合（data_loader 2100–2149）                                                                                | Meta 確定人気（DL-M1）。レガシー odds レーン（DL-M2）                                                                                                                                                  | DL-M1 単体テスト                                                 |
| 取消・除外・返還・同着        | 条件付き PASS  | 返還・取消は `settlement_refund.py`（stake 返還・profit=0 分離記録、race_cancelled/full_refund 分岐 86–94）。同着: win は馬別行結合、place は同馬重複合算（2107・2133）              | **同着専用テストなし**（`同着` のヒットはコメント 2 件のみ）。枠順変更・発走除外の仕様未定義（02 レビュー F-2）                                                                                        | 同着 2 頭 1 着の合成 race_df で target_win 2 行・払戻整合 assert |
| JV-Link 由来 ↔ DB 値          | 未確認（要DB） | `jv_data_division.py` が突合を ETL 側へ委譲                                                                                                                                          | DL-M4（PiT 上書きリスク）                                                                                                                                                                              | §E コマンド 5                                                    |
| race_id / horse_number 一意性 | 条件付き PASS  | 結合後の行数変化 warning + dedup（data_loader 2121–2127 ほか）、meta extra は drop_duplicates（build_meta_dataset 214）                                                              | 重複の**発生検知が warning 止まり**                                                                                                                                                                    | 重複検知の strict（ERROR）モード                                 |
| 新旧データ形式の混在          | FAIL 寄り      | `odds_t30_source` 列の有無で挙動分岐（DL-M3）。partial fallback ERROR 閾値は build 側のみ（行 29）                                                                                   | runner 側フェイルオープン                                                                                                                                                                              | DL-M3 strict テスト                                              |
| 学習/推論の型・順序一致       | 条件付き PASS  | Meta 推論は保存列順 json + fill_values json 適用（meta_inference_engine 121–126）                                                                                                    | Stage1 realtime defaults とバッチ COALESCE の同期テストなし（DL-m4）                                                                                                                                   | defaults↔COALESCE 対照表テスト                                   |

### テスト充足性（確認事項 4 への回答）

- **ガードのテスト**: `test_layer1_pure_guard.py` は exact/prefix/allowed 読込・違反検出・JSON↔コード集合整合を検査し良質。ただし **`_t6` 接尾辞・軌道列が検出されないことを検出するテストが無い**（DL-B1 の盲点をテストも共有）。
- **禁止特徴混入で確実に失敗するテスト**: `test_assert_pure_raises` あり。ただし合成名のみで、実在の現行市場列名での網羅 assert がない。
- **時系列分割テスト**: inner split 前後関係の 2 本のみ（`test_model_oof_inner_splits.py`）。**外側 fold の直接テストなし**。
- **取消・返還・同着・形式混在**: 取消/返還は `test_single_race_backtest_settlement.py`（race_cancelled 含む）で充足。**同着なし**。形式混在は `noop_without_column` が fail-open を仕様として固定しており、防御テストとしては逆向き。

## E. 反証コマンド

1. **DL-B1 再現（即時・DB 不要）**:

```bash
uv run python - <<'EOF'
from pathlib import Path
from vanguard.analysis.layer1_pure_guard import collect_layer1_pure_violations
from vanguard.analysis.layer1_t6_market_features import T6_NATIVE_MARKET_FEATURE_NAMES
from vanguard.analysis.odds_trajectory_features import ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS
cols = list(T6_NATIVE_MARKET_FEATURE_NAMES) + list(ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS)
bad = collect_layer1_pure_violations(cols, banned_path=Path("configs/layer1_pure/banned_feature_columns.json"))
print(f"{len(bad)}/{len(cols)} detected:", bad)  # 実測: detected=1/27 (implied_prob_t6 のみ) → 穴の実証
EOF
```

2. **pure×市場フラグ併用 config の検知（即時）**:

```bash
rg -l "layer1_pure\s*=\s*true" configs/backtest | xargs rg -l "include_odds_trajectory_t2_to_t6\s*=\s*true|layer1_t6_market_stage\s*=\s*\"i2_[1-4]\"" || echo "併用なし(現状)"
```

3. **DL-M1 静的確認（即時）**:

```bash
rg -n "popularity" src/vanguard/analysis/meta_model_runner.py   # exclude 集合に無いこと
rg -n -A12 "drop_columns" configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml
```

4. **DL-M1 動的確認（任意・要 artifacts）**: 週次 primary の meta CSV ヘッダ確認:

```bash
head -1 <meta_dataset_csv> | tr ',' '\n' | rg -x "popularity"
```

5. **DL-M4 PiT 監査（任意・要DB・読み取りのみ）**: 同一 `horse_cd` を `race_date` 昇順で並べ、`horse_total_starts` が非減少かつ直前走比 +1 以内であることをサンプル 1,000 頭で検査する SQL を新規作成して実行する。

6. **DL-M3 現挙動の確認（即時）**:

```bash
uv run pytest tests/unit/test_meta_model_odds_leak_filter.py -q
```

7. **分割・ガードの既存回帰（即時）**:

```bash
uv run pytest tests/unit/test_model_oof_inner_splits.py tests/unit/test_layer1_pure_guard.py -q
```

8. **バッチ vs リアルタイム突合（任意・要DB + 要 artifacts）**:

```bash
uv run pytest -m integration tests/integration/test_batch_vs_realtime_regression.py -q
```

## F. 次フェーズで重点確認すべき点

1. **DL-B1 の波及**: U0 三模型比較・FPA001・phase_t_u 昇格系が「pure」の定義をどう参照しているか。`phase_t_u0_three_model_full_comparison.py` 行 437 の guard 呼出は banned JSON の穴をそのまま継承する。
2. **DL-M1 の実害測定**: 週次 primary の Meta 特徴重要度に `popularity` が現れるか（要 artifacts）。現れる場合は除外再学習との ROI 差分（=リーク寄与）を ablation で確定。
3. **guard 強化の回帰固定**: §B の最小テスト群（suffix 検査・現行市場列の全量検出・strict odds_source・popularity 除外）を tests/unit に追加し、CI strategy-gate-check へ組み込む。
4. **race_entry_stats PiT 監査の定例化**（DL-M4・要DB）。
5. **同着・枠順変更の仕様確定と精算テスト追加**: 02 レビュー F-1/F-2 と連動。`portfolio_simulator._settle_tickets`（行 1330）の枠連・複勝同着分岐を戦略フェーズで精読。
6. **realtime data_division 優先 '7' の再予測経路**: 事後リプレイ（dev 検証・auto_predict リトライ）が確定区分の行集合で特徴を作る場合の、本番予測スナップショットとの差分管理。

---

**未確認事項の明示**: 週次パイプライン実体（`scripts/`）、学習成果物（`artifacts/models/`・meta CSV・predictions.csv）、DB 実データは ZIP 外。DL-M1 の Blocker 昇格判定・DL-M4 の実証・integration 突合は要DB / 要artifacts である。
