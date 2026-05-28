# Doctrine Integration P13 — doctrine_alignment 週次レポート着手 — 2026-05-25

## 概要

Plan §5.13 / runbook §13 に基づき、`portfolio_bets.csv` から `doctrine_alignment` 週次ブロックを生成し、`mvp_weekly` 週次 JSON へ記録する実装を完了した。本証跡は P13 着手（コード実装）の記録である。

## 実装成果物

| 成果物               | パス                                                                                     |
| -------------------- | ---------------------------------------------------------------------------------------- |
| 週次ブロック生成     | `src/vanguard/analysis/doctrine_alignment.py`                                            |
| mvp_weekly 連携      | `scripts/mvp_weekly_summary.py` (`doctrine_alignment` / `zone_share`)                    |
| 単体テスト           | `tests/unit/analysis/test_doctrine_alignment.py`                                         |
| 週次スクリプトテスト | `tests/unit/test_weekly_scripts.py::test_extract_doctrine_alignment_from_portfolio_bets` |

## 出力スキーマ（Plan §5.13.1）

週次 JSON `artifacts/monitoring/mvp_weekly/<week>.json` に以下を記録する。

- `doctrine_alignment.zone_share` — Zone 別 bet_amount シェア
- `doctrine_alignment.zone_share_within_anchor` — PortfolioParams anchor 範囲内か
- `doctrine_alignment.school_classification` — 派閥分類（監視のみ）
- `doctrine_alignment.auto_halt_status` — P7 連携（active / warn / halt）
- `doctrine_alignment.doctrine_penalty_alpha` — `best_portfolio_config.toml` の `doctrine_alpha`
- `doctrine_alignment.loss_week_labels` — 暫定 SYSTEM_LOSS（週次赤字時）
- `zone_share` — P2 runbook 要件のトップレベル出力（`doctrine_alignment.zone_share` と同一）

`signed_kl_distribution` は P3 未実装のためゼロ placeholder とする。

## 検証コマンド

```bash
uv run pytest tests/unit/analysis/test_doctrine_alignment.py tests/unit/test_weekly_scripts.py::test_extract_doctrine_alignment_from_portfolio_bets -v
uv run task quality:backend
```

## 未了（Gate 1 向け）

- [x] 層 B 後期 2 週連続 `doctrine_alignment` 出力（w19, w20）— [layer_b_streak_20260526](./doctrine_integration_P13_layer_b_streak_20260526.md)
- [ ] 層 A forward 1 週以上（W1=2026w23 DB 到達待ち）
- [ ] P3 完了後に `signed_kl_distribution` を実データで埋める（w19/w20 は実データ済）
- [x] `docs/spec/methodology-and-metrics.md` §3.5 戦術別期待レンジ — 2026-05-26 同期済

## 関連コミット

- `cf202bd` — P13 doctrine_alignment 週次ブロックと P2 zone_share 週次出力を追加

## 追補（2026-05-28）— Frontend UI

- **2026-05-27**: P13 専用画面 `/pro/doctrine` + `V2DoctrineAlignmentPanel` を追加（checklist 当時の記録）。
- **2026-05-28**: 専用画面を廃止しダッシュボードへ統合。正本・実装詳細は [P13 ダッシュボード統合](./doctrine_integration_P13_dashboard_integration_20260528.md) および [`webui-guide.md`](../../spec/webui-guide.md) §9.12.7。
