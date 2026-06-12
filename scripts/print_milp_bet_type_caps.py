"""MILP 券種別上限制約 `type_cap = int(max_bet_per_race * w)` (円) を印字する (T2-8v2 / p42 §9.4.2 診断)."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.bet_type_budget_caps import normalize_portfolio_weights
from vanguard.analysis.portfolio_simulator import load_params_from_toml


def main() -> None:
    parser = argparse.ArgumentParser(
        description="`load_params_from_toml` 後の `normalize_portfolio_weights` に基づき券別 type_cap を表示する。",
    )
    parser.add_argument(
        "--params",
        type=Path,
        default=Path("artifacts/portfolio_opt/best_portfolio_config.toml"),
        help="Portfolio 実験 TOML パス (既定: 本番同型の best; 予算正本は load_params 既定と同じくマージ)",
    )
    args = parser.parse_args()
    params = load_params_from_toml(args.params)
    weights = normalize_portfolio_weights(params)
    max_bet = int(params.max_bet_per_race)
    print("max_bet_per_race", max_bet)
    for bt, wt in weights.items():
        cap = int(max_bet * wt)
        flag = " <100" if 0 < cap < 100 and wt > 0 else ""
        print(f"{bt:16} w={wt:.6f} type_cap={cap:4}{flag}")


if __name__ == "__main__":
    main()
