"""4 戦術 + 候補標準 v1 の実験比較 BT CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.experimental_preset_candidate import CandidatePresetKey
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import DEFAULT_SETTLEMENT_DIR
from vanguard.analysis.preset_experiment_pipeline import (
    DEFAULT_ARTIFACT_PATH,
    run_and_save_preset_experiment,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="4 戦術 + 候補標準 v1 の決済 BT 比較 artifact を生成する (実験パイプライン)",
    )
    parser.add_argument(
        "--params-toml",
        type=Path,
        default=DEFAULT_PARAMS_TOML,
        help="portfolio パラメータ TOML",
    )
    parser.add_argument(
        "--oof-2023",
        type=Path,
        default=DEFAULT_OOF_WINDOWS["2023_2024"],
        help="OOF 予測 CSV (2023-2024 窓)",
    )
    parser.add_argument(
        "--oof-2024",
        type=Path,
        default=DEFAULT_OOF_WINDOWS["2024_2025"],
        help="OOF 予測 CSV (2024-2025 窓)",
    )
    parser.add_argument(
        "--output-path",
        type=Path,
        default=DEFAULT_ARTIFACT_PATH,
        help="出力 JSON パス",
    )
    parser.add_argument(
        "--settlement-dir",
        type=Path,
        default=DEFAULT_SETTLEMENT_DIR,
        help="連系払戻 supplement CSV ディレクトリ",
    )
    parser.add_argument(
        "--export-settlement",
        action="store_true",
        help="supplement CSV が無い窓について DB から export する",
    )
    parser.add_argument(
        "--force-settlement-export",
        action="store_true",
        help="supplement CSV を DB から強制再生成する",
    )
    parser.add_argument(
        "--max-races-per-window",
        type=int,
        default=0,
        help="デバッグ用: 窓あたりレース数上限 (0 は全件)",
    )
    parser.add_argument(
        "--normalize-budget-jpy",
        type=int,
        default=None,
        help="全プリセットのレース予算を同額に揃える (例: 3000)。未指定時は各プリセット正本",
    )
    parser.add_argument(
        "--exclude-candidate",
        action="store_true",
        help="候補標準を実行しない (4 戦術のみ)",
    )
    parser.add_argument(
        "--candidate-versions",
        default="v2",
        help="候補の版 (v1 / v2 / v3 / both / all)。both=v1+v2, all=v1+v2+v3",
    )
    return parser.parse_args()


def _parse_candidate_versions(raw: str) -> tuple[CandidatePresetKey, ...]:
    mapping: dict[str, CandidatePresetKey] = {
        "v1": "candidate_standard_v1",
        "v2": "candidate_standard_v2",
        "v3": "candidate_standard_v3",
    }
    tokens = [t.strip().lower() for t in raw.split(",") if t.strip()]
    if not tokens:
        return ("candidate_standard_v2",)
    if "both" in tokens:
        return ("candidate_standard_v1", "candidate_standard_v2")
    if "all" in tokens:
        return ("candidate_standard_v1", "candidate_standard_v2", "candidate_standard_v3")
    out: list[CandidatePresetKey] = []
    for token in tokens:
        if token not in mapping:
            msg = f"未知の candidate version: {token}"
            raise ValueError(msg)
        key = mapping[token]
        if key not in out:
            out.append(key)
    return tuple(out)


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }
    artifact = run_and_save_preset_experiment(
        params_toml=args.params_toml,
        window_to_path=window_to_path,
        output_path=args.output_path,
        settlement_dir=args.settlement_dir,
        export_settlement=bool(args.export_settlement or args.force_settlement_export),
        force_settlement_export=bool(args.force_settlement_export),
        max_races_per_window=int(args.max_races_per_window),
        normalize_budget_jpy=args.normalize_budget_jpy,
        include_candidate=not args.exclude_candidate,
        candidate_versions=_parse_candidate_versions(args.candidate_versions),
    )
    print(  # noqa: T201
        f"wrote {args.output_path} ({len(artifact.get('presets', []))} presets, "
        f"normalize_budget={args.normalize_budget_jpy})"
    )


if __name__ == "__main__":
    main()
