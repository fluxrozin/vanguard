"""data_loader が merge するクエリ結果の列名集合 (手動同期正本).

`race_entry_stats` の**物理カラム**は数百あるが、学習 DataFrame に載るのは SQL で
SELECT された列に限られる。本モジュールは **最終 SELECT の列名**を `data_loader.py`
内の `_SQL_ENTRY_STATS` / `_SQL_EXPANDED_STATS` と突き合わせて維持する。

同期手順: `data_loader.py` の該当 SQL の最外側 SELECT を変更したら、ここを同時更新する。
"""

# _SQL_ENTRY_STATS の最終 SELECT (race_id, horse_cd 以降の派生列)
ENTRY_STATS_LOADER_OUTPUT_COLUMNS: tuple[str, ...] = (
    "race_id",
    "horse_cd",
    "horse_total_starts",
    "horse_total_wins",
    "horse_win_rate",
    "horse_show_rate",
    "horse_race_count",
    "horse_running_style_front",
    "horse_running_style_stalker",
    "horse_running_style_closer",
    "horse_running_style_finisher",
    "horse_front_runner_prob",
    "jockey_career_starts",
    "jockey_career_wins",
    "jockey_career_win_rate",
    "jockey_year_starts",
    "jockey_year_wins",
    "jockey_year_win_rate",
    "trainer_career_starts",
    "trainer_career_wins",
    "trainer_career_win_rate",
    "horse_course_starts",
    "horse_course_show_rate",
    "jockey_course_starts",
    "jockey_course_win_rate",
)

# _SQL_EXPANDED_STATS の最終 SELECT (helpers 経由)
EXPANDED_STATS_LOADER_OUTPUT_COLUMNS: tuple[str, ...] = (
    "race_id",
    "horse_cd",
    "horse_total_prize",
    "horse_condition_show_rate",
    "horse_condition_starts",
    "horse_distance_show_rate",
    "horse_distance_starts",
    "horse_turn_show_rate",
    "horse_turn_starts",
    "horse_distance_win_rate",
)

# load_prev_k_position_pilot の merge 後に DataFrame に残る列 (target_race_date は merge 後に drop)
PREV_K_POSITION_PILOT_COLUMNS: tuple[str, ...] = (
    "prev1_position",
    "prev2_position",
    "prev3_position",
    "prev4_position",
    "prev5_position",
    "prev_runs_available_5",
)
