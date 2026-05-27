# Doctrine Integration P10 — 敗因 ablation スモーク一括 — 2026-05-27

## 概要

`prev_loss_pace` に続き、残り **5 one-hot + counts 3 列**の Layer1 1 列（または 3 列）ablation スモークを一括実行した。いずれも研究スモークであり **`decision=FAIL`**（ROI/DD ゲート）は想定内。

正本ログ: `artifacts/backtest/p10_prev_loss_smoke_batch_20260527.log`

## 実行

```bash
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  # 順: trouble → normal → position → track-bias → condition → counts
  uv run task analysis:p10-prev-loss-{trouble,normal,position,track-bias,condition,counts}-smoke
```

| 区間       | 時刻（JST） | 所要               |
| ---------- | ----------- | ------------------ |
| 全体       | 17:56–18:43 | **~47 分**（6 本） |
| 1 本あたり | —           | **~7–8 分**        |

## サマリ表

| 列                       | `run_dir`（タイムスタンプ）               | `n_features` | `mean_logloss_calibrated` | SHAP abs | rank | SHAP 符号付き |
| ------------------------ | ----------------------------------------- | ------------ | ------------------------- | -------- | ---- | ------------- |
| `prev_loss_pace`（先行） | `.../pace_only_.../20260527-172559`       | 57           | 0.2361                    | 0.00723  | 24   | **+2.57e-05** |
| `prev_loss_trouble`      | `.../trouble_only_.../20260527-175602`    | 57           | 0.2362                    | 0.00724  | 25   | **+5.19e-04** |
| `prev_loss_normal`       | `.../normal_only_.../20260527-180338`     | 57           | 0.2363                    | 0.00712  | 25   | **+3.04e-04** |
| `prev_loss_position`     | `.../position_only_.../20260527-181051`   | 57           | 0.2364                    | 0.00835  | 24   | **+2.32e-04** |
| `prev_loss_track_bias`   | `.../track_bias_only_.../20260527-181814` | 57           | 0.2362                    | 0.00724  | 25   | **+5.19e-04** |
| `prev_loss_condition`    | `.../condition_only_.../20260527-182544`  | 57           | 0.2362                    | 0.00724  | 26   | **+6.63e-04** |
| counts 3 列              | `.../counts_only_.../20260527-183520`     | **59**       | **0.2359**                | 下表     | —    | —             |

### counts 3 列（同一 run）

| 列                          | SHAP abs | rank | SHAP 符号付き |
| --------------------------- | -------- | ---- | ------------- |
| `loss_pace_count_3runs`     | 0.00688  | 25   | **-0.0151**   |
| `loss_position_count_3runs` | 0.02216  | 11   | **-0.0043**   |
| `loss_trouble_count_3runs`  | 0.02954  | 9    | **+1.93e-04** |

## Gate 2 判定メモ（Plan §5.10.4）

- **one-hot 6 値**: 符号付き SHAP は **すべてプラス**（ドクトリン期待のマイナスと不一致）。`pace` は低密度（発火率 2.85%）で寄与も小さい。
- **counts**: `loss_pace_count_3runs` / `loss_position_count_3runs` は **マイナス**（累積敗因が多いほど勝率見込み低下、という解釈と整合しうる）。`loss_trouble_count_3runs` はわずかにプラス。
- **logloss**: counts run が **0.2359** で他列（0.2361–0.2364）より僅かに良いが、いずれも母艦比の採否ゲート（ROI/DD）には未達。
- **次手**: Gate 2 #8 部分合議 — [pack](doctrine_integration_gate2_p10_council_pack_20260527.md)（推奨案 B: counts のみ Layer1・one-hot は Decision 用に温存）

## 発火率（参考・2024-01〜02）

[pace ablation](doctrine_integration_P10_prev_loss_pace_ablation_20260527.md) 参照。`track_bias` **0.90%** は SHAP が `trouble` と同値に近い要因の候補（低密度・識別弱）。

## 参照

- [P10 pace 単独](doctrine_integration_P10_prev_loss_pace_ablation_20260527.md)
- [P10 merge_go](doctrine_integration_P10_merge_go_20260525.md)
- [Gate 2 formal prep](doctrine_integration_gate2_formal_prep_20260527.md)
