"""週次運用状況の API エンドポイント (閲覧専用)."""

import json
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user

router = APIRouter(prefix="/monitoring", tags=["monitoring"])

_MVP_WEEKLY_BASE = Path("artifacts/monitoring/mvp_weekly")


def _load_json(path: Path) -> dict[str, Any]:
    """JSON ファイルを読み込む。ファイルが存在しない場合は 404 を返す."""
    if not path.exists():
        raise HTTPException(status_code=404, detail="週次運用データが見つからない")
    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        raise HTTPException(status_code=500, detail=f"週次運用データの読み込みに失敗した: {e!s}") from e


def _as_record(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return {str(k): v for k, v in value.items()}
    return {}


def _to_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return default
    return default


def _to_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(float(value))
        except ValueError:
            return default
    return default


@router.get("/weekly/progress")
def get_weekly_progress(_user: Annotated[UserContext, Depends(get_current_user)]) -> dict[str, Any]:
    """週次運用の進捗(progress.json)の要約を返す.

    CG1 累積件数、直近推奨アクション、ガードレール状態、券種別指標
    (latest_metrics_by_bet_type) を返す。
    entries は省略し、直近の週次サマリは /weekly/latest で取得すること。
    """
    progress_path = _MVP_WEEKLY_BASE / "progress.json"
    data = _load_json(progress_path)

    # 要約のみ返す(entries は大きいため省略)
    summary: dict[str, Any] = {
        "generated_at": data.get("generated_at"),
        "cg1_target_n_bets": data.get("cg1_target_n_bets"),
        "cg1_cumulative_n_bets": data.get("cg1_cumulative_n_bets"),
        "cg1_progress_rate": data.get("cg1_progress_rate"),
        "latest_no_bet_rate": data.get("latest_no_bet_rate"),
        "latest_no_bet_reason_top": data.get("latest_no_bet_reason_top"),
        "latest_consecutive_no_bet_races": data.get("latest_consecutive_no_bet_races"),
        "latest_guardrail_triggered": data.get("latest_guardrail_triggered"),
        "latest_guardrail_reasons": data.get("latest_guardrail_reasons"),
        "latest_rollback_status": data.get("latest_rollback_status"),
        "latest_rollback_reason": data.get("latest_rollback_reason"),
        "rolling_stability": data.get("rolling_stability"),
        "latest_metrics_by_bet_type": data.get("latest_metrics_by_bet_type"),
    }
    return summary


@router.get("/weekly/recent-actions")
def get_weekly_recent_actions(_user: Annotated[UserContext, Depends(get_current_user)]) -> dict[str, Any]:
    """週次の推奨アクション推移(直近5週)を返す."""
    progress_path = _MVP_WEEKLY_BASE / "progress.json"
    progress = _load_json(progress_path)
    entries_raw = progress.get("entries", [])
    if not isinstance(entries_raw, list):
        entries_raw = []

    recent_entries = entries_raw[-5:]
    rows: list[dict[str, Any]] = []
    for entry_raw in recent_entries:
        entry = _as_record(entry_raw)
        recommendation = _as_record(entry.get("operation_recommendation"))
        action = recommendation.get("action")
        reason = recommendation.get("reason")
        recommended_bet_size_scale = recommendation.get("recommended_bet_size_scale")
        rows.append(
            {
                "week_label": entry.get("week_label"),
                "action": action if isinstance(action, str) else str(entry.get("rollback_status", "")),
                "reason": reason if isinstance(reason, str) else str(entry.get("rollback_reason", "")),
                "recommended_bet_size_scale": recommended_bet_size_scale,
                "guardrail_triggered": bool(entry.get("guardrail_triggered", False)),
                "guardrail_reasons": entry.get("guardrail_reasons"),
            }
        )

    return {"generated_at": progress.get("generated_at"), "rows": rows}


@router.get("/weekly/rolling-history")
def get_weekly_rolling_history(_user: Annotated[UserContext, Depends(get_current_user)]) -> dict[str, Any]:
    """ローリング安定性のカード値と過去8週系列を返す."""
    progress_path = _MVP_WEEKLY_BASE / "progress.json"
    progress = _load_json(progress_path)
    entries_raw = progress.get("entries", [])
    if not isinstance(entries_raw, list):
        entries_raw = []

    entries = [_as_record(e) for e in entries_raw]
    recent8 = entries[-8:]
    prev8 = entries[-9:-1] if len(entries) >= 2 else []

    def _mean_roi(items: list[dict[str, Any]]) -> float | None:
        if not items:
            return None
        values = [_to_float(item.get("roi_proxy_corrected", 0.0)) for item in items]
        return sum(values) / len(values)

    def _sharpe(items: list[dict[str, Any]]) -> float | None:
        if len(items) < 2:
            return None
        values = [_to_float(item.get("roi_proxy_corrected", 0.0)) for item in items]
        mean = sum(values) / len(values)
        variance = sum((value - mean) ** 2 for value in values) / len(values)
        std = variance**0.5
        if std <= 0.0:
            return 0.0
        return mean / std

    latest_mean_roi = _mean_roi(recent8)
    previous_mean_roi = _mean_roi(prev8)
    latest_sharpe = _sharpe(recent8)
    previous_sharpe = _sharpe(prev8)
    latest_week_roi = _to_float(recent8[-1].get("roi_proxy_corrected", 0.0)) if recent8 else None
    previous_week_roi = _to_float(recent8[-2].get("roi_proxy_corrected", 0.0)) if len(recent8) >= 2 else None

    rows = [
        {
            "week_label": entry.get("week_label"),
            "n_bets": _to_int(entry.get("n_bets", 0)),
            "roi_proxy_corrected": _to_float(entry.get("roi_proxy_corrected", 0.0)),
            "max_drawdown": _to_float(entry.get("max_drawdown", 0.0)),
        }
        for entry in recent8
    ]

    return {
        "generated_at": progress.get("generated_at"),
        "cards": {
            "rolling_8w_sharpe": latest_sharpe,
            "rolling_8w_sharpe_diff_prev": (latest_sharpe - previous_sharpe)
            if latest_sharpe is not None and previous_sharpe is not None
            else None,
            "rolling_8w_mean_roi": latest_mean_roi,
            "rolling_8w_mean_roi_diff_prev": (latest_mean_roi - previous_mean_roi)
            if latest_mean_roi is not None and previous_mean_roi is not None
            else None,
            "latest_week_roi": latest_week_roi,
            "latest_week_roi_diff_prev": (latest_week_roi - previous_week_roi)
            if latest_week_roi is not None and previous_week_roi is not None
            else None,
        },
        "rows": rows,
    }


@router.get("/performance")
def get_performance_dashboard(_user: Annotated[UserContext, Depends(get_current_user)]) -> dict[str, Any]:
    """性能ダッシュボード用の集約 JSON を返す.

    データ源: artifacts/monitoring/performance_dashboard.json
    (`uv run task analysis:build-performance-dashboard` で生成)
    """
    dashboard_path = _MVP_WEEKLY_BASE.parent / "performance_dashboard.json"
    return _load_json(dashboard_path)


@router.get("/weekly/latest")
def get_weekly_latest(_user: Annotated[UserContext, Depends(get_current_user)]) -> dict[str, Any]:
    """最新週の週次サマリ({week_label}.json)を返す.

    progress.json の entries から最新の week_label を特定し、
    対応する {week_label}.json を読み込む. 該当ファイルが無い場合は progress の
    最新エントリ情報のみ返す.
    """
    progress_path = _MVP_WEEKLY_BASE / "progress.json"
    progress = _load_json(progress_path)

    entries = progress.get("entries", [])
    if not entries:
        return {
            "week_label": None,
            "message": "週次データがまだ記録されていない",
            "progress_summary": {
                "generated_at": progress.get("generated_at"),
                "cg1_cumulative_n_bets": progress.get("cg1_cumulative_n_bets"),
            },
        }

    latest_entry = entries[-1]
    week_label = latest_entry.get("week_label")
    if not week_label:
        return {
            "week_label": None,
            "progress_latest_entry": latest_entry,
        }

    week_path = _MVP_WEEKLY_BASE / f"{week_label}.json"
    if week_path.exists():
        return _load_json(week_path)

    # ファイルが無い場合は progress の最新エントリを返す
    return {
        "week_label": week_label,
        "source": "progress_entries",
        "entry": latest_entry,
        "message": f"{week_label}.json が存在しないため progress のエントリを返す",
    }
