# Doctrine Integration W0 キックオフ — 2026-05-25

## 概要

`docs/plan/` + `docs/history/plans/` 4 文書に基づき Doctrine Integration 16 週ロードマップを着手した。本証跡は W0 準備と W1 初日（Phase 1.A + P7 + P2 雛形）の完了記録である。

## 起算日

| 項目                | 値                                      |
| ------------------- | --------------------------------------- |
| W1 月曜（合議確定） | **2026-06-01**                          |
| Gate 1 予定週       | W4（2026-06-22 週）                     |
| ブランチ            | `feat/doctrine-P1-quarter-kelly-shadow` |

## W0 完了項目

- [x] 3 制約 PASS セルフチェック（checklist §2.1）
- [x] P1 / P7 / P2 着手判定（checklist §2）
- [x] Plan §10 #3 bankroll 更新ルールを `operations-guide.md` §4.3.1 に正本化
- [x] Plan §5.7 auto-halt 復帰手順を `operations-guide.md` §4.3 に正本化

## W1 実装（同一 PR セット: P1 + P7）

| 成果物                   | パス                                                                           |
| ------------------------ | ------------------------------------------------------------------------------ |
| auto-halt モジュール     | `src/vanguard/analysis/auto_halt.py`                                           |
| staking_mode `halt` 拡張 | `portfolio_simulator.py` / `profitability_runner.py` / `prediction_service.py` |
| Shadow TOML              | `configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml`          |
| Shadow スキャフォールド  | `scripts/run_shadow_kelly.sh`                                                  |
| 差分 JSON ヘルパ         | `src/vanguard/analysis/doctrine_shadow_diff.py`                                |
| 単体テスト               | `tests/unit/analysis/test_auto_halt.py` 他                                     |

## W1 並走（P2 雛形）

| 成果物        | パス                                                                   |
| ------------- | ---------------------------------------------------------------------- |
| zone.py       | `src/vanguard/analysis/zone.py`                                        |
| 単体テスト    | `tests/unit/analysis/test_zone.py`                                     |
| Layer1 禁止列 | `configs/layer1_pure/banned_feature_columns.json` に `rank_ratio` 追加 |

## 未了（次ステップ）

- [ ] Shadow ラン 4 週評価（`scripts/run_shadow_kelly.sh` → 週次パイプライン prod/shadow 二重実行）
- [ ] Plan §10 #1 #2 合議（命名・Zone 境界値）
- [ ] P2 portfolio_simulator への `zone` 列付与（W2 予定）
- [ ] Gate 1 判定（W4）

## 検証コマンド

```bash
uv run pytest tests/unit/analysis/test_auto_halt.py tests/unit/analysis/test_zone.py -v
uv run python -m vanguard.analysis.auto_halt --simulate --window-weeks 52
bash scripts/run_shadow_kelly.sh
```
