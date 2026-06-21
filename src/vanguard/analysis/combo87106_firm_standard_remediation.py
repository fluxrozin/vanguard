"""COMBO firm_bounded ベース + 標準 remediation Shadow trial (B2)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.phase_p1_unreflected_impl_bt import (
    PRESET_KEY_STANDARD,
    _run_pro_quint_variant_bt,
)
from vanguard.analysis.phase_p1_unreflected_impl_closure import (
    OUTPUT_SUBDIR,
    resolve_combo_params,
)
from vanguard.analysis.phase_t_t6_q_asset_reconnect import materialize_t6_eval_oof_paths
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    apply_standard_participation_to_params,
)
from vanguard.analysis.stage1_deploy_remediation import load_deploy_remediation_config

logger = structlog.get_logger()

APPROACH = "combo87106_firm_standard_remediation_trial"
APPROACH_VERSION = "firm_standard_remediation_v1"
DEFAULT_REMEDIATION = Path("artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json")
DEFAULT_JSON = Path("artifacts/monitoring/combo87106_firm_standard_remediation_trial.json")
DEFAULT_MD = Path("docs/analysis/evidence/combo87106_firm_standard_remediation_trial_20260621.md")


class FirmStandardRemediationArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    firm_bounded_only: dict[str, object]
    firm_bounded_standard_remediation: dict[str, object]
    verdict: dict[str, object]
    notes: list[str]


@dataclass(frozen=True)
class FirmStandardRemediationConfig:
    remediation_path: Path = DEFAULT_REMEDIATION
    json_path: Path = DEFAULT_JSON
    md_path: Path = DEFAULT_MD
    skip_bt_rerun: bool = False


def _preset_metrics_from_bt(path: Path, preset_key: str) -> dict[str, float | int | None]:
    """BT JSON から preset 指標を抽出する."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    lt = as_dict(raw.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") != preset_key:
            continue
        roi = block.get("roi")
        return {
            "roi_pct": float(roi) * 100.0 if isinstance(roi, (int, float)) else None,
            "n_bets": as_int(block.get("n_bets")) or 0,
            "n_races": as_int(block.get("n_races")) or 0,
        }
    return {"roi_pct": None, "n_bets": 0, "n_races": 0}


def run_firm_standard_remediation_trial(
    *,
    cfg: FirmStandardRemediationConfig | None = None,
) -> FirmStandardRemediationArtifact:
    """firm_bounded のみ vs firm_bounded + 標準 remediation の Shadow BT を比較する."""
    config = cfg or FirmStandardRemediationConfig()
    window_paths = materialize_t6_eval_oof_paths()
    output_root = Path("artifacts/monitoring") / OUTPUT_SUBDIR
    output_root.mkdir(parents=True, exist_ok=True)

    firm_only_path = output_root / "firm_bounded_only_remediation_trial.json"
    trial_path = output_root / "firm_bounded_standard_remediation_trial.json"

    remediation = load_deploy_remediation_config(config.remediation_path)
    if remediation.standard is None:
        msg = f"standard remediation が無い: {config.remediation_path}"
        raise ValueError(msg)

    firm_params = resolve_combo_params(("AUD-8",))
    trial_params = apply_standard_participation_to_params(firm_params, remediation.standard)

    if not config.skip_bt_rerun:
        _run_pro_quint_variant_bt(
            window_paths=window_paths,
            params=firm_params,
            output_path=firm_only_path,
            label="firm_bounded_only_remediation_trial",
        )
        _run_pro_quint_variant_bt(
            window_paths=window_paths,
            params=trial_params,
            output_path=trial_path,
            label="firm_bounded_standard_remediation_trial",
        )

    firm_std = _preset_metrics_from_bt(firm_only_path, PRESET_KEY_STANDARD)
    trial_std = _preset_metrics_from_bt(trial_path, PRESET_KEY_STANDARD)
    success = (trial_std.get("n_bets") or 0) >= 1
    overall = "SHADOW_TRIAL_PASS" if success else "SHADOW_TRIAL_FAIL"

    artifact: FirmStandardRemediationArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "firm_bounded_only": {"standard": firm_std, "artifact": str(firm_only_path)},
        "firm_bounded_standard_remediation": {"standard": trial_std, "artifact": str(trial_path)},
        "verdict": {
            "standard_n_bets_improved": (trial_std.get("n_bets") or 0) > (firm_std.get("n_bets") or 0),
            "success_n_bets_ge_1": success,
            "overall": overall,
            "production_toml_change": False,
        },
        "notes": [
            "B2 Shadow 研究 — firm_bounded ベースに deploy remediation 標準レバーのみ追加。",
            "COMBO-87106 overlay TOML は変更しない。",
            f"remediation: {config.remediation_path}",
        ],
    }

    config.json_path.parent.mkdir(parents=True, exist_ok=True)
    config.json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    config.md_path.parent.mkdir(parents=True, exist_ok=True)
    config.md_path.write_text(_render_markdown(artifact, json_path=config.json_path), encoding="utf-8")
    logger.info(
        "firm_standard_remediation_trial_complete",
        firm_n_bets=firm_std.get("n_bets"),
        trial_n_bets=trial_std.get("n_bets"),
        overall=overall,
    )
    return artifact


def _fmt_roi_cell(value: float | int | None) -> str:
    """Markdown 表用 ROI セル。"""
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.1f}%"
    return f"{value}%"


def _render_markdown(artifact: FirmStandardRemediationArtifact, *, json_path: Path) -> str:
    verdict = as_dict(artifact.get("verdict"))
    firm = as_dict(artifact.get("firm_bounded_only"))
    trial = as_dict(artifact.get("firm_bounded_standard_remediation"))
    firm_std = as_dict(firm.get("standard"))
    trial_std = as_dict(trial.get("standard"))
    firm_std_roi = as_float(firm_std.get("roi_pct"))
    trial_std_roi = as_float(trial_std.get("roi_pct"))
    return f"""# COMBO firm_bounded + 標準 remediation — Shadow trial — 2026-06-21

## 要点

- **目的**: firm_bounded で標準 0 件になる問題に、**remediation 標準レバー**だけ載せると改善するか見る。
- **結論**: **{verdict.get("overall", "—")}** — 標準 n_bets {firm_std.get("n_bets", 0)} → {trial_std.get("n_bets", 0)}
- **本番 TOML**: **変更なし**

---

## 比較 - 標準 preset

| 経路                         | ROI    | n_bets |
| ---------------------------- | ------ | ------ |
| firm_bounded のみ              | {_fmt_roi_cell(firm_std_roi)} | {firm_std.get("n_bets", 0)} |
| + 標準 remediation           | {_fmt_roi_cell(trial_std_roi)} | {trial_std.get("n_bets", 0)} |

JSON: `{json_path}`
"""
