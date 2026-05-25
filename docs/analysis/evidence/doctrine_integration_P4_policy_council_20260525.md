# Doctrine Integration P4 — W0/W1 運用方針合議 — 2026-05-25

## 概要

[P4 Soft Optuna evidence](./doctrine_integration_P4_soft_20260525.md) の結果（best=`doctrine_alpha=0.0`）を受け、W1 以降の P4 運用方針を確定した。形式は §10 第 1 回合議のフォローアップ（非同期合議）である。

## 背景

| 項目            | 値                           |
| --------------- | ---------------------------- |
| Soft Optuna     | 50 trials 完走               |
| best trial      | #36, score=1.196, **α=0.0**  |
| best α=0.05     | score=-0.42（Baseline 未達） |
| DOCTRINE_BOUNDS | best trial **すべて OK**     |

## 議論

1. **本番 config 置換**: Soft run の best は探索空間・予算パラメータが本番 v2.1 config と異なり、かつ α=0.0 のため **`artifacts/portfolio_opt/best_portfolio_config.toml` は置換しない**
2. **Gate 1 P4 Soft 条件**: 「Shadow 4 週採用ゲート」は層 A で実施するが、α=0.05 が Optuna で改善しなかった以上、forward でも **penalty 本番採用を前提としない**
3. **Firm 以降**: W9 予定の α=0.10 は Gate 1 通過後に再評価（現時点では着手しない）

## 決議（P0）

| 項目                         | 決定                                                                   |
| ---------------------------- | ---------------------------------------------------------------------- |
| W1〜W3 本番 `doctrine_alpha` | **0.0 固定**（penalty 実装は維持、効果は無効）                         |
| Shadow forward               | prod/shadow 週次で **記録のみ**（α=0.05 専用 TOML は W1 では作らない） |
| `best_portfolio_config.toml` | **現行 v2.1 維持**                                                     |
| Gate 1 evidence              | 「P4 penalty 実装済み・Soft Optuna 完走・**Soft 採用見送り**」と記載   |
| W2 Baseline-only Optuna      | Phase 4.A ±2% 正式判定を **同一 8 券種パイプライン**で実施             |

## 正本反映

- checklist §3.1.1 P4 Soft — forward 4 週未了、オフライン完走済み
- checklist §5.11 — best_portfolio_config 置換見送り
- [W1 ops readiness](./doctrine_integration_W1_ops_readiness_20260525.md)
