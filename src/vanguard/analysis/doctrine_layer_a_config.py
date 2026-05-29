"""Doctrine Integration 層 A (forward) 週次運用の共有定数."""

from __future__ import annotations

from pathlib import Path

PRIMARY_RUN_CONFIG = Path("configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml")
PROD_PORTFOLIO_CONFIG = Path("configs/portfolio/budget_profile_5000_180000.toml")
SHADOW_KELLY_PORTFOLIO_CONFIG = Path("configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml")
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
SHADOW_VARIANT_LABEL = "shadow_kelly_full"

# Plan W1 起算 2026-06-01 → ISO 週 2026w23 — [week map] + [revert decision]
DOCTRINE_FORWARD_WEEKS: dict[str, str] = {
    "W1": "2026w23",
    "W2": "2026w24",
    "W3": "2026w25",
    "W4": "2026w26",
}

# execution-backlog P0-B.1 placeholder (update weekly until w23 starts)
P0_WEEK_LABEL = "2026w22"

ADOPTION_GATE_ROI_MIN = 1.00
ADOPTION_GATE_MAX_DRAWDOWN_MIN = -0.20
ADOPTION_GATE_MAX_DRAWDOWN_COMPOSITE_MIN = -0.30
ADOPTION_GATE_N_BETS_MIN = 150
ADOPTION_GATE_P20_WEEKLY_BETS_MIN = 2.0

P1_SHADOW_ROI_DIFF_PCT_MAX = 5.0
P1_SHADOW_N_BETS_DIFF_PCT_MAX = 10.0

P13_MIN_CONSECUTIVE_WEEKS = 2
