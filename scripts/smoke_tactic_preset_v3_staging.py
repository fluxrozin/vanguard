#!/usr/bin/env python3
"""戦術プリセット v3 — staging 機械 smoke (O3 §6.1 補助).

本番反映・TP-O5 削除は行わない。exit 0 = 機械チェック PASS。
"""

from __future__ import annotations

import json
import sys

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.tactic_profile import (
    TACTIC_PROFILES,
    ProTacticKey,
    apply_tactic_profile_to_portfolio_params,
    build_tactic_profile_snapshot,
    is_tactic_profile_v2_enabled,
    resolve_pro_race_tactic_for_execution,
)

_EXPECTED: dict[ProTacticKey, tuple[str, str]] = {
    "conservative": ("greedy_marginal", "min_drawdown"),
    "diversify": ("greedy_marginal", "max_hit_frequency"),
    "aggressive": ("greedy_marginal", "max_participation"),
    "gamble": ("milp", "max_expected_profit"),
}


def main() -> int:
    if not is_tactic_profile_v2_enabled():
        print("FAIL: VANGUARD_TACTIC_PROFILE_V2 is off", file=sys.stderr)  # noqa: T201
        return 1

    base = PortfolioParams(max_bet_per_race=5000, single_race_min_expected_return_index=1.03)
    rows: list[dict[str, object]] = []
    for tactic, (exp_sel, exp_obj) in _EXPECTED.items():
        prof = TACTIC_PROFILES[tactic]
        if prof.selector_mode != exp_sel or prof.objective_mode != exp_obj:
            print(f"FAIL: {tactic} mode mismatch", file=sys.stderr)  # noqa: T201
            return 1
        merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic=tactic)
        snap = build_tactic_profile_snapshot(profile=prof, b_0=5000)
        if snap["tactic_profile_version"] != "v3":
            print(f"FAIL: {tactic} version not v3", file=sys.stderr)  # noqa: T201
            return 1
        rows.append(
            {
                "tactic": tactic,
                "selector_mode": prof.selector_mode,
                "objective_mode": prof.objective_mode,
                "max_tickets": merged.single_race_max_tickets_total,
            }
        )

    if resolve_pro_race_tactic_for_execution("aggressive", tactic_profile_version="v2") != "gamble":
        print("FAIL: v2 aggressive should map to gamble", file=sys.stderr)  # noqa: T201
        return 1
    if resolve_pro_race_tactic_for_execution("aggressive", tactic_profile_version="v3") != "aggressive":
        print("FAIL: v3 aggressive should stay aggressive", file=sys.stderr)  # noqa: T201
        return 1

    print(json.dumps({"status": "pass", "flag_on": True, "tactics": rows}, ensure_ascii=False, indent=2))  # noqa: T201
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
