# 脚数効果の切り分け実験計画（1 足 / 2 脚 / 3 脚）

## 1. 目的

過去の 3 脚オフライン結果と現行本番近似（**c02・LGBM 単体**）を並べたとき、**特徴量セット**と**モデル脚数**が混線し、「脚を足した効果」単体が読めなかった。本計画は **同一の `[run]` / `[period]` / `[model]`（特徴・シード・LGBM ハイパラ）** を保ったまま、**`ensemble` 系の指定だけ**を変え、次を分離して測る。

- **A0（1 足）**: `ensemble = false` — 第 1 段は LightGBM のみ。
- **A1（2 脚）**: `ensemble = true`・`ensemble_include_xgboost = false` — 副系は CatBoost のみ。`w_lgb` と副系合計質量 `(1 - w_lgb)` を 3 脚と揃える。
- **A2（3 脚）**: `ensemble = true`・`ensemble_include_xgboost = true` — LGBM + CatBoost + XGBoost。既存の **T1-5** 制約を満たす重みのみ。

解釈の主軸は **Walk-Forward の `mean_logloss_calibrated`** と、**単勝戦略で固定したセル**における **`best_roi` / `best_sharpe_ratio` / `best_n_bets`**（既存の `[acceptance]` と整合）である。

## 2. 固定する条件（混線源の除去）

以下は **全レーンで同一**とする（いずれかを変える場合は別バッチとし、表では行を分ける）。

| 軸                                         | 固定値の例（正本）                                                                                                                                                                                        |
| ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `[period]`                                 | 現行の収益評価と揃えるなら `train_start`〜`test_end` は **`unified_opt_best_t67_fsd21.toml` と同一**（例: `test_end = "2026-04-12"`）。脚間比較のみなら **`2026-04-05`** 固定のスモークより長い端を推奨。 |
| `[run].seed`                               | 同一（例: `42`）。                                                                                                                                                                                        |
| `[model]` の特徴・TE                       | **いずれか一系統だけを採用**する（混在禁止）。                                                                                                                                                            |
| **推奨スパイン A（脚の差だけを見る）**     | `structured_comment_ablation = "sc_only"`・その他は `configs/backtest/unified_opt_best_t67_fsd21.toml` の `[model]` を母型とする（P4-5 正本と整合）。                                                     |
| **推奨スパイン B（本番列に寄せたい場合）** | `p44_stage2_high_n_cell` の c02 TOML の `[model]` を母型とし、`ensemble` 以外は触らない。スパイン A と **別表**で報告する（脚効果と列効果の分離は不可。脚比較はスパイン内のみ有効）。                     |
| `ranking_aux_mode` / `weight`              | 脚間で同一（本番近似なら `blend` + 既存 weight）。                                                                                                                                                        |
| `calibration_method`                       | 同一（現状どおり `none` など）。                                                                                                                                                                          |
| `lgbm_params`                              | 同一。                                                                                                                                                                                                    |
| `[strategy]`（第 1 段比較の最小セット）    | **1×1**: `ev_thresholds = [0.30]`・`odds_slippage_rates = [0.03]`・単勝のみ — 過去の 3 脚 PASS セルとの脚間整合に使う。                                                                                   |
| `[acceptance]`                             | 脚切り分けでは **母 TOMLを同一**にする。                                                                                                                                                                  |

## 3. 脚の定義と重みの揃え方（T1-5）

実効重みは `methodology-and-metrics.md` §2.3 および `model._ensemble_tree_weights` の定義に従う。

- **3 脚**（例: 既存の `w090_s030`）: `ensemble_lgbm_weight = 0.9`・`ensemble_catboost_share_of_secondary = 0.3` → **LGBM 0.90 / Cat 0.03 / XGB 0.07**。
- **2 脚（対応ペア）**: `ensemble_include_xgboost = false`。副系は Cat のみ。`(1 - w_lgb)` を **Cat に全配分**するため、同一 `ensemble_lgbm_weight = 0.9` なら **Cat 0.10 / XGB 0**（副系合計質量 **0.10** は 3 脚と一致）。

**1 足**は `ensemble = false` とし、LGBM 以外の質量は **0**。

任意の感度として、`ensemble_lgbm_weight` を変えずに **3 脚の Cat 質量だけ 2 脚へ寄せる**などの変形は脚の解釈を難しくするため、第 1 バッチでは採用しない。

## 4. 評価の二層（必須と任意）

### 4.1 第 1 層 — Stage1（ランキング）

- 各 Run の **`fold_summary.csv`** から **`logloss_calibrated`** を fold 平均し、**`mean_logloss_calibrated`** を脚ごとに 1 行で記録する。
- 付記: screening 経路がある場合は `scripts/screening_ensemble.py`（`future-work-track.md` §3 参照）を **同一スパイン・同一期間**に限定して使うか、必ず **`profitability_runner` 完走の数値**を正とする。

### 4.2 第 2 層 — 単勝利益プロキシ（戦略）

- **必須（脚の差の比較用）**: **1×1**（§2）で `report.md` Summary を取得。`roi_slippage_3pct` は 3% 列と一致する前提で記録。
- **任意（運用との距離）**: 既存と同様の **6×5 フルグリッド**。脚ごとに **ゲート PASS 率・失敗理由（`run_meta.json`）** を比較し、過去の「フルグリッドでは件数不足」問題の再現可否を確認する。

## 5. 推論バンドル検証（任意・別ブランチ）

`ranking_aux_mode = "blend"` のままでは **ツリーアンサンブル成果物が保存されない**既知経路がある（`p41_three_leg_backtest_plan_20260411.md` §1.3）。脚の切り分けの主目的は Stage1〜単勝プロキシであるため **必須ではない**。将来デプロイ判断で必要なら、**同一 `[model]` で `ranking_aux_mode = "none"`（または weight 0 相当の契約が取れる設定）**のサブランを追加し、`stage1_tree_ensemble.json` 等の出力実検証を別表にする。

## 6. 実施手順（推奨順）

1. **母 TOML を 1 本決める**（§2 のスパイン A または B）。
2. **A0 / A1 / A2** の 3 本を `configs/backtest/` 下に保存（命名例: `..._leg_isolation_{0,2,3}leg_...toml`）。差分は `[model]` の `ensemble*` のみ。
3. `uv run python -m vanguard.analysis.profitability_runner --config ... --output-root artifacts/backtest` を **順次**実行（DB 負荷を考慮）。
4. 同一表に **`mean_logloss_calibrated`**・**1×1 の `best_roi` / `best_sharpe_ratio` / `best_n_bets` / `decision`** を転記。
5. 任意: フルグリッド TOML（`[strategy]` のみ差し替え）で 3 本を再実行し、ゲート結果を比較。

既存タスクとの接続:

- 設定の機械生成は `analysis:generate-ensemble-three-leg-configs` の **`--two-leg-only`** が 2 脚格子に使える場合があるが、本計画の **A0（1 足）** と **「副系質量一致の 2 脚」** は手書き 1 本の方が誤りが少ない。ジェネレータを使う場合は **出力 manifest をレビュー**すること。

## 7. 成果物と受入（合議前の最低ライン）

| 成果物    | 内容                                                                                              |
| --------- | ------------------------------------------------------------------------------------------------- |
| 証跡 1 枚 | 本ファイルまたは派生更新に、**脚別 1 表**（logloss + 1×1 単勝指標 + `run_dir`）。                 |
| 再現性    | 各 Run の **config パス**・**タイムスタンプ付き `run_dir`** を記載。                              |
| 解釈      | スパイン A と B を併走した場合は **表を分け**、本文で「脚効果」「列セット効果」を混同しないこと。 |

**脚の優位**を主張するには、少なくとも **同一スパイン・同一戦略セルで、2 脚/1 足に対する 3 脚の安定した優位**（logloss または ROI/Sharpe のいずれかを事前定義）を満たすことが望ましい。定義は `methodology-and-metrics.md` §3.1 と運用ゲートに委ねる。

## 8. スコープ外（本計画では扱わない）

- メタ層の再学習（`predictions.csv` 差し替え）は **脚効果が出た後の第 2 バッチ**とする。
- `ensemble_oof_stacking` は **別 Run** とし、単純ブレンドとの比較は `p41_three_leg_backtest_plan_20260411.md` フェーズ 3 に委ねる。
- 週次パイプラインへの自動接続・重みセレクタは `future-work-track.md` §3.3 のとおり **スコープ外**。

## 9. 実験結果（スパイン A・2026-04-19 実施）

### 9.1 固定条件

- **母型**: `configs/backtest/unified_opt_best_t67_fsd21.toml`（`sc_only`）
- **`[period]`**: `train_start = 2023-04-01`・`test_end = 2026-04-12`・`fold_size_days = 21`
- **`[strategy]`**: 1×1（`ev = 0.30`・`slippage = 3%`・単勝のみ）
- **`ranking_aux_mode`**: `blend`（weight 0.065）
- **seed**: 42

### 9.2 脚別比較表

| レーン | 構成             | 実効重み           | `mean_logloss_cal` | `best_roi` | `roi_slippage_3pct` | `best_n_bets` | `best_sharpe_ratio` | `best_max_drawdown` | `decision` | `run_dir`                                                          |
| ------ | ---------------- | ------------------ | -----------------: | ---------: | ------------------: | ------------: | ------------------: | ------------------- | ---------- | ------------------------------------------------------------------ |
| **A0** | LGBM のみ        | 1.00 / 0 / 0       |         **0.2056** |      1.007 |               1.007 |           235 |               0.098 | −0.2%               | **FAIL**   | `artifacts/backtest/leg_isolation_a0_lgbm_only/20260419-013850`    |
| **A1** | LGBM + Cat       | 0.90 / 0.10 / 0    |         **0.2055** |      0.959 |               0.959 |           205 |              −0.489 | −0.2%               | **FAIL**   | `artifacts/backtest/leg_isolation_a1_lgbm_cat/20260419-015146`     |
| **A2** | LGBM + Cat + XGB | 0.90 / 0.03 / 0.07 |         **0.2056** |  **1.110** |           **1.110** |       **242** |           **1.329** | −0.2%               | **PASS**   | `artifacts/backtest/leg_isolation_a2_lgbm_cat_xgb/20260419-022305` |

### 9.3 所見

1. **logloss（予測の質）**: 3 レーンとも **0.2055〜0.2056** であり、脚数による差は **事実上ゼロ**である。すなわち、確率推定の精度は「脚を足しても上がらない・下がらない」。
2. **単勝戦略での収益差（ROI / Sharpe）は劇的に異なる**:
   - **A0（1 足）**: ROI 1.007（ゲート未満）。
   - **A1（2 脚）**: ROI **0.959** に悪化。CatBoost を LGBM 比 10% も混ぜると**件数が減り（235→205）、ROI が下がった**。
   - **A2（3 脚）**: ROI **1.110**・Sharpe **1.329**。**唯一の PASS** であり、1 足比で **ROI +10.3pp・件数 +7**。
3. **解釈**: logloss が同等である以上、3 脚の ROI 改善は**「確率が良くなった」のではなく、3 モデルのブレンドが EV 閾値付近で個別判定の揺らぎを平滑化し、ベットのスクリーニングに好影響した」**可能性が高い。CatBoost 単独ブレンド（A1）では **副系の質量が大きすぎて判定がずれた**と読める。
4. **2 脚 vs 3 脚の差の正体**: Cat のみ 10% vs Cat 3%+XGB 7% で副系合計質量は同一だが、**XGB を加えたブレンドの方が判定の分散を小さくした**可能性がある（多様性効果）。ただし、この重み 1 点でしか検証しておらず、感度は不明。
5. **運用上の所見**: 3 脚（A2）は **唯一ゲートを通過**しており、脚数効果自体は **プラスに出ている**。ただし logloss に差がないことから「予測品質の改善」ではなく「戦略上の噛み合わせ」による優位である。**スパイン B（c02 列）の追走は §10 で完了**し、c02 では ROI/Sharpe 改善が事実上ゼロであることを確認した。**3 脚研究は棚上げ**とする。

### 9.4 TOML パス（スパイン A）

| レーン | TOML                                                                |
| ------ | ------------------------------------------------------------------- |
| A0     | `configs/backtest/leg_isolation/leg_isolation_a0_lgbm_only.toml`    |
| A1     | `configs/backtest/leg_isolation/leg_isolation_a1_lgbm_cat.toml`     |
| A2     | `configs/backtest/leg_isolation/leg_isolation_a2_lgbm_cat_xgb.toml` |

## 10. 実験結果（スパイン B — c02 列・2026-04-19 実施）

### 10.1 固定条件

- **母型**: `configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml`
- **列セット**: `structured_comment_ablation = "custom"`（c02: 前走言い訳系 2 列除外・9 列保持）
- **`[period]`・`[strategy]`・`ranking_aux`・seed**: スパイン A と同一

### 10.2 脚別比較表（c02 列）

| レーン | 構成             | 実効重み           | `mean_logloss_cal` | `best_roi` | `roi_slippage_3pct` | `best_n_bets` | `best_sharpe_ratio` | `best_max_drawdown` | `decision` | `run_dir`                                                              |
| ------ | ---------------- | ------------------ | -----------------: | ---------: | ------------------: | ------------: | ------------------: | ------------------- | ---------- | ---------------------------------------------------------------------- |
| **B0** | LGBM のみ        | 1.00 / 0 / 0       |         **0.2057** |      1.135 |               1.135 |           236 |               1.599 | −0.2%               | **PASS**   | `artifacts/backtest/leg_isolation_b0_c02_lgbm_only/20260419-033022`    |
| **B2** | LGBM + Cat + XGB | 0.90 / 0.03 / 0.07 |         **0.2056** |  **1.142** |           **1.142** |       **244** |               1.507 | −0.2%               | **PASS**   | `artifacts/backtest/leg_isolation_b2_c02_lgbm_cat_xgb/20260419-035630` |

### 10.3 所見（スパイン B）

1. **logloss**: B0=0.2057、B2=0.2056 で **差なし**（スパイン A と同じ結論）。
2. **ROI**: B2 が **+0.7pp**（1.135→1.142）と**微増**。スパイン A の +10.3pp（1.007→1.110）に比べ**劇的な差は消えた**。
3. **Sharpe**: B0 が **1.599** で B2 の **1.507** を上回る。3 脚を足すと**シャープがやや下がった**。
4. **件数**: B2 が +8（236→244）で微増。
5. **判定**: **B0・B2 ともに PASS**。スパイン A では A0 が FAIL だったが、c02 列では **LGBM 単体でもゲートを満たしている**。

### 10.4 スパイン A と B の横断解釈

| 比較軸                       | スパイン A（`sc_only`）          | スパイン B（c02 `custom`）       |
| ---------------------------- | -------------------------------- | -------------------------------- |
| **logloss に脚数差があるか** | **なし**                         | **なし**                         |
| **1 足のゲート通過**         | FAIL（ROI 1.007）                | **PASS（ROI 1.135）**            |
| **3 脚の ROI 上乗せ**        | +10.3pp（大）                    | +0.7pp（微）                     |
| **3 脚の Sharpe**            | 1.329（1 足 0.098 から大幅改善） | 1.507（1 足 1.599 からやや低下） |

**結論**: **列セットが変わると 3 脚の戦略上の効き方が大きく変わる**。`sc_only` では 1 足が弱すぎたために 3 脚のブレンド平滑化が劇的に効いたが、**c02 列では 1 足の時点で ROI が十分高い**ため、3 脚を足しても **ROI は微増・Sharpe はむしろ微減**であった。これは「脚数で予測品質が改善していない（logloss 不変）」ことと完全に整合する。**3 脚のメリットは本番 c02 列の上では事実上ゼロ**であり、載せ替えの根拠にはならないと判断できる。

### 10.5 TOML パス（スパイン B）

| レーン | TOML                                                                    |
| ------ | ----------------------------------------------------------------------- |
| B0     | `configs/backtest/leg_isolation/leg_isolation_b0_c02_lgbm_only.toml`    |
| B2     | `configs/backtest/leg_isolation/leg_isolation_b2_c02_lgbm_cat_xgb.toml` |

## 11. 次の研究方針（GBDT → 異種モデルへの転換）

本計画の実験（スパイン A・B）で、**GBDT 族（LGBM / CatBoost / XGBoost）のアンサンブルは logloss を改善しない**ことが確定した。原因は同じ勾配ブースティング決定木族のため**帰納バイアスが同一であり、予測相関が極めて高い**（多様性ゼロ）ことにある。

この知見を踏まえ、**P4-1 の GBDT アンサンブル研究は棚上げ**とし、新たに **P5-1（異種モデルアンサンブル）** を設定した。

- **方針**: LGBM + 線形モデル（Ridge）+ バギング木（ExtraTrees）+ ニューラルネット（MLP / PyTorch）を Layer 1 とし、OOF スタッキング（Layer 2: LogisticRegression）で統合する
- **正本**: [`future-work-track.md`](../../spec/future-work-track.md) §8
- **計画書**: [`diverse_ensemble_research_plan_20260419.md`](diverse_ensemble_research_plan_20260419.md)
- **再開条件（本 GBDT アンサンブル）**: 新特徴・新モデル追加により GBDT 族の予測相関が下がる見込みが立った場合

## 12. 改訂履歴

| 日付       | 内容                                                                                          |
| ---------- | --------------------------------------------------------------------------------------------- |
| 2026-04-19 | 初版（脚数切り分けの固定条件・重み対応・二層評価・手順）                                      |
| 2026-04-19 | §9 追記: スパイン A 実験結果（A0/A1/A2 完走・脚別比較表・所見・TOML パス）                    |
| 2026-04-19 | §10 追記: スパイン B 実験結果（B0/B2 完走・c02 列での脚別比較・横断解釈・載せ替え不要の結論） |
| 2026-04-19 | §11 追記: GBDT → 異種モデルへの研究方針転換・P5-1 索引                                        |
