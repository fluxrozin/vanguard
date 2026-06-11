"""Phase T U4 — プリセットラインアップ検証の共通ヘルパー."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pandas as pd

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u0_three_model_full_comparison import prepare_pro_quint_oof, write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import (
    DefensiveCandidateSpec,
    StakeAccountingMode,
    WindowSpec,
    _collect_baseline_purchased,
    _collect_purchased_for_defensive,
    build_defensive_candidates,
    compute_window_metrics,
)
from vanguard.analysis.phase_t_u4_mid_range_design import (
    DESIGN_END,
    DESIGN_START,
    _enrich_oof_for_runners,
)
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _parse_race_dates
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml

U4LineupWindowKind = Literal["design_material", "validation", "forward", "sealed_test"]

VALIDATION_START = "2026-03-01"
VALIDATION_END = "2026-04-30"
FORWARD_START = "2026-03-01"
FORWARD_END = "2026-06-07"
SEALED_START = "2026-05-01"
SEALED_END = "2026-06-07"


@dataclass(frozen=True)
class U4LineupWindow:
    kind: U4LineupWindowKind
    label: str
    start: str
    end: str
    contaminated: bool


U4_WINDOWS: dict[U4LineupWindowKind, U4LineupWindow] = {
    "design_material": U4LineupWindow(
        "design_material",
        "設計材料窓",
        DESIGN_START,
        DESIGN_END,
        True,
    ),
    "validation": U4LineupWindow(
        "validation",
        "検証窓",
        VALIDATION_START,
        VALIDATION_END,
        False,
    ),
    "forward": U4LineupWindow(
        "forward",
        "フォワード窓",
        FORWARD_START,
        FORWARD_END,
        False,
    ),
    "sealed_test": U4LineupWindow(
        "sealed_test",
        "封印窓",
        SEALED_START,
        SEALED_END,
        True,
    ),
}


@dataclass(frozen=True)
class WindowCollectionContext:
    window: U4LineupWindow
    window_to_path: dict[str, Path]
    settlement_supplements: dict[str, Path]
    oof_race_count: int
    base_params: PortfolioParams


def exclude_wide_tickets(purchased: pd.DataFrame) -> pd.DataFrame:
    """標準購入行からワイド券種を除外する."""
    if purchased.empty or "bet_type" not in purchased.columns:
        return purchased.copy()
    return purchased.loc[purchased["bet_type"].astype(str) != "wide"].copy()


def wide_ticket_summary(purchased: pd.DataFrame) -> dict[str, object]:
    """ワイド券の損益サマリ."""
    if purchased.empty or "bet_type" not in purchased.columns:
        return {"n_bets": 0, "total_profit_jpy": 0, "hit_count": 0}
    wide = purchased.loc[purchased["bet_type"].astype(str) == "wide"]
    if wide.empty:
        return {"n_bets": 0, "total_profit_jpy": 0, "hit_count": 0}
    return {
        "n_bets": len(wide),
        "total_profit_jpy": int(wide["profit"].sum()),
        "hit_count": int(wide["is_hit"].sum()) if "is_hit" in wide.columns else 0,
    }


def _load_oof_for_u4_window(
    window: U4LineupWindow,
    *,
    oof_path: Path,
    unlock_sealed: bool = False,
) -> pd.DataFrame:
    """U4 窓定義どおり OOF を切り出す."""
    if window.kind == "sealed_test" and not unlock_sealed:
        msg = f"封印窓 {window.start}〜{window.end} は unlock_sealed なしでは使用禁止"
        raise ValueError(msg)
    raw = pd.read_csv(oof_path)
    dates = _parse_race_dates(raw["race_date"])
    mask = (dates >= pd.Timestamp(window.start)) & (dates <= pd.Timestamp(window.end))
    scoped = raw.loc[mask].copy()
    if scoped.empty:
        msg = f"窓に OOF 行が無い: {window.start}〜{window.end}"
        raise ValueError(msg)
    prepared = prepare_pro_quint_oof(scoped, window_key=f"u4_lineup_{window.kind}")
    return _enrich_oof_for_runners(prepared)


def prepare_window_collection(
    window: U4LineupWindow,
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    artifact_subdir: str,
    unlock_sealed: bool = False,
) -> WindowCollectionContext:
    """指定窓の OOF · 決済 · ベース params を準備する."""
    oof = _load_oof_for_u4_window(window, oof_path=oof_path, unlock_sealed=unlock_sealed)
    tmp = Path(f"artifacts/baseline_phase_t/{artifact_subdir}/{window.kind}")
    paths = write_eval_set_oof_window(oof, output_root=tmp, eval_key=window.kind)
    supplements = resolve_settlement_supplements(
        window_to_path=paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/{artifact_subdir}/{window.kind}"),
        export_missing=True,
    )
    return WindowCollectionContext(
        window=window,
        window_to_path=paths,
        settlement_supplements=supplements,
        oof_race_count=int(oof["race_id"].nunique()),
        base_params=load_params_from_toml(params_toml),
    )


def collect_lineup_purchased(
    preset_key: str,
    ctx: WindowCollectionContext,
    *,
    defensive_spec: DefensiveCandidateSpec | None = None,
) -> pd.DataFrame:
    """標準 · 集中 · 守備の購入行を収集する."""
    if preset_key == "defensive":
        if defensive_spec is None:
            defensive_spec = next(c for c in build_defensive_candidates() if c.key == "def_s2_wide_exclude")
        return _collect_purchased_for_defensive(
            defensive_spec,
            window_to_path=ctx.window_to_path,
            base_params=ctx.base_params,
            settlement_supplements=ctx.settlement_supplements,
        )
    key = "focus" if preset_key == "focus" else preset_key
    return _collect_baseline_purchased(
        preset_key=key,
        window_to_path=ctx.window_to_path,
        base_params=ctx.base_params,
        settlement_supplements=ctx.settlement_supplements,
    )


def compute_u4_window_metrics(
    tickets: pd.DataFrame,
    *,
    preset_key: str,
    preset_label: str,
    window: U4LineupWindow,
    accounting_mode: StakeAccountingMode,
    oof_race_count: int,
    reference: dict[str, object] | None = None,
) -> dict[str, object]:
    """U4 窓メトリクスを計算する. window_kind は U4 正本を反映する."""
    metrics_window = WindowSpec("full_design", window.label, window.start, window.end)
    row = compute_window_metrics(
        tickets,
        preset_key=preset_key,
        preset_label=preset_label,
        window=metrics_window,
        accounting_mode=accounting_mode,
        oof_race_count=oof_race_count,
        reference=reference,
    )
    row["window_kind"] = window.kind
    row["window_start"] = window.start
    row["window_end"] = window.end
    return row
