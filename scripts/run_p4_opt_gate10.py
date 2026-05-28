"""P4-OPT-2 / P4-OPT-4: gate10 連動 best 選定と横並び replay 監査 CLI."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import structlog

from vanguard.analysis.p4_gate10_tools import (
    DEFAULT_FIRM_BOUNDED_CONFIG,
    DEFAULT_META_FALLBACK,
    MID4_WEEKS,
    AuditCandidateSpec,
    build_hard_study_audit_candidates,
    run_gate10_audit_compare,
    select_gate10_best_from_top_k,
)

logger = structlog.get_logger()

DEFAULT_HARD_TRIALS = Path("artifacts/portfolio_opt/hard_20260528/portfolio_trials.csv")


def _parse_weeks(raw: str) -> list[str]:
    return [w.strip() for w in raw.split(",") if w.strip()]


def _cmd_select(args: argparse.Namespace) -> int:
    replay_id = str(args.replay_id).strip()
    output_root = args.output_root or Path(f"artifacts/portfolio_sim_shadow/p4_opt2_{replay_id}")
    summary = select_gate10_best_from_top_k(
        trials_csv=args.trials_csv,
        top_k=int(args.top_k),
        output_root=output_root,
        replay_id=replay_id,
        soft_config=args.soft_config,
        week_labels=_parse_weeks(args.weeks),
        meta_fallback=args.meta_fallback,
    )
    summary_path = output_root / f"p4_opt2_gate10_select_{replay_id}.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("P4-OPT-2 選定結果を出力", path=str(summary_path), status=summary["status"])
    print(json.dumps(summary, ensure_ascii=False, indent=2))  # noqa: T201
    if summary["status"] == "FAIL":
        return 1
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    replay_id = str(args.replay_id).strip()
    output_root = args.output_root or Path(f"artifacts/portfolio_sim_shadow/p4_opt4_{replay_id}")
    trial_numbers = [int(x.strip()) for x in str(args.trials).split(",") if x.strip()]

    if args.candidate_config:
        candidates = [
            AuditCandidateSpec(
                candidate_id=f"config_{idx}",
                portfolio_config=path,
            )
            for idx, path in enumerate(args.candidate_config)
        ]
    else:
        candidates = build_hard_study_audit_candidates(
            trials_csv=args.trials_csv,
            trial_numbers=trial_numbers,
            firm_bounded_config=args.firm_bounded_config,
        )

    summary = run_gate10_audit_compare(
        candidates=candidates,
        replay_id=replay_id,
        output_root=output_root,
        soft_config=args.soft_config,
        week_labels=_parse_weeks(args.weeks),
        meta_fallback=args.meta_fallback,
    )
    summary_path = output_root / f"p4_opt4_audit_{replay_id}.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("P4-OPT-4 監査結果を出力", path=str(summary_path), status=summary["status"])
    print(json.dumps(summary, ensure_ascii=False, indent=2))  # noqa: T201
    if summary["status"] != "PASS":
        return 1
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="P4 gate10 連動選定 (OPT-2) / 横並び監査 (OPT-4)")
    sub = parser.add_subparsers(dest="command", required=True)

    select = sub.add_parser("select", help="P4-OPT-2: OOF top-K → gate10 PASS のみ best 選定")
    select.add_argument("--trials-csv", type=Path, default=DEFAULT_HARD_TRIALS)
    select.add_argument("--top-k", type=int, default=5, help="OOF score 上位 K 件")
    select.add_argument("--replay-id", default=datetime.now(tz=UTC).strftime("%Y%m%d"))
    select.add_argument("--weeks", default=",".join(MID4_WEEKS))
    select.add_argument("--soft-config", type=Path, default=DEFAULT_FIRM_BOUNDED_CONFIG)
    select.add_argument("--meta-fallback", type=Path, default=DEFAULT_META_FALLBACK)
    select.add_argument("--output-root", type=Path, default=None)
    select.set_defaults(func=_cmd_select)

    audit = sub.add_parser("audit", help="P4-OPT-4: 指定 trial / TOML の横並び replay 監査")
    audit.add_argument("--trials-csv", type=Path, default=DEFAULT_HARD_TRIALS)
    audit.add_argument("--trials", default="1,36", help="監査対象 trial 番号 (カンマ区切り)")
    audit.add_argument("--firm-bounded-config", type=Path, default=DEFAULT_FIRM_BOUNDED_CONFIG)
    audit.add_argument(
        "--candidate-config",
        type=Path,
        action="append",
        default=None,
        help="trial CSV の代わりに TOML を直接指定 (複数可)",
    )
    audit.add_argument("--replay-id", default=datetime.now(tz=UTC).strftime("%Y%m%d"))
    audit.add_argument("--weeks", default=",".join(MID4_WEEKS))
    audit.add_argument("--soft-config", type=Path, default=DEFAULT_FIRM_BOUNDED_CONFIG)
    audit.add_argument("--meta-fallback", type=Path, default=DEFAULT_META_FALLBACK)
    audit.add_argument("--output-root", type=Path, default=None)
    audit.set_defaults(func=_cmd_audit)

    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    raise SystemExit(args.func(args))


if __name__ == "__main__":
    main()
