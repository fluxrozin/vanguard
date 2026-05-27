# Doctrine Integration P4 — Firm Shadow 準備 — 2026-05-27

## 概要

Gate 2 条件 #10（P4 Firm: Soft 比 ROI/DD）向けに **α=0.10 候補 Shadow 設定**を起票した。本番 `best_portfolio_config.toml` への置換は **Gate 2 正式通過後**とする（runbook §4.6）。

## Shadow 成果物

| 項目                     | パス                                                                      |
| ------------------------ | ------------------------------------------------------------------------- |
| Firm 候補 Optuna 重み    | `artifacts/portfolio_opt/firm_shadow_20260527/best_portfolio_config.toml` |
| Portfolio Shadow overlay | `configs/portfolio/budget_profile_5000_180000_shadow_doctrine_firm.toml`  |
| Soft 比較正本            | `artifacts/portfolio_opt/soft_20260525/best_portfolio_config.toml`        |

## 変更点

- `doctrine_alpha`: **0.0 → 0.10**（Soft W0 Optuna 重みは維持）
- `DOCTRINE_BOUNDS` 充足: 現行 Soft 重みは Firm 段階制約を満たす（Plan §5.4.1）

## 層 B オフライン評価（penalty 感度）

現行 Soft 重みに対する `_doctrine_penalty`（α=0.10）:

```python
# w_quinella=0.186, w_trio=0.137, w_show=0.335, w_exacta=0.062, w_trifecta=0.295, w_frame_quinella=0.198
# → penalty ≈ 0.0（全券種が DOCTRINE_BOUNDS 内）
```

**所見**: 現行 Soft 重みはすでに Firm 制約内のため、α=0.10 固定時の Optuna penalty は **実質 0**。Firm 段階の効果測定には **再 Optuna（探索空間 [0.10] 固定）**または層 B replay（w10–w13）が必要である。

## 層 B replay 手順（未実行 / 任意）

```bash
# 本番 progress.json を上書きしない (--no-sync-run-meta)
uv run python scripts/run_doctrine_gate2_rehearsal.py \
  --portfolio-config-path artifacts/portfolio_opt/firm_shadow_20260527/best_portfolio_config.toml \
  --weeks 2026w10,2026w11,2026w12,2026w13
```

## Prod GO

- **禁止** — Gate 2 正式判定 + 層 A forward 待ち
- P4 Soft 本番置換も [P4_soft evidence](doctrine_integration_P4_soft_20260525.md) 通り見送り維持

## 参照

- [Gate 2 formal prep](doctrine_integration_gate2_formal_prep_20260527.md) §3.2.1 #10
- runbook §4 Phase 4.C
- [P4 Soft W0](doctrine_integration_P4_soft_20260525.md)
