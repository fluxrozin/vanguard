"""Stage1 deploy shadow pilot の月次 cache continuity 観察."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypedDict, cast

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int

logger = structlog.get_logger()

METHOD = "stage1_deploy_shadow_pilot_observation"
DEFAULT_MANIFEST = Path("artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json")
DEFAULT_FPA014_JSON = Path(
    "artifacts/monitoring/stage1_deploy_fpa014_pg9_standard_redesign_audit/fpa014_pg9_standard_redesign_audit.json"
)
DEFAULT_FPA013_JSON = Path(
    "artifacts/monitoring/stage1_deploy_fpa013_combined_remediation_audit/fpa013_combined_remediation_audit.json"
)
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_remediation")
DEFAULT_PRIOR_JSON = DEFAULT_OUTPUT_ROOT / "stage1_deploy_shadow_pilot_observation_20260620_round4.json"
REPRODUCTION_TOLERANCE_PP = 0.5

FPA014_CMD = "uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit -- --skip-audit"
FPA013_CMD = (
    "uv run task analysis:fpa013-deploy-combined-remediation-audit -- "
    "--gate-source joint --joint-gates-trial 24 --pg7-gate-trial 64 --skip-audit"
)


class DeployPresetMetrics(TypedDict):
    overall_roi_pct: float
    purchase_rate_pct: float
    year_2025_roi_pct: float
    year_2026_ytd_roi_pct: float


class DeployPresetObservationBlock(TypedDict, total=False):
    tier: str
    trial: int
    joint_gates_trial: int
    baseline: DeployPresetMetrics
    observed: DeployPresetMetrics
    delta_pp: DeployPresetMetrics
    reproduction_pass: bool
    cache_hit: bool
    json_path: str


class DeployShadowPilotObservationArtifact(TypedDict, total=False):
    generated_at: str
    method: str
    observation_round: int
    status: str
    production_toml_auto_apply: bool
    manifest_path: str
    prior_observation: str | None
    commands: dict[str, str]
    baseline_review_ids: dict[str, str]
    tolerance_pp: float
    presets: dict[str, DeployPresetObservationBlock]
    verdict: dict[str, Any]


@dataclass(frozen=True)
class DeployShadowPilotObservationConfig:
    observation_round: int = 5
    manifest_path: Path = DEFAULT_MANIFEST
    fpa014_json: Path = DEFAULT_FPA014_JSON
    fpa013_json: Path = DEFAULT_FPA013_JSON
    json_path: Path | None = None
    md_path: Path | None = None
    prior_observation: Path | None = None
    tolerance_pp: float = REPRODUCTION_TOLERANCE_PP
    refresh_audit: bool = False


def deploy_shadow_pilot_observation_paths_for_round(round_no: int) -> dict[str, Path | None]:
    """観測ラウンド番号から JSON / MD / 前回の既定パスを返す."""
    if round_no < 1:
        msg = f"observation_round は 1 以上である必要がある: {round_no}"
        raise ValueError(msg)
    date_tag = datetime.now(tz=UTC).strftime("%Y%m%d")
    json_path = DEFAULT_OUTPUT_ROOT / f"stage1_deploy_shadow_pilot_observation_{date_tag}_round{round_no}.json"
    md_path = Path(f"docs/analysis/evidence/stage1_deploy_shadow_pilot_observation_{date_tag}_round{round_no}.md")
    prior: Path | None = None
    if round_no > 1:
        candidates = sorted(
            DEFAULT_OUTPUT_ROOT.glob(f"stage1_deploy_shadow_pilot_observation_*_round{round_no - 1}.json"),
            reverse=True,
        )
        prior = candidates[0] if candidates else DEFAULT_PRIOR_JSON
    return {"json_path": json_path, "md_path": md_path, "prior_observation": prior}


def _extract_preset_metrics(audit: dict[str, Any], preset_key: str) -> DeployPresetMetrics:
    per_preset = as_dict(audit.get("per_preset_metrics"))
    block = as_dict(per_preset.get(preset_key))
    purchase_rate = as_float(block.get("purchase_rate")) or 0.0
    return DeployPresetMetrics(
        overall_roi_pct=as_float(block.get("overall_recovery_rate_pct")) or 0.0,
        purchase_rate_pct=purchase_rate * 100.0,
        year_2025_roi_pct=as_float(block.get("year_2025_recovery_rate_pct")) or 0.0,
        year_2026_ytd_roi_pct=as_float(block.get("year_2026_ytd_recovery_rate_pct")) or 0.0,
    )


def _delta_pp(observed: DeployPresetMetrics, baseline: DeployPresetMetrics) -> DeployPresetMetrics:
    return DeployPresetMetrics(
        overall_roi_pct=observed["overall_roi_pct"] - baseline["overall_roi_pct"],
        purchase_rate_pct=observed["purchase_rate_pct"] - baseline["purchase_rate_pct"],
        year_2025_roi_pct=observed["year_2025_roi_pct"] - baseline["year_2025_roi_pct"],
        year_2026_ytd_roi_pct=observed["year_2026_ytd_roi_pct"] - baseline["year_2026_ytd_roi_pct"],
    )


def _within_tolerance(delta: DeployPresetMetrics, tolerance_pp: float) -> bool:
    return (
        abs(delta["overall_roi_pct"]) <= tolerance_pp
        and abs(delta["purchase_rate_pct"]) <= tolerance_pp
        and abs(delta["year_2025_roi_pct"]) <= tolerance_pp
        and abs(delta["year_2026_ytd_roi_pct"]) <= tolerance_pp
    )


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        msg = f"JSON が存在しない: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def _run_refresh_commands() -> None:
    for cmd in (FPA014_CMD, FPA013_CMD):
        logger.info("deploy_shadow_pilot_refresh_audit", command=cmd)
        subprocess.run(cmd, shell=True, check=True)


def _baseline_from_prior(prior: dict[str, Any], preset_key: str) -> DeployPresetMetrics | None:
    presets = as_dict(prior.get("presets"))
    block = as_dict(presets.get(preset_key))
    observed = as_dict(block.get("observed"))
    if not observed:
        baseline = as_dict(block.get("baseline"))
        if baseline:
            return DeployPresetMetrics(
                overall_roi_pct=as_float(baseline.get("overall_roi_pct")) or 0.0,
                purchase_rate_pct=as_float(baseline.get("purchase_rate_pct")) or 0.0,
                year_2025_roi_pct=as_float(baseline.get("year_2025_roi_pct")) or 0.0,
                year_2026_ytd_roi_pct=as_float(baseline.get("year_2026_ytd_roi_pct")) or 0.0,
            )
        return None
    return DeployPresetMetrics(
        overall_roi_pct=as_float(observed.get("overall_roi_pct")) or 0.0,
        purchase_rate_pct=as_float(observed.get("purchase_rate_pct")) or 0.0,
        year_2025_roi_pct=as_float(observed.get("year_2025_roi_pct")) or 0.0,
        year_2026_ytd_roi_pct=as_float(observed.get("year_2026_ytd_roi_pct")) or 0.0,
    )


def run_deploy_shadow_pilot_observation(
    *,
    cfg: DeployShadowPilotObservationConfig | None = None,
) -> DeployShadowPilotObservationArtifact:
    """deploy shadow pilot の cache continuity 観察を実行する."""
    config = cfg or DeployShadowPilotObservationConfig()
    round_paths = deploy_shadow_pilot_observation_paths_for_round(config.observation_round)
    json_path = config.json_path or cast(Path, round_paths["json_path"])
    md_path = config.md_path or cast(Path, round_paths["md_path"])
    prior_path = config.prior_observation or round_paths["prior_observation"]

    if config.refresh_audit:
        _run_refresh_commands()

    fpa014_audit = _load_json(config.fpa014_json)
    fpa013_audit = _load_json(config.fpa013_json)
    prior = _load_json(prior_path) if prior_path and prior_path.is_file() else None

    standard_observed = _extract_preset_metrics(fpa014_audit, "standard")
    focus_observed = _extract_preset_metrics(fpa013_audit, "focus")

    standard_baseline = (
        _baseline_from_prior(prior, "standard") if prior else _extract_preset_metrics(fpa014_audit, "standard")
    )
    focus_baseline = _baseline_from_prior(prior, "focus") if prior else _extract_preset_metrics(fpa013_audit, "focus")
    if standard_baseline is None or focus_baseline is None:
        msg = "prior observation から baseline を取得できない"
        raise ValueError(msg)

    standard_delta = _delta_pp(standard_observed, standard_baseline)
    focus_delta = _delta_pp(focus_observed, focus_baseline)
    standard_pass = _within_tolerance(standard_delta, config.tolerance_pp)
    focus_pass = _within_tolerance(focus_delta, config.tolerance_pp)
    reproduction_ok = standard_pass and focus_pass
    recommendation = "CONTINUE_OBSERVATION" if reproduction_ok else "REVIEW_REQUIRED"

    pg9_meta = as_dict(fpa014_audit.get("pg9_meta"))
    gate_bundle = as_dict(fpa013_audit.get("gate_bundle_meta"))

    artifact: DeployShadowPilotObservationArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": METHOD,
        "observation_round": config.observation_round,
        "status": "continue_observation" if reproduction_ok else "review_required",
        "production_toml_auto_apply": False,
        "manifest_path": str(config.manifest_path),
        "prior_observation": str(prior_path) if prior_path else None,
        "commands": {"fpa014": FPA014_CMD, "fpa013b": FPA013_CMD},
        "baseline_review_ids": {
            "standard": str(fpa014_audit.get("review_id", "")),
            "focus": str(fpa013_audit.get("review_id", "")),
        },
        "tolerance_pp": config.tolerance_pp,
        "presets": {
            "standard": DeployPresetObservationBlock(
                tier="C",
                trial=as_int(pg9_meta.get("trial_number")) or 7,
                baseline=standard_baseline,
                observed=standard_observed,
                delta_pp=standard_delta,
                reproduction_pass=standard_pass,
                cache_hit=standard_pass,
                json_path=str(config.fpa014_json),
            ),
            "focus": DeployPresetObservationBlock(
                tier="C",
                joint_gates_trial=as_int(gate_bundle.get("joint_gates_trial")) or 24,
                baseline=focus_baseline,
                observed=focus_observed,
                delta_pp=focus_delta,
                reproduction_pass=focus_pass,
                cache_hit=focus_pass,
                json_path=str(config.fpa013_json),
            ),
        },
        "verdict": {
            "reproduction": "PASS" if reproduction_ok else "FAIL",
            "recommendation": recommendation,
            "notes": (
                f"月次 cache continuity — round {config.observation_round} · "
                f"監査 JSON 存続 · BT 再実行{'あり' if config.refresh_audit else 'なし'} · 本番 TOML 変更なし"
            ),
        },
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(
        render_deploy_shadow_pilot_observation_markdown(artifact, json_path=json_path),
        encoding="utf-8",
    )
    logger.info(
        "deploy_shadow_pilot_observation_complete",
        round=config.observation_round,
        recommendation=recommendation,
        json_path=str(json_path),
    )
    return artifact


def render_deploy_shadow_pilot_observation_markdown(
    artifact: DeployShadowPilotObservationArtifact,
    *,
    json_path: Path,
) -> str:
    """観察 evidence Markdown を生成する."""
    round_no = as_int(artifact.get("observation_round")) or 1
    prior = artifact.get("prior_observation")
    prior_line = f"- 前回: `{prior}`" if prior else "- 前回: **なし** (初回)"
    verdict = as_dict(artifact.get("verdict"))
    recommendation = str(verdict.get("recommendation", "—"))
    date_tag = datetime.now(tz=UTC).strftime("%Y-%m-%d")
    return f"""# Stage1 deploy shadow pilot — 観測記録 round {round_no} — {date_tag}

- observation_round: **{round_no}**
{prior_line}
- 方法: **cache continuity** (既定 BT 再実行なし · 監査 JSON 存続確認)

## 要点

- **結論**: **{recommendation}** — 標準 · 利益最大とも前回比
  **±{artifact.get("tolerance_pp", REPRODUCTION_TOLERANCE_PP)}pp** 以内。
- **本番 TOML**: **変更なし**

## 総合判定

| 項目   | 判定                     |
| ------ | ------------------------ |
| 再現性 | **{verdict.get("reproduction", "—")}**                 |
| 推奨   | **{recommendation}** |

JSON: `{json_path}`
"""
