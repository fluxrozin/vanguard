"""_SQL_PREVIOUS_RACES の契約(タイブレーク・主要列)の軽量検証."""

from vanguard.analysis import data_loader as dl


def test_previous_races_sql_row_number_has_race_id_tiebreak() -> None:
    """同一 race_date の並びを race_id で決める."""
    sql = dl._SQL_PREVIOUS_RACES
    assert "ORDER BY vhp.race_date DESC, vhp.race_id DESC" in sql.replace("\n", " ")


def test_previous_races_sql_selects_view_scalar_aliases() -> None:
    """v_horse_previous_races の主要スカラーを prev_* として取得する."""
    sql = dl._SQL_PREVIOUS_RACES
    assert "vhp.weather_cd AS prev_weather_cd" in sql.replace("\n", " ")
    assert "vhp.jockey_cd AS prev_jockey_cd" in sql.replace("\n", " ")
    assert "vhp.weight_diff_signed_kg AS prev_weight_diff_signed_kg" in sql.replace("\n", " ")
    assert "vhp.exception_cd AS prev_exception_cd" in sql.replace("\n", " ")


def test_previous_races_sql_selects_jsonb_and_discourse_aliases() -> None:
    """JSONB・談話・構造化コメント列を prev_* として取得する."""
    sql = dl._SQL_PREVIOUS_RACES
    flat = sql.replace("\n", " ")
    assert "vhp.odds_anomaly AS prev_odds_anomaly" in flat
    assert "vhp.kb_discourse_evaluation AS prev_kb_discourse_evaluation" in flat
    assert "vhp.kb_stable_comment_features AS prev_kb_stable_comment_features" in flat
    assert "vhp.kb_training_analysis_features AS prev_kb_training_analysis_features" in flat


def test_previous_races_single_sql_uses_strictly_before_target_date() -> None:
    """リアルタイム前走 SQL は対象日より前の走りのみ取得する (batch 同等)."""
    from vanguard.repositories.race_repository import _SQL_PREVIOUS_RACES_SINGLE

    flat = _SQL_PREVIOUS_RACES_SINGLE.replace("\n", " ")
    assert "vhp.race_date < %s::date" in flat
    assert "vhp.race_date >= %s::date" in flat
    assert "%s::date AS target_race_date" in flat
    assert "ORDER BY vhp.race_date DESC, vhp.race_id DESC" in flat
    assert "prev_rank <= 5" in flat
