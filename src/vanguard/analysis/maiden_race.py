"""新馬戦の判定と race_type_skip による明示除外.

方針: 新馬戦は実績ベース特徴量が構造的に欠落するため、本体ポートフォリオの購入対象外とする。
判定は JV ``eligibility_cd=701`` を正とし、レース名・条件行の「新馬」表記をフォールバックとする。
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    import pandas as pd

    from vanguard.analysis.portfolio_simulator import PortfolioParams

logger = structlog.get_logger()

MAIDEN_ELIGIBILITY_CODE = "701"

_maiden_flag_cache: dict[str, bool] = {}


def normalize_eligibility_codes(raw: object) -> list[str]:
    """eligibility_codes を正規化した 3 桁コード列を返す."""
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(item).strip() for item in raw if str(item).strip()]
    return []


def is_maiden_race(
    *,
    eligibility_codes: list[str] | None = None,
    condition_line: str = "",
    race_name: str = "",
    eligibility_name: str | None = None,
) -> bool:
    """新馬戦かどうかを判定する."""
    for code in normalize_eligibility_codes(eligibility_codes):
        if code == MAIDEN_ELIGIBILITY_CODE:
            return True
    if eligibility_name and "新馬" in eligibility_name:
        return True
    if condition_line:
        tokens = condition_line.split()
        if "新馬" in tokens:
            return True
    return bool(race_name and "新馬" in race_name)


def is_maiden_race_from_df(race_df: pd.DataFrame) -> bool:
    """単一レース DataFrame から新馬戦か判定する (列がある場合のみ)."""
    if race_df.empty:
        return False
    row = race_df.iloc[0]
    eligibility_codes: list[str] | None = None
    if "eligibility_codes" in race_df.columns:
        raw = row.get("eligibility_codes")
        eligibility_codes = normalize_eligibility_codes(raw)
    race_name = str(row.get("race_name", "") or "")
    condition_line = str(row.get("condition_line", "") or "")
    eligibility_name = row.get("eligibility_name")
    eligibility_name_str = str(eligibility_name) if eligibility_name is not None else None
    return is_maiden_race(
        eligibility_codes=eligibility_codes,
        condition_line=condition_line,
        race_name=race_name,
        eligibility_name=eligibility_name_str,
    )


def resolve_is_maiden_race(
    *,
    race_id: str,
    eligibility_codes: list[str] | None = None,
    condition_line: str = "",
    race_name: str = "",
    eligibility_name: str | None = None,
    race_df: pd.DataFrame | None = None,
) -> bool:
    """明示メタ → DataFrame 列 → キャッシュ → DB の順で新馬戦を解決する."""
    if is_maiden_race(
        eligibility_codes=eligibility_codes,
        condition_line=condition_line,
        race_name=race_name,
        eligibility_name=eligibility_name,
    ):
        return True
    if race_df is not None and is_maiden_race_from_df(race_df):
        return True
    cached = _maiden_flag_cache.get(race_id)
    if cached is not None:
        return cached
    return _lookup_maiden_flag_from_db(race_id)


def prefetch_maiden_flags_for_race_ids(race_ids: Sequence[str]) -> None:
    """simulate_window 向けに race_id 単位の新馬フラグを DB から一括取得する."""
    missing = [str(race_id) for race_id in race_ids if str(race_id) not in _maiden_flag_cache]
    if not missing:
        return
    try:
        from vanguard.repositories.race_repository import fetch_race_maiden_meta_batch

        rows = fetch_race_maiden_meta_batch(missing)
    except Exception as exc:
        logger.warning("新馬フラグの一括取得に失敗", error=str(exc), n_race_ids=len(missing))
        for race_id in missing:
            _maiden_flag_cache.setdefault(race_id, False)
        return

    seen: set[str] = set()
    for row in rows:
        race_id = str(row["race_id"])
        seen.add(race_id)
        _maiden_flag_cache[race_id] = is_maiden_race(
            eligibility_codes=row.get("eligibility_codes"),
            race_name=str(row.get("race_name") or ""),
            eligibility_name=row.get("eligibility_name"),
        )
    for race_id in missing:
        if race_id not in seen:
            _maiden_flag_cache[race_id] = False


def clear_maiden_flag_cache() -> None:
    """テスト用: 新馬フラグキャッシュをクリアする."""
    _maiden_flag_cache.clear()


def is_race_id_maiden_cached(race_id: str) -> bool:
    """prefetch 済みキャッシュから新馬フラグを返す (未 prefetch は False)."""
    return bool(_maiden_flag_cache.get(race_id, False))


def _lookup_maiden_flag_from_db(race_id: str) -> bool:
    try:
        from vanguard.repositories.race_repository import fetch_race_info

        info = fetch_race_info(race_id)
    except Exception as exc:
        logger.warning("新馬判定の DB 参照に失敗", race_id=race_id, error=str(exc))
        _maiden_flag_cache[race_id] = False
        return False
    if info is None:
        _maiden_flag_cache[race_id] = False
        return False
    result = is_maiden_race(
        eligibility_codes=info.get("eligibility_codes"),
        race_name=str(info.get("race_name") or ""),
        eligibility_name=info.get("eligibility_name"),
    )
    _maiden_flag_cache[race_id] = result
    return result


def _drop_feature_missing_skip_for_maiden(reasons: list[str]) -> None:
    """新馬戦は構造欠損ではなく種別除外。欠損率ゲート理由は保存表示から外す."""
    while "skip_if_feature_missing_rate_gt" in reasons:
        reasons.remove("skip_if_feature_missing_rate_gt")


def append_race_exclusion_reasons(
    reasons: list[str],
    *,
    params: PortfolioParams,
    race_id: str = "",
    race_type_label: str | None = None,
    eligibility_codes: list[str] | None = None,
    condition_line: str = "",
    race_name: str = "",
    eligibility_name: str | None = None,
    race_df: pd.DataFrame | None = None,
) -> None:
    """race_type_skip (障害・地方・新馬) を reasons に追加する."""
    maiden_skip = (
        params.skip_maiden_races_enabled
        and bool(race_id)
        and resolve_is_maiden_race(
            race_id=race_id,
            eligibility_codes=eligibility_codes,
            condition_line=condition_line,
            race_name=race_name,
            eligibility_name=eligibility_name,
            race_df=race_df,
        )
    )
    if (
        params.race_type_filter_enabled
        and race_type_label
        and race_type_label in params.race_type_skip_set
        and "race_type_skip" not in reasons
    ):
        reasons.append("race_type_skip")
    if maiden_skip and "race_type_skip" not in reasons:
        reasons.append("race_type_skip")
    if maiden_skip:
        _drop_feature_missing_skip_for_maiden(reasons)
