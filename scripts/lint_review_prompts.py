"""レビュープロンプト正本内の path / シンボル参照がリポジトリに存在するか検証する."""

from __future__ import annotations

import re
from pathlib import Path

import structlog

logger = structlog.get_logger()

REPO_ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILE = REPO_ROOT / "docs/prompts/vanguard_comprehensive_review_prompts.md"

BACKTICK_PATH_RE = re.compile(
    r"`([^`\n]+?\.(?:py|md|mdc|toml|json|yml|yaml|csv))`"
)
PERF_ID_RE = re.compile(r"PERF-(\d+)")
REQUIRED3_IDS: dict[str, tuple[str, ...]] = {
    "PRED": ("PRED-A", "PRED-B", "PRED-C"),
    "LEAK": ("LEAK-1", "LEAK-2", "LEAK-7"),
    "STRAT": ("STRAT-D", "STRAT-H", "STRAT-I"),
    "PERF": ("PERF-1", "PERF-4", "PERF-13"),
    "OPS-SAFE": ("OPS-SAFE-2", "OPS-SAFE-6", "OPS-SAFE-7"),
    "IDEMP": ("IDEMP-1", "IDEMP-2", "IDEMP-5"),
}
SECTION4_TO_10: tuple[tuple[str, str], ...] = (
    ("§4.10", "§10.5"),
    ("§4.5", "§10.6"),
    ("§4.6", "§10.7"),
    ("§4.7", "§10.8"),
    ("§4.4", "§10.9"),
    ("§4.12", "§10.9"),
    ("§4.11", "§10.10"),
)

CRITICAL_BASENAMES: tuple[str, ...] = (
    "layer1_pure_guard.py",
    "live_portfolio_gates.py",
    "auto_halt.py",
    "circuit_breaker_runtime.py",
    "circuit_breaker_state_service.py",
    "circuit_breaker_state.py",
    "portfolio_mutation_service.py",
    "prediction_service.py",
    "decision_scorer.py",
    "pro_mode_stats_filter.py",
    "settlement_refund.py",
    "ruin_probability.py",
    "inference_engine.py",
    "features.py",
    "build_meta_dataset.py",
    "build_training_dataset.py",
    "data_loader.py",
    "oof_odds_contract.py",
    "ev_strategy.py",
    "milp_selector.py",
    "main.py",
)

SKIP_PREFIXES = (
    "artifacts/",
    "configs/backtest/generated_",
)


def _is_skippable_reference(raw: str) -> bool:
    if any(ch in raw for ch in ("*", "[", "]", "?")):
        return True
    if raw.endswith("/**/*.mdc") or raw.endswith("/*.mdc"):
        return True
    if "YYYYMMDD" in raw or "[topic]" in raw:
        return True
    return any(raw.startswith(p) for p in SKIP_PREFIXES)


def _candidate_paths(raw: str) -> list[Path]:
    cleaned = raw.strip().strip("*")
    if not cleaned or _is_skippable_reference(cleaned):
        return []

    candidates: list[Path] = []
    if cleaned.startswith("docs/") or cleaned.startswith(".cursor/"):
        candidates.append(REPO_ROOT / cleaned)
    elif "/" in cleaned:
        candidates.append(REPO_ROOT / cleaned)
        candidates.append(REPO_ROOT / "src" / "vanguard" / cleaned)
    else:
        matches = list(REPO_ROOT.glob(f"**/{cleaned}"))
        candidates.extend(matches[:5])
    return candidates


def _resolve_exists(raw: str) -> bool:
    return any(candidate.is_file() for candidate in _candidate_paths(raw))


def _glob_basename_exists(basename: str) -> bool:
    return any(REPO_ROOT.glob(f"**/{basename}"))


BROKEN_BOLD_RE = re.compile(r"[\w\u3040-\u9fff)]\\\*\*")


def _check_broken_bold(text: str) -> list[str]:
    if BROKEN_BOLD_RE.search(text):
        return ["Markdown bold escape leak: check section 3.4.0"]
    return []


def _check_perf_range(text: str) -> list[str]:
    perf_ids = [int(m.group(1)) for m in PERF_ID_RE.finditer(text)]
    if not perf_ids:
        return ["PERF 項目が見つからない"]
    max_perf = max(perf_ids)
    h_match = re.search(r"PERF-1〜(\d+)", text)
    if h_match is None:
        return ["§3.9 H に `PERF-1〜N` の記載がない"]
    declared_max = int(h_match.group(1))
    if declared_max != max_perf:
        return [f"PERF 範囲不一致: §3.9 H は PERF-1〜{declared_max}、表の最大は PERF-{max_perf}"]
    return []


def _check_required3_markers(text: str) -> list[str]:
    errors: list[str] = []
    for _group, ids in REQUIRED3_IDS.items():
        for item_id in ids:
            pattern = rf"\| {re.escape(item_id)} .*\| ✅"
            if not re.search(pattern, text):
                errors.append(f"必須3 未マーク: {item_id} に ✅ がない")
    return errors


def _check_section4_10_mapping(text: str) -> list[str]:
    errors: list[str] = []
    for sec4, sec10 in SECTION4_TO_10:
        if sec4 not in text or sec10 not in text:
            errors.append(f"§4↔§10 対応欠落: {sec4} / {sec10}")
    return errors


def lint_prompt_file(prompt_path: Path = PROMPT_FILE) -> list[str]:
    if not prompt_path.is_file():
        return [f"プロンプト正本が見つからない: {prompt_path}"]

    text = prompt_path.read_text(encoding="utf-8")
    errors: list[str] = []
    seen: set[str] = set()

    errors.extend(_check_broken_bold(text))
    errors.extend(_check_perf_range(text))
    errors.extend(_check_required3_markers(text))
    errors.extend(_check_section4_10_mapping(text))

    for match in BACKTICK_PATH_RE.finditer(text):
        raw = match.group(1)
        if raw in seen:
            continue
        seen.add(raw)
        if _is_skippable_reference(raw):
            continue
        if "/" not in raw and not raw.endswith(".py"):
            continue
        if not _resolve_exists(raw):
            errors.append(f"未解決 path 参照: `{raw}`")

    for basename in CRITICAL_BASENAMES:
        if not _glob_basename_exists(basename):
            errors.append(f"未解決 critical basename: `{basename}`")

    return errors


def main() -> int:
    errors = lint_prompt_file()
    if errors:
        logger.error("review:lint-prompt FAIL", count=len(errors), errors=errors)
        return 1
    logger.info("review:lint-prompt OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
