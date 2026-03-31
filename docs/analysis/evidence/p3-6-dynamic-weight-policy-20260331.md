# P3-6 可変重み方針（B）確定メモ（2026-03-31）

> 証跡区分: 研究トラック（P3-6 接続設計）  
> 参照: `docs/analysis/evidence/p3-5-fixed-weight-evaluation-20260331.md`

## 1. 方針決定

`P3-6` の重み運用方針は **B（可変重み + 監査強化）** を採用する。

理由:

1. 固定重み `w=0.3` は 5 seed で `n_pass=4/5` に留まり、安定性が不足する。
2. 可変重み前提では 5 seed で再現性が確保され、ROI 改善を維持できる。

## 2. 実装

1. セレクタ実装:
   - `scripts/select_p3_6_dynamic_blend_weight.py`
2. 入力:
   - `run_p3_5_predictions_redesign.py` の `redesign_report.json`
3. 出力:
   - `dynamic_weight_selection.json`
   - 内容: 閾値、候補数、可行候補数、採用重み、選定理由

## 3. 再現確認

1. 5 seed 集約:
   - `artifacts/backtest/p3_6_dynamic_weight_selection_repro_20260331.json`
2. 要約:
   - `weight_set={0.0,0.3,0.4,0.8,0.9}`
   - `mean_roi_delta=+0.1493`
   - `min_roi_delta=+0.0530`

## 4. 接続時の監査項目

1. 選定入力:
   - `report_json` パス
   - 閾値（`roi_delta_min`, `n_bets_ratio_min`, `p10_delta_min`, `max_drawdown_delta_min`）
2. 選定出力:
   - `selected.blend_weight_teacher`
   - `selected.roi_delta`
   - `selected.n_bets_ratio`
   - `selection_reason`
3. 週次監査:
   - `mvp_weekly/<week>.json` に重みと選定理由を保存し、`recommended_action` 連鎖への副作用を確認する。
