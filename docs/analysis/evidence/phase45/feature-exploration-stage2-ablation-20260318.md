# E-26 Stage2 特徴量探索（単列/グループ ablation + 判定テーブル, 2026-03-18）

> 証跡区分: DB 全カラム探索（T-P1-1）Step1-4  
> 正本参照: `docs/analysis/roadmap.md`  
> 関連仕様: `docs/analysis/feature-dictionary.md`

## 1. 目的

`T-P1-1` の完了条件に向けて、Stage2 特徴量セットの寄与を定量検証し、
採用維持/再検証/切り離し候補を判定可能な形式で固定することを目的とする。

本証跡では、以下 4 ステップを実行した。

1. カラム棚卸（可用率・欠損率・リークリスク・取得可否）
2. 単列 ablation（1列除外）
3. グループ ablation（意味単位除外）
4. 判定テーブル生成（採用判定ラベル付与）

## 2. 固定条件

| 項目         | 値                                                                                 |
| ------------ | ---------------------------------------------------------------------------------- |
| 本番設定     | `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml` |
| ベースライン | `roi_proxy_corrected=1.2127`, `n_bets=220`, `max_drawdown=-0.0130`                 |
| メタデータ   | `t503_proxy_long_oof_2023_2026w11_dm_tm_burden_split_odds.csv`                     |
| 実行モード   | `ablation`（除外時劣化で寄与を判定）                                               |

## 3. 実行内容

### 3.1 Step1: カラム棚卸

- スクリプト: `scripts/build_feature_column_inventory.py`
- 成果物:
  - `artifacts/feature_exploration/feature_column_inventory.csv`
  - `artifacts/feature_exploration/feature_column_inventory_shortlist.csv`

実測:

- 対象テーブル: 8
- 対象カラム: 560
- ショートリスト: 219

### 3.2 Step2: 単列 ablation

- スクリプト: `scripts/screening_meta_single_columns.py`
- 主成果物:
  - `artifacts/feature_exploration/meta_single_column_screening/single_column_screening_20260318-193948.csv`
  - `artifacts/feature_exploration/meta_single_column_screening/single_column_screening_20260318-193948.json`

結果:

- 上位10列（有効10列）すべてで `delta_roi_proxy_corrected < 0`
- 悪化幅上位:
  1. `odds_confirmed`: `-0.3377`
  2. `pred_proba_zscore_race`: `-0.1727`
  3. `tm_score`: `-0.1708`
  4. `tm_score_zscore`: `-0.1698`
  5. `weight_change_rate`: `-0.1620`

### 3.3 Step3: グループ ablation

- スクリプト: `scripts/screening_meta_feature_groups.py`
- 主成果物:
  - `artifacts/feature_exploration/meta_group_screening/group_screening_20260318-200039.csv`
  - `artifacts/feature_exploration/meta_group_screening/group_screening_20260318-200039.json`

結果:

| group                    | dropped_count | delta_roi_proxy_corrected | 備考                       |
| ------------------------ | ------------: | ------------------------: | -------------------------- |
| `odds_and_value`         |            19 |                   -0.2324 | 価格/期待値群の中核        |
| `structured_comment_min` |             3 |                   -0.1976 | 構造化コメント最小群も有効 |
| `course_calendar`        |             5 |                   -0.1207 | コース/開催文脈が寄与      |
| `mining_scores`          |             5 |                   -0.1093 | DM/TM 群は継続寄与         |
| `ranking_context`        |             5 |                   -0.0627 | 中程度寄与                 |
| `burden_physics`         |             2 |                   -0.0446 | 寄与はあるが相対的に小さい |
| `domain_guard`           |             1 |                    0.0000 | 今回条件では差分なし       |

### 3.4 Step4: 判定テーブル生成

- スクリプト: `scripts/build_feature_selection_decision_table.py`
- 主成果物:
  - `artifacts/feature_exploration/decision_tables/feature_selection_decision_20260318-201803.csv`
  - `artifacts/feature_exploration/decision_tables/feature_selection_decision_20260318-201803.md`

判定サマリ:

- `採用維持(高)`: 9
- `採用維持`: 6
- `再検証`: 1
- `切り離し候補`: 1

## 4. 結論

1. Stage2 の主要特徴量は単列/グループ両方で寄与が再現された。
2. `domain_guard` は今回条件で差分が 0 であり、切り離し候補と判定した。
3. `burden_ratio` は寄与はあるが悪化幅が小さく、再検証ラベルを付与した。
4. `T-P1-1` は Step1-4 を完了し、次段は Step5（週次実運用再現）へ遷移可能である。

## 5. 次アクション（Step5 接続）

1. A/B 条件を 2 本作成する。
   - A: 現行本番（対照）
   - B: `domain_guard` を除外（候補）
2. `burden_ratio` は B'（追加比較）で除外し、`n_bets` 変化を監査する。
3. `run_weekly_pipeline` で同一週ラベル比較を実施し、`weekly_comparison.csv` に統合する。

## 6. 変更ファイル

- `scripts/build_feature_column_inventory.py`
- `scripts/screening_meta_single_columns.py`
- `scripts/screening_meta_feature_groups.py`
- `scripts/build_feature_selection_decision_table.py`
- `docs/analysis/roadmap.md`
- `docs/README.md`
- 本書
