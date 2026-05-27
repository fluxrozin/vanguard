# Doctrine Integration P9 — Phase 1 kickoff — 2026-05-27

## 概要

Plan §5.9 / runbook §9 に基づく race-meta 層 **Phase 1（学習のみ）** の着手証跡である。Decision 配線は Phase 2 で行う。

## DB 到達

- `uv run task analysis:probe-doctrine-forward-weeks` — DB 接続 **成功**（192.168.1.10）
- forward 週 w22–w23 は **0 件**（2026-06-01 以降・未到達）
- 学習用過去データは別途 loader 接続が必要（Phase 1 骨格段階）

## 実装（Phase 1 骨格）

| 成果物              | パス                                      | 状態     |
| ------------------- | ----------------------------------------- | -------- |
| `predict_race_meta` | `src/vanguard/analysis/race_meta.py`      | 契約定義 |
| 学習スクリプト骨格  | `scripts/train_race_meta.py`              | skeleton |
| 単体テスト          | `tests/unit/analysis/test_race_meta.py`   | 3 ケース |

## 検証

```bash
uv run pytest tests/unit/analysis/test_race_meta.py -v
uv run python scripts/train_race_meta.py --start 2024-01-01 --end 2025-12-31 --dry-run
```

## 未了

- [ ] DB からレース特徴量 loader 接続
- [ ] pace_scenario LightGBM 学習 + OOF Brier 記録
- [ ] track_bias 回帰 + OOF MAE 記録
- [ ] `banned_feature_columns.json` に race-meta prefix 追加（Phase 2 前）

## 設計契約

per-horse Layer1 入力に race-meta 出力を **混入しない**（Plan §5.9.2 因果方向保護）。
