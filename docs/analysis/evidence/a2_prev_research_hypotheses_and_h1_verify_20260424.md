# A2 前走ライン: 研究仮説と H1 検証（2026-04-24）

正本・週次は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) **§8.5** のとおり変更しない。本書は **§8.5 外の研究**として、仮説の明示と **H1 の再現検証**（CSV 突合）を正本とする。

## 1. 仮説一覧

| ID      | 仮説                                                                                                                                                                                                                                                                                                                                                                 | 含意                                                                                                                                                                                                             |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **H1**  | **同一キー・同一日窓**において、c02 **正本メタ CSV** を Layer1 partial t6 キーへ inner join した行は、c02 **Stage1 `predictions`** から `build_meta_dataset`（同一確定オッズ・partial t6）で生成した行と **数値列を含め同一**である。                                                                                                                                | §7.10 の `v1_w13` メタ指標と §7.11 の指標が一致した理由は **入力メタ行の恒等**であり、推論上の偶然ではない。                                                                                                     |
| **H2**  | 前走ロードは ON のまま学習から **`prev_position` / `prev_last_3f` / `prev_speed_nishida` のみ除外**（`interval_days` のみ残す）と、**3 列ブロック併用**のスモーク相比べて **logloss は悪化しやすい**。                                                                                                                                                               | `interval_days` 単体では **3 列ブロックの情報量を代替できない**（[`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 実測: 0.2348 → 0.2369）。                       |
| **H3**  | **`include_prev_k_pilot=true`**（`prev1_position`〜等のブロック）は、同一スモーク窓で **3 列ブロックのみ**より logloss を **わずかに改善しうる**が、**採用ゲート（`decision`）は依然 FAIL**である。                                                                                                                                                                  | パイロットは **別経路の信号**を足すが、§8.5 の再検討トリガー（`decision` 合格）には届かない（実測: 0.2348 → 0.2339・いずれも FAIL）。                                                                            |
| **H4**  | **メタ第2段**では、**同一 `v1_w13`・同一 80517 行**でも **PR-AUC と MAE の優劣が Layer1 メタ列と c02 列で逆転しうる**（短窓 12381 では PR-AUC が Layer1 優位、80517 窓では c02 側 PR-AUC がやや高い）。                                                                                                                                                              | メタ指標は **窓・列セット・閾値格子**に敏感であり、Stage1 の logloss 改善を **メタ単体で代理しない**（[`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) §7.9〜§7.10）。 |
| **H5**  | `include_prev_scalar_block=false`（`interval_days` のみ）のとき、**`has_prev_scalar_features` をホワイトリストから外す**と、前走スカラー非学習とフラグの **意味的不整合が解消**され **mean logloss（校正後）が改善する**。                                                                                                                                           | 整合性より **フラグが代理信号**として効いている可能性（改善しなければ現状維持が合理的）。                                                                                                                        |
| **H6**  | §8.1 と同一スモーク窓で **`seed=43`** に変えても、校正 logloss は **prev_k が最小・3 列ブロックが中間・interval のみが最大**（低いほど良い）という順序が **反転しない**。                                                                                                                                                                                            | §8.1 の解釈が **単一シード 42 の偶然**ではないことの一次根拠。                                                                                                                                                   |
| **H7**  | 上記と同一窓で **`seed=41`** に変えても、同じ **prev_k 最小・interval 最大**の順序が **反転しない**。                                                                                                                                                                                                                                                                | H6 を **別乱数源**で裏付けし、シード感度の主張を厚くする。                                                                                                                                                       |
| **H8**  | 前走ロード ON・**`include_prev_scalar_block=true`** のまま **`include_interval_days=false`**（`prev_position` 等3列のみ）にすると、§8.1 対照と同一スモーク窓で **mean_logloss_calibrated は改善するか非劣**である。                                                                                                                                                  | `interval_days` が **3 列と冗長でない**なら外しても悪化しないはず、と対偶的に読める。                                                                                                                            |
| **H9**  | 前走ロード ON・3 列＋`interval_days` を学習に載せた対照と比べ、**`prev_speed_nishida` のみ**ホワイトリストから外しても **mean_logloss_calibrated は改善するか非劣**である。                                                                                                                                                                                          | 当該列が **`prev_position` / `prev_last_3f` / `interval_days` と冗長**なら除外しても悪化しないはず、と対偶的に読める。                                                                                           |
| **H10** | 同上の対照と比べ、**`prev_position` のみ**ホワイトリストから外しても **mean_logloss_calibrated は改善するか非劣**である。                                                                                                                                                                                                                                            | 着順・枠順相当の信号が **他列で代替**できるなら除外しても悪化しないはず、と対偶的に読める。                                                                                                                      |
| **H11** | 同上の対照と比べ、**`prev_last_3f` のみ**ホワイトリストから外しても **mean_logloss_calibrated は改善するか非劣**である。                                                                                                                                                                                                                                             | 上がり3F が **他列で代替**できるなら除外しても悪化しないはず、と対偶的に読める。                                                                                                                                 |
| **H12** | §8.1 対照（前走3列＋`interval_days`・`include_burden=true`）と同一スモーク窓で、**`include_burden=false`**（`burden_ratio`・`weight_change_rate` をホワイトリストから除外）とすると、**mean_logloss_calibrated は対照より悪化する**。                                                                                                                                | 負荷2列は **前走スカラーと冗長ではなく**、このスパインでは **追加の予測情報**を担う読み（悪化しなければ冗長・害の疑いが残る）。                                                                                  |
| **H13** | §8.1 対照と同一スモーク窓・前走・負荷は対照のまま **`tier2=false`**（`get_feature_columns(..., tier2=False)`）とすると、**mean_logloss_calibrated は対照より悪化する**。                                                                                                                                                                                             | Tier2 ブロック（脚質/トレンド/クラス/フィールド/コース系）は **基底＋前走と冗長ではなく**、このスパインでは **追加の予測情報**を担う読み。                                                                       |
| **H14** | §8.1 対照と同一スモーク窓で、他は母艦のまま **`include_cross=true`**（`_CROSS_COLS` をホワイトリストに追加）とすると、**mean_logloss_calibrated は対照より改善するか非劣**である。                                                                                                                                                                                   | 条件適性×枠順クロスが **相互作用信号**を足すなら logloss が良化する読み（悪化すればこの窓では寄与が限定的またはノイズ）。                                                                                        |
| **H15** | §8.1 対照と同一スモーク窓で、他は母艦のまま **`include_sire_stats=true`**（`_SIRE_STATS_COLS` をホワイトリストに追加、血統ロードは母艦と同型）とすると、**mean_logloss_calibrated は対照より改善するか非劣**である。                                                                                                                                                 | 種牡馬 PiT 産駒成績が **追加の識別情報**を与えるなら logloss が良化する読み。                                                                                                                                    |
| **H16** | §8.1 対照と同一スモーク窓で、他は母艦のまま **`include_synthetic=true`**（`_SYNTHETIC_COLS` を列プールに追加; `market_consensus` / `odds_deviation` は **Layer1 純粋＋禁止 JSON** により学習ホワイトリストから **除外**されうる）とすると、**mean_logloss_calibrated は対照より改善するか非劣**である。                                                              | 実効は **`weather_ord` / `running_style_ord` / `weight_per_distance` 等**の残存合成列（同ブロック内の市場系2列は禁止）が **追加信号**を与えるなら logloss が良化する読み。                                       |
| **H17** | §8.1 対照と同一スモーク窓で、**DM/TM マイニング予測**を DataFrame に結合し（`[run].include_mining_predictions=true`）、**`[model].include_mining=true`**（`_MINING_COLS`）とすると、**mean_logloss_calibrated は対照より改善するか非劣**である。                                                                                                                     | データ結合と学習列は **1 本の ablation として**扱う（`include_mining` 単独では列が来ない）。                                                                                                                     |
| **H18** | §8.1 対照と同一スモーク窓で、拡張統計ロードは母艦と同型のまま **`[model].include_expanded=true`**（`_EXPANDED_STATS_COLS` を学習ホワイトリストに追加）とすると、**mean_logloss_calibrated は対照より改善するか非劣**である。                                                                                                                                         | `get_feature_columns` の `expanded` は歴史的に二番煎じの可能性（`features.py` コメント）— 数値で確認する。                                                                                                       |
| **H19** | **`include_prev_scalar_block=false`（学習は `interval_days` のみ）かつ `include_prev_k_pilot=true`** のとき、§8.1 **行1（interval のみ・パイロット無し）**より **mean_logloss_calibrated は改善する**が、**行2（3列＋パイロット）**よりは **悪化または同水準**である。                                                                                               | 3 列スカラーなしでも **prev1〜5 位置パイロット**が **interval 単体の欠損をどこまで埋めるか**を切り出す（H2/H3 と整合するかを見る）。                                                                             |
| **H20** | §8.1 対照と同一スモーク窓で、他は母艦のまま **`ranking_aux_mode=blend`** かつ **`ranking_aux_weight=0.15`**（LambdaRank 補助を LGBM 出力にブレンド）とすると、**mean_logloss_calibrated は対照より改善するか非劣**である。                                                                                                                                           | 補助ランカーが **校正前後の確率に追加信号**を与えるかを、前走 ON・単一 LGBM のまま切り出す。                                                                                                                     |
| **H21** | §8.1 対照と同一スモーク窓で、他は H20 と同型のまま **`ranking_aux_weight=0.10`**（H20 は 0.15）に下げたとき、**mean_logloss_calibrated は対照より改善するか非劣**であり、**H20 と同程度の改善**を維持しうる。                                                                                                                                                        | 補助ブレンド強度の **感度**を切り出し、**weight を下げた場合の logloss と ROI ゲート**の挙動を見る。                                                                                                             |
| **H22** | §8.1 対照と同一スモーク窓で、他は H20 と同型のまま **`ranking_aux_weight=0.20`**（H20 は 0.15）に上げたとき、**mean_logloss_calibrated は H20 より改善するか非劣**であり、**対照・行2よりも良化**しうる。                                                                                                                                                            | 補助ブレンドを **強める**方向の感度（logloss と ROI のトレードオフ）を切り出す。                                                                                                                                 |
| **H23** | §8.1 対照と同一スモーク窓で、他は H20 と同型のまま **`ranking_aux_weight=0.05`**（H21 は 0.10）にさらに下げたとき、**mean_logloss_calibrated は対照より改善するか非劣**である。                                                                                                                                                                                      | **最弱側**の blend 感度（H21 より補助寄与が小さいときの logloss・ROI）を切り出す。                                                                                                                               |
| **H24** | §8.1 対照と同一スモーク窓で、他は H20 と同型のまま **`ranking_aux_weight=0.175`**（H20=0.15 と H22=0.20 の中間）とすると、**mean_logloss_calibrated は H20〜H22 の間に収まる**一方、**ROI は weight と単調に連動しない**可能性を切り出す。                                                                                                                           | H20〜H22 の間の **補間点**（logloss と執行プロキシの形状）を固定する。                                                                                                                                           |
| **H25** | §8.1 対照と同一スモーク窓で、他は H20 と同型のまま **`ranking_aux_weight=0.125`**（H21=0.10 と H20=0.15 の中間）とすると、**mean_logloss_calibrated は H21 と H20 の間に収まる**。                                                                                                                                                                                   | **0.10〜0.15** の weight グリッドの **補間点**を固定する。                                                                                                                                                       |
| **H26** | §8.1 対照と同一スモーク窓で、他は H20 と同型のまま **`ranking_aux_weight=0.1375`**（H25=0.125 と H20=0.15 の中点）とすると、**mean_logloss_calibrated は H25 と H20 の間に収まる**（同一窓では weight 増に伴う校正 logloss の低下傾向の **細かい補間**を切り出す）。                                                                                                 | H25〜H20 の **中点 weight** で logloss が線形補間の内側に入るかを確認する。                                                                                                                                      |
| **H27** | §8.1 対照と同一スモーク窓で、**H20 と同型**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`）のまま **`roi_proxy_weight_mode=linear`**（対照 H20 は `none`）にすると、**mean_logloss_calibrated は H20 より悪化する**か、または logloss 目的との **トレードオフ**が現れる。                                                                                     | 学習 `sample_weight` に ROI プロキシを載せる **`linear`** モードが、純粋 logloss 比較に与える影響を **ranking_aux 固定**で切り出す。                                                                             |
| **H28** | §8.1 対照と同一スモーク窓で、**H20 と同型**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`）のまま **`roi_proxy_weight_mode=sqrt`**（対照 H20 は `none`・**H27 は `linear`**）にすると、**mean_logloss_calibrated は H20 より悪化する**が、**H27 よりは緩和**されうる。                                                                                        | ROI プロキシ重みの **`sqrt`** が **`linear`** と比べて logloss 目的への負荷をどう変えるかを **ranking_aux 固定**で切り出す。                                                                                     |
| **H29** | §8.1 対照と同一スモーク窓で、**H20 と同型**（特徴・`ranking_aux`・`roi_proxy_weight_mode=none`）のまま **`calibration_method=platt`**（H20 は **`isotonic`**）にすると、**mean_logloss_calibrated は H20 と比べて改善・非劣・悪化のいずれか**が観測される。                                                                                                          | **Platt** と **isotonic** の校正差が、**同一特徴・同一補助ランカー**の窓で **校正 logloss** に与える影響を切り出す。                                                                                             |
| **H30** | §8.1 対照と同一スモーク窓で、**H20 と同型**のまま **`calibration_method=none`**（H20 は **`isotonic`**）にすると、WF 集約の **`mean_logloss_calibrated` は `mean_logloss_raw` と一致**し、**素の葉確率 logloss** と **H20 の isotonic 後**の指標は **定義が揃わない**。                                                                                              | **校正オフ**が **素の logloss** と **執行プロキシ（ROI）** に与える影響を **ranking_aux 固定**で切り出す。                                                                                                       |
| **H31** | §8.1 対照と同一スモーク窓で、**H20 と同型**（特徴・`ranking_aux`・`calibration_method=isotonic`）のまま **`ensemble=true`**（既定: LGBM+CatBoost 等比ブレンド）にすると、**mean_logloss_calibrated** および **ROI プロキシ**が **H20（単一 LGBM）**と比べて **改善・非劣・悪化のいずれか**が観測される。                                                             | **GBDT アンサンブル**が **補助ランカー・校正は H20 と同条件**のまま **logloss / 執行ゲート**に与える影響を切り出す。                                                                                             |
| **H32** | §8.1 対照と同一スモーク窓で、**H31 と同型**（`ensemble=true`）のまま **`ensemble_lgbm_weight=0.75`**（H31 は **0.5** 既定）にすると、**mean_logloss_calibrated** および **ROI プロキシ**が **H31 と比べて**どう変わるかが観測される。                                                                                                                                | **LGBM/副系（CatBoost）ブレンド比**の感度（P4-1: LGBM 重みは副系以上、**0.25 は設定拒否**）。                                                                                                                    |
| **H33** | §8.1 対照と **H32 と同一**の `[period]`（フル帯 TOML）で、**H32 と同型**のまま **`ensemble_lgbm_weight=0.85`**（H32=0.75・H31=0.5）にすると、**mean_logloss_calibrated** および **ROI プロキシ**が **H32 と比べて**どう変わるかが観測される。                                                                                                                        | LGBM 更に寄り（**0.15 CatBoost 側**）の感度。H32 の 0.75 が H31 より悪化した**反転**が起きるかの確認。                                                                                                           |
| **H34** | §8.1 対照と **H33 と同一**の `[period]`（フル帯 TOML）で、**H33 と同型**のまま **`calibration_method=none`**（H33 は `isotonic`）にすると、**mean_logloss_calibrated** と **ROI プロキシ**が H33 と比べてどう変わるかが観測される。                                                                                                                                  | `ensemble=true` + `ranking_aux=blend` + `lgbm_weight=0.85` を固定し、**校正 ON/OFF**だけの差を切り出す。                                                                                                         |
| **H35** | §8.1 対照と **H34 と同一**の `[period]`（フル帯 TOML）で、**H34 と同型**のまま **`ensemble_include_xgboost=true`**（H34 は LGBM+CatBoost のみ）にすると、**mean_logloss_calibrated** と **ROI プロキシ**が H34 と比べてどう変わるかが観測される。                                                                                                                    | **P4-1 三脚**（XGBoost 追加）が、**校正なし・LGBM 0.85 固定**の窓で **logloss / 執行ゲート**に与える影響を切り出す。                                                                                             |
| **H36** | **H35 と同一**の `[period]`・`ensemble`・`ensemble_include_xgboost`・`calibration_method=none`・`ensemble_lgbm_weight=0.85` のまま **`ranking_aux_mode=none`**（H35 は `blend`・0.15）にすると、**mean_logloss_calibrated** と **ROI プロキシ**が H35 と比べてどう変わるかが観測される。                                                                             | **補助 LambdaRank ブレンド**と **GBDT 三脚**の効果を分離し、**三脚＋LGBM/Cat 比のみ**（補助ランカー無し）の挙動を切り出す。                                                                                      |
| **H37** | **H35 と同一**の三脚・`calibration_method=none`・`ensemble_lgbm_weight=0.85` のまま **`ranking_aux_mode=blend`** かつ **`ranking_aux_weight=0.10`**（H35 は **0.15**。H21 は **`ensemble=false`**）にすると、**mean_logloss_calibrated** と **ROI プロキシ**が H35 と比べてどう変わるかが観測される。                                                                | **補助ランカー blend 強度**を三脚系で切り出す（H21 の **0.10** は単一 LGBM 母艦のため**別軸**）。                                                                                                                |
| **H38** | **H35 と同一**の三脚・`calibration_method=none`・`ensemble_lgbm_weight=0.85` のまま **`ranking_aux_mode=blend`** かつ **`ranking_aux_weight=0.125`**（H35 は **0.15**・**H37** は **0.10**。**H25** と同値だが **`ensemble=false`** の単一 LGBM 母体とは別軸）にすると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                  | **H37〜H35 の補間 weight** で三脚系の **blend 感度帯**を埋める。                                                                                                                                                 |
| **H39** | **H35 と同一**の三脚・`calibration_method=none`・`ensemble_lgbm_weight=0.85` のまま **`ranking_aux_mode=blend`** かつ **`ranking_aux_weight=0.1375`**（**H38**（**0.125**）と **H35**（**0.15**）の**中点**。**H26** と同値だが **`ensemble=false`** の単一 LGBM 母体とは別軸）にすると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。 | **H38〜H35 の中点 weight** で三脚系の **blend 感度帯**をさらに埋める。                                                                                                                                           |
| **H40** | **H35 と同一**の三脚・`calibration_method=none`・`ensemble_lgbm_weight=0.85` のまま **`ranking_aux_mode=blend`** かつ **`ranking_aux_weight=0.1125`**（**H37**（**0.10**）と **H38**（**0.125**）の**算術中点**）にすると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                               | **H37〜H38 の補間**で三脚系の **blend 感度格子**の隙間を埋める。                                                                                                                                                 |
| **H41** | **H35 と同一**の三脚・`calibration_method=none`・`ensemble_lgbm_weight=0.85` のまま **`ranking_aux_mode=blend`** かつ **`ranking_aux_weight=0.13125`**（**H38**（**0.125**）と **H39**（**0.1375**）の**算術中点**）にすると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                            | **H38〜H39 の補間**で三脚系の **blend 感度帯**をさらに埋める。                                                                                                                                                   |
| **H42** | **H35 と同一**の三脚・`calibration_method=none`・`ensemble_lgbm_weight=0.85` のまま **`ranking_aux_mode=blend`** かつ **`ranking_aux_weight=0.14375`**（**H39**（**0.1375**）と **H35**（**0.15**）の**算術中点**）にすると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                             | **H39〜H35 の補間**で三脚系の **blend 感度帯の H35 側格子**を埋める。                                                                                                                                            |
| **H43** | **H35 と同一**の三脚・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true` のまま、**`calibration_method=isotonic`**（H35/H42 は `none`）へ戻すと、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                          | **0.15 固定**で `calibration_method` だけを切り替える **[model] 別次元 ablation** を行い、H35（none）との差分を直接比較する。                                                                                    |
| **H44** | **H43 と同一**の三脚・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`calibration_method=isotonic`・`ensemble_include_xgboost=true` のまま、**`ensemble_lgbm_weight=0.75`**（H43 は 0.85）へ下げると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                              | **0.15 固定**で `ensemble_lgbm_weight` だけを切り替える **[model] 別次元 ablation** を行い、H43（0.85）との差分を直接比較する。                                                                                  |
| **H45** | **H43 と同一**の三脚・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`calibration_method=isotonic`・`ensemble_include_xgboost=true` のまま、**`ensemble_lgbm_weight=0.95`**（H43 は 0.85）へ上げると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                              | **0.15 固定**で `ensemble_lgbm_weight` を上側へ振る **[model] 別次元 ablation** を行い、H43（0.85）との差分を直接比較する。                                                                                      |
| **H46** | **H43 と同一**の三脚・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true` のまま、**`calibration_method=platt`**（H43 は `isotonic`）へ切り替えると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                       | **0.15 固定**で `calibration_method` を `isotonic`/`platt` で比較する **[model] 別次元 ablation** を行い、H43 との差分を直接比較する。                                                                           |
| **H47** | **H43 と同一**の三脚・`ranking_aux_mode=blend`・`calibration_method=isotonic`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true` のまま、**`ranking_aux_weight=0.146875`**（H43 は 0.15）へ微調整すると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                      | **0.15 近傍**で `ranking_aux_weight` だけを切り替える **[model] 別次元再微調整 ablation** を行い、H43 との差分を直接比較する。                                                                                   |
| **H48** | **H43 と同一**の三脚・`ranking_aux_mode=blend`・`calibration_method=isotonic`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true` のまま、**`ranking_aux_weight=0.153125`**（H43 は 0.15）へ微調整すると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                      | **0.15 近傍**で `ranking_aux_weight` だけを切り替える **[model] 別次元再微調整 ablation** を行い、H43 との差分を直接比較する。                                                                                   |
| **H49** | **H43 と同一**の二脚・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`calibration_method=isotonic`・`ensemble_lgbm_weight=0.85` のまま、**`ensemble_include_xgboost=false`**（H43 は `true`）へ切り替えると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                       | **0.15 固定**で `ensemble_include_xgboost` の有無だけを切り替える **[model] 別次元 ablation** を行い、H43（三脚）との差分を直接比較する。                                                                        |
| **H50** | **H43 と同一**の三脚・`ranking_aux_mode=blend`・`calibration_method=isotonic`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true` のまま、**`ranking_aux_weight=0.14875`**（Optuna 局所探索の提案近傍）へ切り替えると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                         | **0.15 近傍**で Optuna 提案値を手動検証する **[model] 別次元再微調整 ablation** を行い、H43/H47/H48 との差分を直接比較する。                                                                                     |
| **H51** | **H43 と同一**の三脚・`ranking_aux_mode=blend`・`calibration_method=isotonic`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true` のまま、**`ranking_aux_weight=0.15366176145774935`**（Optuna 再現試行で安定した提案点）へ切り替えると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                       | Optuna の再現性確認後の **提案点そのもの**を手動検証する **[model] 再微調整 ablation** を行い、H43/H50 との差分を直接比較する。                                                                                  |
| **H52** | **H48 と同一**の三脚・`ranking_aux_mode=blend`・`ranking_aux_weight=0.153125`・`calibration_method=isotonic`・`ensemble_include_xgboost=true` のまま、**`ensemble_lgbm_weight=0.80`**（H48 は `0.85`）へ切り替えると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                    | `ranking_aux_weight=0.153125` 固定で **`ensemble_lgbm_weight` 別次元**を再検証し、H48/H43 との差分を直接比較する。                                                                                               |
| **H53** | **H48 と同一**の三脚・`ranking_aux_mode=blend`・`ranking_aux_weight=0.153125`・`calibration_method=isotonic`・`ensemble_include_xgboost=true` のまま、**`ensemble_lgbm_weight=0.90`**（H48 は `0.85`）へ切り替えると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                    | `ranking_aux_weight=0.153125` 固定で **`ensemble_lgbm_weight` の対称側（0.90）**を検証し、H48/H52/H43 の差分を直接比較する。                                                                                     |
| **H54** | **H48 と同一**の三脚・`ranking_aux_mode=blend`・`ranking_aux_weight=0.153125`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true` のまま、**`calibration_method=platt`**（H48 は `isotonic`）へ切り替えると、**mean_logloss_calibrated** と **ROI プロキシ**がどう変わるかが観測される。                                                                   | `ranking_aux_weight=0.153125` 固定で **校正方式（isotonic ↔ platt）**の別次元比較を行い、H48/H46 と差分を直接比較する。                                                                                          |

## 2. H1 の検証手順（再現）

次の 2 CSV を **`race_date` ∈ [2023-04-01, 2025-03-31]** に切り、`(race_id, horse_number, race_date)` で inner joinし、**共通列**について差分を取る。

1. **canonical inner join**: `artifacts/meta_dataset/layer1_pure_prev_on/c02_meta_matched_layer1_partial80517_20260423.csv`（[`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) §7.10）。
2. **Stage1 鎖 `build_meta_dataset` 直出し**: `artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_c02_stage1_predictions_partial_t6_fb_20260424.csv`（同証跡 §7.11）。

## 3. H1 の結果

- **行数**: いずれも **80517**（inner join 後も **80517**）。
- **列集合の差分**: **なし**（`only in canon` / `only in stage` は空）。
- **共通列の値**: 数値列について **最大絶対差分 > 1e-6 の列は存在しない**（浮動小数の機械誤差のみ）。`pred_proba`・`target_return`・`raw_return` も **完全一致**（差分 0）。

**結論**: H1 は **棄却されない**（この窓・この成果物ペアでは **メタ行は恒等**とみなしてよい）。

## 3.1 H5 の検証（スモーク・一次結論）

- **設定**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_interval_only_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_interval_only_20260424.toml) と同一 CLI 窓（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **操作**: 一時的に `get_feature_columns(..., include_prev_scalar_block=False)` で **`has_prev_scalar_features` をホワイトリストから除外**する実装で `profitability_runner` を実行（静的特徴 **53→52**、TE 込み **n_features=53→52**）。
- **対照（現行コード・フラグあり）**: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 表・`artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_interval_only_smoke_20260424/20260423-223255/`（ログ上 **mean_logloss_calibrated ≈ 0.2369**）。
- **H5 実走**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_interval_only_smoke_h5_drop_has_prev_flag_20260424/20260423-231958/` — **mean_logloss_calibrated ≈ 0.2378**（悪化）、`decision` はいずれも **FAIL**。ROI 指標は当該スモークでは若干改善（0.704 → 0.769）だが §8.1 の主眼は校正 logloss の比較である。

**結論（H5）**: この窓では **「フラグを外すと logloss が改善する」仮説は支持されない**。リポジトリは **現行（フラグ残置）** を維持する（H5 用パッチはマージしない）。

## 3.2 H6 の検証（同一窓・`seed=43`）

§4 と同一 CLI 窓（`train_start=2024-01-01` … `test_end=2025-03-31`）、`--seed 43`、`profitability_runner`。`mean_logloss_calibrated` は WF ログの集約値（`fold_summary.csv` の `n_test` 加重平均と一致）。

| 条件                                 | `run_dir`（タイムスタンプ配下）                                                                                                            | mean_logloss_calibrated（ログ） |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------- |
| 3 列ブロック ON（対照・§8.1 と同系） | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_r1_smoke_prev_on_seed43_h6_20260424/20260423-233355/`                  | **≈0.2361**                     |
| `interval_days` のみ                 | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_interval_only_interval_only_smoke_seed43_h6_20260424/20260423-234000/` | **≈0.2370**                     |
| `prev_k` パイロット ON               | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_prev_k_pilot_prev_k_pilot_smoke_seed43_h6_20260424/20260423-234551/`   | **≈0.2350**                     |

**結論（H6）**: **prev_k（0.2350）が最良、3 列ブロック（0.2361）が中間、interval のみ（0.2370）が最悪**で、`seed=42` 時の順序と一致。**H6 は棄却されない**（少なくともこの窓では **シードを 43 に変えても大小関係は反転しない**）。

## 3.3 H7 の検証（同一窓・`seed=41`）

手順は §3.2 と同じ（`--seed 41`、成果物サフィックス `_seed41_h7_20260424`）。

| 条件                   | `run_dir`（タイムスタンプ配下）                                                                                                            |                                                     mean_logloss_calibrated |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------: |
| 3 列ブロック ON        | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_r1_smoke_prev_on_seed41_h7_20260424/20260423-235400/`                  |                                                      **≈0.2361**（WF ログ） |
| `interval_days` のみ   | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_interval_only_interval_only_smoke_seed41_h7_20260424/20260423-235959/` | **≈0.2366**（`fold_summary.csv` の `n_test` 加重平均。WF ログ未保存のため） |
| `prev_k` パイロット ON | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_prev_k_pilot_prev_k_pilot_smoke_seed41_h7_20260424/20260424-000610/`   |                                                      **≈0.2350**（WF ログ） |

**結論（H7）**: **prev_k が最良・3 列が中間・interval が最悪**で H6 と同型。**H7 は棄却されない**。§8.1 表の **`seed=42`** と合わせ、この窓では **少なくともシード 41・42・43 で順序が安定**する。

## 3.4 H8 の検証（前走3列のみ・`interval_days` 除外）

- **仮説**: 上表 **H8** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_prev3_no_interval_days_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_prev3_no_interval_days_20260424.toml)（`[model].include_interval_days=false`・`include_prev_scalar_block=true`）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_prev3_no_interval_days_smoke_h8_prev3_no_interval_20260424/20260424-003119/` — **mean_logloss_calibrated ≈ 0.2356**（`n_features=55`・対照 **≈0.2348** / `n_features=56`）、`decision` は **FAIL**。

**結論（H8）**: **対照より logloss はわずかに悪化**（0.2348 → 0.2356）。「`interval_days` を外しても非劣」という読みは **支持されない**（この窓では **冗長ではない**）。

## 3.5 H9 の検証（`prev_speed_nishida` のみ学習から除外）

- **仮説**: 上表 **H9** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_speed_nishida_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_speed_nishida_20260424.toml)（`[model].include_prev_speed_nishida=false`・`include_prev_scalar_block=true`・他は母艦と同型）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_drop_prev_speed_nishida_smoke_h9_drop_prev_speed_nishida_20260424/20260424-004545/` — **mean_logloss_calibrated ≈ 0.2363**（`n_features=55`・対照 **≈0.2348** / `n_features=56`）、`decision` は **FAIL**。

**結論（H9）**: **対照より logloss は悪化**（0.2348 → 0.2363）。「`prev_speed_nishida` は他前走スカラー＋間隔と冗長で外しても非劣」という読みは **支持されない**。

## 3.6 H10 の検証（`prev_position` のみ学習から除外）

- **仮説**: 上表 **H10** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_position_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_position_20260424.toml)（`[model].include_prev_position=false`）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_drop_prev_position_smoke_h10_drop_prev_position_20260424/20260424-005651/` — **mean_logloss_calibrated ≈ 0.2372**（`n_features=55`）、`decision` は **FAIL**。

**結論（H10）**: **対照より logloss は悪化**（0.2348 → 0.2372）。**3 単列除外のうち最大の悪化**（H9・H11 と比較）— この窓では **`prev_position` の寄与が最も大きい**読み。

## 3.7 H11 の検証（`prev_last_3f` のみ学習から除外）

- **仮説**: 上表 **H11** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_last_3f_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_last_3f_20260424.toml)（`[model].include_prev_last_3f=false`）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_drop_prev_last_3f_smoke_h11_drop_prev_last_3f_20260424/20260424-010243/` — **mean_logloss_calibrated ≈ 0.2352**（`n_features=55`）、`decision` は **FAIL**。

**結論（H11）**: **対照より logloss はわずかに悪化**（0.2348 → 0.2352）。「`prev_last_3f` 単独は冗長」という読みは **支持されない**。

## 3.8 H12 の検証（`include_burden=false`・前走ブロックは対照のまま）

- **仮説**: 上表 **H12** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_burden_20260423.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_burden_20260423.toml)（`[model].include_burden=false`・前走ロード ON・`include_prev_scalar_block` 既定のまま）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_drop_burden_smoke_h12_drop_burden_20260423/20260424-012326/` — **mean_logloss_calibrated ≈ 0.2353**（`n_features=54`・対照 **≈0.2348** / `n_features=56`）、`decision` は **FAIL**。

**結論（H12）**: **対照より logloss はわずかに悪化**（0.2348 → 0.2353）。「負荷2列は前走スカラーと冗長で外しても非劣」という読みは **支持されない**（この窓では **負荷ブロックは独立に寄与**する読み）。

## 3.9 H13 の検証（`tier2=false`・前走・負荷は対照のまま）

- **仮説**: 上表 **H13** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_tier2_false_20260423.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_tier2_false_20260423.toml)（`[model].tier2=false`・他は母艦 `prev_on` と同型）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_tier2_false_smoke_h13_tier2_false_20260423/20260424-013523/` — **mean_logloss_calibrated ≈ 0.2371**（`n_features=38`・対照 **≈0.2348** / `n_features=56`・`n_static=36` vs 54）、`decision` は **FAIL**。

**結論（H13）**: **対照より logloss は悪化**（0.2348 → 0.2371）。「Tier2 を外しても非劣」という読みは **支持されない**（この窓では **Tier2 ブロックは冗長ではない**）。

## 3.10 H14 の検証（`include_cross=true`・他は母艦のまま）

- **仮説**: 上表 **H14** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_cross_true_20260423.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_cross_true_20260423.toml)（`[model].include_cross=true`・母艦 `prev_on` と同型）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_cross_true_smoke_h14_cross_true_20260423/20260424-014517/` — **mean_logloss_calibrated ≈ 0.2351**（`n_features=62`・対照 **≈0.2348** / `n_features=56`・`n_static=60` vs 54）、`decision` は **FAIL**。

**結論（H14）**: **対照より logloss はわずかに悪化**（0.2348 → 0.2351）。差は小さいが **改善・明確な非劣を主張するには不足**。「クロス追加でこの窓の校正 logloss が良化する」という読みは **支持されない**。

## 3.11 H15 の検証（`include_sire_stats=true`・他は母艦のまま）

- **仮説**: 上表 **H15** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_sire_stats_true_20260423.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_sire_stats_true_20260423.toml)（`[model].include_sire_stats=true`・`[run].include_bloodline_features=true` は母艦と同型）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_sire_stats_true_smoke_h15_sire_stats_true_20260423/20260424-102408/` — **mean_logloss_calibrated ≈ 0.2347**（`n_features=63`・対照 **≈0.2348** / `n_features=56`・`n_static=61` vs 54）、`decision` は **FAIL**。

**結論（H15）**: **対照より logloss はわずかに改善**（0.2348 → 0.2347）。差は **極小**で **`decision` は FAIL** のまま。プロトコル上 **正本 TOML を変えない**（[`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) §8.5）。「**改善または非劣**」という仮説は **悪化していない**ため **棄却されない**（効果量はスモーク窓では小さい）。

## 3.12 H16 の検証（`include_synthetic=true`・他は母艦のまま）

- **仮説**: 上表 **H16** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_synthetic_true_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_synthetic_true_20260424.toml)（`[model].include_synthetic=true`・`layer1_pure`＋禁止 JSON により `market_consensus` / `odds_deviation` は学習に **入らない**）。合成ブロックの残りは主に **`weather_ord` / `running_style_ord` / `weight_per_distance`**（`n_features=56` 対照 → **59**・`n_static=57`）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_synthetic_true_smoke_h16_synthetic_true_20260424/20260424-104220/` — **mean_logloss_calibrated ≈ 0.2207**（WF ログ集約）、`decision` は **PASS**。

**結論（H16）**: **対照より logloss は大きく改善**（0.2348 → 0.2207）。**`decision` は PASS**（同窓スモーク）。「改善または非劣」は **棄却されない**。いっぽう **正本 TOML への `include_synthetic` 採用**は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) **§8.5**（本番近似 `include_previous` も当面 OFF）どおり **短窓の一次結果だけで差し替えない**。フル期間・リーク観点の追試は **別タスク**。

## 3.13 H17 の検証（`include_mining_predictions=true` + `include_mining=true`・他は母艦のまま）

- **仮説**: 上表 **H17** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_mining_true_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_mining_true_20260424.toml)（`[run].include_mining_predictions=true`・`[model].include_mining=true`・`_MINING_COLS` は `dm_time_sec` 等 **5 列**）。`n_features=56` 対照 → **61**・`n_static=59`。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_mining_true_smoke_h17_mining_true_20260424/20260424-105255/` — **mean_logloss_calibrated ≈ 0.2282**（WF ログ集約）、`decision` は **FAIL**。

**結論（H17）**: **対照より logloss は改善**（0.2348 → 0.2282）。**`decision` は FAIL**（採用ゲートは満たさない）。「改善または非劣」は **棄却されない**。**正本へのマイニング有効化**は §8.5・データ経路合議のうえ **別途**。

## 3.14 H18 の検証（`include_expanded=true`・`include_expanded_stats` は母艦どおり）

- **仮説**: 上表 **H18** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_expanded_true_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_expanded_true_20260424.toml)（`[model].include_expanded=true`・`[run].include_expanded_stats=true`）。`n_features=56` 対照 → **67**・`n_static=65`。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_expanded_true_smoke_h18_expanded_true_20260424/20260424-110824/` — **mean_logloss_calibrated ≈ 0.2352**、`decision` は **FAIL**。

**結論（H18）**: **対照より logloss はわずかに悪化**（0.2348 → 0.2352）。`features.py` が示す通り、**学習に拡張列を足しても**この窓では **非劣を支持しない**。**`include_expanded` は本番外の切り出し**として記録（正本 TOML は §8.5 どおり）。

## 3.15 H19 の検証（`interval_days` のみ学習列 + `include_prev_k_pilot=true`）

- **仮説**: 上表 **H19** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_interval_only_prev_k_pilot_true_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_interval_only_prev_k_pilot_true_20260424.toml)（`include_prev_scalar_block=false`・`include_prev_k_pilot=true`）。WF ログ上 **fold 内 `n_features=59`**（§8.1 行1 の interval のみ構成より **`prev_k` パイロット列が学習に加わった**ことを示す）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_interval_only_prev_k_pilot_smoke_h19_interval_only_prev_k_pilot_20260424/20260424-171615/` — **mean_logloss_calibrated = 0.2348**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json`: ROI 不足 ≈0.693）。

**結論（H19）**: **§8.1 行1（interval のみ・0.2369）より改善**（0.2369 → 0.2348）。**§8.1 対照（3列＋interval・パイロット無し・0.2348）と数値上一致**。**行2（3列＋パイロット・0.2339）には届かない**。`top_features` に **`prev1_position` / `prev2_position`** が入り、パイロットが **3列スカラーの代替として相当量の信号**を担う読みが支持されるが、**`decision` 合格には至らない**。正本 TOML は §8.5 どおり変更しない。

## 3.16 H20 の検証（`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`）

- **仮説**: 上表 **H20** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml)（母艦 `prev_on` と同一の前走・特徴フラグ・`ensemble=false`）。`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_smoke_h20_ranking_aux_blend_20260424/20260424-173424/` — **mean_logloss_calibrated = 0.2336**（WF 完了ログ）、`decision` は **FAIL**。

**結論（H20）**: **対照（0.2348）より改善**（0.2348 → 0.2336）。**§8.1 行2（prev_k パイロット・0.2339）よりもわずかに良い**（0.0003 差）。いっぽう **`decision` は FAIL**（ROI ゲート未達のまま）。**正本への `ranking_aux` 有効化**は §8.5・合議・フル期間追試を待つ。

## 3.17 H21 の検証（`ranking_aux_mode=blend`・`ranking_aux_weight=0.10`）

- **仮説**: 上表 **H21** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w010_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w010_20260424.toml)（H20 TOML と同一の前走・特徴フラグ・`ensemble=false`）。`ranking_aux_mode=blend`・`ranking_aux_weight=0.10`。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w010_smoke_h21_ranking_aux_blend_w010_20260424/20260424-184757/` — **mean_logloss_calibrated = 0.2340**（WF 完了ログ）、`decision` は **FAIL**。

**結論（H21）**: **対照（0.2348）よりわずかに改善**（0.2348 → 0.2340）。**H20（0.15・0.2336）よりは劣る**が、**行2（prev_k・0.2339）とはほぼ同水準**（0.0001 差）。**`decision` は FAIL**（`run_meta.json`: ROI 不足 ≈0.725）。**weight を下げる**方向では logloss が弱体化する一方、**weight を上げた H22（§3.18・0.20）**では logloss はさらに良化するが ROI はさらに悪化する（トレードオフの一次読み）。

## 3.18 H22 の検証（`ranking_aux_mode=blend`・`ranking_aux_weight=0.20`）

- **仮説**: 上表 **H22** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w020_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w020_20260424.toml)（H20 TOML と同一の前走・特徴フラグ・`ensemble=false`）。`ranking_aux_mode=blend`・`ranking_aux_weight=0.20`。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w020_smoke_h22_ranking_aux_blend_w020_20260424/20260424-190735/` — **mean_logloss_calibrated = 0.2327**（WF 完了ログ）、`decision` は **FAIL**。

**結論（H22）**: **H20（0.2336）より logloss は改善**（0.2336 → 0.2327）。**対照（0.2348）・行2（0.2339）よりも良い**。**`decision` は FAIL**（`run_meta.json`: ROI 不足 ≈0.646・H21 の ≈0.725 より悪化）。**校正 logloss と執行 ROI はトレードオフ**になりうる一次示唆。正本の `ranking_aux_weight` 変更は §8.5・合議・別窓追試を待つ。

## 3.19 H23 の検証（`ranking_aux_mode=blend`・`ranking_aux_weight=0.05`）

- **仮説**: 上表 **H23** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w005_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w005_20260424.toml)（H20 TOML と同一の前走・特徴フラグ・`ensemble=false`）。`ranking_aux_mode=blend`・`ranking_aux_weight=0.05`。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w005_smoke_h23_ranking_aux_blend_w005_20260424/20260424-194227/` — **mean_logloss_calibrated = 0.2344**（WF 完了ログ）、`decision` は **FAIL**。

**結論（H23）**: **対照（0.2348）よりわずかに改善**（0.2348 → 0.2344）。**H21（0.10・0.2340）・H20（0.15）・行2（0.2339）よりはいずれも劣る**。**`decision` は FAIL**（ROI 不足 ≈0.681）。この窓では **weight を 0.10 未満に下げても logloss は H21 より良化しない**（補助が弱すぎる読み）。

## 3.20 H24 の検証（`ranking_aux_mode=blend`・`ranking_aux_weight=0.175`）

- **仮説**: 上表 **H24** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0175_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0175_20260424.toml)（H20 TOML と同一の前走・特徴フラグ・`ensemble=false`）。`ranking_aux_mode=blend`・`ranking_aux_weight=0.175`。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0175_smoke_h24_ranking_aux_blend_w0175_20260424/20260424-200603/` — **mean_logloss_calibrated = 0.2334**（WF 完了ログ）、`decision` は **FAIL**。

**結論（H24）**: **H20（0.15・0.2336）より logloss は改善**（0.2336 → 0.2334）。**H22（0.20・0.2327）よりは劣る**（補助を強めるほどこの窓では logloss は良化する傾きが続く）。**`decision` は FAIL**（`run_meta.json` の理由行: ROI 不足 **≈0.596**・**H22（≈0.646）より悪化**）。したがって **logloss と ROI は weight について単調ではない**（0.175 が 0.20 より logloss は僅かに悪いが ROI は大きく悪い）一次示唆。正本の `ranking_aux_weight` 変更は §8.5 のとおり行わない。

## 3.21 H25 の検証（`ranking_aux_mode=blend`・`ranking_aux_weight=0.125`）

- **仮説**: 上表 **H25** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_20260425.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_20260425.toml)（H20 TOML と同一の前走・特徴フラグ・`ensemble=false`）。`ranking_aux_mode=blend`・`ranking_aux_weight=0.125`。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0125_smoke_h25_ranking_aux_blend_w0125_20260425/20260424-205930/` — **mean_logloss_calibrated = 0.2339**（WF 完了ログ）、`decision` は **FAIL**。

**結論（H25）**: **H21（0.10・0.2340）より logloss はわずかに改善**（0.2340 → 0.2339）。**H20（0.15・0.2336）よりは劣る**。**`decision` は FAIL**（`run_meta.json`: ROI 不足 **≈0.687**）。**ROI** は **H21（≈0.725）より悪く**、**H22（≈0.646）よりは良い**（[`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 20・H25 注）。正本の `ranking_aux_weight` 変更は §8.5 のとおり行わない。

## 3.22 H26 の検証（`ranking_aux_mode=blend`・`ranking_aux_weight=0.1375`）

- **仮説**: 上表 **H26** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_20260426.toml)（H25 TOML と同一の前走・特徴フラグ・`ensemble=false`）。`ranking_aux_mode=blend`・`ranking_aux_weight=0.1375`。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w01375_smoke_h26_ranking_aux_blend_w01375_20260426/20260425-011555/` — **mean_logloss_calibrated = 0.2338**（WF 完了ログ）、`decision` は **FAIL**。

**結論（H26）**: **H25（0.125・0.2339）より logloss はわずかに改善**（0.2339 → 0.2338）。**H20（0.15・0.2336）よりは劣る**（0.2336 未満には届かない）。**`decision` は FAIL**（`run_meta.json` の `reasons`: ROI 不足 **≈0.635**）。**ROI** は **H25（≈0.687）より悪く**、**H24（≈0.596）よりは良い**。同一窓の **0.125〜0.15** 帯では、校正 logloss は **weight 増に伴い単調低下（良化）**する傾向が **H25→H26→H20** で続く。正本の `ranking_aux_weight` 変更は §8.5 のとおり行わない。

## 3.23 H27 の検証（H20 同型 + `roi_proxy_weight_mode=linear`）

- **仮説**: 上表 **H27** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_20260426.toml)（H20 TOML と同一の前走・特徴・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`ensemble=false`）。**`roi_proxy_weight_mode=linear`**（H20 は `none`）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_smoke_h27_roi_proxy_linear_20260426/20260425-013328/` — **mean_logloss_calibrated = 0.2463**（WF 完了ログ）、`mean_logloss_raw = 0.3637`、`decision` は **FAIL**。

**結論（H27）**: **H20（0.15・`roi_proxy_weight_mode=none`・mean_logloss_calibrated 0.2336）より校正 logloss は明確に悪化**（0.2336 → 0.2463）。**`decision` は FAIL**（`run_meta.json` の `reasons`: ROI 不足 **≈0.657**）。同一窓・同一 `ranking_aux` でも、**ROI プロキシを `linear` で学習重みに載せる**と **logloss 目的は損なわれやすい**一次示唆。正本の `roi_proxy_weight_mode` は **`none` 維持**（§8.5・本番近似 TOMLの既定）を支持する。

## 3.24 H28 の検証（H20 同型 + `roi_proxy_weight_mode=sqrt`）

- **仮説**: 上表 **H28** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_20260426.toml)（H20 TOML と同一の前走・特徴・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`ensemble=false`）。**`roi_proxy_weight_mode=sqrt`**（H20 は `none`・H27 は `linear`）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_smoke_h28_roi_proxy_sqrt_20260426/20260425-014957/` — **mean_logloss_calibrated = 0.2403**（WF 完了ログ）、`mean_logloss_raw = 0.2441`、`decision` は **FAIL**。

**結論（H28）**: **H20（0.2336）より校正 logloss は依然悪化**（0.2336 → 0.2403）だが、**H27 の `linear`（0.2463）よりは改善**（0.2463 → 0.2403）。**`decision` は FAIL**（`run_meta.json` の `reasons`: ROI 不足 **≈0.858**・`scenario_summary.csv` の best シナリオ ROI と一致）。**`sqrt` は `linear` より logloss 主目的への負荷は小さい**一次示唆。いずれにせよ **H20 の `none` には届かず**、正本の **`roi_proxy_weight_mode=none` 維持**（§8.5）を支持する。

## 3.25 H29 の検証（H20 同型 + `calibration_method=platt`）

- **仮説**: 上表 **H29** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_platt_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_platt_20260426.toml)（H20 TOML と同一の前走・特徴・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`roi_proxy_weight_mode=none`・`ensemble=false`）。**`calibration_method=platt`**（H20 は `isotonic`）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_calib_platt_smoke_h29_calib_platt_20260426/20260425-023140/` — **mean_logloss_calibrated = 0.2364**（WF 完了ログ）、`mean_logloss_raw = 0.2315`、`decision` は **FAIL**。

**結論（H29）**: **H20（`isotonic`・0.2336）より校正 logloss は悪化**（0.2336 → 0.2364）。**`decision` は FAIL**（`run_meta.json` の `reasons`: ROI 不足 **≈0.713**）。同一窓・同一 **`ranking_aux`** でも **Platt 校正は isotonic に対して優位にならない**一次示唆。Stage1 本番近似の **`calibration_method=isotonic` 維持**（§8.5・参照 TOML）を支持する。

## 3.26 H30 の検証（H20 同型 + `calibration_method=none`）

- **仮説**: 上表 **H30** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_none_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_none_20260426.toml)（H20 TOML と同一の前走・特徴・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`roi_proxy_weight_mode=none`・`ensemble=false`）。**`calibration_method=none`**（H20 は `isotonic`）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_calib_none_smoke_h30_calib_none_20260426/20260425-033525/` — **mean_logloss_calibrated = 0.2299**（WF 完了ログ・**`none` では `mean_logloss_raw` と一致**）、`mean_logloss_raw = 0.2299`、`decision` は **FAIL**。

**結論（H30）**: **`calibration_method=none` では集約列 `mean_logloss_calibrated` は素の葉確率に対する logloss**（= `mean_logloss_raw`）であり、**H20（行 15）の 0.2336 は isotonic 後**の指標であるため **数値だけの直接比較は不正確**。**補助**: 当該窓の **H20 実走**（`artifacts/backtest/.../smoke_h20_.../20260424-173424/fold_summary.csv`）の **`logloss`（素）を `n_test` 加重**すると **≈0.2314**、H30 の加重素は **≈0.2298**（同一 `fold_summary` 手順）— **素 logloss はわずかに改善**しうる一方、**ROI は悪化**（H30 **`scenario_summary` ≈0.569**・H20 の `run_meta` **≈0.619**）。**`decision` はいずれも FAIL**。**正本を `none` に切り替える根拠にはならない**（校正済み確率・執行ゲート・§8.5）。

## 3.27 H31 の検証（H20 同型 + `ensemble=true`）

- **仮説**: 上表 **H31** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_20260426.toml)（H20 TOML と同一の前走・特徴・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`calibration_method=isotonic`・`roi_proxy_weight_mode=none`）。**`ensemble=true`**（H20 は `false`・既定 LGBM 0.5 + CatBoost 0.5 副系ブレンド）。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_smoke_h31_ensemble_20260426/20260425-072042/` — **mean_logloss_calibrated = 0.2317**（WF 完了ログ）、`mean_logloss_raw = 0.2296`、`decision` は **FAIL**。

**結論（H31）**: **H20（0.2336）より校正 logloss は改善**（0.2336 → 0.2317）。**`run_meta` の ROI 不足は ≈0.785**（H20 の ≈0.619 より高い）だが、**min_roi 未満**で **`decision` は FAIL**。**学習コスト増**に対し **執行合格ラインには届かず**— 正本を **`ensemble=true`** に切り替える**根拠にはならない**（§8.5）。

## 3.28 H32 の検証（H31 同型 + `ensemble_lgbm_weight=0.75`）

- **仮説**: 上表 **H32** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_20260426.toml)（H31 TOML と同一の前走・`ranking_aux`・`ensemble=true`）。**`ensemble_lgbm_weight=0.75`**（H31 は `0.5` 未明示＝既定）。
- **補足（P4-1）**: **`ensemble_lgbm_weight=0.25`** を置く案は、ローダ前検証（LightGBM のブレンド重みは CatBoost 以上）に **抵触**し **TOML 未採用**。
- **窓**: §8.1 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_smoke_h32_ensemble_lgbm_w075_20260426/20260425-074353/` — **mean_logloss_calibrated = 0.2324**（WF 完了ログ）、`mean_logloss_raw = 0.2303`、`decision` は **FAIL**。

**結論（H32）**: **H31（0.2317）より校正 logloss は悪化**（0.2317 → 0.2324）。**`run_meta` の ROI 不足 ≈0.693**（H31 **≈0.785** より**低い**）で **`decision` は FAIL**。同一窓では **0.5 より LGBM 0.75 寄り**のブレンドは **H31 より非優位**な一次示唆。正本化の根拠にはならない（§8.5）。

## 3.29 H33 の検証（H32 同型 + `ensemble_lgbm_weight=0.85`）

- **仮説**: 上表 **H33** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_20260426.toml)（H32 TOML と同一の `[period]`・前走・`ranking_aux`・`ensemble=true`）。**`ensemble_lgbm_weight=0.85`**（H32 は **0.75**・H31 **0.5**）。
- **窓**: TOML `[period]` 正本（H31/H32 フル帯）・`seed=42`（**2026-04-26** 実走）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_smoke_h33_ensemble_lgbm_w085_20260426/20260426-143008/` — **mean_logloss_calibrated = 0.2298**（WF 完了ログ）、`mean_logloss_raw = 0.2287`、`decision` は **FAIL**（`run_meta` ROI 不足 **≈0.741**）。

**結論（H33）**: **H32（0.2324）より校正 logloss は改善**（0.2324 → 0.2298）し **H31（0.2317）よりも良い**（0.2317 → 0.2298）。**ROI は H32（≈0.693）より高いが H31（≈0.785）より低く**、いずれも **min_roi 未満**で **`decision` は FAIL**。**0.75→0.85** は **H32 の悪化方向を打ち消す**一次示唆だが、**執行合格には届かない**（§8.5）。正本の **`ensemble` / `ensemble_lgbm_weight` 採択**は本結果だけでは行わない。

## 3.30 H34 の検証（H33 同型 + `calibration_method=none`）

- **仮説**: 上表 **H34** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_20260426.toml)（H33 TOML と同一の `[period]`・前走・`ranking_aux`・`ensemble=true`・`ensemble_lgbm_weight=0.85`）。差分は **`calibration_method=none`** のみ。
- **窓**: TOML `[period]` 正本（H31/H32/H33 フル帯）・`seed=42`（**2026-04-26** 実走）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_smoke_h34_ensemble_lgbm_w085_calib_none_20260426/20260426-144523/` — **mean_logloss_calibrated = 0.2276**（WF 完了ログ）、`mean_logloss_raw = 0.2276`、`decision` は **FAIL**（`run_meta` ROI 不足 **≈0.714**）。

**結論（H34）**: **H33（0.2298）より校正 logloss（=素 logloss）は改善**（0.2298 → 0.2276）するが、**ROI は H33（≈0.741）より悪化**（≈0.714）し、いずれも **min_roi 未満**で **`decision` は FAIL**。この条件では **校正オフは logloss 指標を下げる一方で執行ゲートに不利**という一次示唆である。正本の校正方式は引き続き `isotonic` を維持する（§8.5）。

## 3.31 H35 の検証（H34 同型 + `ensemble_include_xgboost=true`）

- **仮説**: 上表 **H35** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_xgb_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_xgb_20260426.toml)（H34 TOML と同一の `[period]`・前走・`ranking_aux`・`ensemble=true`・`ensemble_lgbm_weight=0.85`・`calibration_method=none`）。差分は **`ensemble_include_xgboost=true`** のみ。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-27** 実走済み。フル帯は TOML `[period]` 正本（H31〜H35）・別途実走可。
- **再現コマンド（スモーク窓の例・§4 と同系）**:

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_xgb_20260426.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _smoke_h35_ensemble_xgb_20260426 \
  --train-start 2024-01-01 --train-end 2024-08-31 \
  --test-start 2024-09-01 --test-end 2025-03-31
```

上記と同等の定形は **`uv run task analysis:a2-h35-layer1-smoke`**（`pyproject.toml` の `[tool.taskipy.tasks]`）とする。**Cursor/CI シェル**で `DB_*` が **`127.0.0.1:5432` / `ci`** にエクスポートされていると **`.env` の LAN が無効**になるため、その場合は **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD`** を前置してから上記を実行する。

- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_xgb_smoke_h35_ensemble_xgb_20260426/20260427-003800/` — **mean_logloss_calibrated = 0.2295**（WF 完了ログ・`calibration_method=none` のため `mean_logloss_raw` と一致）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.588**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h35_ensemble_xgb_calib_none_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H35）**: **H34（0.2276）より mean_logloss_calibrated は悪化**（0.2276 → 0.2295）し、**ROI プロキシは H34（≈0.714）より悪化**（≈0.588）する。いずれも **min_roi 未満**で **`decision` は FAIL**。**P4-1 の XGBoost 三脚追加は本スモーク窓では logloss・執行ゲート両面で H34 に劣る**一次示唆である。正本への三脚化判断は本結果だけでは行わない（§8.5）。

## 3.32 H36 の検証（H35 同型 + `ranking_aux_mode=none`）

- **仮説**: 上表 **H36** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux_20260428.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux_20260428.toml)（H35 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`calibration_method=none`・`ensemble_include_xgboost=true`）。差分は **`ranking_aux_mode=none`** のみ（`ranking_aux_weight=0.15` は TOML 上残置。実行時 `ranking_aux_mode=none` では重み 0 扱い。ログ上 `ranking_aux_weight=0.0`）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h36-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨） 。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux_smoke_h36_no_ranking_aux_20260428/20260427-024534/` — **mean_logloss_calibrated = 0.2310**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.560**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h36_ensemble_xgb_no_ranking_aux_calib_none_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H36）**: **H35（0.2295）より mean_logloss_calibrated は悪化**（0.2295 → 0.2310）し、**ROI プロキシは H35（理由列 **0.588**）より悪化**（**0.560**）する。いずれも **`decision` は FAIL**。**補助ランカー `blend` を外す**と、同一窓の **三脚+校正なし**では **logloss も執行プロキシも悪化**する一次示唆である（H35 との**差分＝`ranking_aux` の有無**の切り出し。正本 TOML は §8.5 どおり変更しない）。

## 3.33 H37 の検証（H35 三脚同型 + `ranking_aux_weight=0.10`）

- **仮説**: 上表 **H37** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w010_ensemble_lgbm_w085_calib_none_xgb_20260429.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w010_ensemble_lgbm_w085_calib_none_xgb_20260429.toml)（H35 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`calibration_method=none`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`）。差分は **`ranking_aux_weight=0.10`** のみ（H35 は **0.15**）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h37-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w010_ensemble_lgbm_w085_calib_none_xgb_smoke_h37_blend_w010_xgb_20260429/20260428-134540/` — **mean_logloss_calibrated = 0.2299**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.604**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h37_ensemble_xgb_blend_w010_calib_none_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H37）**: **H35（0.2295）より mean_logloss_calibrated はわずかに悪化**（0.2295 → **0.2299**）する一方、**ROI プロキシ（理由列）は H35（≈0.588）より改善**（**0.604**）する。いずれも **`min_roi` 未満**で **`decision` は FAIL**。**補助 blend を 0.15→0.10 に弱める**と、同一窓の **三脚+校正なし**では **logloss と執行プロキシが逆方向に動きうる**一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.34 H38 の検証（H35 三脚同型 + `ranking_aux_weight=0.125`）

- **仮説**: 上表 **H38** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_ensemble_lgbm_w085_calib_none_xgb_20260429.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_ensemble_lgbm_w085_calib_none_xgb_20260429.toml)（H35 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`calibration_method=none`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`）。差分は **`ranking_aux_weight=0.125`** のみ（H35 は **0.15**・**H37** は **0.10**）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h38-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0125_ensemble_lgbm_w085_calib_none_xgb_smoke_h38_blend_w0125_xgb_20260429/20260428-135959/` — **mean_logloss_calibrated = 0.2297**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.598**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h38_ensemble_xgb_blend_w0125_calib_none_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H38）**: **H35（0.2295）より mean_logloss_calibrated はわずかに悪化**（0.2295 → **0.2297**）し、**ROI プロキシ（理由列）は H35（≈0.588）より改善**（**0.598**）するが **H37（0.604）よりは劣る**。いずれも **`min_roi` 未満**で **`decision` は FAIL**。**weight 0.125** は同一窓で **logloss は H37 より僅かに良く・ROI は H37 より劣る**位置づけの一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.35 H39 の検証（H35 三脚同型 + `ranking_aux_weight=0.1375`）

- **仮説**: 上表 **H39** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_ensemble_lgbm_w085_calib_none_xgb_20260430.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_ensemble_lgbm_w085_calib_none_xgb_20260430.toml)（H35 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`calibration_method=none`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`）。差分は **`ranking_aux_weight=0.1375`** のみ（**H38** は **0.125**・H35 は **0.15**・**H38〜H35 の中点**）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h39-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w01375_ensemble_lgbm_w085_calib_none_xgb_smoke_h39_blend_w01375_xgb_20260430/20260428-141002/` — **mean_logloss_calibrated = 0.2296**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.590**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h39_ensemble_xgb_blend_w01375_calib_none_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H39）**: **H35（0.2295）より mean_logloss_calibrated はわずかに悪化**（0.2295 → **0.2296**）し、**H38（0.2297）よりは改善**する。**ROI プロキシ（理由列）は H35（≈0.588）よりわずかに改善**（**0.590**）するが **H38（0.598）・H37（0.604）よりは劣る**。いずれも **`min_roi` 未満**で **`decision` は FAIL**。**weight 0.1375（H38〜H35 の中点）** は同一窓で **logloss は H35 とほぼ同等で H38 より僅かに良く・ROI は H38 より劣る**位置づけの一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.36 H40 の検証（H35 三脚同型 + `ranking_aux_weight=0.1125`）

- **仮説**: 上表 **H40** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01125_ensemble_lgbm_w085_calib_none_xgb_20260501.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01125_ensemble_lgbm_w085_calib_none_xgb_20260501.toml)（H35 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`calibration_method=none`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`）。差分は **`ranking_aux_weight=0.1125`** のみ（**H37** は **0.10**・**H38** は **0.125**・**H37〜H38 の算術中点**）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h40-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w01125_ensemble_lgbm_w085_calib_none_xgb_smoke_h40_blend_w01125_xgb_20260501/20260428-141943/` — **mean_logloss_calibrated = 0.2298**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.600**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h40_ensemble_xgb_blend_w01125_calib_none_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H40）**: **H35（0.2295）より mean_logloss_calibrated はわずかに悪化**（0.2295 → **0.2298**）する。**H37（0.2299）より logloss は僅かに改善・H38（0.2297）よりはわずかに悪化**する。**ROI プロキシ（理由列）は 0.600** で **H37（0.604）より劣る・H38（0.598）より僅かに改善**する。いずれも **`min_roi` 未満**で **`decision` は FAIL**。**weight 0.1125（H37〜H38 の中点）** は同一窓で **logloss と ROI の両方が H37 と H38 の間に入る**一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.37 H41 の検証（H35 三脚同型 + `ranking_aux_weight=0.13125`）

- **仮説**: 上表 **H41** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w013125_ensemble_lgbm_w085_calib_none_xgb_20260502.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w013125_ensemble_lgbm_w085_calib_none_xgb_20260502.toml)（H35 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`calibration_method=none`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`）。差分は **`ranking_aux_weight=0.13125`** のみ（**H38** は **0.125**・**H39** は **0.1375**・**H38〜H39 の算術中点**）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h41-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w013125_ensemble_lgbm_w085_calib_none_xgb_smoke_h41_blend_w013125_xgb_20260502/20260428-142838/` — **mean_logloss_calibrated = 0.2297**（WF 完了ログ・**H38 と同一桁**）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.597**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h41_ensemble_xgb_blend_w013125_calib_none_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H41）**: **mean_logloss_calibrated は H38（0.2297）と一致**する（0.13125 は H38 と H39 の中点だが、この窓では集約 logloss が **H38 水準に張りつく**）。**ROI プロキシ（理由列）は 0.597** で **H38（0.598）より僅かに劣る・H39（0.590）より改善**し、**H38 と H39 の間**に位置づく。いずれも **`min_roi` 未満**で **`decision` は FAIL**である（正本 TOML は §8.5 どおり変更しない）。

## 3.38 H42 の検証（H35 三脚同型 + `ranking_aux_weight=0.14375`）

- **仮説**: 上表 **H42** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014375_ensemble_lgbm_w085_calib_none_xgb_20260503.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014375_ensemble_lgbm_w085_calib_none_xgb_20260503.toml)（H35 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`calibration_method=none`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`）。差分は **`ranking_aux_weight=0.14375`** のみ（**H39** は **0.1375**・H35 は **0.15**・**H39〜H35 の算術中点**）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h42-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014375_ensemble_lgbm_w085_calib_none_xgb_smoke_h42_blend_w014375_xgb_20260503/20260428-143723/` — **mean_logloss_calibrated = 0.2296**（WF 完了ログ・**H39 と同一桁**）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.588**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h42_ensemble_xgb_blend_w014375_calib_none_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H42）**: **mean_logloss_calibrated は H39（0.2296）と一致**する（0.14375 は H39 と H35 の中点だが、この窓では集約 logloss が **H39 水準に張りつく**）。**ROI プロキシ（理由列）は 0.588** で **H35（≈0.588）と同値・H39（0.590）より僅かに劣る**。いずれも **`min_roi` 未満**で **`decision` は FAIL**である（正本 TOML は §8.5 どおり変更しない）。

## 3.39 H43 の検証（H35 三脚同型 + `ranking_aux_weight=0.15` 固定 + `calibration_method=isotonic`）

- **仮説**: 上表 **H43** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_xgb_20260504.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_xgb_20260504.toml)（H35 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`）。差分は **`calibration_method=isotonic`** のみ（H35/H42 は `none`）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h43-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h43_calib_isotonic_xgb_20260504/20260428-144813/` — **mean_logloss_calibrated = 0.2327**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.676**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h43_ensemble_xgb_blend_w015_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H43）**: **0.15 固定の比較**で `calibration_method` を `none`（H35）から `isotonic` へ戻すと、**mean_logloss_calibrated は悪化**（H35 **0.2295** → H43 **0.2327**）し、**ROI 理由列は改善**（H35 **0.588** → H43 **0.676**）する。いずれも **`min_roi` 未満**で **`decision` は FAIL**である。したがって同一窓では、**校正の有無で logloss と ROI 目的のトレードオフ**が再確認される（正本 TOML は §8.5 どおり変更しない）。

## 3.40 H44 の検証（H43 同型 + `ensemble_lgbm_weight=0.75`）

- **仮説**: 上表 **H44** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_calib_isotonic_xgb_20260505.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_calib_isotonic_xgb_20260505.toml)（H43 と同一の `[period]`・前走・`ensemble`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`calibration_method=isotonic`）。差分は **`ensemble_lgbm_weight=0.75`** のみ（H43 は 0.85）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h44-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_calib_isotonic_xgb_smoke_h44_lgbm_w075_calib_isotonic_xgb_20260505/20260428-155108/` — **mean_logloss_calibrated = 0.2327**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.646**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h44_ensemble_xgb_blend_w015_lgbm_w075_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H44）**: **0.15 固定の比較**で `ensemble_lgbm_weight` を 0.85（H43）から 0.75 へ下げると、**mean_logloss_calibrated は同値**（H43 **0.2327** → H44 **0.2327**）で、**ROI 理由列は悪化**（H43 **0.676** → H44 **0.646**）する。いずれも **`min_roi` 未満**で **`decision` は FAIL**である。したがってこの窓では、`calibration_method=isotonic` 固定下で **LGBM 比率を下げても利得は確認できない**一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.41 H45 の検証（H43 同型 + `ensemble_lgbm_weight=0.95`）

- **仮説**: 上表 **H45** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w095_calib_isotonic_xgb_20260506.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w095_calib_isotonic_xgb_20260506.toml)（H43 と同一の `[period]`・前走・`ensemble`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`calibration_method=isotonic`）。差分は **`ensemble_lgbm_weight=0.95`** のみ（H43 は 0.85）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h45-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w095_calib_isotonic_xgb_smoke_h45_lgbm_w095_calib_isotonic_xgb_20260506/20260428-160826/` — **mean_logloss_calibrated = 0.2333**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.651**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h45_ensemble_xgb_blend_w015_lgbm_w095_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H45）**: **0.15 固定の比較**で `ensemble_lgbm_weight` を 0.85（H43）から 0.95 へ上げると、**mean_logloss_calibrated は悪化**（H43 **0.2327** → H45 **0.2333**）し、**ROI 理由列も悪化**（H43 **0.676** → H45 **0.651**）する。いずれも **`min_roi` 未満**で **`decision` は FAIL**である。したがってこの窓では、`calibration_method=isotonic` 固定下で **LGBM 比率を上側へ振っても利得は確認できない**一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.42 H46 の検証（H43 同型 + `calibration_method=platt`）

- **仮説**: 上表 **H46** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_platt_xgb_20260507.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_platt_xgb_20260507.toml)（H43 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`）。差分は **`calibration_method=platt`** のみ（H43 は `isotonic`）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h46-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_platt_xgb_smoke_h46_calib_platt_xgb_20260507/20260428-162735/` — **mean_logloss_calibrated = 0.2364**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.713**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h46_ensemble_xgb_blend_w015_lgbm_w085_calib_platt_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H46）**: **0.15 固定の比較**で `calibration_method` を `isotonic`（H43）から `platt` へ切り替えると、**mean_logloss_calibrated は悪化**（H43 **0.2327** → H46 **0.2364**）する一方、**ROI 理由列は改善**（H43 **0.676** → H46 **0.713**）する。いずれも **`min_roi` 未満**で **`decision` は FAIL**である。したがって同一窓では、**校正方式で logloss と ROI 目的のトレードオフ**が再確認される（正本 TOML は §8.5 どおり変更しない）。

## 3.43 H47 の検証（H43 同型 + `ranking_aux_weight=0.146875`）

- **仮説**: 上表 **H47** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0146875_ensemble_lgbm_w085_calib_isotonic_xgb_20260508.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0146875_ensemble_lgbm_w085_calib_isotonic_xgb_20260508.toml)（H43 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`calibration_method=isotonic`）。差分は **`ranking_aux_weight=0.146875`** のみ（H43 は 0.15）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h47-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0146875_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h47_blend_w0146875_calib_isotonic_xgb_20260508/20260428-164012/` — **mean_logloss_calibrated = 0.2328**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.666**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h47_ensemble_xgb_blend_w0146875_lgbm_w085_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H47）**: **0.15 近傍の比較**で `ranking_aux_weight` を 0.15（H43）から 0.146875 へ微調整すると、**mean_logloss_calibrated はほぼ同等で僅かに悪化**（H43 **0.2327** → H47 **0.2328**）し、**ROI 理由列も悪化**（H43 **0.676** → H47 **0.666**）する。いずれも **`min_roi` 未満**で **`decision` は FAIL**である。したがってこの窓では、**0.15 近傍の微調整利得は確認できない**一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.44 H48 の検証（H43 同型 + `ranking_aux_weight=0.153125`）

- **仮説**: 上表 **H48** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_isotonic_xgb_20260509.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_isotonic_xgb_20260509.toml)（H43 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`calibration_method=isotonic`）。差分は **`ranking_aux_weight=0.153125`** のみ（H43 は 0.15）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h48-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h48_blend_w0153125_calib_isotonic_xgb_20260509/20260428-165003/` — **mean_logloss_calibrated = 0.2326**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.658**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h48_ensemble_xgb_blend_w0153125_lgbm_w085_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H48）**: **0.15 近傍の比較**で `ranking_aux_weight` を 0.15（H43）から 0.153125 へ微調整すると、**mean_logloss_calibrated は僅かに改善**（H43 **0.2327** → H48 **0.2326**）する一方、**ROI 理由列は悪化**（H43 **0.676** → H48 **0.658**）する。いずれも **`min_roi` 未満**で **`decision` は FAIL**である。したがってこの窓では、**0.15 近傍の上側微調整でも採否改善は確認できない**一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.45 H49 の検証（H43 同型 + `ensemble_include_xgboost=false`）

- **仮説**: 上表 **H49** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_no_xgb_20260510.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_no_xgb_20260510.toml)（H43 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・`calibration_method=isotonic`）。差分は **`ensemble_include_xgboost=false`** のみ（H43 は `true`）。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h49-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_no_xgb_smoke_h49_no_xgb_calib_isotonic_20260510/20260428-170924/` — **mean_logloss_calibrated = 0.2328**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.656**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h49_ensemble_no_xgb_blend_w015_lgbm_w085_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H49）**: **0.15 固定の比較**で `ensemble_include_xgboost` を `true`（H43）から `false` へ切り替えると、**mean_logloss_calibrated は僅かに悪化**（H43 **0.2327** → H49 **0.2328**）し、**ROI 理由列も悪化**（H43 **0.676** → H49 **0.656**）する。いずれも **`min_roi` 未満**で **`decision` は FAIL**である。したがってこの窓では、**XGBoost 脚を外す利得は確認できない**一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.46 H50 の検証（H43 同型 + `ranking_aux_weight=0.14875`）

- **仮説**: 上表 **H50** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014875_ensemble_lgbm_w085_calib_isotonic_xgb_20260511.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014875_ensemble_lgbm_w085_calib_isotonic_xgb_20260511.toml)（H43 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`calibration_method=isotonic`）。差分は **`ranking_aux_weight=0.14875`** のみ。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h50-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014875_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h50_blend_w014875_calib_isotonic_xgb_20260511/20260428-185240/` — **mean_logloss_calibrated = 0.2328**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.676**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h50_ensemble_xgb_blend_w014875_lgbm_w085_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H50）**: **0.15 近傍の比較**で `ranking_aux_weight=0.14875` は、**mean_logloss_calibrated は僅かに悪化**（H43 **0.2327** → H50 **0.2328**）する一方、**ROI 理由列は同値**（H43 **0.676** → H50 **0.676**）である。いずれも **`min_roi` 未満**で **`decision` は FAIL**である。したがってこの窓では、Optuna 提案近傍でも採否改善は確認できない一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.47 H51 の検証（H43 同型 + `ranking_aux_weight=0.15366176145774935`）

- **仮説**: 上表 **H51** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015366176_ensemble_lgbm_w085_calib_isotonic_xgb_20260512.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015366176_ensemble_lgbm_w085_calib_isotonic_xgb_20260512.toml)（H43 と同一の `[period]`・前走・`ensemble`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`calibration_method=isotonic`）。差分は **`ranking_aux_weight=0.15366176145774935`** のみ。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h51-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015366176_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h51_blend_w015366176_calib_isotonic_xgb_20260512/20260428-193307/` — **mean_logloss_calibrated = 0.2326**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.657**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h51_ensemble_xgb_blend_w015366176_lgbm_w085_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H51）**: Optuna 再現点 `ranking_aux_weight=0.15366176145774935` では、**mean_logloss_calibrated は僅かに改善**（H43 **0.2327** → H51 **0.2326**）する一方、**ROI 理由列は悪化**（H43 **0.676** → H51 **0.657**）し、**`decision` は FAIL**である。したがってこの窓では、提案点をそのまま採用しても採否改善は確認できない一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.48 H52 の検証（H48 同型 + `ensemble_lgbm_weight=0.80`）

- **仮説**: 上表 **H52** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w080_calib_isotonic_xgb_20260513.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w080_calib_isotonic_xgb_20260513.toml)（H48 と同一の `[period]`・前走・`ensemble`・`ranking_aux_weight=0.153125`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`calibration_method=isotonic`）。差分は **`ensemble_lgbm_weight=0.80`** のみ。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h52-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w080_calib_isotonic_xgb_smoke_h52_blend_w0153125_lgbm_w080_calib_isotonic_xgb_20260513/20260428-195229/` — **mean_logloss_calibrated = 0.2325**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.599**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h52_ensemble_xgb_blend_w0153125_lgbm_w080_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H52）**: `ensemble_lgbm_weight=0.80` では、**mean_logloss_calibrated は僅かに改善**（H48 **0.2326** → H52 **0.2325**）する一方、**ROI 理由列は大幅悪化**（H48 **0.658** → H52 **0.599**）し、**`decision` は FAIL**である。したがってこの窓では、`ranking_aux_weight=0.153125` 固定下で LGBM 比率を 0.80 へ下げる採否改善は確認できない一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.49 H53 の検証（H48 同型 + `ensemble_lgbm_weight=0.90`）

- **仮説**: 上表 **H53** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w090_calib_isotonic_xgb_20260514.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w090_calib_isotonic_xgb_20260514.toml)（H48 と同一の `[period]`・前走・`ensemble`・`ranking_aux_weight=0.153125`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`・`calibration_method=isotonic`）。差分は **`ensemble_lgbm_weight=0.90`** のみ。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h53-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w090_calib_isotonic_xgb_smoke_h53_blend_w0153125_lgbm_w090_calib_isotonic_xgb_20260514/20260428-200147/` — **mean_logloss_calibrated = 0.2330**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.651**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h53_ensemble_xgb_blend_w0153125_lgbm_w090_calib_isotonic_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H53）**: `ensemble_lgbm_weight=0.90` では、**mean_logloss_calibrated は悪化**（H48 **0.2326** → H53 **0.2330**）し、**ROI 理由列も悪化**（H48 **0.658** → H53 **0.651**）し、**`decision` は FAIL**である。したがってこの窓では、`ranking_aux_weight=0.153125` 固定下で LGBM 比率を 0.90 へ上げる採否改善は確認できない一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 3.50 H54 の検証（H48 同型 + `calibration_method=platt`）

- **仮説**: 上表 **H54** 行参照。
- **TOML**: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_platt_xgb_20260515.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_platt_xgb_20260515.toml)（H48 と同一の `[period]`・前走・`ensemble`・`ranking_aux_weight=0.153125`・`ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true`・`ranking_aux_mode=blend`）。差分は **`calibration_method=platt`** のみ。
- **窓**: **スモーク**は §4 と同一 CLI（`train_start=2024-01-01` … `test_end=2025-03-31`・`seed=42`）で **2026-04-28** 実走済み。
- **再現（定形）**: `uv run task analysis:a2-h54-layer1-smoke`（`env -u DB_*` 前置は a2-h35 と同趣旨）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_platt_xgb_smoke_h54_blend_w0153125_calib_platt_xgb_20260515/20260428-201330/` — **mean_logloss_calibrated = 0.2364**（WF 完了ログ）、`decision` は **FAIL**（`run_meta.json` 理由: ROI 不足 **0.713**）。
- **コード担保**: `tests/unit/test_p45_profitability_toml_load.py::test_layer1_pure_h54_ensemble_xgb_blend_w0153125_lgbm_w085_calib_platt_toml_loads` で **`load_config` 成功**を確認済みである。

**結論（H54）**: `calibration_method=platt` では、**mean_logloss_calibrated は悪化**（H48 **0.2326** → H54 **0.2364**）する一方、**ROI 理由列は改善**（H48 **0.658** → H54 **0.713**）し、**`decision` は FAIL**である。したがってこの窓では、校正方式切替は「logloss 悪化と ROI 改善のトレードオフ」を再確認する一次示唆である（正本 TOML は §8.5 どおり変更しない）。

## 4. 次に進める場合（研究のみ）

- **横断同期（P0 外・2026-04-24）**: [`execution-backlog.md`](../../guide/execution-backlog.md)「P0 以外の前進キュー」（**2026-04-24 棚卸し**・**進行順チェックリスト** 1→2 完了・3 オンデマンド）、[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §4.4、[`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) §8 項 5・§4.2、[`strategy-and-roadmap.md`](../../guide/strategy-and-roadmap.md)、[`results-history.md`](../../history/results-history.md) §6.15、[`p51_workstream_a_ops_rerun_20260423.md`](p51_workstream_a_ops_rerun_20260423.md) §3.4.4、[`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) §8、[`future-work-track.md`](../../spec/future-work-track.md) §8.5。**H12**（`include_burden=false`・2026-04-23 スモーク）は §3.8・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 7。**H13**（`tier2=false`）は §3.9・同 §8.1 行 8。**H14**（`include_cross=true`）は §3.10・同 §8.1 行 9。**H15**（`include_sire_stats=true`）は §3.11・同 §8.1 行 10。**H16**（`include_synthetic=true`）は §3.12・同 §8.1 行 11。**H17**（マイニング結合+`include_mining`）は §3.13・同 §8.1 行 12。**H18**（`include_expanded`）は §3.14・同 §8.1 行 13。**H19**（interval のみ + `prev_k` パイロット）は §3.15・同 §8.1 行 14。**H20**（`ranking_aux` blend 0.15）は §3.16・同 §8.1 行 15。**H21**（`ranking_aux` blend 0.10）は §3.17・同 §8.1 行 16。**H22**（`ranking_aux` blend 0.20）は §3.18・同 §8.1 行 17。**H23**（`ranking_aux` blend 0.05）は §3.19・同 §8.1 行 18。**H24**（`ranking_aux` blend 0.175）は §3.20・同 §8.1 行 19。**H25**（`ranking_aux` blend 0.125）は §3.21・同 §8.1 行 20。**H26**（`ranking_aux` blend 0.1375）は §3.22・同 §8.1 行 21。**H27**（H20 同型 + `roi_proxy_weight_mode=linear`）は §3.23・同 §8.1 行 22。**H28**（H20 同型 + `roi_proxy_weight_mode=sqrt`）は §3.24・同 §8.1 行 23。**H29**（H20 同型 + `calibration_method=platt`）は §3.25・同 §8.1 行 24。**H30**（H20 同型 + `calibration_method=none`）は §3.26・同 §8.1 行 25。**H31**（H20 同型 + `ensemble=true`）は §3.27・同 §8.1 行 26。**H32**（H31 同型 + `ensemble_lgbm_weight=0.75`）は §3.28・同 §8.1 行 27。**H33**（H32 同型 + `ensemble_lgbm_weight=0.85`）は §3.29・同 §8.1 行 28。**H34**（H33 同型 + `calibration_method=none`）は §3.30・同 §8.1 行 29。**H35**（H34 同型 + `ensemble_include_xgboost=true`）は §3.31・同 §8.1 行 30。**H36**（H35 同型 + `ranking_aux_mode=none`）は §3.32・同 §8.1 行 31。**H37**（H35 三脚同型 + `ranking_aux_weight=0.10`）は §3.33・同 §8.1 行 32。**H38**（H35 三脚同型 + `ranking_aux_weight=0.125`）は §3.34・同 §8.1 行 33。**H39**（H35 三脚同型 + `ranking_aux_weight=0.1375`）は §3.35・同 §8.1 行 34。**H40**（H35 三脚同型 + `ranking_aux_weight=0.1125`）は §3.36・同 §8.1 行 35。**H41**（H35 三脚同型 + `ranking_aux_weight=0.13125`）は §3.37・同 §8.1 行 36。**H42**（H35 三脚同型 + `ranking_aux_weight=0.14375`）は §3.38・同 §8.1 行 37。**H43**（H35 三脚同型 + `ranking_aux_weight=0.15` 固定 + `calibration_method=isotonic`）は §3.39・同 §8.1 行 38。**H44**（H43 同型 + `ensemble_lgbm_weight=0.75`）は §3.40・同 §8.1 行 39。**H45**（H43 同型 + `ensemble_lgbm_weight=0.95`）は §3.41・同 §8.1 行 40。**H46**（H43 同型 + `calibration_method=platt`）は §3.42・同 §8.1 行 41。

- **H2/H3**: 別窓・フル期間での再採は **仮説が変わる場合のみ**（コスト大）。スモーク結果は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 を正本とする。
- **H4**: 新たなメタ runner 実走は不要。**§7.9〜§7.10 の表を再解釈する**だけで足りる。
- **新仮説**: 1 仮説につき **別証跡 1 枚**（[`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §6）。
- **H5**: 上記 §3.1 まで実施済み。追加の本番寄せは不要。
- **H6**: 上記 §3.2 まで実施済み。
- **H7**: 上記 §3.3 まで実施済み。**H6/H7 以降のシード掃引**はコスト対効果が低いため、**仮説が変わる場合のみ**。
- **H8**: 上記 §3.4 まで実施済み（`include_interval_days` スイッチは **本番外**の研究用。正本 TOML は §8.5 のとおり変更しない）。
- **H9**: 上記 §3.5 まで実施済み（`include_prev_speed_nishida` … **1 列単位**スイッチは **本番外**の研究用。正本 TOML は §8.5 のとおり変更しない）。
- **H10** / **H11**: 上記 §3.6 / §3.7 まで実施済み（**前走スカラー 3 列の単列除外**は **いずれも対照より悪化**・H10 が最大）。**同一窓での追加の「列を 1 本ずつ外す」ablation**は、**新仮説**（例: 相互作用・別ブロック）を立てたときに限る。
- **H12**: 上記 §3.8 まで実施済み（**負荷ブロック除外**・`include_burden=false` は対照より logloss **わずかに悪化**）。
- **H13**: 上記 §3.9 まで実施済み（**Tier2 ブロック除外**・`tier2=false` は対照より logloss **悪化**）。
- **H14**: 上記 §3.10 まで実施済み（**クロスブロック追加**・`include_cross=true` は対照より logloss **わずかに悪化**）。
- **H15**: 上記 §3.11 まで実施済み（**種牡馬 PiT 成績ブロック追加**・`include_sire_stats=true` は対照より logloss **わずかに改善**、`decision` は **FAIL**）。
- **H16**: 上記 §3.12 まで実施済み（**合成ブロック ON**・`include_synthetic=true`・禁止列除く **3 列**が有効。対照より logloss **大改善**、同窓 `decision` **PASS**。**正本差し替えは §8.5 どおり別プロセス**）。
- **H17**: 上記 §3.13 まで実施済み（**DM/TM マイニング予測結合 + `include_mining`**。対照より logloss **改善**、`decision` **FAIL**）。
- **H18**: 上記 §3.14 まで実施済み（**`include_expanded=true`**。対照より logloss **わずかに悪化**、`decision` **FAIL**）。
- **H19**: 上記 §3.15 まで実施済み（**`include_prev_scalar_block=false` かつ `include_prev_k_pilot=true`**。§8.1 行1 より改善・対照と同水準・行2 より劣る、`decision` **FAIL**）。
- **H20**: 上記 §3.16 まで実施済み（**`ranking_aux_mode=blend`**・**weight=0.15**・対照より logloss 改善・行2 よりわずかに良い、`decision` **FAIL**）。
- **H21**: 上記 §3.17 まで実施済み（**`ranking_aux_mode=blend`**・**weight=0.10**・対照より logloss わずかに改善・H20 より劣る・行2 とほぼ同水準、`decision` **FAIL**）。
- **H22**: 上記 §3.18 まで実施済み（**`ranking_aux_mode=blend`**・**weight=0.20**・H20 より logloss 改善・ROI は H21 より悪化、`decision` **FAIL**）。
- **H23**: 上記 §3.19 まで実施済み（**`ranking_aux_mode=blend`**・**weight=0.05**・対照より logloss わずかに改善・H21 より劣る、`decision` **FAIL**）。
- **H24**: 上記 §3.20 まで実施済み（**`ranking_aux_mode=blend`**・**weight=0.175**・H20 より logloss 改善・H22 より劣る・ROI は H22 より悪化、`decision` **FAIL**）。
- **H25**: 上記 §3.21 まで実施済み（**`ranking_aux_mode=blend`**・**weight=0.125**・H21 より logloss わずかに改善・H20 より劣る・ROI ≈0.687、`decision` **FAIL**）。
- **H26**: 上記 §3.22 まで実施済み（**`ranking_aux_mode=blend`**・**weight=0.1375**・H25 より logloss わずかに改善・H20 より劣る・ROI ≈0.635、`decision` **FAIL**）。
- **H27**: 上記 §3.23 まで実施済み（**H20 同型** + **`roi_proxy_weight_mode=linear`**・H20 より logloss **悪化**（0.2463 vs 0.2336）・ROI ≈0.657、`decision` **FAIL**）。
- **H28**: 上記 §3.24 まで実施済み（**H20 同型** + **`roi_proxy_weight_mode=sqrt`**・H20 より logloss **悪化**（0.2403 vs 0.2336）・**H27 より改善**（0.2403 vs 0.2463）・ROI ≈0.858、`decision` **FAIL**）。
- **H29**: 上記 §3.25 まで実施済み（**H20 同型** + **`calibration_method=platt`**・H20（`isotonic`）より校正 logloss **悪化**（0.2364 vs 0.2336）・ROI ≈0.713、`decision` **FAIL**）。
- **H30**: 上記 §3.26 まで実施済み（**H20 同型** + **`calibration_method=none`**・集約 **0.2299** は素 logloss・H20 実走 fold 加重の素 **≈0.2314** よりわずかに良い一方 ROI **≈0.569**（H20 **≈0.619**）・`decision` **FAIL**）。
- **H31**: 上記 §3.27 まで実施済み（**H20 同型** + **`ensemble=true`**・**0.2317**・H20 より logloss 改善・ROI **`run_meta` ≈0.785**（H20 **≈0.619**）だが **`decision` は FAIL**）。
- **H32**: 上記 §3.28 まで実施済み（**H31 同型** + **`ensemble_lgbm_weight=0.75`**・**0.2324**・H31 より logloss 悪化・ROI **≈0.693**（H31 **≈0.785**）・`decision` **FAIL**）。
- **H33**: 上記 §3.29 まで実施済み（**H32 同型** + **`ensemble_lgbm_weight=0.85`**・**0.2298**・H32 より logloss 改善・H31 より logloss 改善・ROI **≈0.741**（H32 **≈0.693**・H31 **≈0.785**）・`decision` **FAIL**）。
- **H34**: 上記 §3.30 まで実施済み（**H33 同型** + **`calibration_method=none`**・**0.2276**・H33 より logloss 改善・ROI **≈0.714**（H33 **≈0.741**）・`decision` **FAIL**）。
- **H35**: §3.31・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 30まで実施済み（**2026-04-27** スモーク・**0.2295**・ROI **≈0.588**・`decision` **FAIL**・H34 比で logloss/ROI 悪化）。
- **H36**: §3.32・同 §8.1 行 31まで実施済み（**2026-04-28** スモーク・**0.2310**・ROI 理由 **0.560**・`decision` **FAIL**・H35 比で logloss/ROI 悪化）。
- **H37**: §3.33・同 §8.1 行 32まで実施済み（**2026-04-28** スモーク・**0.2299**・ROI 理由 **0.604**・`decision` **FAIL**・H35 比で logloss わずかに悪化・ROI プロキシは改善）。
- **H38**: §3.34・同 §8.1 行 33まで実施済み（**2026-04-28** スモーク・**0.2297**・ROI 理由 **0.598**・`decision` **FAIL**・H35 比で logloss わずかに悪化・ROI プロキシは改善・H37 比で logloss 改善・ROI は劣化）。
- **H39**: §3.35・同 §8.1 行 34まで実施済み（**2026-04-28** スモーク・**0.2296**・ROI 理由 **0.590**・`decision` **FAIL**・H35 比で logloss わずかに悪化・ROI プロキシはわずかに改善・H38 比で logloss 改善・ROI は劣化）。
- **H40**: §3.36・同 §8.1 行 35まで実施済み（**2026-04-28** スモーク・**0.2298**・ROI 理由 **0.600**・`decision` **FAIL**・H37 と H38 の間に logloss・ROI が位置づく）。
- **H41**: §3.37・同 §8.1 行 36まで実施済み（**2026-04-28** スモーク・**0.2297**（H38 と同値）・ROI 理由 **0.597**・`decision` **FAIL**・ROI は H38 と H39 の間）。
- **H42**: §3.38・同 §8.1 行 37まで実施済み（**2026-04-28** スモーク・**0.2296**（H39 と同値）・ROI 理由 **0.588**・`decision` **FAIL**・logloss は H39 と同桁・ROI は H35 と同値）。
- **H43**: §3.39・同 §8.1 行 38まで実施済み（**2026-04-28** スモーク・**0.2327**・ROI 理由 **0.676**・`decision` **FAIL**・`ranking_aux_weight=0.15` 固定で `calibration_method` の [model] 別次元比較）。
- **H44**: §3.40・同 §8.1 行 39まで実施済み（**2026-04-28** スモーク・**0.2327**・ROI 理由 **0.646**・`decision` **FAIL**・`ranking_aux_weight=0.15` と `calibration_method=isotonic` 固定で `ensemble_lgbm_weight` の [model] 別次元比較）。
- **H45**: §3.41・同 §8.1 行 40まで実施済み（**2026-04-28** スモーク・**0.2333**・ROI 理由 **0.651**・`decision` **FAIL**・`ranking_aux_weight=0.15` と `calibration_method=isotonic` 固定で `ensemble_lgbm_weight` の上側（0.95）比較）。
- **H46**: §3.42・同 §8.1 行 41まで実施済み（**2026-04-28** スモーク・**0.2364**・ROI 理由 **0.713**・`decision` **FAIL**・`ranking_aux_weight=0.15` と `ensemble_lgbm_weight=0.85` 固定で `calibration_method` の `isotonic` / `platt` 比較）。
- **H47**: §3.43・同 §8.1 行 42まで実施済み（**2026-04-28** スモーク・**0.2328**・ROI 理由 **0.666**・`decision` **FAIL**・`calibration_method=isotonic` と `ensemble_lgbm_weight=0.85` 固定で `ranking_aux_weight` の 0.15 近傍再微調整）。
- **H48**: §3.44・同 §8.1 行 43まで実施済み（**2026-04-28** スモーク・**0.2326**・ROI 理由 **0.658**・`decision` **FAIL**・`calibration_method=isotonic` と `ensemble_lgbm_weight=0.85` 固定で `ranking_aux_weight` の 0.15 近傍再微調整（上側）。
- **H49**: §3.45・同 §8.1 行 44まで実施済み（**2026-04-28** スモーク・**0.2328**・ROI 理由 **0.656**・`decision` **FAIL**・`ranking_aux_weight=0.15` 固定で `ensemble_include_xgboost` の有無比較）。
- **H50**: §3.46・同 §8.1 行 45まで実施済み（**2026-04-28** スモーク・**0.2328**・ROI 理由 **0.676**・`decision` **FAIL**・`calibration_method=isotonic` と `ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true` 固定で Optuna 提案近傍の `ranking_aux_weight` 手動検証）。
- **H51**: §3.47・同 §8.1 行 46まで実施済み（**2026-04-28** スモーク・**0.2326**・ROI 理由 **0.657**・`decision` **FAIL**・`calibration_method=isotonic` と `ensemble_lgbm_weight=0.85`・`ensemble_include_xgboost=true` 固定で Optuna 再現提案点 `ranking_aux_weight=0.15366176145774935` を手動検証）。
- **H52**: §3.48・同 §8.1 行 47まで実施済み（**2026-04-28** スモーク・**0.2325**・ROI 理由 **0.599**・`decision` **FAIL**・`ranking_aux_weight=0.153125` と `calibration_method=isotonic` 固定で `ensemble_lgbm_weight=0.80` の別次元検証）。
- **H53**: §3.49・同 §8.1 行 48まで実施済み（**2026-04-28** スモーク・**0.2330**・ROI 理由 **0.651**・`decision` **FAIL**・`ranking_aux_weight=0.153125` と `calibration_method=isotonic` 固定で `ensemble_lgbm_weight=0.90` の別次元検証）。
- **H54**: §3.50・同 §8.1 行 49まで実施済み（**2026-04-28** スモーク・**0.2364**・ROI 理由 **0.713**・`decision` **FAIL**・`ranking_aux_weight=0.153125` と `ensemble_lgbm_weight=0.85` 固定で `calibration_method=platt` の別次元検証）。

## 5. 改訂履歴

| 日付       | 内容                                                                                                                                                                                                                                                                                                 |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-24 | 初版（H1〜H4・H1 CSV 突合）                                                                                                                                                                                                                                                                          |
| 2026-04-24 | H5 追加・§3.1 スモーク結果（フラグ除去は logloss 悪化、コードは非採用）                                                                                                                                                                                                                              |
| 2026-04-24 | H6 追加・§3.2（`seed=43` で §8.1 順序再現・3 実走）                                                                                                                                                                                                                                                  |
| 2026-04-24 | H7 追加・§3.3（`seed=41` で同順序・3 実走）                                                                                                                                                                                                                                                          |
| 2026-04-24 | §4: P0 外の横断同期（バックログ・仕様・履歴・p51 §3.4.4）への索引を追記                                                                                                                                                                                                                              |
| 2026-04-24 | H8・§3.4（`include_interval_days=false` スモーク・対照より logloss わずかに悪化）                                                                                                                                                                                                                    |
| 2026-04-24 | H9・§3.5（`include_prev_speed_nishida=false` スモーク・対照より logloss 悪化）・`get_feature_columns` 1 列単位スイッチ                                                                                                                                                                               |
| 2026-04-24 | H10・§3.6（`include_prev_position=false`）・H11・§3.7（`include_prev_last_3f=false`）スモーク                                                                                                                                                                                                        |
| 2026-04-23 | **H12**・§3.8（`include_burden=false`・前走ブロック対照のまま）スモーク。§8.1 行 7・横断索引 **H1〜H12**                                                                                                                                                                                             |
| 2026-04-23 | **H13**・§3.9（`tier2=false`）スモーク。§8.1 行 8・横断索引 **H1〜H13**                                                                                                                                                                                                                              |
| 2026-04-23 | **H14**・§3.10（`include_cross=true`）スモーク。§8.1 行 9・横断索引 **H1〜H14**                                                                                                                                                                                                                      |
| 2026-04-24 | **H15**・§3.11（`include_sire_stats=true`）スモーク。§8.1 行 10・横断索引 **H1〜H15**                                                                                                                                                                                                                |
| 2026-04-24 | **H16**・§3.12（`include_synthetic=true`）スモーク。§8.1 行 11・横断索引 **H1〜H16**（禁止JSON下で市場系2列は学習外・残り3列が有効）                                                                                                                                                                 |
| 2026-04-24 | **H17**・§3.13（`include_mining_predictions`+`include_mining`）スモーク。§8.1 行 12・横断索引 **H1〜H17**                                                                                                                                                                                            |
| 2026-04-24 | **H18**・§3.14（`include_expanded=true`）スモーク。§8.1 行 13・横断索引 **H1〜H18**                                                                                                                                                                                                                  |
| 2026-04-24 | §4: `execution-backlog` 棚卸し・`future-work-track` §8.5・`p51_p5_1` §8 を索引に追加                                                                                                                                                                                                                 |
| 2026-04-24 | §4: `execution-backlog`「進行順チェックリスト」・`future-work-track` §9 項 0                                                                                                                                                                                                                         |
| 2026-04-24 | **H19**・§3.15・仮説表 **H19**・`a2_prev_scalars` §8.1 行 14（interval のみ + `prev_k` パイロット）                                                                                                                                                                                                  |
| 2026-04-24 | **H20**・§3.16・仮説表 **H20**・`a2_prev_scalars` §8.1 行 15（`ranking_aux` blend 0.15）                                                                                                                                                                                                             |
| 2026-04-24 | **H21**・§3.17・仮説表 **H21**・`a2_prev_scalars` §8.1 行 16（`ranking_aux` blend 0.10・weight 感度）                                                                                                                                                                                                |
| 2026-04-24 | **H22**・§3.18・仮説表 **H22**・`a2_prev_scalars` §8.1 行 17（`ranking_aux` blend 0.20・weight 感度高側）                                                                                                                                                                                            |
| 2026-04-24 | **H23**・§3.19・仮説表 **H23**・`a2_prev_scalars` §8.1 行 18（`ranking_aux` blend 0.05・weight 感度最低側）                                                                                                                                                                                          |
| 2026-04-24 | **H24**・§3.20・仮説表 **H24**・`a2_prev_scalars` §8.1 行 19（`ranking_aux` blend 0.175・H20–H22 補間）・TOML `..._w0175_20260424.toml`                                                                                                                                                              |
| 2026-04-25 | **H25**・§3.21・仮説表 **H25**・`a2_prev_scalars` §8.1 行 20（`ranking_aux` blend 0.125・H21–H20 補間）・TOML `..._w0125_20260425.toml`                                                                                                                                                              |
| 2026-04-26 | **H26**・§3.22・仮説表 **H26**・`a2_prev_scalars` §8.1 行 21（`ranking_aux` blend 0.1375・H25–H20 中点）・TOML `..._w01375_20260426.toml`                                                                                                                                                            |
| 2026-04-26 | **H27**・§3.23・仮説表 **H27**・`a2_prev_scalars` §8.1 行 22（`roi_proxy_weight_mode=linear`・H20 同型）・TOML `..._roi_proxy_linear_20260426.toml`                                                                                                                                                  |
| 2026-04-26 | **H28**・§3.24・仮説表 **H28**・`a2_prev_scalars` §8.1 行 23（`roi_proxy_weight_mode=sqrt`・H20 同型）・TOML `..._roi_proxy_sqrt_20260426.toml`                                                                                                                                                      |
| 2026-04-26 | **H29**・§3.25・仮説表 **H29**・`a2_prev_scalars` §8.1 行 24（`calibration_method=platt`・H20 同型）・TOML `..._calib_platt_20260426.toml`                                                                                                                                                           |
| 2026-04-26 | **H30**・§3.26・仮説表 **H30**・`a2_prev_scalars` §8.1 行 25（`calibration_method=none`・H20 同型）・TOML `..._calib_none_20260426.toml`                                                                                                                                                             |
| 2026-04-25 | **H31**・§3.27・仮説表 **H31**・`a2_prev_scalars` §8.1 行 26（`ensemble=true`・H20 同型）・TOML `..._ensemble_20260426.toml`                                                                                                                                                                         |
| 2026-04-25 | **H32**・§3.28・仮説表 **H32**・`a2_prev_scalars` §8.1 行 27（`ensemble_lgbm_weight=0.75`・H31 同型）・TOML `..._ensemble_lgbm_w075_20260426.toml`                                                                                                                                                   |
| 2026-04-26 | **H33**・§3.29・仮説表 **H33**・`a2_prev_scalars` §8.1 行 28（`ensemble_lgbm_weight=0.85`・H32 同型）・TOML `..._ensemble_lgbm_w085_20260426.toml`                                                                                                                                                   |
| 2026-04-26 | **H34**・§3.30・仮説表 **H34**・`a2_prev_scalars` §8.1 行 29（`calibration_method=none`・H33 同型）・TOML `..._ensemble_lgbm_w085_calib_none_20260426.toml`                                                                                                                                          |
| 2026-04-26 | **H35**・§3.31・仮説表 **H35**・`a2_prev_scalars` §8.1 行 30（`ensemble_include_xgboost=true`・H34 同型）・TOML `..._ensemble_lgbm_w085_calib_none_xgb_20260426.toml`・`test_layer1_pure_h35_ensemble_xgb_calib_none_toml_loads`                                                                     |
| 2026-04-27 | §3.31・`task analysis:a2-h35-layer1-smoke` を `pyproject.toml` に追加。ローカル `DB_*` 上書き時は `127.0.0.1:5432` **拒否**。`env -u DB_*` + LAN で **H35 スモーク完走**（`run_dir` `.../20260427-003800/`・**0.2295**）・§8.1 行 30 数値同期                                                        |
| 2026-04-28 | **H36**・§3.32・仮説表 **H36**・`a2_prev_scalars` §8.1 行 31（H35 同型 + `ranking_aux_mode=none`）・TOML `..._xgb_no_ranking_aux_20260428.toml` ・`task analysis:a2-h36-layer1-smoke` ・`test_layer1_pure_h36_...` ・スモーク **0.2310** ・ROI 理由 0.560                                            |
| 2026-04-28 | **H37**・§3.33・仮説表 **H37**・`a2_prev_scalars` §8.1 行 32（H35 三脚同型 + `ranking_aux_weight=0.10`）・TOML `..._blend_w010_..._xgb_20260429.toml` ・`task analysis:a2-h37-layer1-smoke` ・`test_layer1_pure_h37_...` ・スモーク **0.2299** ・ROI 理由 0.604                                      |
| 2026-04-28 | **H38**・§3.34・仮説表 **H38**・`a2_prev_scalars` §8.1 行 33（H35 三脚同型 + `ranking_aux_weight=0.125`）・TOML `..._blend_w0125_..._xgb_20260429.toml` ・`task analysis:a2-h38-layer1-smoke` ・`test_layer1_pure_h38_...` ・スモーク **0.2297** ・ROI 理由 0.598                                    |
| 2026-04-28 | **H39**・§3.35・仮説表 **H39**・`a2_prev_scalars` §8.1 行 34（H35 三脚同型 + `ranking_aux_weight=0.1375`・H38〜H35 中点）・TOML `..._blend_w01375_..._xgb_20260430.toml` ・`task analysis:a2-h39-layer1-smoke` ・`test_layer1_pure_h39_...` ・スモーク **0.2296** ・ROI 理由 0.590                   |
| 2026-04-28 | **H40**・§3.36・仮説表 **H40**・`a2_prev_scalars` §8.1 行 35（H35 三脚同型 + `ranking_aux_weight=0.1125`・H37〜H38 中点）・TOML `..._blend_w01125_..._xgb_20260501.toml` ・`task analysis:a2-h40-layer1-smoke` ・`test_layer1_pure_h40_...` ・スモーク **0.2298** ・ROI 理由 0.600                   |
| 2026-04-28 | **H41**・§3.37・仮説表 **H41**・`a2_prev_scalars` §8.1 行 36（H35 三脚同型 + `ranking_aux_weight=0.13125`・H38〜H39 中点）・TOML `..._blend_w013125_..._xgb_20260502.toml` ・`task analysis:a2-h41-layer1-smoke` ・`test_layer1_pure_h41_...` ・スモーク **0.2297** ・ROI 理由 0.597                 |
| 2026-04-28 | **H42**・§3.38・仮説表 **H42**・`a2_prev_scalars` §8.1 行 37（H35 三脚同型 + `ranking_aux_weight=0.14375`・H39〜H35 中点）・TOML `..._blend_w014375_..._xgb_20260503.toml` ・`task analysis:a2-h42-layer1-smoke` ・`test_layer1_pure_h42_...` ・スモーク **0.2296** ・ROI 理由 0.588                 |
| 2026-04-28 | **H43**・§3.39・仮説表 **H43**・`a2_prev_scalars` §8.1 行 38（H35 三脚同型 + `ranking_aux_weight=0.15` 固定 + `calibration_method=isotonic`）・TOML `..._calib_isotonic_xgb_20260504.toml` ・`task analysis:a2-h43-layer1-smoke` ・`test_layer1_pure_h43_...` ・スモーク **0.2327** ・ROI 理由 0.676 |
| 2026-04-28 | **H44**・§3.40・仮説表 **H44**・`a2_prev_scalars` §8.1 行 39（H43 同型 + `ensemble_lgbm_weight=0.75`）・TOML `..._w075_calib_isotonic_xgb_20260505.toml` ・`task analysis:a2-h44-layer1-smoke` ・`test_layer1_pure_h44_...` ・スモーク **0.2327** ・ROI 理由 0.646                                   |
| 2026-04-28 | **H45**・§3.41・仮説表 **H45**・`a2_prev_scalars` §8.1 行 40（H43 同型 + `ensemble_lgbm_weight=0.95`）・TOML `..._w095_calib_isotonic_xgb_20260506.toml` ・`task analysis:a2-h45-layer1-smoke` ・`test_layer1_pure_h45_...` ・スモーク **0.2333** ・ROI 理由 0.651                                   |

| 2026-04-28 | **H46**・§3.42・仮説表 **H46**・`a2_prev_scalars` §8.1 行 41（H43 同型 + `calibration_method=platt`）・TOML `..._w085_calib_platt_xgb_20260507.toml` ・`task analysis:a2-h46-layer1-smoke` ・`test_layer1_pure_h46_...` ・スモーク **0.2364** ・ROI 理由 0.713 |

| 2026-04-28 | **H47**・§3.43・仮説表 **H47**・`a2_prev_scalars` §8.1 行 42（H43 同型 + `ranking_aux_weight=0.146875`）・TOML `..._w0146875_ensemble_lgbm_w085_calib_isotonic_xgb_20260508.toml` ・`task analysis:a2-h47-layer1-smoke` ・`test_layer1_pure_h47_...` ・スモーク **0.2328** ・ROI 理由 0.666 |

| 2026-04-28 | **H48**・§3.44・仮説表 **H48**・`a2_prev_scalars` §8.1 行 43（H43 同型 + `ranking_aux_weight=0.153125`）・TOML `..._w0153125_ensemble_lgbm_w085_calib_isotonic_xgb_20260509.toml` ・`task analysis:a2-h48-layer1-smoke` ・`test_layer1_pure_h48_...` ・スモーク **0.2326** ・ROI 理由 0.658 |

| 2026-04-28 | **H49**・§3.45・仮説表 **H49**・`a2_prev_scalars` §8.1 行 44（H43 同型 + `ensemble_include_xgboost=false`）・TOML `..._w085_calib_isotonic_no_xgb_20260510.toml` ・`task analysis:a2-h49-layer1-smoke` ・`test_layer1_pure_h49_...` ・スモーク **0.2328** ・ROI 理由 0.656 |

| 2026-04-28 | **H50**・§3.46・仮説表 **H50**・`a2_prev_scalars` §8.1 行 45（H43 同型 + `ranking_aux_weight=0.14875`）・TOML `..._w014875_ensemble_lgbm_w085_calib_isotonic_xgb_20260511.toml` ・`task analysis:a2-h50-layer1-smoke` ・`test_layer1_pure_h50_...` ・スモーク **0.2328** ・ROI 理由 0.676 |

| 2026-04-28 | **H51**・§3.47・仮説表 **H51**・`a2_prev_scalars` §8.1 行 46（H43 同型 + `ranking_aux_weight=0.15366176145774935`）・TOML `..._w015366176_ensemble_lgbm_w085_calib_isotonic_xgb_20260512.toml` ・`task analysis:a2-h51-layer1-smoke` ・`test_layer1_pure_h51_...` ・スモーク **0.2326** ・ROI 理由 0.657 |

| 2026-04-28 | **H52**・§3.48・仮説表 **H52**・`a2_prev_scalars` §8.1 行 47（H48 同型 + `ensemble_lgbm_weight=0.80`）・TOML `..._w0153125_ensemble_lgbm_w080_calib_isotonic_xgb_20260513.toml` ・`task analysis:a2-h52-layer1-smoke` ・`test_layer1_pure_h52_...` ・スモーク **0.2325** ・ROI 理由 0.599 |

| 2026-04-28 | **H53**・§3.49・仮説表 **H53**・`a2_prev_scalars` §8.1 行 48（H48 同型 + `ensemble_lgbm_weight=0.90`）・TOML `..._w0153125_ensemble_lgbm_w090_calib_isotonic_xgb_20260514.toml` ・`task analysis:a2-h53-layer1-smoke` ・`test_layer1_pure_h53_...` ・スモーク **0.2330** ・ROI 理由 0.651 |

| 2026-04-28 | **H54**・§3.50・仮説表 **H54**・`a2_prev_scalars` §8.1 行 49（H48 同型 + `calibration_method=platt`）・TOML `..._w0153125_ensemble_lgbm_w085_calib_platt_xgb_20260515.toml` ・`task analysis:a2-h54-layer1-smoke` ・`test_layer1_pure_h54_...` ・スモーク **0.2364** ・ROI 理由 0.713 |
