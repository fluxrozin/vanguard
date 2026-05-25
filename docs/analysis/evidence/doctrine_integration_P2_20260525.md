# Doctrine Integration P2 — Zone Doctrine 観測専用 evidence — 2026-05-25

## 概要

Plan §5.2 段階 4〜5 に基づき、P2 Zone Doctrine（`rank_ratio` / `zone` 列）が **Layer1 純粋契約を侵さず**、**`zone_filter_enabled=False` で Portfolio 挙動を変えない** ことを確認した。

## Layer1 純粋契約（Brier 不変の根拠）

`rank_ratio` は Layer1 禁止列に登録済みである。Layer1 学習・OOF パイプラインには入力されない。

```json
// configs/layer1_pure/banned_feature_columns.json
"rank_ratio", "odds_rank_ratio"
```

Portfolio 層での `rank_ratio` 計算は `src/vanguard/analysis/zone.py` の `popularity / n_horses` であり、Layer1 特徴量とは独立である。

## Portfolio リグレッション（zone_filter_enabled=False）

`_apply_zone_ev_filter` は `zone_filter_enabled=False`（既定）のとき候補 dataframe を **無変更で返す** 実装である。

```1083:1090:src/vanguard/analysis/portfolio_simulator.py
def _apply_zone_ev_filter(candidates: pd.DataFrame, params: PortfolioParams) -> pd.DataFrame:
    """zone_filter_enabled=True のとき Zone 別 EV ハードルで候補を絞る."""
    if not params.zone_filter_enabled or candidates.empty:
        return candidates
```

単体テスト `tests/unit/analysis/test_portfolio_zone.py::TestZoneEvFilterRegression` で、列付与後も filter 無効時は行数・内容が一致することを固定した。

## walk-forward zone_share 分布（層 B リハーサル）

Gate 1 リハーサル（[gate1_rehearsal_20260525.md](./doctrine_integration_gate1_rehearsal_20260525.md)）の prod variant から集計:

| ストラタ | 週      | Zone A     | Zone B     | Zone C     |
| -------- | ------- | ---------- | ---------- | ---------- |
| early    | w06     | 0.21       | 0.55       | 0.24       |
| early    | w07     | 0.22       | 0.65       | 0.12       |
| early    | w08     | 0.20       | 0.70       | 0.10       |
| mid      | w10-w13 | 0.20〜0.30 | 0.62〜0.70 | 0.00〜0.14 |
| late     | w18-w20 | 0.19〜0.63 | 0.36〜0.65 | 0.01〜0.17 |

Zone B が主シェア（約 55〜70%）。w19 のみ Zone A 偏重（0.63）でレジーム外挿の例として記録する。

## 検証コマンド

```bash
uv run pytest tests/unit/analysis/test_zone.py tests/unit/analysis/test_portfolio_zone.py -v
uv run task quality:backend
```

## Gate 1 向け

- [x] checklist §3.1.1: Layer1 OOF Brier — [layer1_brier evidence](./doctrine_integration_P2_layer1_brier_20260525.md)
- [x] Plan §10 #2: Zone 境界 0.25 / 0.60 の合議確定 — [anchor review](./doctrine_integration_P2_anchor_review_20260525.md)
