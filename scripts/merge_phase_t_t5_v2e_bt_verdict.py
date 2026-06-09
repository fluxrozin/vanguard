"""v2e 校正 ablation + 既存 pro_quint BT を突合し verdict を再確定する."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.analysis.phase_t_t5_v2e_low_prob_calibration_ablation import (
    DEFAULT_JSON,
    DEFAULT_MD,
    evaluate_v2e_verdict,
    render_v2e_markdown,
)

BT_DIR = Path("artifacts/monitoring")


def _load_bt(method: str) -> dict[str, object]:
    path = BT_DIR / f"phase_t_t5_v2e_pro_quint_bt_{method}_20260609.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    presets: dict[str, float | None] = {}
    for row in as_list(as_dict(data.get("longterm")).get("presets")):
        block = as_dict(row)
        roi = block.get("roi")
        presets[str(block.get("key"))] = float(roi) if isinstance(roi, (int, float)) else None
    return {
        "output_path": str(path),
        "standard_roi": presets.get("standard"),
        "conservative_roi": presets.get("conservative"),
        "presets": presets,
    }


def main() -> None:
    artifact = json.loads(DEFAULT_JSON.read_text(encoding="utf-8"))
    results = [as_dict(r) for r in as_list(artifact.get("method_results"))]
    best = as_dict(artifact.get("best_method"))

    bt_by_method: dict[str, dict[str, object]] = {}
    for method in as_list(artifact.get("methods")):
        bt = _load_bt(str(method))
        if bt:
            bt_by_method[str(method)] = bt

    verdict = evaluate_v2e_verdict(results=results, best=best, bt_by_method=bt_by_method)
    artifact["pro_quint_bt_by_method"] = bt_by_method
    artifact["ablation_verdict"] = verdict
    artifact["pro_quint_bt_merged"] = True

    DEFAULT_JSON.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    DEFAULT_MD.write_text(render_v2e_markdown(artifact), encoding="utf-8")
    import structlog

    structlog.get_logger().info("v2e_bt_verdict_merged", verdict=verdict)


if __name__ == "__main__":
    main()
