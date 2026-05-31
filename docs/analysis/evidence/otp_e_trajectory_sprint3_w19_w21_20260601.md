# OTP-E Sprint 3: プロキシ ablation・replay 突合・人気調査 (2026-06-01)

**正本**: [`otp_e_trajectory_sprint2_ic_w19_w21_20260601.md`](otp_e_trajectory_sprint2_ic_w19_w21_20260601.md) · JSON: `artifacts/monitoring/otp_e/trajectory_sprint3_w19_w21.json`  
**索引**: [`odds-time-pipeline-design.md`](../../spec/odds-time-pipeline-design.md) §7.2 · [`execution-backlog.md`](../../guide/execution-backlog.md) OTP-E · [`otp_ops_recommended_sequence_20260601.md`](otp_ops_recommended_sequence_20260601.md) §4

## 設定

| 項目             | 値                                                            |
| ---------------- | ------------------------------------------------------------- |
| サンプル週       | **2026w19–w21**                                               |
| ホールドアウト   | train=w19+w20 · **test=2026w21**                              |
| サンプル race_id | **202605240511**（オークス）                                  |
| JOIN 正本        | `artifacts/monitoring/otp_e/_sprint2_holdout_predictions.csv` |

## 再現

```bash
uv run task analysis:otp-e-trajectory-sprint3
# holdout 無し時: uv run task analysis:otp-e-trajectory-sprint3 --regenerate-join
```

## 1. プロキシ ablation（凍結 predictions）

**方法**: 既存 `pred_proba` に軌道列を **1 列ずつ**足したロジスティック回帰の test AUC 差分。  
**含まないもの**: 本番 Stage1 の walk-forward 再学習（真の Stage1 ablation は別タスク）。

| 特徴               | test AUC (baseline≈0.869) | ΔAUC (test)                   |
| ------------------ | ------------------------- | ----------------------------- |
| `odds_at_tau_now`  | 0.866                     | **-0.003**                    |
| `drift_60_30`      | 0.869                     | **+0.0003**                   |
| `late_drift`       | 0.868                     | -0.0005                       |
| `popularity_shift` | —                         | （Sprint 2 時点で特徴未算出） |

**ゲート**: ΔAUC ≥ 0.005 → **未達** (`proxy_pass: false`)

## 2. replay ストラット突合

既存証跡: `runtime_profile_replay_tau_w19_w21_post_d3_20260601.json`（OTP-D3 後）

| τ ストラット | n_rows | mean EMR 成分 |
| ------------ | ------ | ------------- |
| 16_30        | 1633   | -0.096        |
| 31_45        | 1410   | +0.019        |

軌道特徴 vs EMR 成分（Spearman）: `odds_at_tau_now` -0.34 · `drift_60_30` -0.23 · `late_drift` +0.20

→ D3 replay 証跡と矛盾する大幅な破綻は見えないが、軌道列が EMR を直接「改善」する証拠にはならない。

## 3. 人気データ調査（オークス）

| 項目                             | 結果                                                                        |
| -------------------------------- | --------------------------------------------------------------------------- |
| `odds_win_history.popularity` 列 | **あり**                                                                    |
| オークス履歴行（人気非 NULL）    | **8046**                                                                    |
| `popularity_shift` 実装          | Sprint 2 では **未配線**（次スプリントで `points_from_history` に載せ可能） |

## 採否

| 判定                        | 内容                                               |
| --------------------------- | -------------------------------------------------- |
| **adoption_recommendation** | **`no_go_production`**                             |
| 段階 4 本番配線             | **見送り継続**                                     |
| R&D                         | `popularity_shift` 配線・真 Stage1 ablation は任意 |

## Sprint 4 候補（任意）

1. `odds_win_history.popularity` を軌道特徴に配線し IC / プロキシ ablation を再実行
2. 本番 TOML での Stage1 walk-forward 1 列 ablation（コスト大）
3. ADR: `late_drift` 定義（R-τ-E1）の固定
