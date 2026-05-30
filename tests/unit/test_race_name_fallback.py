"""レース名フォールバック規則のテスト."""

from vanguard.services.race_service import _build_race_name


def test_race_name_keeps_raw_when_length_is_16_or_less() -> None:
    """race_name が16文字以下ならそのまま採用すること."""
    name = _build_race_name(
        "abcdefghijklmnop",
        11,
        race_name_short_10="short_name",
        race_name_netkeiba="netkeiba_name",
    )
    assert name == "abcdefghijklmnop"


def test_race_name_falls_back_to_short_when_length_exceeds_16() -> None:
    """race_name が17文字以上なら race_name_short_10 を採用すること."""
    name = _build_race_name(
        "abcdefghijklmnopq",
        11,
        race_name_short_10="short_name",
        race_name_netkeiba="netkeiba_name",
    )
    assert name == "short_name"


def test_race_name_falls_back_to_netkeiba_when_short_is_missing() -> None:
    """race_name が長く short が空のとき race_name_netkeiba を採用すること."""
    name = _build_race_name(
        "abcdefghijklmnopq",
        11,
        race_name_short_10=None,
        race_name_netkeiba="netkeiba_name",
    )
    assert name == "netkeiba_name"


def test_race_name_uses_netkeiba_when_raw_and_short_are_missing() -> None:
    """race_name と short が空のとき race_name_netkeiba を採用すること."""
    name = _build_race_name(
        "",
        11,
        race_name_short_10=None,
        race_name_netkeiba="netkeiba_name",
    )
    assert name == "netkeiba_name"


def test_race_name_normalizes_fullwidth_alnum_to_halfwidth() -> None:
    """レース名の全角英数が半角へ正規化されること."""
    fullwidth_name = "\uff27\uff11\u3000\uff34\uff25\uff33\uff34\uff11\uff12"
    name = _build_race_name(
        fullwidth_name,
        11,
        race_name_short_10=None,
        race_name_netkeiba=None,
    )
    assert name == "G1 TEST12"


def test_race_name_uses_bracket_for_japan_derby() -> None:
    """race_name_bracket が日本ダービーのとき本題より bracket を採用すること."""
    name = _build_race_name(
        "東京優駿",
        11,
        race_name_short_10="東京優駿",
        race_name_netkeiba="日本ダービー",
        race_name_bracket="日本ダービー",
    )
    assert name == "日本ダービー"


def test_race_name_uses_bracket_for_oaks() -> None:
    """race_name_bracket がオークスのとき本題より bracket を採用すること."""
    name = _build_race_name(
        "優駿牝馬",
        11,
        race_name_short_10="優駿牝馬",
        race_name_netkeiba="オークス",
        race_name_bracket="オークス",
    )
    assert name == "オークス"


def test_race_name_ignores_unlisted_bracket() -> None:
    """許可リスト外の race_name_bracket は採用しないこと."""
    name = _build_race_name(
        "有馬記念",
        11,
        race_name_short_10="有馬記念",
        race_name_netkeiba="有馬記念",
        race_name_bracket="グランプリ",
    )
    assert name == "有馬記念"
