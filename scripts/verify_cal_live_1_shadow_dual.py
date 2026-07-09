#!/usr/bin/env python3
"""CAL-LIVE-1 shadow_dual 本番投入前スモーク — 成果物と env を検証する."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import structlog

from vanguard.services.inference_engine import _load_engine, invalidate_cache
from vanguard.services.stage1_calibration_layer import (
    ENV_CALIBRATION_LAYER,
    EVAL_LOMO_ARTIFACT_NAME,
    load_eval_lomo_platt_bundle,
    resolve_active_layer_id,
)

SHADOW_LAYER = "shadow_dual"

logger = structlog.get_logger()

DEFAULT_MANIFEST = Path("artifacts/monitoring/cal_live_1/cal_live_1_shadow_pilot_manifest.json")


@dataclass(frozen=True, slots=True)
class CheckResult:
    name: str
    passed: bool
    detail: str


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CAL-LIVE-1 shadow_dual 投入前検証")
    parser.add_argument(
        "--require-shadow-dual",
        action="store_true",
        help="VANGUARD_STAGE1_CALIBRATION_LAYER=shadow_dual を必須とする",
    )
    parser.add_argument("--output-json", type=Path, default=None)
    return parser.parse_args()


def _models_dir() -> Path:
    return Path(os.getenv("VANGUARD_MODELS_DIR", "artifacts/models"))


def run_checks(*, require_shadow_dual: bool) -> list[CheckResult]:
    results: list[CheckResult] = []
    models_dir = _models_dir()
    layer_raw = os.getenv(ENV_CALIBRATION_LAYER, "")
    layer_id = resolve_active_layer_id()

    results.append(
        CheckResult(
            name="env_layer_raw",
            passed=True,
            detail=f"{ENV_CALIBRATION_LAYER}={layer_raw!r}",
        )
    )
    results.append(
        CheckResult(
            name="resolved_layer_id",
            passed=(layer_id == SHADOW_LAYER) if require_shadow_dual else True,
            detail=f"resolved={layer_id!r} expected={SHADOW_LAYER!r} when require",
        )
    )

    wf_path = models_dir / "stage1_calibrator.joblib"
    eval_path = models_dir / EVAL_LOMO_ARTIFACT_NAME
    results.append(
        CheckResult(
            name="wf_calibrator_present",
            passed=wf_path.is_file(),
            detail=str(wf_path),
        )
    )
    results.append(
        CheckResult(
            name="eval_lomo_artifact_present",
            passed=eval_path.is_file(),
            detail=str(eval_path),
        )
    )

    bundle = load_eval_lomo_platt_bundle(models_dir)
    n_months = len(bundle.month_calibrators) if bundle else 0
    results.append(
        CheckResult(
            name="eval_lomo_bundle_load",
            passed=bundle is not None and bundle.default_calibrator is not None,
            detail=f"n_month_models={n_months}",
        )
    )

    manifest_ok = DEFAULT_MANIFEST.is_file()
    results.append(
        CheckResult(
            name="shadow_manifest_present",
            passed=manifest_ok,
            detail=str(DEFAULT_MANIFEST),
        )
    )

    invalidate_cache()
    engine = _load_engine()
    if engine is None:
        results.append(
            CheckResult(
                name="inference_engine_load",
                passed=False,
                detail="engine_unavailable",
            )
        )
    else:
        results.append(
            CheckResult(
                name="inference_engine_load",
                passed=True,
                detail=f"calibration_layer={engine.calibration_layer_id}",
            )
        )
        results.append(
            CheckResult(
                name="engine_shadow_layer",
                passed=(engine.calibration_layer_id == SHADOW_LAYER) if require_shadow_dual else True,
                detail=f"engine_layer={engine.calibration_layer_id!r}",
            )
        )
        results.append(
            CheckResult(
                name="engine_eval_lomo_bundle",
                passed=engine.eval_lomo_bundle is not None,
                detail="eval_lomo_bundle loaded" if engine.eval_lomo_bundle else "missing",
            )
        )

    return results


def main() -> None:
    from vanguard.services.stage1_calibration_layer import _ensure_project_dotenv_loaded

    _ensure_project_dotenv_loaded()
    args = _parse_args()
    results = run_checks(require_shadow_dual=args.require_shadow_dual)
    all_pass = all(r.passed for r in results)
    payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": "verify_cal_live_1_shadow_dual",
        "require_shadow_dual": args.require_shadow_dual,
        "overall_ok": all_pass,
        "checks": [asdict(r) for r in results],
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(text + "\n", encoding="utf-8")
    print(text)  # noqa: T201
    if not all_pass:
        logger.error("CAL-LIVE-1 shadow_dual 検証 FAIL")
        sys.exit(1)
    logger.info("CAL-LIVE-1 shadow_dual 検証 PASS")


if __name__ == "__main__":
    main()
