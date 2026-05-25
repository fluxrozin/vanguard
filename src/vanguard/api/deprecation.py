"""single_race_opt 廃止予告 Deprecation ヘッダ (P17 Stage 1)."""

from __future__ import annotations

from fastapi import Response

SINGLE_RACE_SUNSET = "Sat, 31 Dec 2026 23:59:59 GMT"
SINGLE_RACE_DEPRECATION_LINK = '</docs/spec/webui-guide.md>; rel="deprecation"'


def attach_single_race_deprecation(response: Response) -> None:
    """single_race_opt 系 API レスポンスに Deprecation ヘッダを付与する."""
    response.headers["Deprecation"] = "true"
    response.headers["Sunset"] = SINGLE_RACE_SUNSET
    response.headers["Link"] = SINGLE_RACE_DEPRECATION_LINK
