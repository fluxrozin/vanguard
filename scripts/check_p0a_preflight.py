"""P0-A 全鎖開始前の preflight: 4 TOML ``period.test_end`` 整合."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

P0A_CONFIG_PATHS: tuple[tuple[str, Path], ...] = (
    (
        "stage1_c02",
        Path(
            "configs/backtest/p44_stage2_high_n_cell/"
            "unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml"
        ),
    ),
    ("stage1_stepe", Path("configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml")),
    ("meta_primary", Path("configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml")),
    (
        "meta_shadow",
        Path("configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml"),
    ),
)

P0A_L1_CONFIG_PATHS: tuple[tuple[str, Path], ...] = (
    ("stage1_l1", Path("configs/backtest/layer1_pure_wf_l1_1_i2_w23_infer_20260602.toml")),
    ("meta_primary_l1", Path("configs/backtest/meta_model_layer1_pure_l1_1_i2_production_w23_20260602.toml")),
)


@dataclass(frozen=True)
class PreflightItem:
    name: str
    ok: bool
    detail: str


def _load_weekly_pipeline_module():
    script_path = Path(__file__).resolve().parent / "run_weekly_pipeline.py"
    spec = importlib.util.spec_from_file_location("run_weekly_pipeline_for_p0a_preflight", script_path)
    if spec is None or spec.loader is None:
        msg = f"run_weekly_pipeline.py を読み込めない: {script_path}"
        raise ImportError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run_preflight(
    *,
    week_label: str,
    expected_test_end: str | None = None,
    config_paths: tuple[tuple[str, Path], ...] = P0A_CONFIG_PATHS,
    output_json: Path | None = None,
) -> dict[str, object]:
    """4 TOML の ``period.test_end`` が対象週を包含し、相互一致することを検証する."""
    weekly = _load_weekly_pipeline_module()
    _, week_end = weekly._infer_target_week_range(week_label)

    items: list[PreflightItem] = []
    resolved_ends: list[tuple[str, date]] = []

    for label, config_path in config_paths:
        if not config_path.is_file():
            items.append(PreflightItem(f"config_exists:{label}", False, f"存在しない: {config_path}"))
            continue
        items.append(PreflightItem(f"config_exists:{label}", True, str(config_path)))

        test_end = weekly._resolve_period_test_end(config_path)
        if test_end is None:
            items.append(
                PreflightItem(
                    f"test_end_parse:{label}",
                    False,
                    f"[period].test_end を解決できない: {config_path}",
                )
            )
            continue
        resolved_ends.append((label, test_end))
        covers_week = test_end >= week_end
        items.append(
            PreflightItem(
                f"test_end_covers_week:{label}",
                covers_week,
                f"test_end={test_end.isoformat()} week_end={week_end.isoformat()}",
            )
        )

    unified_test_end: date | None = None
    if resolved_ends:
        unified_test_end = resolved_ends[0][1]
        all_same = all(end == unified_test_end for _, end in resolved_ends)
        items.append(
            PreflightItem(
                "test_end_all_configs_match",
                all_same,
                (
                    f"unified={unified_test_end.isoformat()}"
                    if all_same
                    else ", ".join(f"{label}={end.isoformat()}" for label, end in resolved_ends)
                ),
            )
        )

    if expected_test_end is not None:
        try:
            expected = date.fromisoformat(expected_test_end.strip())
        except ValueError:
            items.append(
                PreflightItem(
                    "expected_test_end_parse",
                    False,
                    f"expected-test-end が ISO 日付でない: {expected_test_end}",
                )
            )
            expected = None
        if expected is not None and unified_test_end is not None:
            matches = expected == unified_test_end
            items.append(
                PreflightItem(
                    "expected_test_end_matches_toml",
                    matches,
                    (
                        f"expected={expected.isoformat()} toml={unified_test_end.isoformat()}"
                        if matches
                        else (
                            f"TEST_END/expected-test-end={expected.isoformat()} と "
                            f"4 TOML test_end={unified_test_end.isoformat()} が不一致"
                        )
                    ),
                )
            )

    ready = all(item.ok for item in items)
    payload: dict[str, object] = {
        "ready": ready,
        "week_label": week_label,
        "week_end": week_end.isoformat(),
        "unified_test_end": unified_test_end.isoformat() if unified_test_end is not None else None,
        "expected_test_end": expected_test_end,
        "checks": [{"name": item.name, "ok": item.ok, "detail": item.detail} for item in items],
    }
    if output_json is not None:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _resolve_config_paths(profile: str) -> tuple[tuple[str, Path], ...]:
    if profile == "l1":
        return P0A_L1_CONFIG_PATHS
    if profile == "c02":
        return P0A_CONFIG_PATHS
    msg = f"未知の profile: {profile} (c02 または l1)"
    raise ValueError(msg)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P0-A preflight: TOML test_end 整合")
    parser.add_argument("--week-label", required=True, help="対象 ISO 週ラベル, 例: 2026w22")
    parser.add_argument(
        "--profile",
        choices=("c02", "l1"),
        default="c02",
        help="c02=従来 4 TOML · l1=layer1_pure stage1 + primary meta (2 TOML)",
    )
    parser.add_argument(
        "--expected-test-end",
        default=None,
        help="環境変数 TEST_END 相当。TOML test_end と一致必須。省略時は TOML 相互一致のみ",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="省略時は profile に応じた既定パスへ書き出す",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    config_paths = _resolve_config_paths(args.profile)
    output_json = args.output_json
    if output_json is None:
        if args.profile == "l1":
            output_json = Path("artifacts/monitoring/mvp_weekly/p0a_l1_preflight_latest.json")
        else:
            output_json = Path("artifacts/monitoring/mvp_weekly/p0a_preflight_latest.json")
    payload = run_preflight(
        week_label=args.week_label,
        expected_test_end=args.expected_test_end,
        config_paths=config_paths,
        output_json=output_json,
    )
    print(  # noqa: T201
        json.dumps(
            {
                "ready": payload["ready"],
                "week_label": payload["week_label"],
                "week_end": payload["week_end"],
                "unified_test_end": payload["unified_test_end"],
            },
            ensure_ascii=False,
        )
    )
    if not payload["ready"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
