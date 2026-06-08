"""現行標準 / v3 / v3.1(D3) / v3.1(D6) の 4 者統合長期 BT 比較."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.bet_type_labels import bet_type_label_ja
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import (
    BACKTEST_PRESET_KEYS,
    DEFAULT_PARAMS_TOML,
    resolve_oof_window_paths,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import (
    ExperimentPresetRunSpec,
    _apply_normalize_budget,
    build_experiment_preset_specs,
)
from vanguard.analysis.standard_v3_ablation import (
    V3AblationProfile,
    build_v3_ablation_spec,
    collect_v3_ablation_audit_frames,
)
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermRunConfig,
    build_extended_preset_metrics,
    comparison_by_bet_type,
    count_oof_races_in_path,
)
from vanguard.analysis.standard_v3_phase_d import get_phase_d_profile

logger = structlog.get_logger()

APPROACH_VERSION = "standard_v3_unified_quad_v1"
UnifiedPresetKey = Literal["standard", "candidate_standard_v3", "v31_d3", "v31_d6"]


class UnifiedLongtermArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    note: str
    params_toml: str
    predictions: dict[str, str]
    normalize_budget_jpy: int | None
    oof_race_counts: dict[str, int]
    oof_race_count_total: int
    target_tickets_min: int
    target_tickets_max: int
    preset_keys: list[str]
    preset_labels: dict[str, str]
    presets: list[dict[str, object]]
    by_window: dict[str, list[dict[str, object]]]
    comparison: dict[str, object]


@dataclass(frozen=True)
class UnifiedPresetSlot:
    key: str
    label: str
    kind: Literal["experiment", "ablation"]
    profile_id: str | None = None

    @property
    def ablation_profile(self) -> V3AblationProfile:
        if self.profile_id is None:
            msg = f"ablation profile_id が未設定: {self.key}"
            raise ValueError(msg)
        return get_phase_d_profile(self.profile_id)


UNIFIED_PRESET_SLOTS: tuple[UnifiedPresetSlot, ...] = (
    UnifiedPresetSlot(key="standard", label="現行標準", kind="experiment"),
    UnifiedPresetSlot(key="candidate_standard_v3", label="v3", kind="experiment"),
    UnifiedPresetSlot(key="v31_d3", label="v3.1 (D3)", kind="ablation", profile_id="D3"),
    UnifiedPresetSlot(key="v31_d6", label="v3.1 (D6)", kind="ablation", profile_id="D6"),
)

PRO_PRESET_SLOTS: tuple[UnifiedPresetSlot, ...] = tuple(
    UnifiedPresetSlot(key=key, label=label, kind="experiment") for key, label in BACKTEST_PRESET_KEYS
)

_COMPARISON_METRIC_KEYS: tuple[str, ...] = (
    "roi",
    "hit_rate",
    "max_drawdown",
    "n_bets",
    "n_bet_races",
    "purchase_rate",
    "total_profit",
    "mean_tickets_per_bet_race",
    "mean_budget_utilization",
    "monthly_positive_rate",
    "max_losing_streak_bets",
    "sharpe_ratio",
)


def _experiment_specs_by_key(*, include_candidate: bool) -> dict[str, ExperimentPresetRunSpec]:
    versions: tuple[str, ...] = ("candidate_standard_v3",) if include_candidate else ()
    specs = build_experiment_preset_specs(
        include_candidate=include_candidate,
        candidate_versions=versions,
    )
    return {spec.key: spec for spec in specs}


def _resolve_experiment_spec(key: str) -> ExperimentPresetRunSpec:
    by_key = _experiment_specs_by_key(include_candidate=True)
    if key in by_key:
        return by_key[key]
    msg = f"experiment spec がない key: {key}"
    raise KeyError(msg)


def comparison_by_bet_type_multi(presets: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    """券種別 KPI を全プリセット横並びで返す."""
    maps: list[dict[str, dict[str, object]]] = []
    for preset in presets:
        row_map: dict[str, dict[str, object]] = {}
        for r_obj in as_list(preset.get("by_bet_type")):
            if isinstance(r_obj, dict):
                row = as_dict(r_obj)
                bt = row.get("bet_type")
                if bt is not None:
                    row_map[str(bt)] = row
        maps.append(row_map)
    all_types = sorted({bt for m in maps for bt in m})
    out: list[dict[str, object]] = []
    for bet_type in all_types:
        entry: dict[str, object] = {
            "bet_type": bet_type,
            "bet_type_ja": bet_type_label_ja(bet_type),
        }
        for preset, row_map in zip(presets, maps, strict=True):
            key = str(preset.get("key", ""))
            entry[key] = row_map.get(bet_type, {})
        out.append(entry)
    return out


def _multi_preset_comparison(
    presets: Sequence[Mapping[str, object]],
    *,
    baseline_key: str = "standard",
) -> dict[str, object]:
    baseline = next((p for p in presets if p.get("key") == baseline_key), presets[0])
    deltas: dict[str, dict[str, object]] = {}
    for preset in presets:
        key = str(preset.get("key", ""))
        if key == baseline_key:
            continue
        delta: dict[str, object] = {}
        for metric_key in _COMPARISON_METRIC_KEYS:
            b_val = baseline.get(metric_key)
            p_val = preset.get(metric_key)
            if isinstance(b_val, (int, float)) and isinstance(p_val, (int, float)):
                delta[metric_key] = float(p_val) - float(b_val)
        deltas[key] = delta

    def _roi(p: Mapping[str, object]) -> float:
        return as_float(p.get("roi"))

    ranked = sorted(presets, key=_roi, reverse=True)
    winner_roi = str(ranked[0].get("key", "")) if ranked else ""
    ranked_dd = sorted(presets, key=lambda p: as_float(p.get("max_drawdown"), -1e9), reverse=True)
    winner_dd = str(ranked_dd[0].get("key", "")) if ranked_dd else ""

    legacy_pair: dict[str, object] = {}
    std_m = next((p for p in presets if p.get("key") == "standard"), None)
    v3_m = next((p for p in presets if p.get("key") == "candidate_standard_v3"), None)
    if std_m is not None and v3_m is not None:
        legacy_pair = {
            "by_bet_type_legacy_std_v3": comparison_by_bet_type(std_m, v3_m),
        }

    return {
        "baseline_key": baseline_key,
        "preset_keys": [str(p.get("key", "")) for p in presets],
        "deltas_vs_baseline": deltas,
        "winner_by_roi": winner_roi,
        "winner_by_drawdown": winner_dd,
        "by_bet_type": comparison_by_bet_type_multi(presets),
        **legacy_pair,
    }


def _collect_slot_frames(
    slot: UnifiedPresetSlot,
    *,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], ExperimentPresetRunSpec]:
    """1 スロットの購入・見送り DataFrame と audit カウンタを返す."""
    if slot.kind == "experiment":
        spec = _resolve_experiment_spec(slot.key)
        purchased, skipped, audit_counters = collect_preset_audit_frames(
            spec=spec,
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            max_races_per_window=cfg.max_races_per_window,
            normalize_budget_jpy=cfg.normalize_budget_jpy,
        )
        return purchased, skipped, audit_counters, spec

    profile = slot.ablation_profile
    spec = build_v3_ablation_spec(profile=profile)
    purchased, skipped = collect_v3_ablation_audit_frames(
        profile=profile,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
        spec=spec,
    )
    n_skip_bets = len(skipped) if not skipped.empty else 0
    audit_counters = {
        "n_below_ev_threshold": 0,
        "n_executable_skipped": n_skip_bets,
    }
    return purchased, skipped, audit_counters, spec


@dataclass
class UnifiedQuadCollection:
    """4 者統合 BT の 1 回分収集結果."""

    resolved: dict[str, Path]
    oof_counts: dict[str, int]
    oof_total: int
    presets_out: list[dict[str, object]]
    by_window_out: dict[str, list[dict[str, object]]]
    skip_metrics: dict[str, dict[str, object]]
    payout_concentration: dict[str, dict[str, object]]
    preset_guide_analysis: dict[str, dict[str, object]]
    preset_extended: dict[str, dict[str, object]]
    guide_comparison_stats: dict[str, object]
    purchased_frames: dict[str, pd.DataFrame]


def collect_unified_quad_run(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    base_params: PortfolioParams | None = None,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    slots: Sequence[UnifiedPresetSlot] = UNIFIED_PRESET_SLOTS,
) -> UnifiedQuadCollection:
    """4 プリセットを 1 パスずつ収集する (レビュー・JSON 共用)."""
    from vanguard.analysis.guide_backtest_metrics import (
        build_equity_curve_jpy,
        compute_advanced_risk_metrics,
        compute_rolling_roi_metrics,
        summarize_skip_reason_roi,
    )
    from vanguard.analysis.standard_v3_backtest_review import (
        _payout_concentration,
        _preset_guide_analysis,
        _skip_metrics,
    )

    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if base_params is None:
        if not params_toml.is_file():
            msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
            raise FileNotFoundError(msg)
        base_params = load_params_from_toml(params_toml)
    oof_counts = {k: count_oof_races_in_path(p) for k, p in resolved.items()}
    oof_total = sum(oof_counts.values())

    presets_out: list[dict[str, object]] = []
    by_window_out: dict[str, list[dict[str, object]]] = {k: [] for k in oof_counts}
    skip_metrics: dict[str, dict[str, object]] = {}
    payout_concentration: dict[str, dict[str, object]] = {}
    preset_guide_analysis: dict[str, dict[str, object]] = {}
    preset_extended: dict[str, dict[str, object]] = {}
    purchased_frames: dict[str, pd.DataFrame] = {}

    for slot in slots:
        logger.info("統合 BT 開始", preset=slot.key, kind=slot.kind)
        purchased, skipped, audit_counters, spec = _collect_slot_frames(
            slot,
            window_to_path=resolved,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            cfg=cfg,
        )
        params = spec.resolve_params(base_params)
        if cfg.normalize_budget_jpy is not None:
            params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
        if spec.candidate_tuning is not None:
            from vanguard.analysis.experimental_preset_candidate import sync_candidate_from_budget

            params = sync_candidate_from_budget(params, spec.candidate_tuning)
        race_budget = max(int(params.single_race_max_bet_per_race), 100)
        n_bet = int(purchased["race_id"].nunique()) if not purchased.empty and "race_id" in purchased.columns else 0
        skip_block = _skip_metrics(
            n_bet_races=n_bet,
            oof_race_count=oof_total,
            skipped_df=skipped,
            audit_counters=audit_counters,
        )
        skip_block["by_skip_reason"] = summarize_skip_reason_roi(skipped)
        skip_metrics[slot.key] = skip_block
        payout_concentration[slot.key] = _payout_concentration(purchased)
        preset_guide_analysis[slot.key] = _preset_guide_analysis(purchased=purchased, skipped=skipped)

        metrics = build_extended_preset_metrics(
            spec=spec,
            tickets=purchased,
            race_budget_jpy=race_budget,
            target_tickets_min=cfg.target_tickets_min,
            target_tickets_max=cfg.target_tickets_max,
            oof_race_count_total=oof_total,
            oof_race_counts=oof_counts,
            selector_mode=str(params.single_race_selector_mode),
        )
        metrics["key"] = slot.key
        metrics["label"] = slot.label
        if slot.profile_id is not None:
            metrics["profile_id"] = slot.profile_id
        presets_out.append(metrics)
        preset_extended[slot.key] = {
            "risk_advanced": compute_advanced_risk_metrics(
                purchased,
                total_profit=as_int(metrics.get("total_profit")),
                max_drawdown_ratio=as_float(metrics.get("max_drawdown")),
            ),
            "rolling_roi": compute_rolling_roi_metrics(purchased),
            "equity_curve": build_equity_curve_jpy(purchased),
        }
        purchased_frames[slot.key] = purchased

        if isinstance(metrics.get("by_window"), dict):
            by_window_metrics = as_dict(metrics.get("by_window"))
            for wk, wm in by_window_metrics.items():
                if isinstance(wm, dict):
                    row = as_dict(wm)
                    row["key"] = slot.key
                    row["label"] = slot.label
                    by_window_out.setdefault(str(wk), []).append(row)

        logger.info(
            "統合 BT 完了",
            preset=slot.key,
            roi=metrics.get("roi"),
            total_profit=metrics.get("total_profit"),
            purchase_rate=metrics.get("purchase_rate"),
        )

    from vanguard.analysis.guide_comparison_statistics import build_guide_comparison_statistics

    slot_labels = {s.key: s.label for s in slots}
    guide_comparison_stats = dict(
        build_guide_comparison_statistics(
            purchased_frames,
            slot_labels=slot_labels,
            by_window=by_window_out,
        )
    )

    return UnifiedQuadCollection(
        resolved=resolved,
        oof_counts=oof_counts,
        oof_total=oof_total,
        presets_out=presets_out,
        by_window_out=by_window_out,
        skip_metrics=skip_metrics,
        payout_concentration=payout_concentration,
        preset_guide_analysis=preset_guide_analysis,
        preset_extended=preset_extended,
        guide_comparison_stats=guide_comparison_stats,
        purchased_frames=purchased_frames,
    )


def build_unified_longterm_artifact(
    *,
    collection: UnifiedQuadCollection | None = None,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    slots: Sequence[UnifiedPresetSlot] = UNIFIED_PRESET_SLOTS,
    note: str | None = None,
) -> UnifiedLongtermArtifact:
    """4 プリセットを同一 OOF 上で比較する."""
    cfg = config or LongtermRunConfig()
    run = collection or collect_unified_quad_run(
        window_to_path=window_to_path,
        params_toml=params_toml,
        settlement_supplements=settlement_supplements,
        config=cfg,
        slots=slots,
    )
    labels = {slot.key: slot.label for slot in slots}
    default_note = (
        "現行標準 (MILP) / v3 (greedy+gate) / v3.1 D3 (A5+A6 帯フィルタ) / v3.1 D6 (D3+gate緩和)。"
        "同一 OOF・予算正規化。selector 差に注意。"
    )

    return cast(
        UnifiedLongtermArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": "standard_v3_unified_quad",
            "approach_version": APPROACH_VERSION,
            "note": note or default_note,
            "params_toml": str(params_toml),
            "predictions": {k: str(v) for k, v in run.resolved.items()},
            "normalize_budget_jpy": cfg.normalize_budget_jpy,
            "oof_race_counts": run.oof_counts,
            "oof_race_count_total": run.oof_total,
            "target_tickets_min": cfg.target_tickets_min,
            "target_tickets_max": cfg.target_tickets_max,
            "preset_keys": [slot.key for slot in slots],
            "preset_labels": labels,
            "presets": run.presets_out,
            "by_window": run.by_window_out,
            "comparison": _multi_preset_comparison(run.presets_out),
        },
    )


def save_unified_longterm_artifact(artifact: UnifiedLongtermArtifact, path: Path) -> Path:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path
