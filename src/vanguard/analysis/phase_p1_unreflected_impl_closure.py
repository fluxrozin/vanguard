"""P1 AUD-6〜10: 優先順 BT · 組み合わせ · 開発 Shadow 採否クローズ."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_p1_unreflected_impl_bt import (
    DEFAULT_PARAMS_TOML,
    FIRM_BOUNDED_CONFIG,
    P1_VARIANTS,
    P1VariantSpec,
    _extract_all_preset_rois,
    _extract_standard_roi,
    _params_snapshot,
    _run_pro_quint_variant_bt,
    _run_variant_bt,
    resolve_variant_params,
)
from vanguard.analysis.phase_t_t6_q_asset_reconnect import materialize_t6_eval_oof_paths
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml

logger = structlog.get_logger()

APPROACH = "phase_p1_unreflected_impl_closure"
APPROACH_VERSION = "p1_aud_closure_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_p1_unreflected_impl_closure_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_p1_unreflected_impl_closure_20260609.md")
OUTPUT_SUBDIR = "p1_unreflected_impl_closure_runs"

P1_PRIORITY_ORDER: tuple[str, ...] = ("AUD-8", "AUD-7", "AUD-10", "AUD-6", "AUD-9")

AdoptionVerdict = Literal["DEV_ADOPT_SHADOW", "REJECT", "BASELINE"]


class PhaseP1ClosureArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    closure_status: str
    priority_order: list[str]
    baseline: dict[str, object]
    individuals: list[dict[str, object]]
    combinations: list[dict[str, object]]
    recommended_dev_stack: dict[str, object]
    notes: list[str]


@dataclass(frozen=True)
class P1ComboSpec:
    """組み合わせ BT 仕様."""

    combo_id: str
    label: str
    aud_ids: tuple[str, ...]


P1_COMBOS: tuple[P1ComboSpec, ...] = (
    P1ComboSpec("COMBO-87", "firm_bounded + zone_filter", ("AUD-8", "AUD-7")),
    P1ComboSpec("COMBO-8710", "firm_bounded + zone_filter + race_type_filter", ("AUD-8", "AUD-7", "AUD-10")),
    P1ComboSpec(
        "COMBO-87106",
        "firm_bounded + zone_filter + race_type_filter + quarter_kelly",
        ("AUD-8", "AUD-7", "AUD-10", "AUD-6"),
    ),
)


def _spec_by_aud_id() -> dict[str, P1VariantSpec]:
    return {spec.aud_id: spec for spec in P1_VARIANTS}


def resolve_combo_params(aud_ids: tuple[str, ...]) -> PortfolioParams:
    """複数 AUD の Shadow 設定を 1 つの PortfolioParams に合成する."""
    if not aud_ids or aud_ids[0] != "AUD-8":
        msg = "組み合わせ BT は AUD-8 (firm_bounded) を先頭に含める必要がある"
        raise ValueError(msg)

    spec_map = _spec_by_aud_id()
    params = load_params_from_toml(spec_map["AUD-8"].params_toml)
    for aud_id in aud_ids[1:]:
        if aud_id == "AUD-7":
            params = params.model_copy(update={"zone_filter_enabled": True})
        elif aud_id == "AUD-10":
            params = params.model_copy(update={"race_type_filter_enabled": True})
        elif aud_id == "AUD-6":
            params = params.model_copy(update={"kelly_fraction": 0.25})
        else:
            msg = f"組み合わせ BT に未対応の AUD: {aud_id}"
            raise ValueError(msg)
    return params


def _adopt_individual(*, aud_id: str, delta_pp: float | None) -> AdoptionVerdict:
    """単体 variant の開発 Shadow 採否."""
    if aud_id == "AUD-9":
        return "REJECT"
    if delta_pp is None:
        return "REJECT"
    if delta_pp > 0.0:
        return "DEV_ADOPT_SHADOW"
    return "REJECT"


def _run_combo_bt(
    *,
    spec: P1ComboSpec,
    window_paths: dict[str, Path],
    output_root: Path,
    baseline_std_roi: float | None,
) -> dict[str, object]:
    """組み合わせ variant を pro_quint BT する."""
    params = resolve_combo_params(spec.aud_ids)
    label = spec.combo_id.lower().replace("-", "")
    output_path = output_root / f"{label}_combo_bt.json"
    bt = _run_pro_quint_variant_bt(
        window_paths=window_paths,
        params=params,
        output_path=output_path,
        label=label,
    )
    variant_roi = as_float(bt.get("standard_combined_roi"))
    delta_pp: float | None = None
    if baseline_std_roi is not None and variant_roi is not None:
        delta_pp = (variant_roi - baseline_std_roi) * 100.0
    return {
        "combo_id": spec.combo_id,
        "label": spec.label,
        "aud_ids": list(spec.aud_ids),
        "params_snapshot": _params_snapshot(params, source_toml=FIRM_BOUNDED_CONFIG),
        "verdict": "BT_COMPLETE",
        "bt": bt,
        "delta_vs_baseline_std_roi_pp": delta_pp,
    }


def _pick_recommended_stack(
    *,
    individuals: list[dict[str, object]],
    combinations: list[dict[str, object]],
) -> dict[str, object]:
    """開発 Shadow 推奨スタックを選ぶ (本番 TOML 変更なし)."""
    adopted_singles = [
        row
        for row in individuals
        if row.get("adoption_verdict") == "DEV_ADOPT_SHADOW"
        and as_float(row.get("delta_vs_baseline_std_roi_pp")) is not None
    ]
    combo_candidates = [
        row
        for row in combinations
        if row.get("verdict") == "BT_COMPLETE" and as_float(row.get("delta_vs_baseline_std_roi_pp")) is not None
    ]

    best_combo = max(
        combo_candidates,
        key=lambda row: as_float(row.get("delta_vs_baseline_std_roi_pp")) or float("-inf"),
        default=None,
    )
    best_single = max(
        adopted_singles,
        key=lambda row: as_float(row.get("delta_vs_baseline_std_roi_pp")) or float("-inf"),
        default=None,
    )

    combo_delta = as_float(as_dict(best_combo).get("delta_vs_baseline_std_roi_pp")) if best_combo else None
    single_delta = as_float(as_dict(best_single).get("delta_vs_baseline_std_roi_pp")) if best_single else None

    if best_combo is not None and (single_delta is None or (combo_delta is not None and combo_delta >= single_delta)):
        block = as_dict(best_combo)
        return {
            "kind": "combination",
            "id": block.get("combo_id"),
            "label": block.get("label"),
            "aud_ids": block.get("aud_ids"),
            "delta_vs_baseline_std_roi_pp": combo_delta,
            "shadow_toml_hint": "firm_bounded TOML + zone_filter + race_type_filter (+ optional ¼ Kelly)",
            "production_toml_change": False,
        }

    if best_single is not None:
        block = as_dict(best_single)
        return {
            "kind": "individual",
            "id": block.get("aud_id"),
            "feature": block.get("feature"),
            "delta_vs_baseline_std_roi_pp": single_delta,
            "production_toml_change": False,
        }

    return {
        "kind": "baseline",
        "id": "production_equivalent",
        "production_toml_change": False,
    }


def _bt_summary_from_artifact_file(path: Path) -> dict[str, object]:
    """pro_quint フル artifact / MILP JSON から BT サマリ dict を組み立てる."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    std_roi = _extract_standard_roi(raw)
    if std_roi is None:
        combined = as_dict(raw.get("combined"))
        roi = combined.get("roi")
        if isinstance(roi, (int, float)):
            std_roi = float(roi)
    preset_rois = _extract_all_preset_rois(raw) if raw.get("longterm") else {}
    if not preset_rois and std_roi is not None:
        preset_rois = {"standard": std_roi}
    lt = as_dict(raw.get("longterm"))
    window_keys = (
        list(as_dict(lt.get("predictions")).keys())
        if lt
        else [
            str(as_dict(row).get("window_key"))
            for row in as_list(raw.get("per_window"))
            if as_dict(row).get("window_key")
        ]
    )
    return {
        "output_path": str(path),
        "standard_combined_roi": std_roi,
        "standard_combined_roi_pct": std_roi * 100.0 if std_roi is not None else None,
        "preset_rois": preset_rois,
        "window_keys": window_keys,
    }


def regenerate_phase_p1_closure_from_runs(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseP1ClosureArtifact:
    """既存 BT 成果物からクローズ JSON / evidence を再生成する (BT 再実行なし)."""
    spec_map = _spec_by_aud_id()
    output_root = json_path.parent / OUTPUT_SUBDIR

    baseline_path = output_root / "baseline_pro_quint_bt.json"
    baseline_summary = _bt_summary_from_artifact_file(baseline_path)
    baseline_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    baseline_summary["params_snapshot"] = _params_snapshot(baseline_params, source_toml=DEFAULT_PARAMS_TOML)
    baseline_summary["label"] = "production_equivalent"
    baseline_summary["reused_existing"] = True
    baseline_std_roi = as_float(baseline_summary.get("standard_combined_roi"))

    individuals: list[dict[str, object]] = []
    for aud_id in P1_PRIORITY_ORDER:
        spec = spec_map[aud_id]
        label = spec.aud_id.lower().replace("-", "")
        bt_path = output_root / f"{label}_variant_bt.json"
        bt = _bt_summary_from_artifact_file(bt_path)
        params = resolve_variant_params(spec) if aud_id != "AUD-8" else load_params_from_toml(spec.params_toml)
        variant_roi = as_float(bt.get("standard_combined_roi"))
        delta_pp: float | None = None
        if baseline_std_roi is not None and variant_roi is not None:
            delta_pp = (variant_roi - baseline_std_roi) * 100.0
        row: dict[str, object] = {
            "aud_id": spec.aud_id,
            "phase": spec.phase,
            "feature": spec.feature,
            "prod_state": spec.prod_state,
            "variant_state": spec.variant_state,
            "params_snapshot": _params_snapshot(
                params,
                source_toml=spec.params_toml if spec.aud_id == "AUD-8" else spec.overlay_toml,
            ),
            "verdict": "BT_COMPLETE",
            "bt": bt,
            "delta_vs_baseline_std_roi_pp": delta_pp,
            "priority_rank": P1_PRIORITY_ORDER.index(aud_id) + 1,
            "adoption_verdict": _adopt_individual(aud_id=aud_id, delta_pp=delta_pp),
            "production_toml_change": False,
        }
        individuals.append(row)

    combinations: list[dict[str, object]] = []
    for combo in P1_COMBOS:
        label = combo.combo_id.lower().replace("-", "")
        bt_path = output_root / f"{label}_combo_bt.json"
        bt = _bt_summary_from_artifact_file(bt_path)
        params = resolve_combo_params(combo.aud_ids)
        variant_roi = as_float(bt.get("standard_combined_roi"))
        delta_pp: float | None = None
        if baseline_std_roi is not None and variant_roi is not None:
            delta_pp = (variant_roi - baseline_std_roi) * 100.0
        combo_row: dict[str, object] = {
            "combo_id": combo.combo_id,
            "label": combo.label,
            "aud_ids": list(combo.aud_ids),
            "params_snapshot": _params_snapshot(params, source_toml=FIRM_BOUNDED_CONFIG),
            "verdict": "BT_COMPLETE",
            "bt": bt,
            "delta_vs_baseline_std_roi_pp": delta_pp,
            "adoption_verdict": "DEV_ADOPT_SHADOW" if delta_pp is not None and delta_pp > 0.0 else "REJECT",
            "production_toml_change": False,
        }
        combinations.append(combo_row)

    recommended = _pick_recommended_stack(individuals=individuals, combinations=combinations)
    notes = [
        "実行順: AUD-8 → AUD-7 → AUD-10 → AUD-6 → AUD-9 → 組み合わせ 3 本。",
        "eval 窓 = Phase T promoted L1 (show/top3 v2c) · T6 materialize OOF。",
        "DEV_ADOPT_SHADOW = 開発用 Shadow TOML / 実験設定での継続検証可。本番 TOML 自動反映なし。",
        "AUD-9 (decision threshold>0) は eval 劣化のため REJECT 固定。",
        "Gate 合議 · 層 A forward PASS は本番昇格時のみ再評価。",
    ]
    artifact = PhaseP1ClosureArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        closure_status="COMPLETE",
        priority_order=list(P1_PRIORITY_ORDER),
        baseline=baseline_summary,
        individuals=individuals,
        combinations=combinations,
        recommended_dev_stack=recommended,
        notes=notes,
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_phase_p1_closure_markdown(artifact, json_path=json_path), encoding="utf-8")
    return artifact


def run_phase_p1_unreflected_impl_closure(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseP1ClosureArtifact:
    """AUD-6〜10 を優先順に BT し、組み合わせと開発 Shadow 採否を確定する."""
    spec_map = _spec_by_aud_id()
    window_paths = materialize_t6_eval_oof_paths()
    output_root = json_path.parent / OUTPUT_SUBDIR
    output_root.mkdir(parents=True, exist_ok=True)

    baseline_path = output_root / "baseline_pro_quint_bt.json"
    baseline_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    baseline_run = _run_pro_quint_variant_bt(
        window_paths=window_paths,
        params=baseline_params,
        output_path=baseline_path,
        label="baseline",
    )
    baseline_summary: dict[str, object] = {
        **baseline_run,
        "params_snapshot": _params_snapshot(baseline_params, source_toml=DEFAULT_PARAMS_TOML),
        "label": "production_equivalent",
    }
    baseline_std_roi = as_float(baseline_summary.get("standard_combined_roi"))

    individuals: list[dict[str, object]] = []
    for aud_id in P1_PRIORITY_ORDER:
        spec = spec_map[aud_id]
        row = _run_variant_bt(spec=spec, window_paths=window_paths, output_root=output_root)
        variant_roi = as_float(as_dict(row.get("bt")).get("standard_combined_roi"))
        delta_pp: float | None = None
        if baseline_std_roi is not None and variant_roi is not None:
            delta_pp = (variant_roi - baseline_std_roi) * 100.0
        row["delta_vs_baseline_std_roi_pp"] = delta_pp
        adoption = _adopt_individual(aud_id=aud_id, delta_pp=delta_pp)
        row["priority_rank"] = P1_PRIORITY_ORDER.index(aud_id) + 1
        row["adoption_verdict"] = adoption
        row["production_toml_change"] = False
        individuals.append(row)
        logger.info(
            "p1_closure_individual",
            aud_id=aud_id,
            adoption=adoption,
            delta_pp=delta_pp,
        )

    combinations: list[dict[str, object]] = []
    for combo in P1_COMBOS:
        combo_row = _run_combo_bt(
            spec=combo,
            window_paths=window_paths,
            output_root=output_root,
            baseline_std_roi=baseline_std_roi,
        )
        combo_delta = as_float(combo_row.get("delta_vs_baseline_std_roi_pp"))
        combo_row["adoption_verdict"] = (
            "DEV_ADOPT_SHADOW" if combo_delta is not None and combo_delta > 0.0 else "REJECT"
        )
        combo_row["production_toml_change"] = False
        combinations.append(combo_row)
        logger.info(
            "p1_closure_combo",
            combo_id=combo.combo_id,
            delta_pp=combo_delta,
        )

    recommended = _pick_recommended_stack(individuals=individuals, combinations=combinations)

    individual_complete = sum(1 for row in individuals if row.get("verdict") == "BT_COMPLETE")
    combo_complete = sum(1 for row in combinations if row.get("verdict") == "BT_COMPLETE")
    closure_status = (
        "COMPLETE" if individual_complete == len(P1_PRIORITY_ORDER) and combo_complete == len(P1_COMBOS) else "PARTIAL"
    )

    notes = [
        "実行順: AUD-8 → AUD-7 → AUD-10 → AUD-6 → AUD-9 → 組み合わせ 3 本。",
        "eval 窓 = Phase T promoted L1 (show/top3 v2c) · T6 materialize OOF。",
        "DEV_ADOPT_SHADOW = 開発用 Shadow TOML / 実験設定での継続検証可。本番 TOML 自動反映なし。",
        "AUD-9 (decision threshold>0) は eval 劣化のため REJECT 固定。",
        "Gate 合議 · 層 A forward PASS は本番昇格時のみ再評価。",
    ]

    artifact = PhaseP1ClosureArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        closure_status=closure_status,
        priority_order=list(P1_PRIORITY_ORDER),
        baseline=baseline_summary,
        individuals=individuals,
        combinations=combinations,
        recommended_dev_stack=recommended,
        notes=notes,
    )

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_phase_p1_closure_markdown(artifact, json_path=json_path), encoding="utf-8")
    return artifact


def render_phase_p1_closure_markdown(artifact: PhaseP1ClosureArtifact, *, json_path: Path = DEFAULT_JSON) -> str:
    """P1 AUD-6〜10 クローズ evidence Markdown."""
    baseline = as_dict(artifact.get("baseline"))
    baseline_roi_pct = as_float(baseline.get("standard_combined_roi_pct"))
    baseline_roi_str = f"{baseline_roi_pct:.1f}%" if baseline_roi_pct is not None else "—"

    individual_lines: list[str] = []
    for row in artifact.get("individuals") or []:
        block = as_dict(row)
        bt = as_dict(block.get("bt"))
        roi_pct = as_float(bt.get("standard_combined_roi_pct"))
        delta = as_float(block.get("delta_vs_baseline_std_roi_pp"))
        roi_str = f"{roi_pct:.1f}%" if roi_pct is not None else "—"
        delta_str = f"{delta:+.1f}pp" if delta is not None else "—"
        individual_lines.append(
            f"| {block.get('priority_rank')} | **{block.get('aud_id')}** | {block.get('feature')} | "
            f"{block.get('verdict')} | {roi_str} | {delta_str} | **{block.get('adoption_verdict')}** |"
        )

    combo_lines: list[str] = []
    for row in artifact.get("combinations") or []:
        block = as_dict(row)
        bt = as_dict(block.get("bt"))
        roi_pct = as_float(bt.get("standard_combined_roi_pct"))
        delta = as_float(block.get("delta_vs_baseline_std_roi_pp"))
        roi_str = f"{roi_pct:.1f}%" if roi_pct is not None else "—"
        delta_str = f"{delta:+.1f}pp" if delta is not None else "—"
        auds = ", ".join(str(x) for x in as_list(block.get("aud_ids")))
        combo_lines.append(
            f"| **{block.get('combo_id')}** | {block.get('label')} | {auds} | {roi_str} | {delta_str} | "
            f"**{block.get('adoption_verdict')}** |"
        )

    rec = as_dict(artifact.get("recommended_dev_stack"))
    rec_delta = as_float(rec.get("delta_vs_baseline_std_roi_pp"))
    rec_delta_str = f"{rec_delta:+.1f}pp" if rec_delta is not None else "—"
    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))

    return f"""# P1 — 未反映実装クローズ (AUD-6〜10 · 優先順完走)

- generated_at: `{artifact.get("generated_at")}`
- closure_status: **`{artifact.get("closure_status")}`**
- backlog: [`execution-backlog.md`](../../guide/execution-backlog.md)

## 0. 要点

| 項目 | 値 |
| --- | --- |
| **baseline (本番相当) 標準 ROI** | **{baseline_roi_str}** |
| **優先順** | {" → ".join(artifact.get("priority_order") or [])} |
| **推奨開発 Shadow スタック** | **{rec.get("kind")}** · `{rec.get("id")}` · Δ {rec_delta_str} |
| **本番 TOML 変更** | **なし** |

## 1. 単体 BT (優先順)

| 順 | ID | 機能 | BT | 標準 ROI | Δ baseline | 開発採否 |
| ---: | --- | --- | --- | ---: | ---: | --- |
{chr(10).join(individual_lines)}

## 2. 組み合わせ BT

| combo | 内容 | 含む AUD | 標準 ROI | Δ baseline | 開発採否 |
| --- | --- | --- | ---: | ---: | --- |
{chr(10).join(combo_lines)}

## 3. 推奨開発 Shadow スタック

- kind: **{rec.get("kind")}**
- id: `{rec.get("id")}`
- label / feature: {rec.get("label") or rec.get("feature") or "—"}
- aud_ids: {rec.get("aud_ids") or "—"}
- delta_vs_baseline_std_roi_pp: **{rec_delta_str}**
- production_toml_change: **{rec.get("production_toml_change")}**

## 4. 注意

{note_lines}

JSON 正本: `{json_path}`
"""
