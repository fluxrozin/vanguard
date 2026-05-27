"""single_race_opt 廃止 (P17 Stage 1 Deprecation → Stage 4 Gone)."""

from typing import NoReturn

from fastapi import HTTPException, Response, status

SINGLE_RACE_SUNSET = "Sat, 31 Dec 2026 23:59:59 GMT"
SINGLE_RACE_DEPRECATION_LINK = '</docs/spec/webui-guide.md>; rel="deprecation"'
SINGLE_RACE_GONE_DETAIL = {
    "code": "SINGLE_RACE_OPT_RETIRED",
    "message": "single_race_opt 系 API は P17 Stage 4 で廃止された。PRO/PLAY 新 UI と session_mode を使用すること。",
    "details": {"replacement": "docs/spec/webui-guide.md §9"},
}


def attach_single_race_deprecation(response: Response) -> None:
    """single_race_opt 系 API レスポンスに Deprecation ヘッダを付与する (Stage 4 以前の互換)."""
    response.headers["Deprecation"] = "true"
    response.headers["Sunset"] = SINGLE_RACE_SUNSET
    response.headers["Link"] = SINGLE_RACE_DEPRECATION_LINK


def raise_single_race_gone() -> NoReturn:
    """旧 single_race_opt 専用 REST エンドポイントへのアクセスを 410 で拒否する."""
    raise HTTPException(status_code=status.HTTP_410_GONE, detail=SINGLE_RACE_GONE_DETAIL)
