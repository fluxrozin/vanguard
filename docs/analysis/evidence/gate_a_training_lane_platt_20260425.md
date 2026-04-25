# 学習層最短レーン: Platt / isotonic 校正版 `profitability_runner`（2026-04-25）

## 1. 位置づけ

`docs/analysis/evidence/gate_a_offline_scan_20260425.md` **§5** および本計画の「**学習層**を戻す」方針に従い、第1段の**校正版**（`"platt"` または `"isotonic"`）だけを導入した TOML で、**オフライン**比較（**§3.2**・**§3.3**）の証跡を残す。本番**採択**用では**なく**、**ゲート A**（期待・実損益**とも**正）**可否**の**中間証跡**とする。

## 2. 定義 TOML

- Platt: `configs/backtest/gate_a_lane/unified_opt_t67_fsd21_calib_platt.toml`
- isotonic: `configs/backtest/gate_a_lane/unified_opt_t67_fsd21_calib_isotonic.toml`
- いずれも**正本** `configs/backtest/unified_opt_best_t67_fsd21.toml` と**骨格**は**同一**で、`[model].calibration_method`（`"platt"` または `"isotonic"`）と `[run].name` **のみ**差**分**とする\*\*（他は据え置き。2026-04-25 時点基準）。

## 3. 実行（スモーク: 第1回）

短い **test 窓**で 1 往復完走するため、CLI で test 日付を**上書き**した。成果物 run 名に `_smoke_202510` が付与される。

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/gate_a_lane/unified_opt_t67_fsd21_calib_platt.toml \
  --output-root artifacts/backtest \
  --test-start 2025-10-01 \
  --test-end 2025-10-31 \
  --run-name-suffix _smoke_202510
```

- 出力: `artifacts/backtest/unified_opt_t67_fsd21_calib_platt_smoke_202510/20260425-105959/predictions.csv`（`predictions` の**実際**のタイムスタンプは**実行**で変化する。ディレクトリ階層名は**固定でない**）。
- 同 run の `decision=FAIL` である。理由は**スモーク窓**では `[acceptance] min_bets` 等を**満たさない**可能性が高いことによる（`profitability` の**受容**失敗。`predictions.csv` の**存在**は独立）。

## 3.1 `artifacts/models` 上書きと復元

`profitability_runner` は**完了時に**`artifacts/models` へ**正本**（第1段）を**上書き**保存する。本日のスモーク直後、本番用に揃えていた**校わない (none) 第1段**に戻すため、**直前の保存**のうち 2025-10-26 時点で利用していた退避元として、次 6 ファイルを **`artifacts/models`** へ**コピーし直し**、**手順として記録**した（退避正本: `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194420/models/*` 相当。実施日は 2026-04-25）。

- `stage1_model.joblib`
- `stage1_calibrator.joblib`（`none` 用の 46B 等）
- `stage1_feature_columns.json`
- `stage1_ranker.joblib`
- `stage1_ranking_aux.json`
- `stage1_te_maps.joblib`

**今後**の研究 run も同じ挙動のため、**採択**まで本番**を**維持する必要がある場合は、**実行前退避** or **専用 `VANGUARD_MODELS_DIR`** など、**上書きを避ける**手順を別途合議で固定するとよい。

`inference_engine` はプロセス**初回**ロードでキャッシュする。API 起動**中**に**退避**した場合は、**再読み込み**（再起動）等で**一貫**にする。

## 3.2 フル期間 `profitability_runner`（第2回）とゲート A 同窓の単体集計

**事前**: `artifacts/backup/stage1_before_platt_full_20260425/` へ本番用 `stage1_*.joblib` / `stage1_*.json` 6 ファイルを**退避**（上書き防止。2026-04-25 フル**実行**直前）。

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/gate_a_lane/unified_opt_t67_fsd21_calib_platt.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _platt_full_20260425
```

- **目安**: 15 折ウォームスタート、**約 9.8 分**（Wall 時計 589s 前後。CPU・DB 依存）。
- **`predictions.csv` 例**: `artifacts/backtest/unified_opt_t67_fsd21_calib_platt_platt_full_20260425/20260425-111106/predictions.csv`（ディレクトリ名の 2 重 `platt` は `[run].name` と `--run-name-suffix` の**重複**）。
- **`profitability` 判定**: `decision=FAIL`（`predictions` は**出力**される）。
- **事後**: 退避から**同一 6 ファイル**を `artifacts/models/` へ**復元**（本番**校わない**主系の維持。実施済）。

**`export-settlement` → `single_race`**: `best_portfolio` 等**条件**は `gate_a_offline_scan_20260425` §2**と**同**。**`race_date`\*\*: 2025-03-01 〜 2026-04-12。補助: `gate_a_scan_20260425/settlement_supplement_platt_full_20260425.csv`。JSON: `gate_a_scan_20260425/single_race_platt_full_20260425_gate_a.json`。

| 指標                            | Platt フル OOF・同窓                |
| ------------------------------- | ----------------------------------- |
| `n_races`（`race_date` 絞り後） | 3905                                |
| `mean_expected_profit_sum`      | 約 492.9 円                         |
| `n_races_settlement_ok`         | 3386（`skipped_empty_tickets` 519） |
| `mean_realized_profit_jpy`      | **約 −256.1 円**                    |

`gate_a_offline_scan_20260425` §3 の p24 本（同窓・**約 −432 円**/レース）に対し、**Platt のみ**に差し替えた**当該**フル OOF では、**損**の**絶対値**は**下がる**傾向であるが、**`mean_realized` は**なお**負**であり**ゲート A 未達**である。`mean_expected_profit_sum` は**全 3905** レースの**平均**、実損益**は**決済コホート 3386 の**平均**である点に**留意**する（スモーク §4 と**定義**は**同**だが**窓**は**短い**）。

## 3.3 isotonic フル（§3.2 **と**同**手順**）

- **TOML**: `configs/backtest/gate_a_lane/unified_opt_t67_fsd21_calib_isotonic.toml`（**`[model].calibration_method = "isotonic"`** および `[run].name` の**み**、骨格**は**正本 t67 系**と**同\*\*。
- **退避**: `artifacts/backup/stage1_before_isotonic_full_20260425/`（2026-04-25 フル**直前**）。

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/gate_a_lane/unified_opt_t67_fsd21_calib_isotonic.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _isotonic_full_20260425
```

- **目安（参考）**: Wall 約 10.2 分前後。run 内は DB 前処理と折の長さ**で**変動する。
- **`predictions.csv` 例**: `artifacts/backtest/unified_opt_t67_fsd21_calib_isotonic_isotonic_full_20260425/20260425-112551/predictions.csv`（2 重 `isotonic` は Platt フル**と**同**く**`name` + **suffix**）。
- **判定・事後**: `decision=FAIL` だが `predictions` は**出力**。**事後**は**同一** 6 ファイルを**復元**（実施**済**）。
- 補助: `gate_a_scan_20260425/settlement_supplement_isotonic_full_20260425.csv`。JSON: `gate_a_scan_20260425/single_race_isotonic_full_20260425_gate_a.json`。

| 指標                            | isotonic フル OOF・同窓    |
| ------------------------------- | -------------------------- |
| `n_races`（`race_date` 絞り後） | 3905                       |
| `mean_expected_profit_sum`      | 約 1181.8 円               |
| `n_races_settlement_ok`         | 3905（空券**スキップ** 0） |
| `mean_realized_profit_jpy`      | **約 −450.1 円**           |

**比較**: 同**窓**の Platt フル（**§3.2**、決済 3386・`mean_realized` 約 −256 円）**に対し**、isotonic は期待を**大きく**見せる一方、実損は p24 同窓（約 −432 円）**より**悪化した。**ゲート A 未達**（期待と実損**の**双方**が**正**に**至ら**ない**）。

## 4. 単体（スモーク: 比較に**近い**窓のみ）

- 払戻: `settlement_supplement_platt_smoke_202510.csv`。
- **`race_date`**: 2025-03-01 〜 2025-10-26（**フル**同窓とは**非一致**）。

| 指標                       | 値（スモーク・Platt） | 前表 p24（窓 〜2026-04）参考 |
| -------------------------- | --------------------- | ---------------------------- |
| 評価レース数 n_races       | 2351                  | 3833                         |
| `mean_expected_profit_sum` | 約 524.9 円           | 約 1152 円                   |
| `mean_realized_profit_jpy` | **約 −284.0 円**      | **約 −432.1 円**             |

## 5. 次の一手

1. **2026-04-25 時点**: Platt フル（**§3.2**）および isotonic フル（**§3.3**）を**完了**した。校正版**のみ**の差分では**ゲート A**（期待・実損**益**の**双方**が正）に**到達**し**ていない**。
2. 次**は**校正版の**枠**を**越**え、**損失**・`ranking_aux`・P44/第2**段**特**徴**等**の TOML 改変、または**学習**方針**の**合議**に**回**す**（`gate_a_offline_scan_20260425` **§6**・本計画 **§11** と**整合\*\*）。

## 6. 改訂

**フル**以降**の**数値**差分**は**§3.2** 等**に**追記**し**、**大**改稿**は**新**日付**ファイル**か**本節**下**の**小**見**出し**に**分ける**。
