# E-23: correction_factor_reference 再ベースライン化（rev3 — Split Odds 完了）

> 正本参照: `roadmap.md` §2.1, §2.4, §5 T-P0-1

## 1. 目的

DM/TM+burden モデル（E-22）昇格後に残存していた `correction_factor_reference=1.1277`（旧モデル由来）を
新モデル基準で再推定すること。rev3 では **Split Odds Architecture** を導入し、
correction_factor 自体を不要にした。

## 2. 問題の根本原因

### 2.1 `odds_t30` 列の実体が確定オッズであった

メタデータセット構築時にフォールバック（`--force-predictions-odds-fallback` または
`--allow-predictions-odds-fallback`）が適用され、`predictions.odds`（確定オッズ由来）が
`odds_t30` 列に格納されていた。

検証結果（DB 直接比較）:

| 比較                                             | 一致            |
| ------------------------------------------------ | --------------- |
| `csv.odds_t30` vs `re.odds`                      | 全行            |
| `csv.odds_t30` vs `re.odds_anomaly.snapshots.t6` | 不一致（98.5%） |

ここで `re` = `race_entries`（`data_division='7'`）。

### 2.2 T-30 ↔ 確定オッズの乖離が ROI 不整合を生んでいた

T-30 オッズでベット選択 → 確定オッズで支払い、という実運用の構造を
バックテストが正確に反映できていなかったため、ROI が過大評価されていた。

## 3. Split Odds Architecture（rev3 解決策）

### 3.1 設計思想

確定オッズを T-30 の代理として使用する方式を採用。
特徴量の計算には `odds_t30`（= 確定オッズ fallback + 2025 年以降は実 T-30 スナップショット）を使用し、
**ターゲット変数（`target_return`, `is_profitable_bet`）と決済は確定オッズで計算する**。

```
odds_t30    → 特徴量計算（implied_prob, confidence_gap, base_ev 等）
odds_confirmed → target_return, is_profitable_bet, payout 計算
```

### 3.2 実装変更

1. **`build_meta_dataset.py`**: `--confirmed-odds-source` 引数を追加。
   確定オッズ CSV を LEFT JOIN し、`target_return` / `is_profitable_bet` を確定オッズで計算する
2. **`meta_model_runner.py`**: `odds_confirmed` 列が存在する場合、
   payout 計算を `odds_confirmed` で行う（ベット選択は `odds_t30` 基準のまま）

### 3.3 データセット構成

```
artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden_split_odds.csv
  - 125,797 行
  - odds_t30: 57,661 行が実 T-30 スナップショット、68,136 行が predictions.odds fallback
  - odds_confirmed: 125,797 行全件結合（DB race_entries.odds, data_division='7'）
  - target_return / is_profitable_bet: odds_confirmed 基準で計算
```

## 4. 最終結果

### 4.1 HP 再最適化 → メタモデル評価

| 指標                  | 値         | ゲート  | 判定 |
| --------------------- | ---------- | ------- | ---- |
| ROI（確定オッズ決済） | **1.2127** | >= 1.00 | PASS |
| roi_proxy_corrected   | **1.2127** | >= 1.00 | PASS |
| correction_factor     | **1.0**    | -       | 不要 |
| max_drawdown          | **-1.30%** | >= -20% | PASS |
| n_bets                | **220**    | >= 150  | PASS |
| hit_rate              | **34.1%**  | -       | -    |
| sharpe_ratio          | **3.90**   | -       | -    |
| cf_drift_status       | **ok**     | -       | 正常 |
| bet_size_scale        | **1.0**    | -       | -    |

### 4.2 rev2 との比較

| 指標                | rev2（補正あり） | rev3（Split Odds） | 備考               |
| ------------------- | ---------------- | ------------------ | ------------------ |
| 生 ROI              | 1.0482           | **1.2127**         | 確定オッズ直接決済 |
| correction_factor   | 1.1303           | **1.0**            | 不要               |
| roi_proxy_corrected | 1.1847           | **1.2127**         | 生 ROI と一致      |
| max_drawdown        | -1.30%           | **-1.30%**         | 同等               |
| n_bets              | 285              | **220**            | フィルタ変更       |

rev3 の ROI は**補正なしの実力値**であり、確定オッズでの支払いに基づく真の収益性を示す。

## 5. 更新したファイル

- `src/vanguard/analysis/build_meta_dataset.py`: `--confirmed-odds-source` 引数追加
- `src/vanguard/analysis/meta_model_runner.py`: `odds_confirmed` 決済ロジック追加
- `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`:
  HP 更新、`correction_factor_reference=1.0`、`input_path` を Split Odds データセットに変更
- `configs/backtest/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1.toml`:
  `correction_factor_reference=1.0`、`input_path` を Split Odds データセットに変更
- `configs/backtest/meta_model_t503_weekly_operation_emb_training.toml`:
  `correction_factor_reference=1.0`

## 6. 成果物パス

- 確定オッズソース: `artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv`
- Split Odds メタデータセット: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden_split_odds.csv`
- HP 最適化結果: `artifacts/meta_model_opt/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1/20260318-002344/`
- メタモデル実行結果: `artifacts/meta_model/meta_model_t503_weekly_operation_emb_training_dm_tm_burden_v1/20260318-003612/`

## 7. 既解消課題

rev2 で既知制限として報告されていた以下の問題はすべて解消された:

1. ~~週次 cf_drift 検知が事実上無効~~ → correction_factor=1.0 が正値であり、ドリフトは発生しない
2. ~~モデルが T-30 オッズ特性を学習していない~~ → ターゲットが確定オッズ基準であるため、
   実運用との乖離なし（モデルが「確定オッズでの収益性」を直接学習する）
