# Doctrine Integration P7 — 乗数原理差分レビュー — 2026-05-25

## 概要

Plan v2.3 §0.3 不変条件 #8 / runbook §7.0 に基づき、現行 `auto_halt` 配線が ②③（賭け金計算・券種配分）を書き換えないことを確認した。

## レビュー対象

| ファイル                                       | 役割                                           |
| ---------------------------------------------- | ---------------------------------------------- |
| `src/vanguard/analysis/auto_halt.py`           | トリガ評価                                     |
| `scripts/run_weekly_pipeline.py`               | `resolve_staking_mode_with_auto_halt` 呼び出し |
| `src/vanguard/analysis/portfolio_simulator.py` | `_select_tickets` / Kelly 計算                 |

## 結論

| 項目                   | Gate 1 時点の判定                                                   |
| ---------------------- | ------------------------------------------------------------------- |
| Kelly / fixed 計算式   | **未変更**（`staking_mode != halt` 時は従来どおり）                 |
| EV 閾値・MILP 候補生成 | **未変更**（halt 時は `_select_tickets` が空 DataFrame を返すのみ） |
| 長窓 halt              | `staking_mode=halt` 相当 **multiplier=0**（購入ゼロ）               |
| 短窓 shrink（0.5）     | **未実装**（#16 見送りと整合）                                      |
| warn                   | ログのみ。賭け金乗算なし                                            |

## 根拠（コード）

`resolve_staking_mode_with_auto_halt` は `should_halt` 時のみ `staking_mode` を `"halt"` に上書きする。

```225:236:src/vanguard/analysis/auto_halt.py
def resolve_staking_mode_with_auto_halt(
    params: PortfolioParams,
    history: AutoHaltHistory,
) -> tuple[PortfolioParams, AutoHaltCheckResult]:
    """auto-halt 判定に応じて staking_mode を上書きする."""
    result = auto_halt_check(history)
    if result.should_halt:
        ...
        return params.model_copy(update={"staking_mode": "halt"}), result
```

`_select_tickets` は halt 時に候補を空にするだけで、Kelly 式・`ev_adj` ソートは触らない。

```1182:1186:src/vanguard/analysis/portfolio_simulator.py
def _select_tickets(race_candidates: pd.DataFrame, params: PortfolioParams) -> pd.DataFrame:
    if race_candidates.empty:
        return race_candidates
    if params.staking_mode == "halt":
        return race_candidates.iloc[0:0].copy()
```

## Gate 2 以降のギャップ（記録のみ）

runbook §7.0 は将来 `guardrail_multiplier` を `stake *= multiplier` で適用する形を示す。現行は **halt のみ 0 相当**。#16 で短窓 shrink を採用する場合にリファクタ対象とする。

## 判定

- [x] Gate 1 通過判定の前提として **乗数原理（長窓 halt = 購入停止）を満たす** とする
- [ ] shrink 0.5 実装（#16 採用時・Gate 2 以降）
