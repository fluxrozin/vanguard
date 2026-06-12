"""realtime 補完デフォルトとバッチ SQL COALESCE 既定の対照表 (DL-m4).

Stage1 リアルタイム推論は列欠損時に ``REALTIME_SUPPLEMENT_DEFAULTS`` で補完する。
バッチ学習は ``data_loader`` / ``fetch_entry_stats_single`` の SQL が
``COALESCE(..., 0)`` 等で欠損を埋める。両者の対応を本モジュールで固定する。
"""

from __future__ import annotations

from typing import Final

# realtime ``_supplement_missing_columns`` が列欠損時に埋める値
REALTIME_SUPPLEMENT_DEFAULTS: Final[dict[str, float | int | str]] = {
    "horse_win_rate": 0.0,
    "horse_show_rate": 0.0,
    "horse_total_starts": 0,
    "horse_front_runner_prob": 0.0,
    "horse_course_show_rate": 0.0,
    "horse_course_starts": 0,
    "horse_race_count": 1,
    "horse_condition_show_rate": 0.0,
    "horse_condition_starts": 0,
    "horse_distance_show_rate": 0.0,
    "horse_distance_starts": 0,
    "horse_distance_win_rate": 0.0,
    "horse_turn_show_rate": 0.0,
    "horse_turn_starts": 0,
    "jockey_career_win_rate": 0.0,
    "jockey_career_starts": 0,
    "jockey_year_win_rate": 0.0,
    "jockey_year_starts": 0,
    "jockey_course_win_rate": 0.0,
    "jockey_course_starts": 0,
    "trainer_career_win_rate": 0.0,
    "trainer_career_starts": 0,
    "grade_cd": "",
    "track_condition_cd": "0",
    "horse_sex_cd": "0",
    "course_cd": "00",
    "track_cd": "00",
}

# バッチ SQL (data_loader 行 135-150 / race_repository fetch_entry_stats_single) の COALESCE 既定
BATCH_SQL_COALESCE_DEFAULTS: Final[dict[str, float | int | str]] = {
    "horse_win_rate": 0.0,
    "horse_show_rate": 0.0,
    "horse_total_starts": 0,
    "horse_front_runner_prob": 0.0,
    "horse_course_show_rate": 0.0,
    "horse_course_starts": 0,
    "horse_race_count": 0,
    "horse_condition_show_rate": 0.0,
    "horse_condition_starts": 0,
    "horse_distance_show_rate": 0.0,
    "horse_distance_starts": 0,
    "horse_distance_win_rate": 0.0,
    "horse_turn_show_rate": 0.0,
    "horse_turn_starts": 0,
    "jockey_career_win_rate": 0.0,
    "jockey_career_starts": 0,
    "jockey_year_win_rate": 0.0,
    "jockey_year_starts": 0,
    "jockey_course_win_rate": 0.0,
    "jockey_course_starts": 0,
    "trainer_career_win_rate": 0.0,
    "trainer_career_starts": 0,
    "grade_cd": "",
    "track_condition_cd": "0",
    "horse_sex_cd": "0",
    "course_cd": "00",
    "track_cd": "00",
}

# 意図的な realtime ≠ batch。変更時は理由コメントとテストを同時更新すること。
REALTIME_BATCH_KNOWN_DIVERGENCES: Final[dict[str, tuple[object, object, str]]] = {
    "horse_race_count": (
        1,
        0,
        "realtime は horse_front_runner_prob 計算時の 0 除算回避のため 1 を用いる。"
        "バッチ SQL は COALESCE(res.horse_race_count, 0)。",
    ),
}


def collect_unexpected_realtime_batch_mismatches() -> list[str]:
    """共有列で既知 divergences 以外のズレを列挙する."""
    shared = set(REALTIME_SUPPLEMENT_DEFAULTS) & set(BATCH_SQL_COALESCE_DEFAULTS)
    mismatches: list[str] = []
    for col in sorted(shared):
        rt = REALTIME_SUPPLEMENT_DEFAULTS[col]
        batch = BATCH_SQL_COALESCE_DEFAULTS[col]
        if rt == batch:
            continue
        if col in REALTIME_BATCH_KNOWN_DIVERGENCES:
            known_rt, known_batch, _reason = REALTIME_BATCH_KNOWN_DIVERGENCES[col]
            if rt == known_rt and batch == known_batch:
                continue
        mismatches.append(f"{col}: realtime={rt!r} batch={batch!r}")
    return mismatches


def assert_realtime_batch_defaults_in_sync() -> None:
    """共有列のデフォルトが対照表どおりであることを検証する."""
    mismatches = collect_unexpected_realtime_batch_mismatches()
    if mismatches:
        preview = "; ".join(mismatches[:10])
        more = f" …他 {len(mismatches) - 10} 件" if len(mismatches) > 10 else ""
        msg = f"realtime/batch デフォルトの未知のズレ: {preview}{more}"
        raise ValueError(msg)
