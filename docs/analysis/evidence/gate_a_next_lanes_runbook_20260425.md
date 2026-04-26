# ゲート A 次レーン実行手順（優先度順・2026-04-25）

## 1. 位置づけ

`gate_a_training_lane_platt_20260425` **§5** および `single_race_production_replacement_plan_20260425` **§11** の方針に従い、**校正版のみ**ではゲート A に届かなかった**後**の**優先度順**レーン用 TOML と、**オフライン**手順の**正本**とする。

## 2. 優先度と TOML

| 順位 | 内容                       | TOML                                                                                                                                                             |
| ---- | -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | 学習時 ROI Proxy 重み付け  | `gate_a_lane/unified_opt_t67_fsd21_gate_a_roi_proxy_linear.toml` / `_sqrt.toml`                                                                                  |
| 2    | `ranking_aux` ブレンド強弱 | `gate_a_lane/unified_opt_t67_fsd21_gate_a_rankblend_w0.toml` / `_w10.toml` / `_w15.toml`                                                                         |
| 3    | 第2段・特徴（P44 系）      | 既存 `p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_...toml` 等を**同一**ゲート A 窓で `single_race`（`gate_a_offline_scan_20260425` **§2**） |

**共通**: 正本 t67 と**骨格**は**同一**、`calibration_method = "none"`（校正版レーンとは切り離し、第1段主系に近い比較）。`include_odds = true` は ROI Proxy に必要である。

## 3. 各レーンの標準コマンド

**事前**: `artifacts/models` の `stage1_*` 6 ファイルを**退避**（`profitability_runner` **終**了**時**に**上**書**き**さ**れ**る**）**。

```bash
# 例: 優先度 1 linear フル
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/gate_a_lane/unified_opt_t67_fsd21_gate_a_roi_proxy_linear.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _gate_a_lane1_linear_20260425
```

**事後**: 退避**から**`artifacts/models` **へ**復**元**。

**ゲート A 同窓**（`race_date` 2025-03-01〜2026-04-12、`best_portfolio`、`--cover-pass`、`--single-race-cover-pass-enabled false`、`--with-settlement`）は `gate_a_training_lane_platt_20260425` **§3.2** と同手順で `export-settlement-payouts-supplement` → `run_single_race_opt_experiments` を当該 `predictions.csv` に対して実行する。

## 4. 実施ログ（追記用）

| 日付       | レーン                                 | run / `predictions` ディレクトリ（`predictions.csv` 所在）                                                               | 同窓 `mean_realized`（円/レース）      | 備考                                                                                                                          |
| ---------- | -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-25 | 1 linear（ROI Proxy）                  | `unified_opt_t67_fsd21_gate_a_roi_proxy_linear_gate_a_lane1_linear_20260425/20260425-115345/`                            | **約 −594**（決済 3894）               | `single_race_lane1_linear_gate_a_20260425.json`                                                                               |
| 2026-04-25 | 1 sqrt（ROI Proxy）                    | `unified_opt_t67_fsd21_gate_a_roi_proxy_sqrt_gate_a_lane1_sqrt_20260425/20260425-160941/`                                | **約 −515**（決済 **3904**）           | `single_race_lane1_sqrt_gate_a_20260425.json`（`profitability` `FAIL`・`skipped_empty_tickets` **1**）                        |
| 2026-04-25 | 2 `ranking_aux` w0 オフ                | `unified_opt_t67_fsd21_gate_a_rankblend_w0_gate_a_lane2_w0_20260425/*/`                                                  | **約 −436**（決済 3905）               | `single_race_lane2_w0_gate_a_20260425.json`                                                                                   |
| 2026-04-25 | 2 w0.10                                | `unified_opt_t67_fsd21_gate_a_rankblend_w10_gate_a_lane2_w10_20260425/*/`                                                | **約 −427**（決済 3905）               | `single_race_lane2_w10_gate_a_20260425.json`                                                                                  |
| 2026-04-25 | 2 w0.15                                | `unified_opt_t67_fsd21_gate_a_rankblend_w15_gate_a_lane2_w15_20260425/*/`                                                | **約 −417**（決済 3905）               | `single_race_lane2_w15_gate_a_20260425.json`（`profitability` `decision=PASS` だが**ゲート A 実損**は**負**）                 |
| 2026-04-25 | 3 P44 c01（`high_n_cell`）             | `unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_ev030_slip003_gate_a_lane3_c01_20260425/20260425-154357/`      | **約 −466**（決済 **3833**）           | `gate_a_scan_20260425/single_race_gate_a_p44_c01_lane3_20260425.json`（`profitability` `FAIL`）                               |
| 2026-04-25 | 3 P44 c03（`high_n_cell`）             | `unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_ev030_slip003_gate_a_lane3_c03_20260425/20260425-155437/` | **約 −421**（決済 **3833**）           | `gate_a_scan_20260425/single_race_gate_a_p44_c03_lane3_20260425.json`（`profitability` `PASS` だが**ゲート A 実損**は**負**） |
| 2026-04-26 | 6a P44 c03 `ranking_aux` 0.05 ブレンド | `unified_opt_best_t67_fsd21_p44_stage2_c03_rankblend_w005_gate_a_lane6a_20260426_run_20260426/20260426-101029/`          | **約 −414.84**（決済 3833・w871 固定） | `single_race_lane6a_c03_rankblend_w005_aligned_lte20260405_w871_20260426.json`（`profitability` `PASS`）                      |
| 2026-04-26 | 6b P44 c03 `ranking_aux` 0.10 ブレンド | `unified_opt_best_t67_fsd21_p44_stage2_c03_rankblend_w010_gate_a_lane6b_20260426_run_20260426/20260426-101030/`          | **約 −401.47**（決済 3833・w871 固定） | `single_race_lane6b_c03_rankblend_w010_aligned_lte20260405_w871_20260426.json`（`profitability` `PASS`）                      |

**比較（同窓 3905）**: `w0.15` は p24 本（約 −432 円/レース）より `mean_realized` の損の**絶対値**が小さい（約 −417 円）が、正の方向には届かない（ゲート A 不能）。**ROI Proxy sqrt**（決済 3904）は **linear（3894）より損の絶対値は小さい**（約 −515 vs 約 −594）が、いずれも負でゲート A 不能である。

退避（lane1 sqrt）: `artifacts/backup/stage1_before_gate_a_lane1_sqrt_20260425`（`profitability` 前に作成。`single_race` 後に復元）。

退避（lane2）: `artifacts/backup/stage1_before_gate_a_lane2_20260425`（3 本実行前に作成。各 `profitability` 直後に同じ退避元から `artifacts/models` へ復元した）。

**優先度 3（P44）**: 退避 `artifacts/backup/stage1_before_gate_a_lane3_p44_20260425`。c01 → c03 の順で各 `profitability` 後に復元した。同窓 `race_date` フィルタ後の **`n_races` は 3833**（`gate_a_offline_scan_20260425` §3 の c02 本 **3905** と予測 CSV のカバレッジが一致しない点に留意）。

### 4.1 同窓母数合わせ再評価（`race_date` 2025-03-01〜2026-04-05）

`n_races` の不一致を避けるため、`single_race` のみを同一窓（上限 2026-04-05）で再評価した。再学習は行わず、既存 `predictions.csv` と既存補助払戻 CSV を再利用した。

| 日付       | 候補                     | 同窓 `mean_realized`（円/レース） | 決済 | JSON                                                                                   |
| ---------- | ------------------------ | --------------------------------- | ---- | -------------------------------------------------------------------------------------- |
| 2026-04-25 | `ranking_aux` w0.15      | **約 −421.67**                    | 3833 | `gate_a_scan_20260425/single_race_lane2_w15_gate_a_aligned_lte20260405_20260425.json`  |
| 2026-04-25 | ROI Proxy `sqrt`         | **約 −529.47**                    | 3832 | `gate_a_scan_20260425/single_race_lane1_sqrt_gate_a_aligned_lte20260405_20260425.json` |
| 2026-04-25 | P44 c02（`high_n_cell`） | **約 −441.35**                    | 3833 | `gate_a_scan_20260425/single_race_gate_a_p44_c02_aligned_lte20260405_20260425.json`    |
| 2026-04-25 | P44 c03（`high_n_cell`） | **約 −420.94**                    | 3833 | `gate_a_scan_20260425/single_race_gate_a_p44_c03_aligned_lte20260405_20260425.json`    |

**所見**: 母数合わせ後の最良は **P44 c03（約 −420.94）**で、`w0.15`（約 −421.67）とほぼ同等である。両者とも負であり、ゲート A は未達である。

### 4.2 上位 2 候補の `objective_or_hit_weight` 再最適化（2026-04-25）

同窓母数合わせ（§4.1）の上位 2 候補（P44 c03 / `w0.15`）に限定し、`--or-hit-optuna-score realized_profit` で `objective_or_hit_weight` を再探索した（20 trial、範囲 0〜15000）。

| 候補                | 既定重み（3520）時 | Optuna 最良重み | 同窓 `mean_realized`（円/レース） | JSON                                                                                                    |
| ------------------- | ------------------ | --------------- | --------------------------------- | ------------------------------------------------------------------------------------------------------- |
| P44 c03             | 約 −420.94         | **約 871.25**   | **約 −404.06**                    | `gate_a_scan_20260425/single_race_gate_a_p44_c03_aligned_lte20260405_optuna20_realized_20260425.json`   |
| `ranking_aux` w0.15 | 約 −421.67         | **約 9016.73**  | **約 −416.52**                    | `gate_a_scan_20260425/single_race_lane2_w15_gate_a_aligned_lte20260405_optuna20_realized_20260425.json` |

追加で近傍グリッド（固定重み）で確認した結果、P44 c03 は **500 付近〜1000 付近**が改善域で、**871.25 が最良**であった。`w0.15` は 9000 近傍で改善し、3905 窓（`race_date` 上限 2026-04-12）へ戻しても **約 −414.44**（`objective_or_hit_weight=9016.725176148133`）まで改善した。

### 4.3 P44 c03 に `ranking_aux` ブレンド（lane6a / lane6b・2026-04-26）

P44 c03 骨格のまま `ranking_aux_weight` だけ 0.05 / 0.10 に振った 2 本を `profitability_runner` から同窓 `single_race` まで完走し、§4.2 の**同一**最良重み（**約 871.25**）で再評価した。

| レーン                    | `ranking_aux_weight`          | 同窓 `mean_realized`（円/レース、w≈871.25 固定） | 決済 | JSON                                                                                                |
| ------------------------- | ----------------------------- | ------------------------------------------------ | ---- | --------------------------------------------------------------------------------------------------- |
| lane6a                    | 0.05                          | **約 −414.84**                                   | 3833 | `gate_a_scan_20260425/single_race_lane6a_c03_rankblend_w005_aligned_lte20260405_w871_20260426.json` |
| lane6b                    | 0.10                          | **約 −401.47**                                   | 3833 | `gate_a_scan_20260425/single_race_lane6b_c03_rankblend_w010_aligned_lte20260405_w871_20260426.json` |
| 参照（§4.2 ベストライン） | （c03 単体・Optuna 最良重み） | **約 −404.06**                                   | 3833 | `single_race_gate_a_p44_c03_aligned_lte20260405_optuna20_realized_20260425.json`                    |

**所見**: **lane6b（0.10）**は同一窓・同一重み帯で **P44 c03 の Optuna ライン（約 −404.06）を僅差で上回る**（損失の絶対値が小さい）。**lane6a（0.05）**はベストラインより悪化する。いずれも**実損益は負**のままであり、**ゲート A には届かない**。`profitability` はいずれも `decision=PASS`。**退避**は `artifacts/backup/stage1_before_gate_a_lane6_c03_rankblend_20260426`（`single_race` 後に `artifacts/models` へ**復元済み**とする）。

## 5. 改訂

数値は上表に追記し、大改稿は新日付ファイルか本節下に分ける。
