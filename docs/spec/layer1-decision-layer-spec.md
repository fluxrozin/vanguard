# Layer1（能力予測）と Decision（買い判断）の分離 — 1 ページ仕様（2026-04-23）

## 1. 目的

異種アンサンブル等の結果から、**同一特徴・高相関のままモデル脚を増やしても logloss が伸びない**局面に入った。以降は **「勝率 $P$ を当てる Layer1」**と **「市場オッズと対峙し買うかを決める層」**を混同しないことで、**タイムトラベル・リーク**と **目的関数のズレ**（logloss vs ROI）を制御する。

本書は **実装前に固定する境界条件** の正本とする。コードの物理配置（`vanguard.analysis.*`）は本書の用語「Meta」「Decision」と 1:1 対応しない場合があるが、**データ契約**は本書を優先する。

## 1.1 主軸としての位置づけ（2026-04-23）

プロジェクトの **メインエンジニアリング軸** を本書に置く。意図は次のとおりである。

1. **Layer1 純粋レーン**（§4）を、新規 Walk-Forward・本番近似検証の **既定の安全柵**として使う（`layer1_pure`・禁止 JSON・棚卸し）。
2. **Decision（§2・本番判断は未配線）** を、市場と対峙する処理の **正規の置き場**として設計する。学習用 v0 行列は `decision_contract.py` / `decision_dataset.py`（`scripts/build_decision_dataset.py`）。**v0.1** 拡張列（§2.1）は**オプトイン**の研究用・Shadow 用であり、Layer1 学習特徴には**載せない**。ベースライン評価用の簡易学習は `decision_stub_train.py`（本番置換ではない）。Meta の入力に市場列を増やす場合は **§3 の非対称表**と矛盾しないことを先に合議する（チェックリスト: `docs/analysis/evidence/meta_market_column_boundary_20260423.md`）。
3. **特徴量選択・メタ鎖・週次 P0**（`feature-selection-protocol.md`・`execution-backlog.md`）は **運用品質のゲート**として継続するが、**Layer1 に確定後情報や市場代理を混ぜる拡張**は、本書の手順を踏まえない限り主軸から外れる。

キュー上の宣言は `docs/guide/execution-backlog.md` の「メインエンジニアリング軸」節と同期する。

## 2. 用語

| 用語                         | 役割                                                                                                           | オッズを見るか                                                                          |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| **Layer1**                   | 出走馬・レース条件・過走など **競技情報** から勝率に近いスコアを学習する（現状は主に LightGBM + 任意の補助）。 | **原則見ない**（純粋レーン）。実験遺産として `include_odds=true` の TOML は別枠とする。 |
| **Meta（既存）**             | 複数 Layer1 系出力の統合・校正など **確率の処理**（`meta_model_runner` / `build_meta_dataset` 周辺）。         | 現仕様は入力列に依存。**将来、市場列を含めるなら本書 §3 の非対称表と整合させる**。      |
| **Decision（研究・Shadow）** | Layer1 の $P$、**発走前スナップのオッズ**、期待値等から **買う／買わない** や資金配分を決める。                | **ここで初めて市場と対峙する**。本番 predict 未配線。                                   |

「Meta の延長で済ませるか / `decision_*` として別モジュールに切るか」は実装フェーズで決めるが、**ログ・成果物・TOML の `run.name` はレーンを混ぜない**。

### 2.1 Decision 行スキーマ（v0 正本・v0.1 オプション）

- **正本**はコードの `src/vanguard/analysis/decision_contract.py` である。列の完全順は `decision_dataset_v0_column_order`（v0）および `decision_dataset_v0_1_column_order`（v0.1）。JSON 出典は `uv run task analysis:build-decision-dataset-schema`（`v0_1` ブロック同梱）。
- **v0** は、馬キー、Layer1 由来勝率（プレースホルダ名 `layer1_p_win`）、**発走前**に定義するオッズ・分タグ、派生（インプライド、ギャップ、EV、出走頭数）、**確定後**の教師（損益・ROI）を含む。§3 の 2 行表と整合させる。`build_decision_dataset_from_predictions`（既定 `include_v0_1_extras=False`）が v0 行列の組み立てに相当する。
- **v0.1（R&D オプトイン）**は v0 に、Layer1 行のオッズ監査列 `odds_layer1_backtest` および、Layer1 行と発走前の対数差 `log_odds_layer1_over_pre_race_db` を**ラベル手前**に加える。これらは **Layer1 学習用 `get_feature_columns` には入れない**（Decision / Shadow 専用）。`build_decision_dataset_from_predictions(..., include_v0_1_extras=True)`・`decision_stub_train` / `decision_train` の `feature_set=v0_1`・`decision_scorer`・R&D スモーク `scripts/phase_a_decision_r_d_smoke.py`（`analysis:phase-a-decision-r-d-smoke`）の対象。DB 同梱 `db_pre_race_odds` 等の入出力境界は `docs/analysis/evidence/layer1_predictions_db_columns_bundle_outline_20260424.md` を正本の補助とする。
- **本番** walk-forward 既定や `profitability_runner` への**自動**差し込みの要否は別合議（`execution-backlog`・`meta_market_column_boundary_20260423`）。
- **v0.2（P5・Plan §5.5.2）**は v0.1 に Zone Doctrine / signed KL 列を加える。正本列順は `decision_dataset_v0_2_column_order()`。学習用 **feature_set**（`decision_train.FeatureSet`）は次のとおり。

| feature_set              | 学習列数 | 追加列（v0.1 比）                                                                      |
| ------------------------ | -------- | -------------------------------------------------------------------------------------- |
| `v0_2`                   | 15       | `rank_ratio`・`zone_ord`・`implied_prob_normalized`・`signed_kl`・`kl_zone_multiplier` |
| `v0_2_race_meta`         | 18       | 上記 + race-meta 3 列（`pace_scenario_*` 等）                                          |
| `v0_2_pre_off`           | 17       | 上記 + Pre-Off 2 列（`body_weight_today_z`・`odds_flow_signed`）                       |
| `v0_2_race_meta_pre_off` | 20       | race-meta + Pre-Off 併載                                                               |

- v0.2 系は **Layer1 学習禁止**（§2.2 表・`banned_feature_columns.json`）。`build_decision_dataset_from_predictions(..., include_v0_2_extras=True)`・`decision_train` / `decision_scorer`（`n_features_in_` 自動推論）・Shadow replay が対象。
- Pre-Off 列の時間軸・寄与上限は §3.1 `DecisionInputContract` を正本とする。

### 2.2 Decision v0.2 列（P5・Plan §5.5.2）— 列意味早見

v0.1 オプション列に加え、Doctrine Phase 5 で次を追加する（`decision_contract.py` 正本）。

| 列                        | 由来             | Layer1            |
| ------------------------- | ---------------- | ----------------- |
| `rank_ratio`              | Vol.II §02       | 禁止              |
| `zone_label`              | A/B/C            | 禁止              |
| `implied_prob_normalized` | 市場正規化       | 禁止              |
| `signed_kl`               | Vol.II §03       | 禁止              |
| `kl_zone_multiplier`      | 6 マス倍率       | 禁止              |
| `body_weight_today_z`     | Pre-Off（P11）   | 禁止              |
| `odds_flow_signed`        | Pre-Off（P8 ix） | **Decision のみ** |

本番 `decision_score_threshold > 0` は Stage 2 Shadow → Stage 3 合議（§4.4.1）でのみ。

## 3. タイムトラベル防止（生命線）

次の **2 行はドキュメント最上段の表として固定**し、実装・学習データ生成のレビューで毎回照合する。

| 項目                                      | 使用するオッズ（または配当）の時刻                                  | 目的                                                 |
| ----------------------------------------- | ------------------------------------------------------------------- | ---------------------------------------------------- |
| **Decision 入力特徴**                     | **発走前**（例: t−30 確定スナップ。プロジェクトのオッズ契約に従う） | 予測時点で観測できる市場の歪み・期待値を特徴にする。 |
| **Decision 正解ラベル**（例: 回収率 > 1） | **レース確定後**（確定オッズ・確定着順・配当に基づく）              | 実際の払戻に基づく真値を定義する。                   |

**絶対ルール**: 上記 2 つの時刻・情報源を **一致させてはならない**。一致すると、未来のオッズ変動や確定情報が **入力に漏れ**、バックテストだけ過大評価になる。

Layer1 純粋レーンでは **確定後オッズを特徴に入れない**。Layer2 のラベル定義に使う確定オッズは **入力行列から除外**する。

### 3.1 DecisionInputContract（P11・Plan §5.11）

`DecisionInputContract`（`decision_contract.py`）は時間軸別入力を固定する。

| 集合                 | 例                                        | 規律                         |
| -------------------- | ----------------------------------------- | ---------------------------- |
| `PRE_RACE_FEATURES`  | `calibrated_p`・暗黙知 Layer1 可 9 種     | 発走前スナップまで           |
| `PRE_OFF_FEATURES`   | `body_weight_today_z`・`odds_flow_signed` | Decision のみ・寄与上限 0.20 |
| `POST_RACE_FEATURES` | `loss_reason_code`・確定着順              | 教師・事後分析のみ           |

`assert_legal_input(decision_time, features)` は post-race 列の混入を `ValueError` で拒否する。Pre-Off 全体の Decision スコア寄与は **0.20 超過禁止**（Plan §5.11.3）。

## 4. Layer1 純粋レーン（`layer1_pure`）

### 4.1 設定（`profitability_runner` `[model]`）

- `layer1_pure = true` … Layer1 学習に対する **禁止列チェック**を有効化する。
- `layer1_banned_features_json = "<path>"` … 禁止列リスト JSON（§5）へのパス。`layer1_pure=true` のとき **必須**。
- `layer1_pure=true` のとき **`include_odds` は false 必須**（`ModelConfig` で検証する）。

**新規 Walk-Forward TOML テンプレート**（L1-0 正本）: `configs/backtest/walk_forward_layer1_pure.template.toml` を複製して使うこと。**`layer1_pure` と `layer1_banned_features_json` の省略は禁止**である。省略 + `include_odds=true` の組み合わせは `ModelConfig` ロード時に **structlog warning** を出す（レガシー c02 別枠の footgun 防止）。参照実装: `configs/backtest/layer1_pure_lane_reference.toml`。CI は `uv run task ci:walk-forward-toml-layer1-policy` で `include_odds=true` に `allow_legacy_odds_lane=true` 必須を検査する（R-layer1-002）。

**T-30 proxy 行（R-leak-002 · Blocker 級）**: 長期学習データセット CLI（`build_training_dataset.py`）は T-30 欠損を確定オッズで補完するが、**`exclude_t30_proxy_rows=False` は RunConfig で拒否**する。採用パイプラインでは `is_t30_proxy=True` 行を学習から除外すること。

### 4.2 禁止リスト検証の位置

検証対象は **`run_walk_forward` / `run_walk_forward_ranking` が学習に用いる `all_feature_cols`（静的 + Target Encoding 列名）** とする。`get_feature_columns` だけに掛けない理由は、TE 列や将来の動的列が学習行列に入るためである。ランキング経路でも `layer1_pure` と禁止 JSON を **`run_walk_forward` と同じ契約**で渡せる。**補足**: `run_walk_forward` 内の補助 LambdaRank（`ranking_aux_mode=blend`）は主分類器と**同一の** `all_feature_cols` で学習するため、単体の `run_walk_forward_ranking` を呼ばなくても純粋レーンと列集合は一致する。

### 4.3 棚卸しパイプライン

1. `scripts/dump_layer1_feature_inventory.py` で **意図した `get_feature_columns` フラグ**に対応する列名を CSV 出力する（`run_walk_forward` の学習列に揃えるなら `--layer1-pure` を併用する）。
2. CSV 上で、オッズ・人気・インプライド・配当由来など **Layer1 に載せたくない列**に手動でフラグを付ける（運用はスプレッドシートでも可）。
3. リポジトリ既定の `configs/layer1_pure/banned_feature_columns.json`（テンプレは `banned_feature_columns.template.json`）の **`exact` / `prefixes`** に反映する。
4. `layer1_pure=true` のランで **学習列 ∩ 禁止が空でない場合は `ValueError`** とし、早期に誤爆を止める。

### 4.4 メタ入力 CSV の契約（本番 c02 と Layer1 派生）

| 区分                 | 主な入力元                                                                                            | 行の意味                                                | 本番比較の注意                                                                                                                                                                                                                                 |
| -------------------- | ----------------------------------------------------------------------------------------------------- | ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **本番主レーン c02** | Stage1 本番鎖の `build_meta_dataset` 出力（`p44` 採用 CSV 等）                                        | `rows_scoped` は本番 `[period]` とメタ CSV の交差に従う | 週次 primary は `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`（`execution-backlog.md` P0-B.1）                                                                                                                                  |
| **Layer1 純粋派生**  | `layer1_pure` の `predictions.csv` を入力にした `build_meta_dataset`（t6 strict または partial 補完） | `pred_*`・オッズ派生が中心で **c02 列集合と一致しない** | c02 正本と **同一 `(race_id, horse_number, race_date)` に inner join** して列だけ差し替えたオフライン比較が可能（[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §7.9〜§7.10） |

**事実（2026-04-24 確認）**: Layer1 partial t6 メタ **80517** 行について、c02 正本メタ CSV とキーが **100% 一致**し、欠損キーは **0** である。それでも **第1段の予測列は Layer1 鎖由来**であり、「本番メタ CSV の複製」ではない。

**正本への前走スカラー合流**: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) **§8.5** に従い、**当面** `layer1_pure_lane_reference_prefer_full_dataset.toml` の **`include_previous_features` は変更しない**（研究用 `_prev_on` TOMLで継続）。**学習列の切り分け**（`interval_days` のみ・**`include_prev_k_pilot`**・**1 列単位の除外**・**`include_burden`**・**`tier2`**・**`include_cross`**・**`include_sire_stats`**・**`include_synthetic`**・**`include_mining`（`[run].include_mining_predictions` とセット）**・**`include_expanded`**・**`ranking_aux_mode` / `ranking_aux_weight`** 等）は **`[model].include_prev_scalar_block`** / **`include_prev_k_pilot`** / **`include_interval_days`** / **`include_prev_position` 等** / **`include_burden`** / **`tier2`** / **`include_cross`** / **`include_sire_stats`** / **`include_synthetic`** / **`include_mining`** / **`include_expanded`** / **`ranking_aux_mode`** / **`ranking_aux_weight`**（`get_feature_columns`・既定はブロック ON・**パイロット OFF**・各列 ON・負荷 ON・Tier2 ON・クロス OFF・種牡 PiT OFF・**合成 OFF**・**マイニング OFF**・**expanded OFF**・**ranking_aux none**）で行い、証跡は同書 **§8.1**。オフライン研究の仮説 **H1〜H32**（メタ行恒等・§8.1 対照・観測フラグ・シード感度・`interval_days` 単独除外・前走スカラー **3 列の単列除外** H9〜H11・**H12**〜**H32**（`ranking_aux` weight 掃引・**`roi_proxy_weight_mode`**・**`calibration_method`**（H30: **`none`**）・**`ensemble`** / **`ensemble_lgbm_weight`**（H31・H32）等）は [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) を正本とする（A2 §7.12 から相互リンク）。

## 5. 禁止リスト JSON 形式

`configs/layer1_pure/banned_feature_columns.template.json` を参照。スキーマは次のとおりである。

- **`exact`**: 列名の完全一致で禁止する文字列の配列。
- **`prefixes`**: 列名がこのいずれかで **始まる** 場合に禁止する接頭辞の配列（例: `implied_`）。
- **`suffixes`**: 列名がこのいずれかで **終わる** 場合に禁止する接尾辞の配列（例: `_t6` — t6-native 市場列）。
- **`allowed_exact`**: 上記禁止規則に該当しても **例外許可** する列名の配列。**追加・変更は合議 evidence 必須**（禁止列の削除と同級）。現行許可: `implied_prob_delta_t2_t6` · `implied_prob_delta_t5_t6` — [合議 2026-06-12](../analysis/evidence/layer1_pure_allowed_exact_council_20260612.md)。

**運用**: 禁止列は **増やすのみ**（`system-design.md` §3.1.1）。`prefixes` / `suffixes` 追加前は `get_feature_columns(layer1_pure=True, …)` 全列との衝突を確認する。

## 5A. race_type 5 分類と三段スコープ（P6・Plan §5.6）

`classify_race_type(race_meta)` の 5 値: `G1_small` / `G1_large` / `OP_G2_G3` / `CONDITIONAL` / `SKIP`（障害・地方）。

| スコープ | race_type                                            | Layer1           | Decision / 執行           |
| -------- | ---------------------------------------------------- | ---------------- | ------------------------- |
| 参戦圏   | G1_small / G1_large / OP_G2_G3 / CONDITIONAL（通常） | 予測             | ticket 出力・閾値適用     |
| 監視圏   | CONDITIONAL（min_ev 緩和対象）                       | 予測             | 抑制・Shadow 追跡         |
| 除外圏   | SKIP                                                 | 学習データに含む | hard filter → 必ず NO_BET |

`race_type_filter_enabled=False` 既定。本番投入手順: `operations-guide.md` §5.3（Doctrine）。

## 6. 関連ドキュメント

- メタ入力の本番 c02 との差分（キー整合・オフライン比較）: **§4.4**
- 直近キュー・主軸宣言: `docs/guide/execution-backlog.md`（冒頭・メインエンジニアリング軸）
- 戦略サマリ: `docs/guide/strategy-and-roadmap.md`
- 特徴量運用の正本: `docs/spec/feature-selection-protocol.md`
- 中長期トラック横断: `docs/spec/future-work-track.md` §1・§8、`docs/analysis/evidence/p51_p5_1_forward_plan_20260421.md`
- 週次・メタ: `docs/guide/operations-guide.md`
- Decision データ契約・実装境界（たたき台）: `docs/analysis/evidence/layer1_decision_data_contract_outline_20260423.md`（行スキーマ正本: `src/vanguard/analysis/decision_contract.py`、参照 TOML: `configs/backtest/layer1_pure_lane_reference.toml`）
- Meta 市場列追加前チェックリスト: `docs/analysis/evidence/meta_market_column_boundary_20260423.md`
- 禁止 JSON と学習列インベントリの突合（参照 TOML相当・静的）: `docs/analysis/evidence/layer1_pure_banned_inventory_alignment_20260425.md`

## 7. 改訂履歴

| 日付       | 内容                                                                                                                                                            |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-23 | 初版（Meta/Decision 境界、非対称オッズ表、`layer1_pure`・禁止 JSON・棚卸し手順）                                                                                |
| 2026-04-23 | §1.1 主軸の位置づけ、§6 にバックログ・戦略へのリンク追加                                                                                                        |
| 2026-04-23 | §4.3 に `--layer1-pure`、§6 に Decision evidence リンク追加                                                                                                     |
| 2026-04-23 | §6 に `decision_contract`・参照 TOML への補助リンク追加                                                                                                         |
| 2026-04-23 | Meta 市場列チェックリスト §6 リンク、§2 Meta 行の節番号修正（§3 非対称表）、§1.1 に同チェックリスト参照                                                         |
| 2026-04-23 | §1.1 項 2: Decision を「本番未配線・v0 データパスあり」に更新（`decision_dataset` への言及）                                                                    |
| 2026-04-23 | §1.1 項 2: `decision_stub_train`（ベースライン学習スタブ）を追記                                                                                                |
| 2026-04-23 | §4.2: `run_walk_forward_ranking` の `layer1_pure` 整合を追記                                                                                                    |
| 2026-04-23 | §4.2: 補助 LambdaRank が WF と同一 `all_feature_cols` である旨を追記                                                                                            |
| 2026-04-24 | §4.4: メタ入力 CSV の契約（本番 c02 と Layer1 派生・キー整合の事実）を追記                                                                                      |
| 2026-04-24 | §4.4: A2 §8.5 に従う正本（前走 OFF 維持）の一文を追記                                                                                                           |
| 2026-04-24 | §4.4: `include_prev_scalar_block` と §8.1 への参照を追記                                                                                                        |
| 2026-04-24 | §4.4: [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md)（H1）への参照を追記 |
| 2026-04-24 | §4.4: 研究仮説 **H1〜H11**（H8〜H11: §8.1 ablation 含む前走スカラー単列除外）・`get_feature_columns` 1 列スイッチ・同証跡正本                                   |
| 2026-04-24 | §4.4: `execution-backlog`「P0 以外の前進キュー」棚卸し（仕様横断。索引 **H1〜H20** は一括前進・H20 追記を正本）への索引をバックログ側で固定                     |
| 2026-04-23 | §4.4: **H12**（`include_burden=false`）・§8.1 行 7・**H1〜H12** 表記・学習列切り分けに `include_burden` を明示                                                  |
| 2026-04-23 | §4.4: **H13**（`tier2=false`）・§8.1 行 8・**H1〜H13**・`tier2` を学習列切り分けに明示                                                                          |
| 2026-04-23 | §4.4: **H14**（`include_cross=true`）・§8.1 行 9・**H1〜H14**                                                                                                   |
| 2026-04-24 | §4.4: **H15**（`include_sire_stats=true`）・§8.1 行 10・**H1〜H15**・`include_sire_stats` を学習列切り分けに明示                                                |
| 2026-04-24 | §4.4: **H16**（`include_synthetic=true`）・§8.1 行 11・**H1〜H16**・`include_synthetic` を学習列切り分けに明示（禁止列下の実効3列は証跡 §3.12）                 |
| 2026-04-24 | §4.4: **H17**（マイニング）・§8.1 行 12・**H1〜H17**・`include_mining` / `include_mining_predictions` を学習列切り分けに明示（証跡 §3.13）                      |
| 2026-04-24 | §4.4: **H18**（`include_expanded`）・§8.1 行 13・**H1〜H18**（証跡 §3.14）                                                                                      |
| 2026-04-24 | §4.4: **H19**（`interval_days` のみ学習列 + `include_prev_k_pilot`）・§8.1 行 14・**H1〜H19**（証跡 §3.15）・学習列切り分けに `include_prev_k_pilot` を明示     |
| 2026-04-24 | §4.4: **H20**（`ranking_aux` blend）・§8.1 行 15・**H1〜H20**（証跡 §3.16）・学習列切り分けに `ranking_aux_mode` / `ranking_aux_weight` を明示                  |
| 2026-04-24 | §4.4: **H21**（`ranking_aux` blend・weight=0.10）・§8.1 行 16・**H1〜H21**（証跡 §3.17）                                                                        |
| 2026-04-24 | §4.4: **H22**（`ranking_aux` blend・weight=0.20）・§8.1 行 17・**H1〜H22**（証跡 §3.18）                                                                        |
| 2026-04-24 | §4.4: **H23**（`ranking_aux` blend・weight=0.05）・§8.1 行 18・**H1〜H23**（証跡 §3.19）                                                                        |
| 2026-04-24 | §4.4: **H24**（`ranking_aux` blend・weight=0.175）・§8.1 行 19・**H1〜H24**（証跡 §3.20）                                                                       |
| 2026-04-25 | §4.4: **H25**（`ranking_aux` blend・weight=0.125）・§8.1 行 20・**H1〜H25**（証跡 §3.21）                                                                       |
| 2026-04-25 | §6 に `layer1_pure_banned_inventory_alignment_20260425`（§4.3 棚卸しと禁止 JSON の突合証跡）へのリンク追加                                                      |
| 2026-04-26 | §4.4: **H26**（`ranking_aux` blend・weight=0.1375）・§8.1 行 21・**H1〜H26**（証跡 §3.22）・§4.4 本文の仮説索引を H26 まで更新                                  |
| 2026-04-26 | §4.4: **H27**（`roi_proxy_weight_mode=linear`・H20 同型 `ranking_aux`）・§8.1 行 22・**H1〜H27**（証跡 §3.23）・本文仮説索引を H27 まで更新                     |
| 2026-04-26 | §4.4: **H28**（`roi_proxy_weight_mode=sqrt`・H20 同型 `ranking_aux`）・§8.1 行 23・**H1〜H28**（証跡 §3.24）・本文仮説索引を H28 まで更新                       |
| 2026-04-26 | §4.4: **H29**（`calibration_method=platt`・H20 同型 `ranking_aux`）・§8.1 行 24・**H1〜H29**（証跡 §3.25）・本文仮説索引を H29 まで更新                         |
| 2026-04-26 | §4.4: **H30**（`calibration_method=none`・H20 同型 `ranking_aux`）・§8.1 行 25・**H1〜H30**（証跡 §3.26）・本文仮説索引を H30 まで更新                          |
| 2026-04-25 | §4.4: **H31**（`ensemble=true`・H20 同型 `ranking_aux`）・§8.1 行 26・**H1〜H31**（証跡 §3.27）・本文仮説索引を H31 まで更新                                    |
| 2026-04-25 | §4.4: **H32**（H31 同型 + `ensemble_lgbm_weight=0.75`）・§8.1 行 27・**H1〜H32**（証跡 §3.28）・本文仮説索引を H32 まで更新                                     |
| 2026-04-26 | **§2.1** 追加: Decision 行 v0 / v0.1 のコード正本・境界（Layer1 学習に v0.1 列を載せない・本番 WF 接続は別合議）                                                |
| 2026-04-26 | §1.1 項 2: v0.1 オプトインと §2.1 への言及を追記                                                                                                                |
| 2026-05-27 | **§2.1** 追記: v0.2 / v0_2_race_meta / v0_2_pre_off / v0_2_race_meta_pre_off の **feature_set** 表（P5・Plan §5.5.2）。§2.2 を列意味早見にリネーム              |
