"""race_service の馬体重増減整形."""

from vanguard.services.race_service import _format_weight_diff


def test_format_weight_diff_positive_with_sign_column() -> None:
    assert _format_weight_diff(4, "+") == "+4"
    assert _format_weight_diff(4, "-") == "-4"


def test_format_weight_diff_negative_value_avoids_double_minus() -> None:
    """DB が負整数かつ sign も '-' のとき、--4 にならないこと."""
    assert _format_weight_diff(-4, "-") == "-4"
    assert _format_weight_diff(-4, "+") == "-4"


def test_format_weight_diff_none_or_zero() -> None:
    assert _format_weight_diff(None, "-") == "0"
    assert _format_weight_diff(0, "-") == "0"
