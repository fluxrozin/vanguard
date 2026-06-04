"""PRO 予測メモリキャッシュキーのテスト."""

from __future__ import annotations

from vanguard.services.prediction_service import _prediction_cache_key


def test_prediction_cache_key_is_user_scoped_pro() -> None:
    """キャッシュキーが user_id + race_id で決まること."""
    key = _prediction_cache_key(user_id="user-1", race_id="202605290101")
    assert key == "user-1:pro:202605290101"
