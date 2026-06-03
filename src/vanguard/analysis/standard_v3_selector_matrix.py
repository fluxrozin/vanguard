"""standard vs v3 の 4 セル selector 分解 (MILP x greedy)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import structlog

from vanguard.analysis.experimental_preset_candidate import (
    CANDIDATE_STANDARD_V3,
    CANDIDATE_V3_TUNING,
    make_apply_candidate_resolver,
    sync_candidate_from_budget,
)
from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    resolve_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import portfolio_params_for_preset_milp
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import (
    ExperimentPresetRunSpec,
    _apply_normalize_budget,
    _preset_params_resolver,
)
from vanguard.analysis.standard_v3_ablation import (
    _recovery_by_band,
    _virtual_recovery_from_skipped,
)
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermRunConfig,
    build_extended_preset_metrics,
    collect_preset_tickets,
    count_oof_races_in_path,
)

logger = structlog.get_logger()

APPROACH_VERSION = "standard_v3_selector_matrix_v1"
MatrixCellId = Literal["std_milp", "std_greedy", "v3_greedy", "v3_milp"]


class SelectorMatrixArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    note: str
    params_toml: str
    predictions: dict[str, str]
    normalize_budget_jpy: int | None
    oof_race_counts: dict[str, int]
    oof_race_count_total: int
    cells: list[dict[str, object]]


@dataclass(frozen=True)
class SelectorMatrixCell:
    """4 セル比較の 1 条件."""

    cell_id: MatrixCellId
    label: str
    description: str
    preset_family: Literal["standard", "v3"]
    selector_mode: Literal["milp", "greedy"]
    enforce_tactic_gates: bool

    def build_spec(self) -> ExperimentPresetRunSpec:
        if self.preset_family == "standard":
            if self.selector_mode == "milp":
                resolve = _preset_params_resolver("standard", force_milp=False)
            else:

                def resolve(base: PortfolioParams) -> PortfolioParams:
                    params = portfolio_params_for_preset_milp(base, "standard", force_milp=False)
                    return params.model_copy(update={"single_race_selector_mode": "greedy"})

            return ExperimentPresetRunSpec(
                key=f"standard_{self.selector_mode}",
                label=f"標準 ({self.selector_mode})",
                pro_race_tactic="standard",
                resolve_params=resolve,
                enforce_tactic_gates=self.enforce_tactic_gates,
                scale_stakes_to_budget=False,
            )

        v3_tuning = CANDIDATE_STANDARD_V3.tuning or CANDIDATE_V3_TUNING
        if self.selector_mode == "greedy" and self.enforce_tactic_gates:
            return ExperimentPresetRunSpec(
                key="candidate_standard_v3_greedy",
                label="候補 v3 (greedy + gate)",
                pro_race_tactic="standard",
                resolve_params=make_apply_candidate_resolver(v3_tuning),
                candidate_tuning=v3_tuning,
                enforce_tactic_gates=True,
                scale_stakes_to_budget=True,
            )
        return ExperimentPresetRunSpec(
            key=f"candidate_standard_v3_{self.selector_mode}",
            label=f"候補 v3 ({self.selector_mode})",
            pro_race_tactic="standard",
            resolve_params=make_apply_candidate_resolver(v3_tuning, selector_mode=self.selector_mode),
            candidate_tuning=v3_tuning,
            enforce_tactic_gates=False,
            scale_stakes_to_budget=True,
        )


SELECTOR_MATRIX_CELLS: tuple[SelectorMatrixCell, ...] = (
    SelectorMatrixCell(
        cell_id="std_milp",
        label="standard + MILP",
        description="現行標準再現 (実験パイプライン)",
        preset_family="standard",
        selector_mode="milp",
        enforce_tactic_gates=False,
    ),
    SelectorMatrixCell(
        cell_id="std_greedy",
        label="standard + greedy",
        description="selector 差の抽出 (ゲートなし)",
        preset_family="standard",
        selector_mode="greedy",
        enforce_tactic_gates=False,
    ),
    SelectorMatrixCell(
        cell_id="v3_greedy",
        label="v3 + greedy",
        description="現行 v3 再現 (gate + util0.82)",
        preset_family="v3",
        selector_mode="greedy",
        enforce_tactic_gates=True,
    ),
    SelectorMatrixCell(
        cell_id="v3_milp",
        label="v3 + MILP",
        description="本番近似 (v3 パラメータ + MILP 選抜)",
        preset_family="v3",
        selector_mode="milp",
        enforce_tactic_gates=False,
    ),
)


def get_matrix_cell(cell_id: MatrixCellId) -> SelectorMatrixCell:
    for cell in SELECTOR_MATRIX_CELLS:
        if cell.cell_id == cell_id:
            return cell
    msg = f"未知の matrix cell: {cell_id}"
    raise KeyError(msg)


def _resolve_params_for_cell(
    *,
    spec: ExperimentPresetRunSpec,
    base_params: PortfolioParams,
    normalize_budget_jpy: int | None,
) -> PortfolioParams:
    params = spec.resolve_params(base_params)
    if normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, normalize_budget_jpy)
    if spec.candidate_tuning is not None:
        params = sync_candidate_from_budget(params, spec.candidate_tuning)
    return params


def run_matrix_cell(
    *,
    cell: SelectorMatrixCell,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
) -> dict[str, object]:
    """4 セル比較の 1 セルを実行する."""
    spec = cell.build_spec()
    params = _resolve_params_for_cell(spec=spec, base_params=base_params, normalize_budget_jpy=cfg.normalize_budget_jpy)
    race_budget = max(int(params.single_race_max_bet_per_race), 100)
    oof_counts = {k: count_oof_races_in_path(p) for k, p in window_to_path.items()}
    oof_total = sum(oof_counts.values())

    logger.info("selector matrix セル開始", cell_id=cell.cell_id, label=cell.label)
    tickets = collect_preset_tickets(
        spec=spec,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
    )
    purchased_audit, skipped_audit, _audit_counters = collect_preset_audit_frames(
        spec=spec,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
    )
    metrics = build_extended_preset_metrics(
        spec=spec,
        tickets=tickets,
        race_budget_jpy=race_budget,
        target_tickets_min=cfg.target_tickets_min,
        target_tickets_max=cfg.target_tickets_max,
        oof_race_count_total=oof_total,
        oof_race_counts=oof_counts,
        selector_mode=str(params.single_race_selector_mode),
    )
    n_bet_races = int(as_float(metrics.get("n_bet_races"))) if metrics.get("available") else 0
    skipped_races = max(oof_total - n_bet_races, 0)
    virtual = _virtual_recovery_from_skipped(skipped_audit)
    logger.info(
        "selector matrix セル完了",
        cell_id=cell.cell_id,
        roi=metrics.get("roi"),
        purchase_rate=metrics.get("purchase_rate"),
    )
    return {
        **metrics,
        "matrix_cell_id": cell.cell_id,
        "matrix_cell_label": cell.label,
        "matrix_cell_description": cell.description,
        "preset_family": cell.preset_family,
        "configured_selector_mode": cell.selector_mode,
        "enforce_tactic_gates": cell.enforce_tactic_gates,
        "skip_metrics": {
            "skipped_races": skipped_races,
            "skip_rate": float(skipped_races / oof_total) if oof_total > 0 else 0.0,
            "virtual_skipped_executable": virtual,
        },
        "guide_bands": {
            "ev_band_purchased": _recovery_by_band(purchased_audit, "ev_band"),
            "odds_band_purchased": _recovery_by_band(purchased_audit, "odds_band"),
            "ev_band_skipped_executable": _recovery_by_band(skipped_audit, "ev_band"),
        },
    }


def build_selector_matrix_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    cell_ids: tuple[MatrixCellId, ...] | None = None,
) -> SelectorMatrixArtifact:
    """4 セル selector 分解 artifact を生成する."""
    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    ids = cell_ids or tuple(c.cell_id for c in SELECTOR_MATRIX_CELLS)
    cells = [
        run_matrix_cell(
            cell=get_matrix_cell(cell_id),
            window_to_path=resolved,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            cfg=cfg,
        )
        for cell_id in ids
    ]
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "standard_v3_selector_matrix",
        "approach_version": APPROACH_VERSION,
        "note": (
            "standard vs v3 の 4 セル分解。"
            "v3_greedy は enforce_tactic_gates=True (現行 v3)。"
            "v3_milp は v3 パラメータ + MILP 選抜 (本番近似)。"
        ),
        "params_toml": str(params_toml),
        "predictions": {k: str(v) for k, v in resolved.items()},
        "normalize_budget_jpy": cfg.normalize_budget_jpy,
        "oof_race_counts": {k: count_oof_races_in_path(p) for k, p in resolved.items()},
        "oof_race_count_total": sum(count_oof_races_in_path(p) for p in resolved.values()),
        "cells": cells,
    }


def save_selector_matrix_artifact(artifact: SelectorMatrixArtifact, path: Path) -> None:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
