"""trial_presets 試験スロット — live 予測 API 配線 (開発 Shadow のみ)."""

from __future__ import annotations

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    _gated_row_mask,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import standard_spec_with_participation
from vanguard.analysis.stage1_deploy_q3_gate_sensitivity import GateScenario, apply_gate_scenario
from vanguard.analysis.stage1_deploy_remediation import load_deploy_remediation_config
from vanguard.analysis.stage1_l4_gate7d_combo_audit import load_gate7d_bundle_from_json
from vanguard.analysis.stage1_preset_trial_manifest_export import DEFAULT_TRIAL_MANIFEST_NAME
from vanguard.config import settings_api
from vanguard.models.prediction import PredictionTicket, ProRaceTactic
from vanguard.models.race import RaceDetail
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

TrialPresetKey = Literal["steady", "l4_participation"]
TRIAL_PRESET_KEYS: tuple[TrialPresetKey, ...] = ("steady", "l4_participation")

DEFAULT_TRIAL_MANIFEST = Path("artifacts/monitoring/stage1_deploy_remediation") / DEFAULT_TRIAL_MANIFEST_NAME
DEFAULT_REMEDIATION_CONFIG = Path("artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json")


class TrialPresetNotEnabledError(ValueError):
    """試験プリセット API が無効なのに要求された."""


def is_trial_preset_api_enabled() -> bool:
    """VANGUARD_TRIAL_PRESET_API=1 のとき True."""
    return bool(settings_api.trial_preset_api_enabled)


def is_trial_preset_key(pro_race_tactic: ProRaceTactic | None) -> bool:
    """pro_race_tactic が試験スロットキーか."""
    return pro_race_tactic in TRIAL_PRESET_KEYS


def assert_trial_preset_allowed(pro_race_tactic: ProRaceTactic | None) -> None:
    """試験プリセット要求時に API ゲートを検証する."""
    if not is_trial_preset_key(pro_race_tactic):
        return
    if not is_trial_preset_api_enabled():
        msg = f"試験プリセット {pro_race_tactic} は API 未配線 (VANGUARD_TRIAL_PRESET_API=0)"
        raise TrialPresetNotEnabledError(msg)


@lru_cache(maxsize=1)
def _load_trial_manifest_cached() -> dict[str, object]:
    path = DEFAULT_TRIAL_MANIFEST
    if not path.is_file():
        msg = f"trial manifest が無い: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def load_trial_manifest(*, refresh: bool = False) -> dict[str, object]:
    """trial_presets 正本 manifest を読み込む."""
    if refresh:
        _load_trial_manifest_cached.cache_clear()
    return _load_trial_manifest_cached()


def _trial_block(key: TrialPresetKey) -> dict[str, object]:
    manifest = load_trial_manifest()
    trial_presets = cast(dict[str, object], manifest["trial_presets"])
    block = trial_presets.get(key)
    if not isinstance(block, dict):
        msg = f"trial_presets.{key} が manifest に無い"
        raise KeyError(msg)
    return cast(dict[str, object], block)


def _apply_pro_cap(base: PortfolioParams, resolved: PortfolioParams) -> PortfolioParams:
    pro_cap = max(base.max_bet_per_race, 0)
    if pro_cap <= 0:
        return resolved
    return resolved.model_copy(update={"single_race_max_bet_per_race": pro_cap})


def _resolve_steady_params(base: PortfolioParams) -> PortfolioParams:
    block = _trial_block("steady")
    remediation_path = Path(str(block["milp_remediation_path"]))
    psych_raw = str(block.get("psych_profile", "v1"))
    psych: StandardPsychProfile = "v1" if psych_raw == "v1" else "v2" if psych_raw == "v2" else "off"
    remediation = load_deploy_remediation_config(remediation_path)
    if remediation.standard is None:
        msg = f"steady remediation.standard が無い: {remediation_path}"
        raise ValueError(msg)
    spec = standard_spec_with_participation(
        remediation.standard,
        standard_psych_profile=psych,
        force_milp=False,
    )
    return _apply_pro_cap(base, spec.resolve_params(base))


def _resolve_l4_participation_params(base: PortfolioParams) -> PortfolioParams:
    block = _trial_block("l4_participation")
    remediation_path = Path(str(block.get("milp_remediation_path", DEFAULT_REMEDIATION_CONFIG)))
    remediation = load_deploy_remediation_config(remediation_path)
    if remediation.standard is None:
        msg = f"l4_participation remediation.standard が無い: {remediation_path}"
        raise ValueError(msg)
    spec = standard_spec_with_participation(
        remediation.standard,
        standard_psych_profile="v2",
        force_milp=True,
    )
    return _apply_pro_cap(base, spec.resolve_params(base))


def resolve_trial_preset_portfolio_params(
    base: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
) -> PortfolioParams:
    """試験スロットに応じた PortfolioParams を解決する."""
    assert_trial_preset_allowed(pro_race_tactic)
    key = cast(TrialPresetKey, pro_race_tactic)
    if key == "steady":
        return _resolve_steady_params(base)
    if key == "l4_participation":
        return _resolve_l4_participation_params(base)
    msg = f"未対応の試験プリセット: {pro_race_tactic}"
    raise ValueError(msg)


def load_l4_participation_gate_config() -> PresetGateConfig:
    """参戦 L4 試験スロットの gate7d standard ゲート正本."""
    block = _trial_block("l4_participation")
    gate_json = Path(str(block["gate7d_optuna_json"]))
    trial_number = int(cast(int | str | float, block["gate7d_trial_number"]))
    gate_configs, _meta = load_gate7d_bundle_from_json(gate_json, trial_number=trial_number)
    return gate_configs["standard"]


def _race_month(detail: RaceDetail) -> int | None:
    race_date = detail.race_date
    if race_date is None:
        return None
    if hasattr(race_date, "month"):
        return int(race_date.month)
    try:
        return datetime.strptime(str(race_date)[:10], "%Y-%m-%d").month
    except ValueError:
        return None


def _ticket_implied_odds(ticket: PredictionTicket, detail: RaceDetail) -> float | None:
    odds_by_horse = {
        int(entry.horse_number): float(entry.odds) for entry in detail.entries if entry.odds and entry.odds > 0
    }
    primary = odds_by_horse.get(int(ticket.horse_number))
    if primary is not None and primary > 0:
        return primary
    return None


def _tickets_to_gate_frame(
    tickets: list[PredictionTicket],
    detail: RaceDetail,
) -> tuple[list[PredictionTicket], pd.DataFrame]:
    if not tickets:
        return [], pd.DataFrame()
    rows: list[dict[str, object]] = []
    for ticket in tickets:
        odds = _ticket_implied_odds(ticket, detail)
        rows.append(
            {
                "race_date": str(detail.race_date),
                "bet_amount": ticket.recommended_bet_unit,
                "payout": 0,
                "profit": -ticket.recommended_bet_unit,
                "odds_band": _assign_odds_band(odds) if odds is not None else "不明",
                "_ticket_index": len(rows),
            }
        )
    return tickets, pd.DataFrame(rows)


def apply_trial_preset_ticket_gate(
    tickets: list[PredictionTicket],
    *,
    detail: RaceDetail,
    pro_race_tactic: ProRaceTactic | None,
) -> list[PredictionTicket]:
    """参戦 L4 試験スロットの購入後ゲートを live チケットへ適用する."""
    if pro_race_tactic != "l4_participation" or not tickets:
        return tickets
    config = load_l4_participation_gate_config()
    month = _race_month(detail)
    if month is not None and month in config.effective_halt_months():
        return []

    original, frame = _tickets_to_gate_frame(tickets, detail)
    if frame.empty:
        return tickets

    gated_mask = _gated_row_mask(frame, config.apply_mode)
    inner = GateScenario(
        key="trial_l4_postpurchase_gate",
        label="trial_l4_postpurchase_gate",
        excluded_odds_bands=config.excluded_odds_bands(),
        excluded_months=config.effective_halt_months(),
        stake_scale_by_month=frozenset(
            (month_no, scale)
            for month_no, scale in (
                (7, config.stake_scale_month_07),
                (8, config.stake_scale_month_08),
                (9, config.stake_scale_month_09),
                (10, config.stake_scale_month_10),
            )
            if scale != 1.0
        ),
    )
    gated_part = apply_gate_scenario(frame.loc[gated_mask].copy(), inner) if bool(gated_mask.any()) else frame.iloc[0:0]
    untouched = frame.loc[~gated_mask].copy()
    if gated_part.empty and untouched.empty:
        return []
    merged = pd.concat([gated_part, untouched], ignore_index=True)

    out: list[PredictionTicket] = []
    for _, row in merged.iterrows():
        idx = int(row["_ticket_index"])
        ticket = original[idx]
        bet = int(row["bet_amount"])
        if bet <= 0:
            continue
        if bet != ticket.recommended_bet_unit:
            ticket = ticket.model_copy(update={"recommended_bet_unit": bet})
        out.append(ticket)
    return out


def is_single_race_pro_execution(pro_race_tactic: ProRaceTactic | None) -> bool:
    """single_race_opt 予算上限を PRO 戦術同様に扱うか."""
    if pro_race_tactic is None:
        return False
    if is_trial_preset_key(pro_race_tactic):
        return True
    from vanguard.services.tactic_profile import is_pro_tactic_profile_key

    return is_pro_tactic_profile_key(pro_race_tactic)
