"""stage1_gap_body_objective_smoke のユニットテスト."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from vanguard.analysis.stage1_gap_body_objective_smoke import (
    OBJECTIVE_VARIANTS,
    run_gap_body_objective_smoke,
)


def test_objective_variants_are_two_existing_tomls() -> None:
    assert len(OBJECTIVE_VARIANTS) == 2
    ids = [v for v, _ in OBJECTIVE_VARIANTS]
    assert ids == ["obj_sqrt", "obj_lgbm_cap"]
    for _, path in OBJECTIVE_VARIANTS:
        assert path.suffix == ".toml"


def test_run_objective_smoke_aggregates(monkeypatch: Any, tmp_path: Path) -> None:
    calls: list[str] = []

    def _fake_period(**kwargs: Any) -> dict[str, Any]:
        cfg = Path(kwargs["config_path"])
        calls.append(cfg.name)
        out = Path(kwargs["out_root"])
        out.mkdir(parents=True, exist_ok=True)
        return {
            "verdict": {
                "decision": "no_go",
                "gap_p50": 0.05,
                "pass_rate_at_0_10": 0.2,
                "gap_zero_rate": 0.0,
            },
            "assemble": {},
        }

    monkeypatch.setattr(
        "vanguard.analysis.stage1_gap_body_objective_smoke.run_gap_body_period_smoke",
        _fake_period,
    )
    # 存在チェックを通すため空ファイルを置く
    for _, path in OBJECTIVE_VARIANTS:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text("# test stub\n", encoding="utf-8")

    summary = run_gap_body_objective_smoke(out_root=tmp_path / "obj", variants=("obj_sqrt",))
    assert summary["any_go_or_conditional"] is False
    assert "obj_sqrt" in summary["variants"]
    assert "obj_lgbm_cap" not in summary["variants"]
    assert len(calls) == 1
    assert "obj_sqrt" in calls[0]
