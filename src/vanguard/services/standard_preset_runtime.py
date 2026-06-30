"""標準プリセット本番解決 — 堅実 (steady) 正本."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.tactic_profile import StandardPsychProfile

DEFAULT_STANDARD_REMEDIATION_CONFIG = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json"
)


def _apply_pro_cap(base: PortfolioParams, resolved: PortfolioParams) -> PortfolioParams:
    pro_cap = max(base.max_bet_per_race, 0)
    if pro_cap <= 0:
        return resolved
    return resolved.model_copy(update={"single_race_max_bet_per_race": pro_cap})


def resolve_steady_style_standard_params(
    base: PortfolioParams,
    *,
    remediation_path: Path = DEFAULT_STANDARD_REMEDIATION_CONFIG,
    standard_psych_profile: StandardPsychProfile = "v1",
    force_milp: bool = False,
) -> PortfolioParams:
    """堅実正本: PG-8 参戦レバー + psych プロファイルを PortfolioParams へ写す."""
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        apply_standard_participation_to_params,
    )
    from vanguard.analysis.stage1_deploy_remediation import load_deploy_remediation_config
    from vanguard.services.tactic_profile import apply_standard_psych_profile, extract_standard_surface
    from vanguard.services.tactical_policy import apply_standard_bt_doctrine_policy

    remediation = load_deploy_remediation_config(remediation_path)
    if remediation.standard is None:
        msg = f"標準 remediation.standard が無い: {remediation_path}"
        raise ValueError(msg)
    params = extract_standard_surface(base)
    if standard_psych_profile != "off":
        params = apply_standard_psych_profile(params, standard_psych_profile)
    if standard_psych_profile in {"off", "v2"}:
        params = apply_standard_bt_doctrine_policy(params=params)
    if standard_psych_profile == "v2":
        from vanguard.services.tactic_profile import apply_standard_psych_v2_participation

        params = apply_standard_psych_v2_participation(params)
    if force_milp:
        params = params.model_copy(update={"single_race_selector_mode": "milp"})
    params = apply_standard_participation_to_params(params, remediation.standard)
    return _apply_pro_cap(base, params)
