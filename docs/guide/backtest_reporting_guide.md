# 長期バックテスト レポーティング指南

## 要点

- **この文書の目的**: 長期バックテスト(BT)の正式レポートの書き方と、保存すべきファイル一式を決める
- **読者が取る判断**: 採用判断用か性能監査用かを先に選び、該当する契約（§3.1）に従う
- **いま関係あること**: 完成済みプリセットの定期測定は **性能監査**（§10.4）。本番採用・昇格は **採用レビュー**（§10.1 全文）

## 1. 目的と位置づけ

本書は、AI競馬予測システムにおける **長期バックテスト（BT）・複数系比較・本番昇格判断・完成品性能監査** のレポート形式を標準化するための指南である。

本書は単なる指標一覧ではなく、次を満たすための **レポート契約** である。

1. すべてのレビューを、選んだ種別（§3.1）に応じた **フルレビュー** として実施する
2. すべての正式レビュー成果物を `docs/review/<review_id>/` に一式出力する
3. モデル・較正器・セレクタ・プリセット・ゲート・設定・データ・コード・期間設計を構造化メタデータとして残す
4. ROIだけでなく、L1〜L7の層別分解により、勝因・敗因・採用理由を追跡可能にする
5. **採用レビュー**では、市場ベースライン、ナイーブベースライン、較正前後比較、見送り品質、選択バイアス対策を必須化する
6. **採用レビュー**の複数系比較では、多重比較補正・統計検定・封印テスト・パレート評価を必須化する
7. 算出不能な項目も省略せず、`N/A` と理由・改善策を明記する（CSV だけに `N/A` を置き、`review.md` の節ごと省略してはならない）

単体バックテストの詳細な指標定義・合格判定は、以下を参照する。

- [`archives/ai_keiba_backtest_guide.md`](archives/ai_keiba_backtest_guide.md) — アーカイブ済み Markdown 版フルリファレンス
- [`vol1_backtest_guide.html`](vol1_backtest_guide.html) — 単体バックテスト編（Vol.1）
- [`vol2_backtest_guide.html`](vol2_backtest_guide.html) — 複数系比較バックテスト編（Vol.2）

本書は、これらを長期 BT・実験レビュー・本番昇格判断に適用するための上位運用規約である。

### 1.1 正本の優先順位（本書の位置づけ）

本書は **レポート様式の正本** であり、指標の定義・採用ゲートの数値の正本ではない。衝突した場合は次の優先順位に従い、本書側を改訂する。

| 対象                                                                                                                              | 正本                                                                                           | 本書の役割                                               |
| --------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| 指標の定義（ROI 系 · drawdown · roi_proxy_corrected · 2 種類の「3%」の峻別）                                                      | `../spec/methodology-and-metrics.md`                                                           | ID 体系と表形式を与える                                  |
| 採用ゲートの数値（`roi_proxy_corrected ≥ 1.00` · `max_drawdown ≥ −0.20`（複合 −0.30）· `n_bets ≥ 150` · `p20_weekly_bets ≥ 2.0`） | `doctrine_layer_a_config.py`（system-design §9.8）                                             | §11.3 G00 として参照する。**本書で別の数値を定義しない** |
| 判断オッズの時点                                                                                                                  | `../spec/odds-time-pipeline-design.md`（週次・学習の正本は t6 = T-30。本番購入判断は実行時 τ） | frontmatter `odds` ブロックで宣言させる                  |
| Layer1 純粋契約・banned feature guard                                                                                             | `../spec/layer1-decision-layer-spec.md` + `configs/layer1_pure/banned_feature_columns.json`    | DQ05 / DQ10 として証跡化する                             |

---

## 2. 成果物配置ポリシー

### 2.1 常にフルレビューとする

レビューは、選んだ種別（§3.1）の契約を **すべて** 満たすフルレビューとして出力する。  
軽量レビュー、簡易レビュー、サマリーのみのレビューは原則として作成しない。

性能監査（§10.4）もフルレビューである。採用レビュー（§10.1）より節数は少ないが、**契約上省略可能な節は `N/A` 節として `review.md` に残す**。

全レビューは、次の形式でレビュー単位のサブディレクトリを作成する。

```text
docs/review/<YYYYMMDD>_<topic_slug>_<run_id>/
```

主成果物は必ず次のファイルとする。

```text
docs/review/<review_id>/review.md
```

`review.md` は、補助ファイルを開かなくても判断内容が理解できるようにする。  
図表、CSV、JSON、ログ、設定スナップショットは同一ディレクトリ配下に保存し、`review.md` から相対パスで参照する。

### 2.2 標準ディレクトリ構成

```text
docs/review/<review_id>/
  review.md
  summary.json
  run_metadata.json
  config_snapshot.yaml
  reproduction.md

  metrics/
    summary_metrics.csv
    data_quality_metrics.csv
    model_metrics.csv
    calibration_metrics.csv
    market_baseline_metrics.csv
    profitability_metrics.csv
    hit_metrics.csv
    buy_action_metrics.csv
    selector_quality_metrics.csv
    stake_metrics.csv
    bet_type_metrics.csv
    ev_band_metrics.csv
    odds_band_metrics.csv
    threshold_sensitivity_metrics.csv
    skip_quality_metrics.csv
    risk_metrics.csv
    condition_metrics.csv
    pairwise_tests.csv
    selection_bias_metrics.csv
    pareto_metrics.csv

  figures/
    equity_curve_overlay.png   # .svg 可（§2.6）
    rolling_roi_overlay.png
    drawdown_curve_overlay.png
    monthly_roi_heatmap.png
    calibration_curve_overlay.png
    ev_band_roi.png
    odds_band_roi.png
    buy_vs_skip_roi.png
    pareto_roi_mdd.png

  logs/
    command.txt
    stdout.log                 # 性能監査では N/A 可（§2.6）
    stderr.log
```

### 2.3 必須ファイル

| ファイル               | 必須 | 内容                                                                                                                           |
| ---------------------- | ---: | ------------------------------------------------------------------------------------------------------------------------------ |
| `review.md`            | 必須 | 人間が読む主レポート。判断・根拠・次アクションを含む                                                                           |
| `summary.json`         | 必須 | 機械可読サマリー。横断集計・ダッシュボード用                                                                                   |
| `run_metadata.json`    | 必須 | 実行条件、コード、データ、モデル、期間、乱数seed。**機械可読の正本**（frontmatter と同一ソースから生成し、差分があれば不合格） |
| `config_snapshot.yaml` | 必須 | 使用設定の固定保存。元TOML/YAMLの内容hashも記録                                                                                |
| `reproduction.md`      | 必須 | 再現コマンド、入力、出力、環境、注意点                                                                                         |
| `metrics/`             | 必須 | 指標CSV一式。算出不能項目は `N/A`                                                                                              |
| `figures/`             | 必須 | 必須可視化。算出不能なら `review.md` に理由を書く                                                                              |
| `logs/`                | 必須 | 実行コマンド。stdout/stderr は §2.6 に従う                                                                                     |

### 2.4 `docs/review` と `docs/analysis/evidence` の役割分担

`docs/review/<review_id>/` は、正式なフルレビュー成果物を保存する場所である。  
**採用レビュー**では採用・不採用・条件付き採用・継続検証・次アクションの正本は `review.md` とする。  
**性能監査**では劣化検知・継続監視の正本は `review.md` とするが、本番採用の正本にはならない（§3.1）。

`docs/analysis/evidence/` は、レビュー前の探索、閾値感度分析、途中実験、補助検証、仮説確認を保存する場所である。  
探索 evidence は、正式な採用判断の正本ではない。

探索 evidence を採用判断に使う場合は、`review.md` から相対パスで参照し、使用した evidence のファイル名・hash・生成日時を記録する。

推奨する棲み分け:

```text
docs/review/<review_id>/
  正式な判断レポート一式

docs/analysis/evidence/
  探索ログ、途中実験、閾値感度分析、補助検証

docs/history/
  採用確定した重要結論の時系列記録
```

### 2.5 N/A明示ルール

指標や図表は省略してはならない。  
算出できない場合は、該当節を残したうえで `N/A` とし、理由と改善策を記載する。

悪い例:

```text
CLVの節が存在しない
```

良い例:

```text
CLV: N/A
理由: odds_at_decision が中間ログに保存されていないため。
改善: 次回BTから odds_at_decision を必須カラムとして保存する。
```

### 2.6 図表・ログの代替形式

| 項目                           | 採用レビュー                   | 性能監査                                                |
| ------------------------------ | ------------------------------ | ------------------------------------------------------- |
| 図表形式                       | `.png` を正本とする            | `.svg` を許可する（matplotlib 未導入等）                |
| 図表 N/A                       | `review.md` §29 に理由・改善策 | 同上                                                    |
| `logs/stdout.log`              | 原則必須                       | `command.txt` のみでも可。`review.md` に N/A 理由を書く |
| `metrics/bet_type_metrics.csv` | 必須                           | `review.md` 内の券種別表で代替可。CSV は `N/A` + 理由可 |

---

## 3. 適用範囲

| 対象             | 例                                                                                            | レビュー種別（§3.1）            |
| ---------------- | --------------------------------------------------------------------------------------------- | ------------------------------- |
| セレクタ比較     | `milp_portfolio_selector` vs `greedy_marginal`                                                | 採用レビュー                    |
| プリセット比較   | `conservative` / `standard` / `diversify` / `aggressive` / `gamble`（正準 enum。glossary §3） | 採用レビュー                    |
| 完成品性能監査   | 五プリセット長期 OOF 再シミュレーション                                                       | **性能監査**                    |
| モデル系比較     | `lgbm_l1_v2c` vs `ensemble_v3` / primary vs shadow                                            | 採用レビュー                    |
| 較正比較         | raw probability vs calibrated probability                                                     | 採用レビュー                    |
| 資金配分比較     | 均等買い vs fractional Kelly vs EV比例                                                        | 採用レビュー                    |
| 閾値・ゲート比較 | EV閾値、オッズ下限、点数上限、予算上限                                                        | 採用レビュー（探索は evidence） |
| 長期BT           | 1年以上、複数eval window、walk-forward含む                                                    | 種別に応じる                    |
| 本番昇格判断     | 採用・不採用・条件付き採用・継続検証                                                          | 採用レビュー                    |

### 3.1 レビュー種別（契約の二系統）

正式レビューは、次の **2 種別** のいずれかを frontmatter で宣言する。混同してはならない。

| 種別             | `review_type`          | 典型 `comparison_type`                      | 目的                                       | 契約の正本           |
| ---------------- | ---------------------- | ------------------------------------------- | ------------------------------------------ | -------------------- |
| **採用レビュー** | `full_backtest_review` | `model_only` 〜 `system_level`（§5.3 A〜F） | 採用・不採用・本番昇格                     | §10.1 全文・§11 全文 |
| **性能監査**     | `performance_audit`    | `preset_performance_audit`                  | 完成済みプリセットの定期性能測定・劣化検知 | §10.4                |

性能監査の禁止事項:

- 結果確認後の閾値・プリセット・ゲート変更（§4.3 と同様）
- 性能監査の結果を、そのまま本番採用の根拠にしない（採用レビューを別途実施する）
- 未使用期間の「後半窓」を、封印テストの代替として開封済み扱いにしない

性能監査の典型例: [`20260613_u4_production_performance_audit_fpa004/`](../review/20260613_u4_production_performance_audit_fpa004/review.md)（U4 3系）· [`20260613_five_presets_performance_audit_fpa003/`](../review/20260613_five_presets_performance_audit_fpa003/review.md)（旧5系）· 履歴 FPA001/FPA002 は [`archives/`](../review/archives/README.md)
実装正本: `src/vanguard/analysis/five_presets_performance_audit.py`

単体系のみのレビューでも、選んだ種別のフル契約に従う。  
2系以上の比較では、種別に応じて §9 または §10.4 の統計比較を追加適用する。

---

## 4. バックテスト期間設計

### 4.1 基本原則

バックテスト期間は、学習・検証・比較テスト・封印テストに分けて記録する。

| 区分           | 用途                       | ルール                    |
| -------------- | -------------------------- | ------------------------- |
| 学習期間       | モデル学習                 | 評価に使わない            |
| 検証期間       | 閾値・較正・プリセット調整 | ここで調整を完了する      |
| 比較テスト期間 | 系比較・採用候補選定       | 結果確認後の再調整は禁止  |
| 封印テスト期間 | 最終OOS確認                | 全比較完了後に1回だけ開封 |

期間分割は原則として時系列分割とし、ランダム分割を使わない。  
同一レース内の馬が学習・検証・テストに分かれないよう、レース単位で分割する。

### 4.2 推奨期間

| 用途         | 推奨                              |
| ------------ | --------------------------------- |
| 長期BT       | 1年以上                           |
| 比較テスト   | 可能な限り複数eval windowを含める |
| 封印テスト   | 比較完了後に未使用期間を確保      |
| walk-forward | 全系で同一窓設定を使用            |
| 本番昇格判断 | 検証・比較・封印の3段階を分離     |

### 4.3 汚染ルール

比較テスト期間は、一度結果を確認した時点で汚染済みとみなす。  
その後に閾値・プリセット・除外条件・ゲート・対象券種・資金配分を変更した場合、同じ期間での再評価は探索扱いとし、本採用判定には使わない。

封印テスト期間は、全候補系・設定hash・採用候補を固定した後に1回だけ開封する。  
開封後に再調整した場合、その結果は封印テストではなく探索結果として扱い、新しい封印期間を設定する。

### 4.4 Walk-forward 窓定義

walk-forward を使う場合、以下を全系で統一し、メタデータに記録する。

| 項目                    | 内容           |
| ----------------------- | -------------- |
| `train_window`          | 学習窓長       |
| `validation_window`     | 検証窓長       |
| `test_window`           | 各評価窓長     |
| `step_size`             | 窓を進める幅   |
| `retrain_frequency`     | 再学習頻度     |
| `calibration_frequency` | 較正器更新頻度 |

窓定義が異なる系を直接比較してはならない。  
やむを得ず異なる場合は、比較設計を `system_level` とし、期間差の影響を明記する。

---

## 5. 再現性メタデータ

### 5.1 YAML frontmatter 標準

`review.md` の冒頭には、必ず以下のYAML frontmatterを置く。

```yaml
---
schema_version: "backtest-report-vNext-2.2"
review_id: "20260610_milp_vs_greedy_bt001"
generated_at: "2026-06-10T10:00:00+09:00"
review_type: "full_backtest_review"
topic: "milp_vs_greedy"
comparison_type: "system_level" # model_only / calibration_only / selector_only / preset_only / stake_only / system_level
verdict: "conditional_adopt" # adopt / conditional_adopt / reject / continue_review
proceed: true

code:
  git_sha: "<commit_hash>"
  branch: "<branch_name>"
  dirty: false
  runner: "<local/nas/github_actions>"

runtime:
  python_version: "<version>"
  os: "<os>"
  container_image: "<image_or_null>"
  random_seed: 42

data:
  data_snapshot_id: "<snapshot_id>"
  db_version: "<db_version>"
  feature_table_version: "<version>"
  odds_source: "<source>"
  payout_source: "<source>"
  jvdata_snapshot: "<snapshot_or_null>"
  banned_features_json_hash: "<sha256>" # configs/layer1_pure/banned_feature_columns.json（DQ10 と対）

scope:
  racing_body: "JRA"
  race_scope: "central"
  include_races:
    - "平地"
  exclude_races:
    - "障害"
    - "新馬"
  min_field_size: 8
  venues: "all"
  classes: "all"
  surfaces:
    - "芝"
    - "ダート"
  bet_types:
    - "win"
    - "place"
    - "wide"
    - "quinella"
    - "exacta"
    - "trio"
    - "trifecta"

odds:
  odds_at_decision_rule: "t6 (T-30)" # 週次・学習の正本。本番購入判断系は実行時 τ を明記（odds-time-pipeline-design）
  final_odds_rule: "確定オッズ"
  payout_rule: "確定払戻"
  settlement_basis: "confirmed_payout" # confirmed_payout（実払戻） / t6_proxy_odds（近似オッズ決済）。proxy の場合は correction を必須化
  correction:
    roi_proxy_corrected_used: false # t6_proxy_odds のとき true 必須
    correction_factor: null # 使用した保守係数
    correction_evidence: null # 係数推定 evidence への相対パス
  odds_source: "<source>"
  payout_source: "<source>"
  odds_leakage_check: true

periods:
  train: "<start>--<end>"
  validation: "<start>--<end>"
  comparison_test: "<start>--<end>"
  sealed_test: "<start>--<end or null>"

walk_forward:
  enabled: true
  train_window: "<duration>"
  validation_window: "<duration>"
  test_window: "<duration>"
  step_size: "<duration>"
  retrain_frequency: "<duration>"
  calibration_frequency: "<duration>"

model:
  model_id: "<model_id>"
  model_version: "<version>"
  trained_at: "<ISO8601>"
  train_period: "<start>--<end>"
  feature_set_id: "<feature_set_id>"
  artifact_path: "<path>"
  artifact_hash: "<sha256>"

calibration:
  calibrator_id: "<calibrator_id>"
  calibrator_type: "<none/isotonic/platt/beta/etc>"
  calibrator_version: "<version>"
  calibration_period: "<start>--<end>"
  artifact_path: "<path>"
  artifact_hash: "<sha256>"

selector:
  selector_id: "<selector_id>"
  selector_version: "<version>"
  algorithm: "<MILP/greedy_marginal/heuristic>"
  objective: "<profit/roi/risk_adjusted_profit>"

preset:
  preset_id: "<preset_id>"
  preset_name: "<display_name>"
  preset_version: "<version>"
  tactic_profile_version: "<version>" # 数値正本 tactic_profile.py の版（v2/v3 改称の取り違え防止）
  config_path: "<toml_or_yaml_path>"
  config_hash: "<sha256>"

bet_generation:
  ev_threshold_rule: "<rule>"
  confidence_threshold_rule: "<rule>"
  max_bets_per_race: 5
  max_stake_per_race: 1000
  min_stake_unit: 100
  allow_multiple_bet_types_per_race: true

gates:
  ev_min: 1.10
  ev_max: 1.25
  odds_min: 10.0
  odds_max: 20.0
  min_odds_wide: true
  max_bets_per_race: 5
  max_stake_per_race: 1000

stake_rule:
  comparison_stake_mode: "flat"
  production_stake_mode: "fractional_kelly"
  flat_stake_per_bet: 100
  kelly_fraction: 0.25 # 例。現行本番は 1/8 (0.125) 半移行 — glossary「不変要素 4 項目」参照
  max_fraction_of_bankroll_per_race: 0.01

comparison:
  purpose: "best_selection" # best_selection / difference_analysis / ensemble_validation / degradation_detection
  objective_priority: "practical_max" # roi_max / profit_max / stability_max / practical_max
  targets:
    - system_id: "<system_a>"
      model_id: "<model_id>"
      calibrator_id: "<calibrator_id>"
      selector_id: "<selector_id>"
      preset_id: "<preset_id>"
      config_path: "<path>"
      config_hash: "<sha256>"
    - system_id: "<system_b>"
      model_id: "<model_id>"
      calibrator_id: "<calibrator_id>"
      selector_id: "<selector_id>"
      preset_id: "<preset_id>"
      config_path: "<path>"
      config_hash: "<sha256>"

bootstrap:
  method: "block"
  block_length: "2 weeks"
  n_resamples: 5000
  random_seed: 42

sealed_test_opening:
  enabled: true
  sealed_period: "<start>--<end>"
  candidate_systems_frozen_at: "<ISO8601>"
  opened_at: "<ISO8601 or null>"
  opened_by: "<user/tool or null>"
  candidate_systems_at_opening:
    - system_id: "<system_id>"
      model_id: "<model_id>"
      preset_id: "<preset_id>"
      config_hash: "<sha256>"
---
```

### 5.2 `pipeline` の扱い

`pipeline` は表示用の短縮名として使用してよい。  
ただし、再現性の正本は `model` / `calibration` / `selector` / `preset` / `gates` / `code` / `data` / `scope` / `periods` の構造化メタデータである。

### 5.3 比較設計の宣言

比較開始前に、以下のいずれかを明示する。

```text
A. model_only       : 予測モデルのみ異なり、買い目・資金・ゲートは統一
B. calibration_only : 較正器のみ異なり、モデル・選別・資金は統一
C. selector_only    : セレクタのみ異なり、モデル・候補・資金は統一
D. preset_only      : プリセットのみ異なり、モデル・セレクタは統一
E. stake_only       : 資金配分のみ異なり、候補・選別は統一
F. system_level     : モデル + 較正 + セレクタ + プリセット + ゲートを含む系全体比較
G. preset_performance_audit : 完成済みプリセット横断の性能監査（§10.4）。`comparison_type` 専用。セレクタ差を含む場合は **実質 F** として層別分解に注記する
```

A〜Fを混在させる場合は、ROI差の原因が判別不能になるため、層別分解を必須とする。  
G は性能監査専用であり、採用レビューの A〜F とは別トラックである。

### 5.4 中間ログの必須カラム

1行1買い目の中間ログがない系は、見送り分析・閾値分析・層別分解ができないため、原則として比較対象から除外する。

```text
race_id, race_date, venue, race_no,
horse_id, horse_no, horse_name,
bet_type, bet_selection,
predicted_prob_raw, predicted_prob_calibrated,
confidence_score, odds_at_decision, final_odds,
expected_value_raw, expected_value_calibrated,
buy_flag, skip_reason, selector_rank,
stake, payout, profit, result,
odds_at_decision_source, settlement_basis, prediction_version,
model_id, calibrator_id, selector_id, preset_id, config_hash
```

`odds_at_decision_source` は判断オッズの出所（t6 スナップショット / 実行時 τ / fallback 代用）を行単位で残す。旧形式 CSV（出所列なし）はリーク除外フィルタが機能しないため、比較対象に入れる場合は N/A 理由と除外件数を明記する。

---

## 6. 評価の7層構造

バックテスト評価は、次の7層を分けて報告する。

```text
L1 予測性能       → ランキング精度（AUC, Race-wise AUC, Top-K, NDCG）
L2 確率品質       → 確率較正（Log Loss, Brier, ECE, Calibration Curve）
L3 期待値推定     → EV帯別回収率、EV単調性、過大EV検知
L4 買い目選別     → セレクタ品質、購入率、見送り品質、機会損失
L5 資金配分       → 均等買い比較、Kelly適合度、stake集中度
L6 リスク耐性     → MDD, Calmar, VaR/CVaR, 破産確率
L7 再現性・頑健性 → 年度別・月別・eval window別・条件別ROIの安定性
```

最重要命題:

```text
買うべきところを買い、見送るべきところを見送り、
現実的な点数と予算で、リスクに耐えながら、
市場ベースラインを上回り、
アウトオブサンプルで長期的に100%超の回収率を示せているか。
```

---

## 7. 指標ID体系

自動集計・JSON化・チェックリスト連携のため、指標IDは重複させない。

| Prefix | 領域                       | 例                               |
| ------ | -------------------------- | -------------------------------- |
| `DQ`   | データ健全性               | 欠損率、future_info_pass         |
| `R`    | 収益性                     | ROI、回収率、純利益              |
| `H`    | 的中・配当                 | 的中率、平均配当、CLV            |
| `BA`   | 購入行動                   | 購入率、平均点数、予算消化率     |
| `SQ`   | セレクタ品質               | MILP/greedy比較、選択転倒率      |
| `ST`   | 資金配分                   | stake方式、Kelly、stake集中度    |
| `K`    | リスク                     | MDD、Sharpe、Calmar、VaR         |
| `M`    | モデル性能                 | AUC、Log Loss、Brier、Top-K      |
| `MB`   | 市場・ナイーブベースライン | 1/オッズ、ランダム、1番人気      |
| `CAL`  | 較正深掘り                 | 較正前後、人気別calibration      |
| `S`    | 見送り品質                 | 見送りROI、機会損失              |
| `O`    | 実運用耐性                 | オッズ変動、購入不能率           |
| `TH`   | 閾値感度                   | EV閾値、点数上限、オッズ下限     |
| `C`    | 多重比較                   | Reality Check、FDR、Bootstrap CI |
| `P`    | ペアワイズ検定             | DM検定、Wilcoxon、ROI差CI        |
| `I`    | 相関・被覆度               | 買い目重複率、収益相関           |
| `SB`   | 選択バイアス対策           | DSR、PBSR、封印テスト            |
| `DC`   | 意思決定                   | パレート、総合スコア、採用判定   |

旧版の `B01-B08` は購入行動を表していたが、vNext-2では `BA01-BA09` に改番する。  
選択バイアス対策は必ず `SB01-` を使用する。

---

## 8. フルレポート指標カタログ

以下は各系ごとに省略せず算出・記載する。サマリー表に載せる指標も、詳細節ではフルセットを出す。

### 8.1 データ健全性指標

| ID   | 指標                      | 内容                                                          |            必須 |
| ---- | ------------------------- | ------------------------------------------------------------- | --------------: |
| DQ01 | 対象レース数              | BT対象レース総数                                              |            必須 |
| DQ02 | 対象買い目候補数          | 生成候補の総数                                                |            必須 |
| DQ03 | 除外レース数              | 条件により除外したレース数                                    |            必須 |
| DQ04 | 欠損率                    | 主要特徴量・オッズ・結果の欠損率                              |            必須 |
| DQ05 | future_info_pass          | 未来情報混入チェックの合否                                    |            必須 |
| DQ06 | odds_timestamp_valid      | 判定用オッズ取得時刻の妥当性                                  |            必須 |
| DQ07 | payout_consistency        | 払戻計算の整合性                                              |            必須 |
| DQ08 | intermediate_log_complete | 必須カラムの充足                                              |            必須 |
| DQ09 | period_split_valid        | 期間分割が時系列・レース単位で正しいか                        |            必須 |
| DQ10 | banned_feature_guard_pass | banned feature guard の実行有無・違反 0 件・使用 JSON の hash | Layer1 系は必須 |

### 8.2 収益性指標（L3〜L4成果）

> **「EV」表記の定義（必読）**: 本書の EV 帯・EV 閾値（例: `1.10 <= EV < 1.25`）は **expected_return_index（ERI = p × odds_adj）** を指す。spec 正本（optimization-design §9.3）の `ev = p × o_adj − 1` とは **+1 の差** がある（ERI 1.10 = ev 0.10）。レポート内では一貫して **ERI 表記** とし、spec の `ev` と併記する場合は単位を明示する。混在は §14.3 で不合格とする。

| ID  | 指標                   | 計算式・内容                                                      | 目安                                                                                                  |
| --- | ---------------------- | ----------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| R01 | 総購入額               | 全購入買い目の購入額合計                                          | —                                                                                                     |
| R02 | 総払戻額               | 的中買い目の払戻額合計                                            | —                                                                                                     |
| R03 | 純利益                 | 総払戻 − 総購入                                                   | プラスで最低条件                                                                                      |
| R04 | 回収率                 | 総払戻 / 総購入 × 100                                             | 100%+ / 105%+ / 110%+                                                                                 |
| R05 | ROI                    | 純利益 / 総購入 × 100                                             | 0%+ / +5%+ / +10%+                                                                                    |
| R06 | 券種別ROI              | 券種別純利益 / 券種別購入額 × 100                                 | 主力券種100%+                                                                                         |
| R07 | 期待値帯別回収率       | EV帯ごとの実績回収率                                              | EV上昇に対して単調増加が理想                                                                          |
| R08 | オッズ帯別回収率       | オッズ帯ごとの実績回収率                                          | 複数帯プラスが望ましい                                                                                |
| R09 | 利益寄与率             | カテゴリ純利益 / 全体純利益 × 100                                 | 特定条件集中を確認                                                                                    |
| R10 | 一撃依存度             | 上位5払戻 / 総払戻 × 100                                          | 40%未満推奨                                                                                           |
| R11 | 最大払戻寄与率         | 最大的中1件 / 総払戻 × 100                                        | 一撃除外後ROIとセット                                                                                 |
| R12 | プロフィットファクター | 総利益 / 総損失                                                   | 1.05+ / 1.10+ / 1.20+                                                                                 |
| R13 | ペイオフレシオ         | 平均利益額 / 平均損失額                                           | 戦略依存                                                                                              |
| R14 | 一撃除外後ROI          | 最大払戻または上位1%利益除外後ROI                                 | 再現性確認                                                                                            |
| R15 | ROI 95% CI             | ブロックBootstrap推定                                             | サマリー必須                                                                                          |
| R16 | roi_slippage_3pct      | 約定後 3% ストレス ROI（methodology の「2 つの 3%」を混同しない） | Vanguard レーンは必須                                                                                 |
| R17 | roi_proxy_corrected    | 近似オッズ決済時の補正後 ROI（保守係数 × 確定長期 ROI）           | `settlement_basis: t6_proxy_odds` のとき必須。係数と evidence を frontmatter `odds.correction` に記録 |

必須表:

- 券種別成績表: 券種 × 購入額, 払戻額, 純利益, 回収率, ROI, 的中率, 平均点数, 最大DD
- EV帯別成績表: EV帯 × 購入数, 購入額, 回収率, ROI, 純利益, 見送り数, 見送り回収率
- オッズ帯別成績表: オッズ帯 × 購入数, 購入額, 回収率, ROI, 純利益, 的中率

EV帯は標準区分に加え、重点区分を必ず出す。

```text
標準区分:
EV < 1.00
1.00 <= EV < 1.10
1.10 <= EV < 1.25
1.25 <= EV < 1.50
EV >= 1.50

重点区分:
1.10 <= EV < 1.25  # 安定利益帯として重点監視
EV >= 1.25         # 膨張EV・過大推定・サンプル不足を疑う
```

オッズ帯は標準区分に加え、重点区分を必ず出す。

```text
標準区分:
1.0〜2.9
3.0〜6.9
7.0〜14.9
15.0〜49.9
50.0以上

重点区分:
7.0〜10.0
10.0〜20.0   # エッジ候補帯として重点監視
20.0〜50.0
```

### 8.3 的中・配当指標

| ID  | 指標          | 計算式・内容                                      | 目安                       |
| --- | ------------- | ------------------------------------------------- | -------------------------- |
| H01 | 買い目的中率  | 的中数 / 購入数 × 100                             | 平均配当とセット           |
| H02 | レース的中率  | 1つ以上的中した購入レース / 購入レース数          | トリガミ率とセット         |
| H03 | 券種別的中率  | 券種ごとの的中率                                  | 券種性質を考慮             |
| H04 | 平均配当      | 的中払戻倍率の平均                                | 高すぎる場合一撃依存       |
| H05 | 中央値配当    | 的中配当の中央値                                  | 平均と併記                 |
| H06 | トリガミ率    | 的中したがレース収支マイナス / 的中レース数 × 100 | 10%未満良好 / 40%+要見直し |
| H07 | CLV           | (推奨時オッズ − 確定オッズ) / 確定オッズ          | 正値が望ましい             |
| H08 | 平均的中間隔  | 的中レース間隔の平均                              | UX確認                     |
| H09 | 的中間隔95%点 | 長期連敗体感の確認                                | UX確認                     |

### 8.4 購入行動指標（L4）

| ID   | 指標         | 計算式・内容                  | 目安                                                    |
| ---- | ------------ | ----------------------------- | ------------------------------------------------------- |
| BA01 | 対象レース数 | BT対象全レース                | 母数として必須                                          |
| BA02 | 購入レース数 | 1点以上購入したレース数       | —                                                       |
| BA03 | 購入率       | 購入レース / 対象レース × 100 | 5%未満サンプル注意 / 15〜30%バランス / 50%+ ROI低下注意 |

**U4 3 枠サブ帯（B03 · 2026-06-15 製品正本）** — 全体 **10–30%**（BA03）内 · **G-PR 順位**（利益最大 > 標準(堅実) > 別券種）を維持する。

| UI 表示名      | 内部キー    | サブ帯（購入率） |
| -------------- | ----------- | ---------------- |
| **利益最大**   | `focus`     | **20–32%**       |
| **標準(堅実)** | `standard`  | **14–20%**       |
| **別券種**     | `defensive` | **10–14%**       |

`PRESET_PR_REFERENCE_BANDS`（`stage1_deploy_preset_participation_alignment.py`）が探索 · 監査の数値正本である。利益最大帯は **2026-06-15** に **20–28% → 20–32%** へ緩和（joint #24 全窓 PR **31.4%** を帯内に載せる製品判断）。
| BA04 | 平均購入点数 | 総購入点数 / 購入レース数 | 中央値・最大も出す |
| BA05 | 平均購入額 | 総購入額 / 購入レース数 | 中央値購入額も出す |
| BA06 | 予算消化率 | 実購入額 / 設定1レース予算 × 100 | 30〜70%現実的 / 100%超は違反 |
| BA07 | 予算超過率 | 予算超過レース / 購入レース × 100 | 原則0% |
| BA08 | 購入点数上限到達率 | 上限まで買ったレース / 購入レース | 高すぎる場合制約が強すぎる |
| BA09 | 参戦密度 | 購入率・平均点数・平均購入額の総合評価 | プリセット比較の主要軸 |

### 8.5 セレクタ品質指標（L4）

MILP、greedy、heuristic等の買い目選択アルゴリズムを比較する場合、以下を必須とする。

| ID   | 指標                  | 内容                                 | 目安               |
| ---- | --------------------- | ------------------------------------ | ------------------ |
| SQ01 | selector_id           | 使用したセレクタID                   | 必須               |
| SQ02 | candidate_count       | EV・ゲート通過前の候補数             | 必須               |
| SQ03 | selected_count        | 実際に購入した買い目数               | 必須               |
| SQ04 | selection_roi         | 選択買い目ROI                        | 高いほど良い       |
| SQ05 | skipped_candidate_roi | 候補だが未選択の仮想ROI              | 高い場合は機会損失 |
| SQ06 | budget_efficiency     | 予算内で高品質候補を選べた度合い     | 高いほど良い       |
| SQ07 | inversion_rate        | 低品質候補が高品質候補を押し出した率 | 低いほど良い       |
| SQ08 | marginal_loss         | 未選択高EV候補の機会損失             | 低いほど良い       |
| SQ09 | solve_status          | MILP等の最適化ステータス             | optimal推奨        |
| SQ10 | solve_time            | 最適化に要した時間                   | 実運用制約と照合   |

`greedy_marginal` などの逐次選択方式は、参戦密度が高くなるほど選択転倒を起こしやすいため、`SQ07 inversion_rate` を必須監視する。

### 8.6 資金配分指標（L5）

比較時は、原則として均等買いを基準とする。  
採用後の運用BTでは、fractional KellyやEV比例などの資金配分を別トラックで評価する。

| ID   | 指標                 | 内容                                            | 目安                     |
| ---- | -------------------- | ----------------------------------------------- | ------------------------ |
| ST01 | stake方式            | 均等買い / EV比例 / 確率比例 / fractional Kelly | 必須                     |
| ST02 | 均等買いROI          | 比較基準となるROI                               | 複数系比較では原則必須   |
| ST03 | 実運用stake ROI      | 実際の資金配分方式でのROI                       | ST02と比較               |
| ST04 | stake差分効果        | 実運用stake ROI − 均等買いROI                   | プラスなら資金配分が寄与 |
| ST05 | stake集中度          | 上位5%レース投資比率 / Gini                     | 過集中に注意             |
| ST06 | fractional Kelly係数 | 1/2, 1/4, 1/8 Kelly等                           | フルKelly非推奨          |
| ST07 | Kelly上限到達率      | 推奨stakeが上限に張り付いた率                   | 高すぎる場合過大確信     |
| ST08 | 最低購入単位未満率   | 100円単位に丸められない率                       | 実運用制約確認           |
| ST09 | 予算超過率           | 予算超過レース / 購入レース                     | 原則0%                   |
| ST10 | 丸め誤差影響         | 理論stakeと実購入stakeの差分影響                | 実運用耐性               |

### 8.7 リスク・安定性指標（L6）

| ID  | 指標            | 内容                             | 目安                                         |
| --- | --------------- | -------------------------------- | -------------------------------------------- |
| K01 | 資金曲線        | レース順累積収支                 | 右肩上がり・長期停滞を確認                   |
| K02 | 最大DD額        | 資金曲線の峰から谷への最大下落額 | —                                            |
| K03 | 最大DD率        | 最大DD / ピーク資産 × 100        | 10%未満安定 / 20〜35%許容 / 50%+危険         |
| K04 | 最長連敗        | 的中なし連続最大レース数         | 券種別も出す                                 |
| K05 | 連敗分布        | 平均 / 75% / 95% / 最大          | UX指標                                       |
| K06 | Sharpe Ratio    | 平均レースリターン / 標準偏差    | 0.3〜0.5有望 / 0.5〜1.0良好 / 1.0+過学習疑い |
| K07 | Sortino Ratio   | 平均リターン / 下方偏差          | 0.5+有望 / 1.0+良好                          |
| K08 | Calmar Ratio    | 期間ROI / 最大DD                 | 0.3〜0.5及第 / 0.5〜1.0良好 / 1.0+優秀       |
| K09 | VaR95 / CVaR95  | 悪い5%の境界・平均損失           | 三連系で特に有用                             |
| K10 | 破産確率        | Monte Carloで推定                | 初期資金・破産ラインを明記                   |
| K11 | 月次ROI標準偏差 | 月次回収率の標準偏差             | 15%未満安定 / 30%+不安定                     |
| K12 | 一撃除外後DD    | 上位払戻除外後のDD               | 再現性確認                                   |

必須可視化:

- 資金曲線: 全系重ね描き
- ローリングROI: 全系重ね描き
- ドローダウン曲線: 全系重ね描き
- 月別ROIヒートマップ

### 8.8 モデル性能指標（L1〜L2）

モデル性能は、ROIの主評価ではなく、ROI差の原因切り分けのために必須とする。  
学習時・検証時の値と、BT期間で再計算した値を必ず分ける。

| ID  | 指標                   | 意味                         | 目安                                        |
| --- | ---------------------- | ---------------------------- | ------------------------------------------- |
| M01 | AUC-ROC                | 勝ち馬のランキング精度       | 0.60+最低 / 0.65+実用 / 0.75+リーケージ疑い |
| M02 | Race-wise AUC          | レースごとAUC平均            | 0.63+目安                                   |
| M03 | PR-AUC                 | 不均衡対応の適合率-再現率AUC | AUC-ROCとセット                             |
| M04 | Log Loss               | 確率予測の対数損失           | 市場ベースラインより改善                    |
| M05 | Brier Score            | 平均二乗確率誤差             | 0.065〜0.075良好目安                        |
| M06 | ECE                    | 予測確率と実測勝率の乖離     | 0.02未満良好 / 0.05+要補正                  |
| M07 | Calibration Curve      | 予測vs実測の可視化           | 45度線に近い                                |
| M08 | Top1 / Top2 / Top3勝率 | AI上位K頭に勝ち馬            | Top1 20〜30%+ / Top3 60〜70%+               |
| M09 | NDCG@K                 | 上位ランキングの質           | K=3,5                                       |
| M10 | MAP@K                  | 上位K頭への正解含有          | 複勝圏評価向け                              |
| M11 | Spearman順位相関       | 予測順位 vs 実着順           | 0.18〜0.28良好 / 0.28+優秀                  |
| M12 | Lift / Gain            | 上位群の勝率 / 全体勝率      | 上位抽出力                                  |
| M13 | BT期間drift            | BT期間指標 − 検証期間指標    | 劣化検知                                    |

必須表:

| metric_id | 指標     | train/valid | BT overall | sealed test | drift | 判定 |
| --------- | -------- | ----------: | ---------: | ----------: | ----: | ---- |
| M01       | AUC      |             |            |             |       |      |
| M04       | Log Loss |             |            |             |       |      |
| M05       | Brier    |             |            |             |       |      |
| M06       | ECE      |             |            |             |       |      |

### 8.9 市場・ナイーブベースライン比較

競馬予測の本質は、単に的中することではなく、市場に勝つことである。  
そのため、以下のベースラインを可能な限り併走させる。

| ID   | ベースライン               | 内容                           | 必須度         |
| ---- | -------------------------- | ------------------------------ | -------------- |
| MB01 | market implied probability | `1 / odds` を確率として使う    | 必須           |
| MB02 | random buy                 | 同購入率・同点数でランダム購入 | 推奨           |
| MB03 | favorite buy               | 1番人気または上位人気を購入    | 推奨           |
| MB04 | public odds rank           | オッズ順位のみのランキング     | 推奨           |
| MB05 | no-calibration model       | 較正前モデル                   | 較正比較時必須 |

必須比較表:

| 系                  | Log Loss | Brier | ECE | 回収率 | ROI |   n | ROI 95% CI | 備考     |
| ------------------- | -------: | ----: | --: | -----: | --: | --: | ---------: | -------- |
| AI system           |          |       |     |        |     |     |            |          |
| market implied prob |          |       |     |        |     |     |            | 1/odds   |
| random buy          |          |       |     |        |     |     |            | 同購入率 |
| favorite buy        |          |       |     |        |     |     |            | 1番人気  |

### 8.10 較正深掘り指標

確率較正はEV計算とROIに直結するため、以下を必須とする。

| ID    | 指標                  | 内容                             | 目的                   |
| ----- | --------------------- | -------------------------------- | ---------------------- |
| CAL01 | 較正前Log Loss        | raw probabilityのLog Loss        | 較正効果確認           |
| CAL02 | 較正後Log Loss        | calibrated probabilityのLog Loss | 同上                   |
| CAL03 | 較正前Brier           | raw probabilityのBrier           | 同上                   |
| CAL04 | 較正後Brier           | calibrated probabilityのBrier    | 同上                   |
| CAL05 | 較正前ECE             | raw probabilityのECE             | 同上                   |
| CAL06 | 較正後ECE             | calibrated probabilityのECE      | 同上                   |
| CAL07 | EV帯単調性            | EV帯上昇に対する実績ROI単調性    | EV妥当性確認           |
| CAL08 | 購入対象ECE           | 実際の購入候補に限定したECE      | 収益直結領域の確認     |
| CAL09 | 人気別Calibration     | 人気帯ごとの予測確率 vs 実測率   | 人気過大・過小推定検知 |
| CAL10 | オッズ帯別Calibration | オッズ帯ごとの予測確率 vs 実測率 | 配当帯ごとの歪み検知   |

必須表:

| 系     | calibration | Log Loss | Brier | ECE | EV単調性 | EV1.10-1.25 ROI | 購入率 | 判定 |
| ------ | ----------- | -------: | ----: | --: | -------: | --------------: | -----: | ---- |
| before | none/raw    |          |       |     |          |                 |        |      |
| after  | calibrated  |          |       |     |          |                 |        |      |

人気・オッズ帯別Calibration:

| セグメント     | 件数 | 平均予測確率 | 実測的中率 | 差分pt | ECE寄与 | 判定 |
| -------------- | ---: | -----------: | ---------: | -----: | ------: | ---- |
| 1番人気        |      |              |            |        |         |      |
| 2〜3番人気     |      |              |            |        |         |      |
| 4〜6番人気     |      |              |            |        |         |      |
| 7番人気以下    |      |              |            |        |         |      |
| オッズ1〜3倍   |      |              |            |        |         |      |
| オッズ3〜7倍   |      |              |            |        |         |      |
| オッズ7〜15倍  |      |              |            |        |         |      |
| オッズ15〜50倍 |      |              |            |        |         |      |

### 8.11 見送り品質・機会損失指標（L4）

| ID  | 指標               | 計算式・内容                             | 目安                          |
| --- | ------------------ | ---------------------------------------- | ----------------------------- |
| S01 | 見送りレース数     | 対象 − 購入レース                        | —                             |
| S02 | 見送り率           | 見送り / 対象 × 100                      | —                             |
| S03 | 見送り候補買い目数 | 生成したが未購入の候補数                 | 理由別内訳必須                |
| S04 | 見送り群仮想回収率 | 見送り候補の仮想払戻 / 仮想購入 × 100    | 80%未満妥当 / 105%+機会損失大 |
| S05 | 見送り群仮想利益   | 仮想払戻 − 仮想購入                      | —                             |
| S06 | 機会損失率         | 見送り群仮想利益 / 購入群純利益 × 100    | 0〜30%小 / 200%+厳しすぎ      |
| S07 | 利益機会捕捉率     | 購入群利益 / (購入+見送り利益) × 100     | 70%+良好 / 30%未満要見直し    |
| S08 | 見送り理由別ROI    | 理由ごとの仮想回収率                     | 点数上限・予算上限診断        |
| S09 | 見送り高期待値率   | EV≥1.10なのに見送った / 見送り候補 × 100 | 10%未満適切 / 20%+厳しすぎ    |

必須比較表:

| 群       | 回収率 | ROI | 純利益 | 的中率 | 平均点数 | 最大DD |
| -------- | -----: | --: | -----: | -----: | -------: | -----: |
| 購入群   |        |     |        |        |          |        |
| 見送り群 |        |     |        |        |          |        |

### 8.12 条件別・頑健性分析（L7）

長期BTでは、以下を系ごとに表形式で出揃える。比較レポートでは系×条件のマトリクスにする。

| 分析軸        | 必須列                                          |
| ------------- | ----------------------------------------------- |
| 年度別        | 購入数, 回収率, ROI, ROI 95% CI, 的中率, 純利益 |
| 月別          | 同上。季節性・劣化検知                          |
| eval window別 | 同上。walk-forward各窓                          |
| 競馬場別      | 同上                                            |
| 芝・ダート別  | 同上                                            |
| 距離区分別    | 短距離 / マイル / 中距離 / 長距離               |
| 馬場状態別    | 良 / 稍重 / 重 / 不良                           |
| クラス別      | 未勝利〜重賞                                    |
| 頭数別        | 出走頭数帯                                      |
| 人気帯別      | 1番人気〜10番人気以下                           |
| オッズ帯別    | R08と同一                                       |
| EV帯別        | R07と同一                                       |

### 8.13 実運用耐性指標

| ID  | 指標         | 内容                           | 目安           |
| --- | ------------ | ------------------------------ | -------------- |
| O01 | オッズ変動率 | 確定オッズ / 推奨時オッズ      | 0.9〜1.1安定   |
| O02 | 期待値消失率 | 推奨時OK → 確定時NG            | 10%未満良好    |
| O03 | CLV          | H07再掲                        | 正値が望ましい |
| O04 | 購入不能率   | 締切・予算・単位未満・点数過多 | 0%理想         |
| O05 | 処理時間     | レースあたり推論・選別時間     | 締切前に余裕   |
| O06 | 最適化失敗率 | MILP等の非optimal/timeout率    | 0%理想         |

### 8.14 閾値感度分析・探索ログ

閾値感度分析は、本番採用前の診断・探索として実施する。  
ただし、テスト期間または封印テスト期間の結果を見て閾値を後出し調整してはならない。

以下を `metrics/threshold_sensitivity_metrics.csv` に保存し、`review.md` に要約する。

| ID   | 分析          | 内容                                           |
| ---- | ------------- | ---------------------------------------------- |
| TH01 | EV閾値別      | EV 1.00〜1.30 の閾値別ROI・購入率・DD          |
| TH02 | 信頼度閾値別  | confidence threshold別のROI・購入率・見送りROI |
| TH03 | 点数上限別    | max_bets_per_race別のROI・機会損失             |
| TH04 | 1レース予算別 | max_stake_per_race別のROI・DD・破産確率        |
| TH05 | オッズ下限別  | min_odds / min_odds_wide別のROI・購入率        |
| TH06 | EV帯上限制御  | EV過大帯を除外した場合のROI・安定性            |

探索により採用した閾値は、検証期間で固定したうえで、比較テスト期間・封印テスト期間では変更しない。

---

## 9. 複数系比較の追加指標

2系以上を比較する場合、§8のフルレポートを全系で出揃えたうえで、以下を追加する。

### 9.1 比較前の独立フル評価

複数系比較では、比較サマリーを作成する前に、各系の単系フルレビューを独立に完了させる。  
比較結果を見た後に、特定系だけ指標・閾値・除外条件を変更してはならない。

### 9.2 多重比較・統計検定

| ID  | 手法                   | 適用場面                                                                                                 |
| --- | ---------------------- | -------------------------------------------------------------------------------------------------------- |
| C01 | 偽発見リスク           | `1 − (1−α)^K`（α=0.05, K=系の数）を記載                                                                  |
| C02 | Bonferroni補正         | K≦4                                                                                                      |
| C03 | Benjamini-Hochberg FDR | K≧5推奨                                                                                                  |
| C04 | White's Reality Check  | ROI系間比較。ブロックBootstrapを使用。ブロック長は1〜4週を目安に、開催日・週次相関を考慮して事前宣言する |
| C05 | Hansen SPA検定         | 外れ値系の影響を除外したい場合                                                                           |
| C06 | z統計量（単系ROI）     | `z = (ROI − 0) / (σ / √n)`                                                                               |
| C07 | ブートストラップCI     | 各系ROI 95% CI。ブロックBS、5,000回以上推奨                                                              |

ブートストラップ設定は `run_metadata.json` と `review.md` に記録する。

```yaml
bootstrap:
  method: "block"
  block_length: "2 weeks"
  n_resamples: 5000
  random_seed: 42
```

### 9.3 ペアワイズ検定

| ID  | 検定              | 対象                                 |
| --- | ----------------- | ------------------------------------ |
| P01 | Diebold-Mariano   | Log Loss / Brier差。HAC標準誤差必須  |
| P02 | ブロックBootstrap | ROI差・純利益差の信頼区間            |
| P03 | Wilcoxon符号順位  | レース単位収支差。外れ値頑健         |
| P04 | McNemar           | 同一レース群の的中率差               |
| P05 | 情報比率IR        | `(ROI_A − ROI_B) / σ(ROI_A − ROI_B)` |

### 9.4 相関・被覆度

| ID  | 指標                   | 目安                                   |
| --- | ---------------------- | -------------------------------------- |
| I01 | 買い目重複率           | 70%+は実質同一系 / 40%未満は補完性あり |
| I02 | 収益相関係数           | 0.8+同一 / 0.4未満分散効果             |
| I03 | EV帯・オッズ帯被覆差異 | 系Aは中穴、系Bは本命などの補完性       |
| I04 | 利益集中一致度         | 利益上位5%レースの重複率               |

### 9.5 選択バイアス対策

| ID   | 手法                  | 用途                                           | 必須度                                         |
| ---- | --------------------- | ---------------------------------------------- | ---------------------------------------------- |
| SB01 | Deflated Sharpe Ratio | K系から最良を選んだ場合のSR補正                | 推奨（算出不能は N/A + 試行数 K の記録で代替） |
| SB02 | PBSR（CSCV）          | バックテスト過学習確率。50%+は運による選択疑い | 推奨（同上）                                   |
| SB03 | 封印テスト期間        | 全比較完了後にのみ開けるOOS期間                | **必須**                                       |
| SB04 | Walk-forward比較      | 各期間の順位安定性                             | 必須                                           |
| SB05 | 開封ログ              | 開封日時・開封者・候補系hashの記録             | **必須**                                       |

SB01/SB02 が N/A の場合でも、**試行した系・グリッドセル・run の総数 K** を `run_metadata.json` に必ず記録する（多重比較の規模を後から監査可能にする最低条件）。

封印テストは、開封日時・開封者・候補系・設定hashを必ず記録する。  
開封後に再調整した場合、その期間は封印テストではなく探索扱いに変更する。

---

## 10. レポート標準構成

### 10.1 `review.md` 標準構成（採用レビュー）

採用レビュー（§3.1）の `review.md` は以下の節を省略しない。算出不能な節は `N/A` と理由を書く。

```text
0. YAML frontmatter
1. エグゼクティブサマリー
2. 最終判定
3. 比較設計
4. 期間設計・汚染管理
5. 再現性メタデータ
6. データ健全性
7. 市場・ナイーブベースライン
8. L1 モデルランキング性能
9. L2 確率品質・較正
10. 較正前後比較
11. L3 期待値推定
12. L4 買い目選別・セレクタ品質
13. L5 資金配分
14. 収益性
15. 的中・配当
16. リスク・安定性
17. 見送り品質
18. 条件別・頑健性
19. 閾値感度分析・探索ログ
20. 実運用耐性
21. 複数系統計比較
22. 相関・被覆度
23. 選択バイアス対策・封印テスト
24. 多目的意思決定・パレート評価
25. 機能した軸 / 機能しなかった軸
26. 採用・棄却コンポーネント
27. 次アクション
28. 再現手順
29. 出力ファイル一覧
```

### 10.2 エグゼクティブサマリー

必ず1段落で、以下を含める。

```text
対象期間・対象レース・比較系一覧。
全体回収率・ROI・純利益・購入率・最大DD・n・ROI 95%CI。
主な利益源（券種・EV帯・オッズ帯）と一撃依存度。
モデル品質（AUC, Log Loss, Brier, ECE）と市場ベースラインとの差。
見送り判断の妥当性。
統計的有意性・封印テスト結果。
最終判定 [実用不可 / 改善余地あり / 実用候補 / 実用水準 / 強い]。
```

### 10.3 比較サマリー必須列

| 系ID |   n | 回収率 | ROI | ROI 95% CI | 純利益 | 購入率 | 最大DD | Calmar | Sharpe | ECE | 見送りROI | 捕捉率 | AUC | 判定 |
| ---- | --: | -----: | --: | ---------: | -----: | -----: | -----: | -----: | -----: | --: | --------: | -----: | --: | ---- |

ROIが高くても、`n` と `ROI 95% CI` が弱い場合は本採用してはならない。

### 10.4 `review.md` 標準構成（性能監査）

性能監査（`review_type: performance_audit` / `comparison_type: preset_performance_audit`）は、§10.1 より節数を減らしてよい。  
ただし **節ごと省略は禁止** である。採用レビュー専用の節は、見出しを残して `N/A`・理由・改善策を書く。

#### 10.4.1 frontmatter 追加ブロック

```yaml
review_type: "performance_audit"
comparison_type: "preset_performance_audit"

performance_audit:
  performance_test_period: "<start>--<end>"
  sealed_test_period: null
  post_result_config_change_forbidden: true
  data_gap_after: "<start>--<end or null>" # 要求期間に対するデータ欠損
```

`periods.comparison_test` は性能監査期間と一致させる。`sealed_test` は原則 `null` とし、未実施理由を §23 に書く。

#### 10.4.2 必須節（性能監査）

| 節  | 内容                                   | 備考                                            |
| --- | -------------------------------------- | ----------------------------------------------- |
| 0   | YAML frontmatter + `performance_audit` | §10.4.1                                         |
| 1   | エグゼクティブサマリー                 | §10.2 のうち封印・市場ベースラインは N/A 可     |
| 2   | 比較サマリー                           | §10.4.3。`n`・ROI 95% CI は算出可能なら必須     |
| 3   | 比較設計・期間・データ欠損             | プリセット一覧・セレクタ差・汚染禁止            |
| 4   | データ健全性                           | DQ01-DQ09。不足は N/A                           |
| 5   | L1-L2 モデル（共有モデル注記）         | 全系同一 OOF の場合は 1 表でよい                |
| 6   | L3-L4 購入行動                         | BA01-BA09                                       |
| 7   | 収益性                                 | R01-R15。券種・EV・オッズ帯                     |
| 8   | L6 リスク                              | K01-K12。資金曲線（SVG 可）                     |
| 9   | L7 条件別                              | 月次・eval window・期間スライス（§8.12 拡張）   |
| 10  | 見送り品質                             | S01-S09                                         |
| 11  | 複数系統計比較                         | C01-C07, P01-P05。BH-FDR / Bootstrap / Wilcoxon |
| 12  | 相関・被覆度                           | I01-I04                                         |
| 13  | 選択バイアス・封印                     | SB03-SB05。封印 N/A + 理由                      |
| 14  | 合格判定（参考）                       | §11.1 三水準。採用結論には使わない              |
| 15  | 結論・次アクション                     | §11.6                                           |
| 16  | 再現手順                               | `reproduction.md` と一致                        |
| 17  | 出力ファイル一覧                       | 図表 N/A 一覧を含む                             |

#### 10.4.3 比較サマリー必須列（性能監査）

| 系ID | n（買い目） | n（購入レース） | 回収率 | ROI | ROI 95% CI | 純利益 | 購入率 | 最大DD | Sharpe | 見送りROI | 捕捉率 | AUC | 判定 |
| ---- | ----------: | --------------: | -----: | --: | ---------: | -----: | -----: | -----: | -----: | --------: | -----: | --: | ---- |

Calmar・ECE は算出可能なら追加する。算出不能は `N/A` と理由。

#### 10.4.4 採用レビュー専用節（性能監査では N/A 節として残す）

次の節は性能監査では **算出・採用判断に使わない**。`review.md` に見出しと N/A を必ず書く。

| 節（§10.1 対応）             | 性能監査での扱い            | N/A 理由の例                                     |
| ---------------------------- | --------------------------- | ------------------------------------------------ |
| 7 市場・ナイーブベースライン | N/A 節                      | 監査ジョブがプリセット比較専念                   |
| 10 較正前後比較              | N/A 節                      | 全系同一較正済み OOF を共有                      |
| 12 L4 セレクタ品質           | N/A 節または設計注記        | プリセットにバンドルされた selector 差は設計固定 |
| 13 L5 資金配分               | 均等買い固定なら 1 行 + N/A | 監査条件で stake 固定                            |
| 19 閾値感度                  | N/A 節                      | 結果後の閾値探索禁止                             |
| 20 実運用耐性                | N/A 節                      | 中間ログ不足                                     |
| 24 パレート評価              | N/A 節                      | 採用多目的判断対象外                             |
| 25 機能した軸                | 任意（推奨）                | 知見蓄積用                                       |
| 26 採用・棄却コンポーネント  | N/A 節                      | 性能監査は採用判断を出さない                     |

閾値感度（TH）の探索は `docs/analysis/evidence/` に分離する（§2.4）。

#### 10.4.5 性能監査の判定ラベル

エグゼクティブサマリー末尾の判定は、§11.6 を用いる。  
`adopt` / `reject` は性能監査では **使用しない**。

---

## 11. 合格判定基準

### 11.1 三水準（系ごと）

| 水準     | 回収率 |         主力券種ROI |         購入率 |    見送り群ROI |   最大DD |   AUC | その他                     |
| -------- | -----: | ------------------: | -------------: | -------------: | -------: | ----: | -------------------------- |
| 最低合格 |  100%+ |               100%+ | 極端に低くない | 購入群より低い | 許容可能 | 0.60+ | Calibration崩れなし        |
| 実用候補 |  105%+ |               105%+ |        10〜30% |        95%未満 |  20〜35% | 0.65+ | 捕捉率70%+、月別大崩れ少   |
| 強い     |  110%+ | 複数主力券種で105%+ |        15〜40% |        90%未満 |  20%未満 | 0.65+ | 一撃依存低、封印テスト通過 |

### 11.2 サンプル数基準

| 単位             | 最低 |   推奨 |
| ---------------- | ---: | -----: |
| 全購入買い目     |  500 | 2,000+ |
| 購入レース       |  200 | 1,000+ |
| 券種別買い目     |  100 |   500+ |
| EV帯別買い目     |  100 |   300+ |
| オッズ帯別買い目 |  100 |   300+ |

サンプル不足の系は、ROIが高くても原則として本採用の比較結論から除外する。  
ただし、探索段階では「継続検証」または「条件付き候補」として扱ってよい。

> **doctrine ゲートの `n_bets ≥ 150` との関係**: 150 は採用ゲート（G00）の下限であり、本表の 500/200 は**レポートとして層別分解が成立する**ための実務最低線である。両者を取り違えない（feature-selection-protocol §5.3.2 の取り違え禁止と同旨）。150 ≤ n < 500 の系は G00 は通過しうるが、本書では「条件付き候補」止まりとする。

### 11.3 本番昇格ゲート

本番昇格には、最低限以下を満たすこと。**G00 が数値正本であり、G01 以降は本書のレポート水準チェックである（G00 を G01〜G08 で代替してはならない）。**

| ゲート | 条件                                                                                                                                                                                                                                              |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G00    | **doctrine 採用ゲート PASS**: `roi_proxy_corrected ≥ 1.00` · `max_drawdown ≥ −0.20`（複合 −0.30）· `n_bets ≥ 150` · `p20_weekly_bets ≥ 2.0`（正本: `doctrine_layer_a_config.py`。昇格ツール側の機械検査 = P0 計画 B-2 と同一入力 summary を参照） |
| G01    | comparison_testで回収率100%超、可能なら105%超                                                                                                                                                                                                     |
| G02    | ROI 95%CI の下限が極端に悪くない                                                                                                                                                                                                                  |
| G03    | 最大DDが許容範囲                                                                                                                                                                                                                                  |
| G04    | ECEが悪化していない                                                                                                                                                                                                                               |
| G05    | 見送り群ROIが購入群より低い                                                                                                                                                                                                                       |
| G06    | 一撃除外後ROIが崩壊しない                                                                                                                                                                                                                         |
| G07    | 市場ベースラインよりLog Loss / Brier / ROIのいずれかで明確な優位                                                                                                                                                                                  |
| G08    | 封印テストを開封済みの場合、開封ログが残っている                                                                                                                                                                                                  |

### 11.4 多目的意思決定とパレート評価

複数系比較では、単一のROI最大だけで採用判断してはならない。  
比較開始前に、以下のどの目的を優先するかを宣言する。

| 目的       | 主指標                             | 補助指標              |
| ---------- | ---------------------------------- | --------------------- |
| ROI最大    | ROI / 回収率                       | n, CI, 一撃依存度     |
| 利益最大   | 純利益                             | 購入率, 資金消化率    |
| 安定性最大 | MDD / Calmar / 月次ROI標準偏差     | 連敗分布              |
| 実用最大   | ROI, 純利益, 購入率, MDDのバランス | 見送りROI, 実運用耐性 |

ROIと安定性がトレードオフになる場合は、系をパレートフロンティアで比較する。  
加重スコアを使う場合は、重みを比較前に宣言する。

例:

```text
総合スコア = ROI × 0.5 + Calmar × 0.3 − MDD率 × 0.2
```

### 11.5 採用判定フォーマット

```yaml
adoption_decision:
  verdict: "adopt / conditional_adopt / reject / continue_review"
  primary_reason: "ROI / risk / skip_quality / model_quality / selector_quality / reproducibility"
  bottleneck_layer: "L1/L2/L3/L4/L5/L6/L7"
  adopted_components:
    model_id: "<model_id>"
    calibrator_id: "<calibrator_id>"
    selector_id: "<selector_id>"
    preset_id: "<preset_id>"
    config_hash: "<sha256>"
  rejected_components:
    - component: "<component>"
      reason: "<reason>"
  next_action: "<action>"
```

### 11.6 性能監査の判定（採用レビューとは別）

性能監査の `verdict` は次のいずれかとする。

| verdict                    | 意味                         | 典型次アクション                |
| -------------------------- | ---------------------------- | ------------------------------- |
| `continue_review`          | 継続監視。致命劣化なし       | 次回監査期間まで待つ            |
| `investigate_degradation`  | 期間スライスで劣化疑い       | 原因切り分け・データ欠損確認    |
| `hold_for_adoption_review` | 採用候補だが監査だけでは不足 | 別途採用レビュー（§10.1）を起票 |

参考ラベル（比較サマリー「判定」列）: `[実用不可 / 改善余地あり / 実用候補 / 実用水準 / 強い]` — §11.1 三水準の **参考** であり、本番採用を意味しない。

サンプル極小（例: 購入買い目 100 未満）の系は、ROI が高くても「判定」列に **サンプル不足** と明記する。

---

## 12. 機能した軸 / 機能しなかった軸

レビュー末尾には、実験知見を必ずまとめる。  
これは単発の勝敗ではなく、今後の設計判断の蓄積として扱う。

### 12.1 機能した軸

| 軸            | 判定 | 根拠                           | 次回以降の扱い         |
| ------------- | ---- | ------------------------------ | ---------------------- |
| MILP selector | 採用 | greedy系より選択品質が高い     | 標準採用候補           |
| EV 1.10-1.25  | 採用 | 安定して利益                   | 重点帯として継続監視   |
| 10-20倍帯     | 採用 | 複数プリセットで一貫したエッジ | 独立オッズ帯として表示 |
| min_odds_wide | 採用 | 低オッズwideのEV膨張抑制       | gateとして維持         |

### 12.2 機能しなかった軸

| 軸                       | 判定   | 理由                         | 今後の扱い                     |
| ------------------------ | ------ | ---------------------------- | ------------------------------ |
| bet_type_weights単独調整 | 不採用 | 馬連・三連複増加に直結しない | 単独施策として扱わない         |
| greedy_marginal高参戦率  | 不採用 | 選択転倒が増える             | MILP比較なしでは採用不可       |
| EV閾値引き上げのみ       | 注意   | 膨張EVが残る                 | calibration/gateとセットで評価 |

---

## 13. `summary.json` 契約

`summary.json` は、横断集計・ダッシュボード・劣化検知に使う機械可読サマリーである。  
指標IDをJSONキーとして使用する。

例:

```json
{
  "schema_version": "backtest-report-vNext-2.2",
  "review_id": "20260610_milp_vs_greedy_bt001",
  "verdict": "conditional_adopt",
  "comparison_type": "selector_only",
  "primary_system_id": "milp_v1",
  "metrics": {
    "R04": 107.2,
    "R05": 7.2,
    "R15_lower": 1.5,
    "BA03": 22.4,
    "K03": 18.1,
    "M01": 0.664,
    "M06": 0.024,
    "S04": 91.0,
    "SQ07": 0.03
  },
  "adopted_components": {
    "model_id": "lgbm_l1_v2c",
    "calibrator_id": "calib_c8",
    "selector_id": "milp_portfolio_selector",
    "preset_id": "standard_milp_v4"
  }
}
```

---

## 14. 最終チェックリスト

### 14.1 再現性

- [ ] `review_id` が一意である
- [ ] `git_sha` が記録されている
- [ ] `config_hash` が記録されている
- [ ] `data_snapshot_id` が記録されている
- [ ] `model_id` / `calibrator_id` / `selector_id` / `preset_id` が構造化されている
- [ ] 対象レース・対象券種・オッズ・払戻ルールが記録されている
- [ ] 期間分割とwalk-forward窓定義が記録されている
- [ ] `settlement_basis`（実払戻 / 近似オッズ）と、proxy の場合の補正係数・evidence が記録されている
- [ ] `banned_features_json_hash` と試行総数 K が `run_metadata.json` にある
- [ ] frontmatter と `run_metadata.json` が同一ソース生成で差分なし

### 14.2 データ・リーケージ

- [ ] future_info_pass が合格している
- [ ] odds_at_decision が後出しでない
- [ ] final_odds と odds_at_decision が区別されている
- [ ] payout計算が整合している
- [ ] テスト期間の汚染有無が記録されている
- [ ] banned feature guard が実行され違反 0 件（DQ10）である
- [ ] `odds_at_decision` の時点が宣言（t6 = T-30 / 実行時 τ）と一致している
- [ ] EV/ERI の表記が本書定義（§8.2 冒頭）に統一されている

### 14.3 指標

- [ ] R/H/BA/SQ/ST/K/M/MB/CAL/S/O/TH が省略されていない
- [ ] N/A項目には理由と改善策がある
- [ ] ROIだけでなく n と ROI 95%CI がある
- [ ] 市場ベースライン比較がある
- [ ] 較正前後比較がある
- [ ] 見送り群ROIがある
- [ ] 一撃除外後ROIがある

### 14.4 複数系比較

- [ ] 比較設計が model_only 等で宣言されている
- [ ] 各系の単系フルレビューが比較前に完了している
- [ ] 多重比較補正がある
- [ ] ペアワイズ検定がある
- [ ] 相関・被覆度がある
- [ ] 選択バイアス対策がある
- [ ] 封印テスト開封ログがある

### 14.5 意思決定

- [ ] ROI最大 / 利益最大 / 安定性最大 / 実用最大のどれを優先するか宣言している
- [ ] パレート評価または総合スコアがある
- [ ] 採用・棄却コンポーネントが明記されている
- [ ] 次アクションが具体的である
- [ ] `docs/history/` に転記すべき確定知見が明示されている

### 14.6 性能監査（§10.4）

- [ ] `review_type: performance_audit` と `comparison_type: preset_performance_audit` が宣言されている
- [ ] `performance_audit` ブロック（期間・データ欠損・設定変更禁止）がある
- [ ] §10.4.2 の必須節が `review.md` に存在する
- [ ] §10.4.4 の N/A 節が **見出し付き** で存在する（CSV のみに N/A を置かない）
- [ ] 比較サマリーに `n` がある
- [ ] ROI 95% CI は算出可能なら記載、不能なら N/A + 理由
- [ ] 多重比較補正・ペアワイズ検定・相関被覆度がある
- [ ] 封印テストは N/A + 理由（後半窓を封印代替にしない）
- [ ] `verdict` が §11.6 のいずれかである（`adopt` / `reject` ではない）
- [ ] 本番採用には別途採用レビューが必要と明記されている

---

## 15. 関連ドキュメントとの同期

本書を更新した場合、以下との整合を確認する。

| 文書                                                                                 | 確認内容                           |
| ------------------------------------------------------------------------------------ | ---------------------------------- |
| [`archives/ai_keiba_backtest_guide.md`](archives/ai_keiba_backtest_guide.md)         | 指標定義・合格判定（アーカイブ）   |
| [`archives/backtest_reporting_guide_v1.md`](archives/backtest_reporting_guide_v1.md) | 旧レポーティング指南（アーカイブ） |
| `vol1_backtest_guide.html`                                                           | 単体BTの前提・指標                 |
| `vol2_backtest_guide.html`                                                           | 複数系比較・多重比較               |
| `../guide/docs-sync.md`（または `.cursor/rules/docs-sync.mdc`）                      | ドキュメント更新手順               |
| `../spec/methodology-and-metrics.md`                                                 | 実装側指標定義                     |
| `docs/history/results-history.md`                                                    | 採用済み結論の転記                 |

相対パスは、リポジトリ内の実際の配置に合わせて定期的に検証する。  
**推奨**: CI に markdown リンク検査（または `rg` ベースの参照存在チェック）を追加し、本書と spec 群のパス切れを機械検知する（外部レビュー 08 §H の提案と同一）。

---
