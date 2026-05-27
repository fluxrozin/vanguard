# Doctrine Integration P14 — Portfolio PL 接続 Shadow — 2026-05-27

## 概要

`PortfolioParams.joint_distribution_mode` / `plackett_luce_mc_samples` を追加し、`_build_trio_trifecta_candidates` で Plackett-Luce MC 確率推定を選択可能にした。既定 `"independent"` で現行挙動は不変。

## 実装

| 項目      | 内容                                                                                    |
| --------- | --------------------------------------------------------------------------------------- |
| 純粋関数  | `plackett_luce.estimate_pl_trio_probability` / `estimate_pl_trifecta_probability`       |
| Portfolio | `joint_distribution_mode="plackett_luce"` 時に `PlackettLuceMcCache`（per-race MC 1回） |
| 既定      | `independent`（従来の独立近似 + calibrator）                                            |

## 検証

```bash
uv run pytest tests/unit/analysis/test_plackett_luce.py tests/unit/test_trio_trifecta_candidates.py -q
```

## 未完了（Gate / 本番）

- [x] 層 B ベンチマーク実行 — [benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md)（**時間比 0.91× — PASS**）
- [x] per-race MC キャッシュ — `PlackettLuceMcCache`
- [ ] Shadow 週次 replay で trio/trifecta EV 分布比較 — **完了** [weekly EV replay](./doctrine_integration_P14_pl_weekly_ev_replay_20260527.md)（PL 保守的・改善なし）
- [ ] 本番 TOML 反映（採用合議後）

## 参照

- [PL extract](./doctrine_integration_P14_plackett_luce_extract_20260527.md)
- Plan §5.14
