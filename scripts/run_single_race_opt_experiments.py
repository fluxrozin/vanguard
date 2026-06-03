"""single_race_opt 向けのモデル/アンサンブル/選抜方式比較を実行する."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import cast

import pandas as pd
import structlog

from vanguard.analysis.metrics_utils import compute_drawdown
from vanguard.analysis.pandas_datetime import as_normalized_timestamp
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.single_race_backtest_settlement import (
    load_payout_supplement_csv,
    try_settle_tickets_with_predictions_csv,
)
from vanguard.analysis.single_race_optimizer import (
    SingleRaceOptimizationResult,
    append_single_race_cover_pass,
    build_single_race_result_from_tickets,
    optimize_single_race_tickets,
    optimize_single_race_tickets_milp,
    resolve_single_race_budget,
    scale_single_race_selected_stakes,
)
from vanguard.analysis.tactic_stake_policy import apply_tactic_stake_policy
from vanguard.models.prediction import BetType, PredictionTicket, ProRaceTactic
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates, _ev_threshold_eri
from vanguard.services.tactic_profile import apply_tactic_profile_to_portfolio_params, get_tactic_profile

logger = structlog.get_logger()

_EV_THRESHOLD_FIELD_NAMES: tuple[str, ...] = (
    "ev_threshold_win",
    "ev_threshold_show",
    "ev_threshold_wide",
    "ev_threshold_frame_quinella",
    "ev_threshold_quinella",
    "ev_threshold_exacta",
    "ev_threshold_trio",
    "ev_threshold_trifecta",
)


def _apply_ev_threshold_shift(params: PortfolioParams, shift: float) -> PortfolioParams:
    """全券種 EV 閾値に同一シフトを加える (一時的な多点可視化用)."""
    if abs(shift) < 1e-12:
        return params
    update = {name: max(0.0, float(getattr(params, name)) + shift) for name in _EV_THRESHOLD_FIELD_NAMES}
    return params.model_copy(update=update)


def apply_multi_ticket_stress_profile(
    params: PortfolioParams,
    *,
    ev_threshold_shift: float = -0.05,
    pair_topk: int = 10,
    kelly_max_bet_per_ticket: int = 350,
    enforce_tactic_gates: bool = True,
) -> PortfolioParams:
    """上限以外のレバーで多点化を一時的に引き出す (本番設定ではない).

    - 候補プール拡大 (pair_topk)
    - 通過候補増 (EV 閾値シフト)
    - 1 点あたり Kelly 上限を下げ予算に載せやすくする
    - 貪欲 + OR + 枚数ボーナス
    - 任意で min_distinct / min_tickets ゲート追い込み
    """
    topk = max(3, int(pair_topk))
    kelly_cap = max(100, int(kelly_max_bet_per_ticket))
    shifted = _apply_ev_threshold_shift(params, ev_threshold_shift)
    gate_min_tickets = 2 if enforce_tactic_gates else 0
    return shifted.model_copy(
        update={
            "single_race_min_total_expected_profit_jpy": 0,
            "single_race_gate_min_ticket_count": gate_min_tickets,
            "single_race_gate_max_concentration_share": 0.95,
            "single_race_max_share_per_bet_type": 0.50,
            "single_race_max_share_per_horse": 0.45,
            "single_race_max_tickets_per_bet_type": 10,
            "single_race_min_expected_return_index": 1.0,
            "single_race_objective_or_hit_weight": 600.0,
            "single_race_objective_ticket_count_weight": 0.50,
            "single_race_objective_profit_sum_weight": 0.25,
            "single_race_objective_concentration_penalty_weight": 0.02,
            "single_race_min_distinct_horses": 3 if enforce_tactic_gates else 1,
            "single_race_max_distinct_horses": 8,
            "kelly_max_bet_per_ticket": kelly_cap,
            "wide_pair_topk": topk,
            "quinella_pair_topk": topk,
            "frame_quinella_pair_topk": topk,
            "trio_topk": topk,
            "trifecta_topk": min(8, topk),
        }
    )


@dataclass(frozen=True)
class RaceResult:
    race_id: str
    ticket_count: int
    objective_score: float
    expected_profit_sum: float
    expected_profit_p10: float
    concentration_share: float
    gate_passed: bool
    # --cover-pass 経路の第1段直後枚数。第1段0枚では第2段(カバー・scaling)を走らせないため None。
    stage1_ticket_count: int | None = None
    expected_profit_median: float | None = None
    gate_reasons: str | None = None
    estimated_or_hit_probability: float | None = None
    # --with-settlement 時: predictions の win/place 払戻のみで決済した値(CSV に無い券種はスキップ)。
    realized_total_stake_jpy: int | None = None
    realized_total_return_jpy: int | None = None
    realized_profit_jpy: int | None = None
    realized_n_hits: int | None = None
    realized_n_tickets: int | None = None
    settlement_skip_reason: str | None = None
    race_date: str | None = None


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="single_race_opt 実験マトリクスを実行する")
    parser.add_argument(
        "--predictions",
        required=True,
        nargs="+",
        help="比較対象の predictions.csv パス(複数可)",
    )
    parser.add_argument(
        "--lgbm-weights",
        default="1.0,0.98,0.95,0.90",
        help="pred_proba と pred_proba_cat のブレンド重み(カンマ区切り)",
    )
    parser.add_argument(
        "--selector-modes",
        default="greedy,milp",
        help="比較する選抜方式(カンマ区切り: greedy,milp)",
    )
    parser.add_argument(
        "--max-races",
        type=int,
        default=0,
        help="評価レース数上限(0 は全件)",
    )
    parser.add_argument(
        "--race-date-lte",
        default=None,
        metavar="YYYY-MM-DD",
        help=(
            "race_date がこの日付以前の行のみ残す(学習・Optuna 窓。例: 2026-01-31 で 2 月以降を除外)。"
            "predictions に race_date 列が必要"
        ),
    )
    parser.add_argument(
        "--race-date-gte",
        default=None,
        metavar="YYYY-MM-DD",
        help=(
            "race_date がこの日付以降の行のみ残す(ホールドアウト窓。例: 2026-02-01)。"
            "両方指定時は gte <= race_date <= lte の交差"
        ),
    )
    parser.add_argument(
        "--portfolio-config-path",
        default="artifacts/portfolio_opt/best_portfolio_config.toml",
        help="PortfolioParams の TOML 設定パス",
    )
    parser.add_argument(
        "--output-json",
        default=None,
        help="集計 JSON の出力先(未指定時は artifacts/backtest 配下へ自動生成)",
    )
    parser.add_argument(
        "--cover-pass",
        action="store_true",
        help=(
            "第1段のあと API と同順でカバー通過→stake scaling を適用する。"
            "portfolio の single_race_cover_pass_enabled が false でも scaling は実行される"
            "(フラグなし経路との差分に scaling が含まれる点に注意)"
        ),
    )
    parser.add_argument(
        "--single-race-cover-pass-enabled",
        default=None,
        choices=("true", "false"),
        help=(
            "単体モードのカバー通過フラグを portfolio TOML に上書きする(UI の cover_pass_enabled に相当)。"
            "未指定時は TOML の single_race_cover_pass_enabled をそのまま使う"
        ),
    )
    parser.add_argument(
        "--with-settlement",
        action="store_true",
        help=(
            "predictions.csv の win_payout / place_payout で単勝・複勝を決済し、"
            "任意で --settlement-payouts-csv を併用してワイド・馬連・馬単・三連複・三連単を決済する。"
            "コア指標を summary に付与する"
        ),
    )
    parser.add_argument(
        "--settlement-payouts-csv",
        default=None,
        help=(
            "連系払戻の補助 CSV (列: race_id,payout_type,horse_numbers,payout_amount)。"
            "馬番・枠番は 3-5 や 3-5-7 形式。payout_type は wide / quinella / quinella_bracket / "
            "exacta / trio / trifecta 等 (DB と同形)。枠連は quinella_bracket (枠番ペア)"
        ),
    )
    parser.add_argument(
        "--objective-or-hit-weights",
        default=None,
        help=(
            "single_race_objective_or_hit_weight のグリッド(カンマ区切り、例: 0,500,1500)。"
            "未指定時は portfolio TOML の値を1通りだけ使用する"
        ),
    )
    parser.add_argument(
        "--or-hit-weight-optuna-trials",
        type=int,
        default=0,
        help=(
            "正のとき Optuna で objective_or_hit_weight を [0, or-hit-weight-max] から探索する。"
            "指定時は --objective-or-hit-weights は使えない"
        ),
    )
    parser.add_argument(
        "--or-hit-weight-max",
        type=float,
        default=5000.0,
        help="Optuna および重みの上界(非負)",
    )
    parser.add_argument(
        "--or-hit-optuna-seed",
        type=int,
        default=42,
        help="Optuna サンプラーの乱数シード",
    )
    parser.add_argument(
        "--or-hit-optuna-score",
        choices=("composite", "expected_profit", "realized_profit", "composite_settlement"),
        default="composite",
        help=(
            "Optuna 最大化スコア。composite は w_exp*(期待利益合計*ゲート率) + w_real*実現平均 + w_hit*券的中率。"
            "composite_settlement は従来どおり実現+的中のみ(決済なし時は期待*ゲートにフォールバック)"
        ),
    )
    parser.add_argument(
        "--or-hit-optuna-hit-bonus",
        type=float,
        default=5000.0,
        help="composite_settlement 専用: ticket_hit_rate に掛ける係数",
    )
    parser.add_argument(
        "--or-hit-optuna-composite-w-expected",
        type=float,
        default=1.0,
        help="composite モード: mean_expected_profit_sum * gate_pass_rate の係数",
    )
    parser.add_argument(
        "--or-hit-optuna-composite-w-realized",
        type=float,
        default=1.0,
        help="composite モード: mean_realized_profit_jpy の係数(決済コホートが空なら項は0)",
    )
    parser.add_argument(
        "--or-hit-optuna-composite-w-hit",
        type=float,
        default=5000.0,
        help="composite モード: ticket_hit_rate_settlement_cohort の係数",
    )
    parser.add_argument(
        "--max-tickets-total-grid",
        default=None,
        help=(
            "single_race_max_tickets_total のグリッド(カンマ区切り整数、例: 3,4,6,8,10,15)。"
            "未指定時は portfolio / 戦術プロファイルの値を1通りだけ使用する"
        ),
    )
    parser.add_argument(
        "--ticket-count-weight-grid",
        default=None,
        help=(
            "single_race_objective_ticket_count_weight のグリッド(カンマ区切り、例: 0,0.35)。"
            "未指定時は portfolio / 戦術の値を使用する"
        ),
    )
    parser.add_argument(
        "--pro-race-tactic",
        default=None,
        choices=("conservative", "diversify", "aggressive", "gamble"),
        help=(
            "指定時は TacticProfile v2 を PortfolioParams に写し、"
            "選抜後に apply_tactic_stake_policy を適用する(本番 PRO 戦術に近い)"
        ),
    )
    parser.add_argument(
        "--single-race-budget-jpy",
        type=int,
        default=None,
        help="max_bet_per_race と single_race_max_bet_per_race を同額で上書きする(例: 1500)",
    )
    parser.add_argument(
        "--dd-initial-capital-jpy",
        type=int,
        default=100_000,
        help="決済 DD 集計の初期資本(日次 race_date 集計用)",
    )
    parser.add_argument(
        "--multi-ticket-stress",
        action="store_true",
        help=(
            "多点可視化用の一時プロファイルを適用する "
            "(EV 緩和・pair_topk 拡大・Kelly 上限低下・or_hit+枚数ボーナス貪欲)。本番設定ではない"
        ),
    )
    parser.add_argument(
        "--ev-threshold-shift",
        type=float,
        default=None,
        help="全券種 ev_threshold_* への加算(負で緩和)。--multi-ticket-stress 時の既定は -0.05",
    )
    parser.add_argument(
        "--pair-topk",
        type=int,
        default=None,
        help="wide/quinella/frame/trio の pair_topk を同値で上書き。stress 既定 10",
    )
    parser.add_argument(
        "--kelly-max-bet-per-ticket",
        type=int,
        default=None,
        help="1 点 Kelly 上限(円)。stress 既定 350",
    )
    parser.add_argument(
        "--enforce-tactic-gates",
        action="store_true",
        default=None,
        help="min_distinct_horses / min_tickets ゲート追い込みを選抜に有効化する",
    )
    parser.add_argument(
        "--no-enforce-tactic-gates",
        action="store_true",
        help="--enforce-tactic-gates を明示的に無効化する",
    )
    parser.add_argument(
        "--scale-stakes-to-budget",
        action="store_true",
        default=None,
        help="選抜後に scale_single_race_selected_stakes で予算へ比例拡大する",
    )
    parser.add_argument(
        "--no-scale-stakes-to-budget",
        action="store_true",
        help="--scale-stakes-to-budget を明示的に無効化する",
    )
    return parser.parse_args()


def _parse_float_list(raw: str) -> list[float]:
    values = [float(token.strip()) for token in raw.split(",") if token.strip()]
    if not values:
        msg = "lgbm-weights が空である"
        raise ValueError(msg)
    return values


def _parse_selector_modes(raw: str) -> list[str]:
    modes = [token.strip().lower() for token in raw.split(",") if token.strip()]
    allowed = {"greedy", "milp"}
    invalid = [mode for mode in modes if mode not in allowed]
    if invalid:
        msg = f"未知の selector mode: {invalid}"
        raise ValueError(msg)
    if not modes:
        msg = "selector-modes が空である"
        raise ValueError(msg)
    return modes


def _parse_optional_int_grid(raw: str | None) -> list[int] | None:
    """None のときグリッドなし。指定時は正の整数列を返す."""
    if raw is None or not str(raw).strip():
        return None
    values = [int(token.strip()) for token in str(raw).split(",") if token.strip()]
    if not values:
        msg = "max-tickets-total-grid が空である"
        raise ValueError(msg)
    for v in values:
        if v < 1:
            msg = f"max_tickets_total は 1 以上である必要がある: {v}"
            raise ValueError(msg)
    return values


def _parse_optional_float_grid(raw: str | None) -> list[float] | None:
    if raw is None or not str(raw).strip():
        return None
    values = [float(token.strip()) for token in str(raw).split(",") if token.strip()]
    if not values:
        msg = "ticket-count-weight-grid が空である"
        raise ValueError(msg)
    return values


def _apply_pro_race_tactic_params(params: PortfolioParams, tactic: str | None) -> PortfolioParams:
    if tactic is None:
        return params
    return apply_tactic_profile_to_portfolio_params(
        params=params,
        pro_race_tactic=cast(ProRaceTactic, tactic),
    )


def _apply_single_race_budget_override(params: PortfolioParams, budget_jpy: int | None) -> PortfolioParams:
    if budget_jpy is None or budget_jpy <= 0:
        return params
    cap = int(budget_jpy)
    return params.model_copy(
        update={
            "max_bet_per_race": cap,
            "single_race_max_bet_per_race": cap,
        }
    )


def _build_params_for_run(
    base: PortfolioParams,
    *,
    max_tickets_total: int | None,
    ticket_count_weight: float | None,
    objective_or_hit_weight: float | None,
) -> PortfolioParams:
    """グリッドセル用に PortfolioParams を組み立てる."""
    update_fields: dict[str, int | float] = {}
    if max_tickets_total is not None:
        per_type = max(1, int(base.single_race_max_tickets_per_bet_type))
        update_fields["single_race_max_tickets_total"] = int(max_tickets_total)
        update_fields["single_race_max_tickets_per_bet_type"] = min(per_type, int(max_tickets_total))
    if ticket_count_weight is not None:
        update_fields["single_race_objective_ticket_count_weight"] = float(ticket_count_weight)
    if objective_or_hit_weight is not None:
        update_fields["single_race_objective_or_hit_weight"] = float(objective_or_hit_weight)
    if not update_fields:
        return base
    return base.model_copy(update=update_fields)


def _resolve_stress_cli_flags(args: argparse.Namespace) -> tuple[bool, bool]:
    """--multi-ticket-stress 時の enforce / scale の既定を解決する."""
    enforce: bool
    if args.no_enforce_tactic_gates:
        enforce = False
    elif args.enforce_tactic_gates:
        enforce = True
    else:
        enforce = bool(args.multi_ticket_stress)
    scale: bool
    if args.no_scale_stakes_to_budget:
        scale = False
    elif args.scale_stakes_to_budget:
        scale = True
    else:
        scale = bool(args.multi_ticket_stress)
    return enforce, scale


def _finalize_selected_tickets(
    *,
    selected: SingleRaceOptimizationResult,
    candidates: list[PredictionTicket],
    ev_thresholds: dict[BetType, float],
    params: PortfolioParams,
    cover_pass: bool,
    pro_race_tactic: str | None,
    scale_stakes_to_budget: bool = False,
) -> tuple[SingleRaceOptimizationResult, int | None]:
    """選抜後の賭け金ポリシー(戦術 stake / カバー通過+scaling)を適用する."""
    final: SingleRaceOptimizationResult = selected
    stage1_ticket_count: int | None = None
    if not selected.tickets:
        return final, stage1_ticket_count

    if pro_race_tactic is not None:
        profile = get_tactic_profile(cast(ProRaceTactic, pro_race_tactic))
        if profile is not None:
            staked = apply_tactic_stake_policy(
                tickets=list(selected.tickets),
                params=params,
                profile=profile,
            ).tickets
            return build_single_race_result_from_tickets(selected=staked, params=params), stage1_ticket_count

    if cover_pass:
        stage1_ticket_count = int(selected.ticket_count)
        merged = append_single_race_cover_pass(
            primary=list(selected.tickets),
            candidate_pool=candidates,
            ev_thresholds=ev_thresholds,
            params=params,
        )
        budget_cap = resolve_single_race_budget(params=params)
        scaled = scale_single_race_selected_stakes(merged, params=params, budget_cap=budget_cap)
        return build_single_race_result_from_tickets(selected=scaled, params=params), stage1_ticket_count

    if scale_stakes_to_budget and selected.tickets:
        budget_cap = resolve_single_race_budget(params=params)
        scaled = scale_single_race_selected_stakes(
            list(selected.tickets),
            params=params,
            budget_cap=budget_cap,
        )
        return build_single_race_result_from_tickets(selected=scaled, params=params), stage1_ticket_count

    return final, stage1_ticket_count


def _parse_optional_objective_or_hit_weights(raw: str | None, *, max_bound: float) -> list[float] | None:
    """None のとき portfolio 既定のみ。指定時は非負・max_bound 以下の列を返す."""
    if raw is None or not str(raw).strip():
        return None
    values = [float(token.strip()) for token in str(raw).split(",") if token.strip()]
    if not values:
        msg = "objective-or-hit-weights が空である"
        raise ValueError(msg)
    hi = max(0.0, float(max_bound))
    for v in values:
        if v < 0.0 or v > hi:
            msg = f"objective_or_hit_weight は 0 以上 {hi} 以下である必要がある: {v}"
            raise ValueError(msg)
    return values


def _summary_float(summary: dict[str, object], key: str, default: float) -> float:
    """_summarize の辞書から float を取り出す(dict[str, object] のため型を絞る)."""
    v = summary.get(key, default)
    if isinstance(v, bool):
        return default
    if isinstance(v, (int, float)):
        return float(v)
    return default


def _summary_int(summary: dict[str, object], key: str, default: int) -> int:
    v = summary.get(key, default)
    if isinstance(v, bool):
        return default
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    return default


def _optuna_scalar_score(
    summary: dict[str, object],
    *,
    score_mode: str,
    with_settlement: bool,
    hit_bonus: float,
    composite_w_expected: float = 1.0,
    composite_w_realized: float = 1.0,
    composite_w_hit: float = 5000.0,
) -> float:
    """Optuna 最大化用スカラー(悪条件は大きな負値)."""
    gate = _summary_float(summary, "gate_pass_rate", 0.0)
    exp_mean = _summary_float(summary, "mean_expected_profit_sum", 0.0)
    term_exp = exp_mean * max(gate, 1e-6)
    n_ok = _summary_int(summary, "n_races_settlement_ok", 0)
    if score_mode == "expected_profit":
        return term_exp
    if score_mode == "realized_profit":
        if not with_settlement or n_ok < 1:
            return -1e9
        return _summary_float(summary, "mean_realized_profit_jpy", -1e9)
    if score_mode == "composite":
        term_real = 0.0
        term_hit = 0.0
        if with_settlement and n_ok >= 1:
            term_real = _summary_float(summary, "mean_realized_profit_jpy", 0.0)
            term_hit = _summary_float(summary, "ticket_hit_rate_settlement_cohort", 0.0)
        return (
            float(composite_w_expected) * term_exp
            + float(composite_w_realized) * term_real
            + float(composite_w_hit) * term_hit
        )
    # composite_settlement
    if with_settlement and n_ok >= 1:
        rp = _summary_float(summary, "mean_realized_profit_jpy", 0.0)
        hr = _summary_float(summary, "ticket_hit_rate_settlement_cohort", 0.0)
        return rp + float(hit_bonus) * hr
    return term_exp


def _load_params(path: Path) -> PortfolioParams:
    """週次 TOML + 予算正本マージで PortfolioParams を読む (標準経路と整合)."""
    from vanguard.analysis.portfolio_simulator import load_params_from_toml

    if not path.exists():
        logger.warning("portfolio 設定が存在しないためデフォルト値を使用", path=str(path))
        return PortfolioParams()
    return load_params_from_toml(path)


def _apply_single_race_cover_override(params: PortfolioParams, override_raw: str | None) -> PortfolioParams:
    """CLI の --single-race-cover-pass-enabled を PortfolioParams に反映する."""
    if override_raw is None:
        return params
    return params.model_copy(update={"single_race_cover_pass_enabled": override_raw == "true"})


def _parse_optional_iso_date(raw: str | None) -> date | None:
    """CLI の YYYY-MM-DD を date に変換する。未指定・空は None."""
    if raw is None or not str(raw).strip():
        return None
    token = str(raw).strip()
    try:
        return date.fromisoformat(token)
    except ValueError as e:
        msg = f"日付は YYYY-MM-DD 形式であること: {raw!r}"
        raise ValueError(msg) from e


def _filter_predictions_by_race_date(
    df: pd.DataFrame,
    *,
    lte: date | None,
    gte: date | None,
) -> pd.DataFrame:
    """race_date で行を絞り込む。lte / gte は両方指定可(閉区間 gte .. lte)."""
    if lte is None and gte is None:
        return df
    if "race_date" not in df.columns:
        msg = "--race-date-lte / --race-date-gte には predictions に race_date 列が必要である"
        raise ValueError(msg)
    if lte is not None and gte is not None and lte < gte:
        msg = (
            "両方指定時は race_date が閉区間 [gte, lte] となるため、"
            "--race-date-lte は --race-date-gte 以上の日付である必要がある"
        )
        raise ValueError(msg)
    d = pd.to_datetime(df["race_date"], errors="coerce")
    if bool(d.isna().any()):
        n_bad = int(d.isna().sum())
        msg = f"race_date を日付に解釈できない行がある: {n_bad} 行"
        raise ValueError(msg)
    norm = d.dt.normalize()
    mask = pd.Series(True, index=df.index)
    if lte is not None:
        mask &= norm <= as_normalized_timestamp(lte)
    if gte is not None:
        mask &= norm >= as_normalized_timestamp(gte)
    out = df.loc[mask].copy()
    if out.empty:
        msg = "race_date フィルタ後に行が0件になった。--race-date-lte / --race-date-gte を確認すること"
        raise ValueError(msg)
    return out


def _load_predictions(path: Path, *, require_settlement_columns: bool) -> pd.DataFrame:
    required = {"race_id", "horse_number", "pred_proba", "odds"}
    df = pd.read_csv(path)
    missing = sorted(required - set(df.columns))
    if missing:
        msg = f"必須列が不足: {missing} ({path})"
        raise ValueError(msg)
    if require_settlement_columns:
        # 単勝・複勝を使う実験では両列が必要。連系のみのレース行でも列自体は空でよい。
        for col in ("win_payout", "place_payout"):
            if col not in df.columns:
                msg = (
                    f"--with-settlement では列 {col} が predictions に必要である ({path})。"
                    "連系のみ評価する場合でも 0 埋め列を用意すること"
                )
                raise ValueError(msg)
    for col in ("horse_number",):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ("pred_proba", "odds"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if "pred_proba_cat" in df.columns:
        df["pred_proba_cat"] = pd.to_numeric(df["pred_proba_cat"], errors="coerce")
    if "popularity" in df.columns:
        df["popularity"] = pd.to_numeric(df["popularity"], errors="coerce")
    for col in ("win_payout", "place_payout"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    df = df.dropna(subset=["race_id", "horse_number", "pred_proba", "odds"])
    df["race_id"] = df["race_id"].astype(str)
    df["horse_number"] = df["horse_number"].astype(int)
    df = df[df["odds"] > 0].copy()
    return df


def _build_runners_for_race(
    race_df: pd.DataFrame, *, lgbm_weight: float
) -> list[tuple[int, str, float, float, float | None]]:
    local = race_df.copy()
    has_cat = "pred_proba_cat" in local.columns and local["pred_proba_cat"].notna().any()
    if has_cat:
        local["blend_proba"] = local["pred_proba"] * lgbm_weight + local["pred_proba_cat"].fillna(
            local["pred_proba"]
        ) * (1.0 - lgbm_weight)
    else:
        local["blend_proba"] = local["pred_proba"]
    total = float(local["blend_proba"].sum())
    if total <= 0:
        return []
    local["win_probability"] = local["blend_proba"] / total
    local = local.sort_values(["win_probability", "horse_number"], ascending=[False, True]).head(10)
    runners: list[tuple[int, str, float, float, float | None]] = []
    for row in local.to_dict(orient="records"):
        horse_number = int(row["horse_number"])
        horse_name = str(row.get("horse_name") or f"{horse_number}番")
        pop_raw = row.get("popularity")
        popularity = float(pop_raw) if pop_raw is not None and not pd.isna(pop_raw) else None
        runners.append(
            (
                horse_number,
                horse_name,
                float(row["win_probability"]),
                float(row["odds"]),
                popularity,
            )
        )
    return runners


def _select(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    selector_mode: str,
    enforce_tactic_gates: bool = False,
) -> SingleRaceOptimizationResult:
    if selector_mode == "milp":
        return optimize_single_race_tickets_milp(
            candidates=candidates,
            params=params,
            enforce_distinct_horse_limits=enforce_tactic_gates,
        )
    return optimize_single_race_tickets(
        candidates=candidates,
        params=params,
        enforce_distinct_horse_limits=enforce_tactic_gates,
    )


def _run_single_matrix(
    *,
    df: pd.DataFrame,
    params: PortfolioParams,
    lgbm_weight: float,
    selector_mode: str,
    max_races: int,
    cover_pass: bool,
    with_settlement: bool,
    supplement_payout_rows: list[PayoutRow] | None,
    pro_race_tactic: str | None = None,
    enforce_tactic_gates: bool = False,
    scale_stakes_to_budget: bool = False,
) -> list[RaceResult]:
    ev_thresholds = _ev_threshold_eri(params)
    results: list[RaceResult] = []
    grouped = df.groupby("race_id", sort=False)
    for idx, (race_id, race_df) in enumerate(grouped):
        if max_races > 0 and idx >= max_races:
            break
        runners = _build_runners_for_race(race_df, lgbm_weight=lgbm_weight)
        if not runners:
            continue
        candidates = _build_ticket_candidates(
            race_id=str(race_id),
            runners=runners,
            reason_suffix=f"single_race_experiment/w={lgbm_weight:.3f}",
            params=params,
        )
        executable = [ticket for ticket in candidates if ticket.expected_return_index >= ev_thresholds[ticket.bet_type]]
        selected = _select(
            candidates=executable,
            params=params,
            selector_mode=selector_mode,
            enforce_tactic_gates=enforce_tactic_gates,
        )
        final, stage1_ticket_count = _finalize_selected_tickets(
            selected=selected,
            candidates=candidates,
            ev_thresholds=ev_thresholds,
            params=params,
            cover_pass=cover_pass,
            pro_race_tactic=pro_race_tactic,
            scale_stakes_to_budget=scale_stakes_to_budget,
        )
        gate_reasons = ";".join(final.gate_reasons) if final.gate_reasons else None
        race_date_val: str | None = None
        if "race_date" in race_df.columns and not race_df["race_date"].isna().all():
            race_date_val = str(race_df["race_date"].iloc[0])
        rs: tuple[int | None, int | None, int | None, int | None, int | None] = (None, None, None, None, None)
        settlement_skip: str | None = None
        if with_settlement:
            settled, settlement_skip = try_settle_tickets_with_predictions_csv(
                race_id=str(race_id),
                race_df=race_df,
                tickets=list(final.tickets),
                supplement_payout_rows=supplement_payout_rows,
            )
            if settled is not None:
                rs = (
                    settled.total_stake_jpy,
                    settled.total_return_jpy,
                    settled.total_profit_jpy,
                    settled.n_hits,
                    settled.n_tickets,
                )
        results.append(
            RaceResult(
                race_id=str(race_id),
                ticket_count=final.ticket_count,
                objective_score=float(final.objective_score),
                expected_profit_sum=float(final.expected_profit_sum),
                expected_profit_p10=float(final.expected_profit_p10),
                concentration_share=float(final.concentration_share),
                gate_passed=bool(final.gate_passed),
                stage1_ticket_count=stage1_ticket_count,
                expected_profit_median=float(final.expected_profit_median),
                gate_reasons=gate_reasons,
                estimated_or_hit_probability=float(final.estimated_or_hit_probability),
                realized_total_stake_jpy=rs[0],
                realized_total_return_jpy=rs[1],
                realized_profit_jpy=rs[2],
                realized_n_hits=rs[3],
                realized_n_tickets=rs[4],
                settlement_skip_reason=settlement_skip,
                race_date=race_date_val,
            )
        )
    return results


def _summarize(rows: list[RaceResult], *, dd_initial_capital_jpy: int = 100_000) -> dict[str, object]:
    if not rows:
        return {
            "n_races": 0,
            "bet_rate": 0.0,
            "mean_objective_score": 0.0,
            "median_objective_score": 0.0,
            "p10_objective_score": 0.0,
            "mean_expected_profit_sum": 0.0,
            "mean_expected_profit_p10": 0.0,
            "mean_ticket_count": 0.0,
            "mean_concentration_share": 0.0,
            "gate_pass_rate": 0.0,
        }
    frame = pd.DataFrame([asdict(row) for row in rows])
    bet_rate = float((frame["ticket_count"] > 0).mean())
    gate_pass_rate = float(frame["gate_passed"].mean())
    summary: dict[str, object] = {
        "n_races": len(frame),
        "bet_rate": bet_rate,
        "mean_objective_score": float(frame["objective_score"].mean()),
        "median_objective_score": float(frame["objective_score"].median()),
        "p10_objective_score": float(frame["objective_score"].quantile(0.1)),
        "mean_expected_profit_sum": float(frame["expected_profit_sum"].mean()),
        "mean_expected_profit_p10": float(frame["expected_profit_p10"].mean()),
        "mean_ticket_count": float(frame["ticket_count"].mean()),
        "mean_concentration_share": float(frame["concentration_share"].mean()),
        "gate_pass_rate": gate_pass_rate,
    }
    if "stage1_ticket_count" in frame.columns and bool(frame["stage1_ticket_count"].notna().any()):
        mask = frame["stage1_ticket_count"].notna()
        s1 = frame.loc[mask, "stage1_ticket_count"].astype(float)
        summary["mean_ticket_count_stage1"] = float(s1.mean())
        summary["n_races_final_gt_stage1"] = int(
            (frame.loc[mask, "ticket_count"] > frame.loc[mask, "stage1_ticket_count"]).sum()
        )
        # 第2段は第1段に購入案があるレースだけが対象。0枚レースは母集団から外し、②③比較の主集計は cohort 側を参照する。
        cohort = frame.loc[mask]
        summary["n_races_stage2_cohort"] = len(cohort)
        summary["mean_objective_score_stage2_cohort"] = float(cohort["objective_score"].mean())
        summary["mean_expected_profit_p10_stage2_cohort"] = float(cohort["expected_profit_p10"].mean())
        summary["mean_ticket_count_stage2_cohort"] = float(cohort["ticket_count"].astype(float).mean())

    if "realized_profit_jpy" in frame.columns:
        ok = frame["realized_profit_jpy"].notna()
        if bool(ok.any()):
            summary["n_races_settlement_ok"] = int(ok.sum())
            summary["mean_realized_profit_jpy"] = float(frame.loc[ok, "realized_profit_jpy"].mean())
            summary["mean_realized_total_stake_jpy"] = float(frame.loc[ok, "realized_total_stake_jpy"].mean())
            summary["mean_realized_total_return_jpy"] = float(frame.loc[ok, "realized_total_return_jpy"].mean())
            delta = frame.loc[ok, "expected_profit_sum"].astype(float) - frame.loc[ok, "realized_profit_jpy"].astype(
                float
            )
            summary["mean_expected_minus_realized_profit_jpy"] = float(delta.mean())
            n_h = float(frame.loc[ok, "realized_n_hits"].sum())
            n_t = float(frame.loc[ok, "realized_n_tickets"].sum())
            summary["ticket_hit_rate_settlement_cohort"] = float(n_h / n_t) if n_t > 0 else 0.0
            total_stake = float(frame.loc[ok, "realized_total_stake_jpy"].sum())
            total_return = float(frame.loc[ok, "realized_total_return_jpy"].sum())
            summary["total_realized_stake_jpy"] = int(total_stake)
            summary["total_realized_return_jpy"] = int(total_return)
            summary["total_realized_profit_jpy"] = int(frame.loc[ok, "realized_profit_jpy"].sum())
            summary["roi_realized_settlement_cohort"] = float(total_return / total_stake) if total_stake > 0 else 0.0
            if "race_date" in frame.columns and bool(frame.loc[ok, "race_date"].notna().any()):
                daily = (
                    frame.loc[ok, ["race_date", "realized_profit_jpy"]]
                    .dropna()
                    .groupby("race_date", as_index=False)["realized_profit_jpy"]
                    .sum()
                    .sort_values("race_date")
                )
                if not daily.empty:
                    summary["max_drawdown_settlement_cohort"] = compute_drawdown(
                        daily["realized_profit_jpy"],
                        initial_capital=float(max(dd_initial_capital_jpy, 1)),
                    )
        skips = frame[frame["settlement_skip_reason"].notna()]["settlement_skip_reason"]
        if not skips.empty:
            summary["settlement_skip_counts"] = {str(k): int(v) for k, v in skips.value_counts().items()}
    if "estimated_or_hit_probability" in frame.columns and bool(frame["estimated_or_hit_probability"].notna().any()):
        summary["mean_estimated_or_hit_probability"] = float(frame["estimated_or_hit_probability"].astype(float).mean())
    return summary


def _default_output_path() -> Path:
    ts = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return Path(f"artifacts/backtest/single_race_opt_experiments_{ts}.json")


def _run_or_hit_optuna_study(
    *,
    df: pd.DataFrame,
    base_params: PortfolioParams,
    lgbm_weight: float,
    selector_mode: str,
    max_races: int,
    cover_pass: bool,
    with_settlement: bool,
    supplement_payout_rows: list[PayoutRow] | None,
    n_trials: int,
    or_hit_max: float,
    seed: int,
    score_mode: str,
    hit_bonus: float,
    composite_w_expected: float,
    composite_w_realized: float,
    composite_w_hit: float,
    pro_race_tactic: str | None,
    dd_initial_capital_jpy: int,
) -> dict[str, object]:
    """objective_or_hit_weight を Optuna で探索する(lgbm・selector は固定)."""
    import optuna

    hi = max(0.0, float(or_hit_max))
    trial_rows: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        w = float(trial.suggest_float("objective_or_hit_weight", 0.0, hi))
        p = base_params.model_copy(update={"single_race_objective_or_hit_weight": w})
        race_rows = _run_single_matrix(
            df=df,
            params=p,
            lgbm_weight=lgbm_weight,
            selector_mode=selector_mode,
            max_races=max_races,
            cover_pass=cover_pass,
            with_settlement=with_settlement,
            supplement_payout_rows=supplement_payout_rows,
            pro_race_tactic=pro_race_tactic,
        )
        summary = _summarize(race_rows, dd_initial_capital_jpy=dd_initial_capital_jpy)
        score = _optuna_scalar_score(
            summary,
            score_mode=score_mode,
            with_settlement=with_settlement,
            hit_bonus=hit_bonus,
            composite_w_expected=composite_w_expected,
            composite_w_realized=composite_w_realized,
            composite_w_hit=composite_w_hit,
        )
        trial_rows.append(
            {
                "trial": int(trial.number),
                "objective_or_hit_weight": w,
                "value": float(score),
                "summary": summary,
            }
        )
        return float(score)

    sampler = optuna.samplers.TPESampler(seed=int(seed))
    study = optuna.create_study(direction="maximize", sampler=sampler)
    study.optimize(objective, n_trials=int(n_trials), show_progress_bar=False)
    best_trial = study.best_trial
    return {
        "lgbm_weight": lgbm_weight,
        "selector_mode": selector_mode,
        "n_trials": int(n_trials),
        "or_hit_weight_max": hi,
        "score_mode": score_mode,
        "hit_bonus": float(hit_bonus),
        "composite_w_expected": float(composite_w_expected),
        "composite_w_realized": float(composite_w_realized),
        "composite_w_hit": float(composite_w_hit),
        "best_value": float(study.best_value),
        "best_objective_or_hit_weight": float(best_trial.params["objective_or_hit_weight"]),
        "trials": trial_rows,
    }


def main() -> None:
    args = _parse_args()
    weights = _parse_float_list(args.lgbm_weights)
    modes = _parse_selector_modes(args.selector_modes)
    race_date_lte = _parse_optional_iso_date(args.race_date_lte)
    race_date_gte = _parse_optional_iso_date(args.race_date_gte)
    params = _apply_single_race_budget_override(
        _apply_pro_race_tactic_params(
            _apply_single_race_cover_override(
                _load_params(Path(args.portfolio_config_path)),
                args.single_race_cover_pass_enabled,
            ),
            args.pro_race_tactic,
        ),
        args.single_race_budget_jpy,
    )
    enforce_tactic_gates, scale_stakes_to_budget = _resolve_stress_cli_flags(args)
    if args.multi_ticket_stress:
        ev_shift = -0.05 if args.ev_threshold_shift is None else float(args.ev_threshold_shift)
        pair_topk = 10 if args.pair_topk is None else int(args.pair_topk)
        kelly_cap = 350 if args.kelly_max_bet_per_ticket is None else int(args.kelly_max_bet_per_ticket)
        params = apply_multi_ticket_stress_profile(
            params,
            ev_threshold_shift=ev_shift,
            pair_topk=pair_topk,
            kelly_max_bet_per_ticket=kelly_cap,
            enforce_tactic_gates=enforce_tactic_gates,
        )
        logger.info(
            "多点ストレスプロファイルを適用",
            ev_threshold_shift=ev_shift,
            pair_topk=pair_topk,
            kelly_max_bet_per_ticket=kelly_cap,
            enforce_tactic_gates=enforce_tactic_gates,
            scale_stakes_to_budget=scale_stakes_to_budget,
        )
    elif args.ev_threshold_shift is not None:
        params = _apply_ev_threshold_shift(params, float(args.ev_threshold_shift))
    if args.pair_topk is not None and not args.multi_ticket_stress:
        topk = max(3, int(args.pair_topk))
        params = params.model_copy(
            update={
                "wide_pair_topk": topk,
                "quinella_pair_topk": topk,
                "frame_quinella_pair_topk": topk,
                "trio_topk": topk,
                "trifecta_topk": min(8, topk),
            }
        )
    if args.kelly_max_bet_per_ticket is not None and not args.multi_ticket_stress:
        params = params.model_copy(update={"kelly_max_bet_per_ticket": max(100, int(args.kelly_max_bet_per_ticket))})

    max_tickets_grid = _parse_optional_int_grid(args.max_tickets_total_grid)
    ticket_count_weight_grid = _parse_optional_float_grid(args.ticket_count_weight_grid)
    max_tickets_list: list[int | None] = [int(x) for x in max_tickets_grid] if max_tickets_grid else [None]
    ticket_count_weight_list: list[float | None] = (
        [float(x) for x in ticket_count_weight_grid] if ticket_count_weight_grid else [None]
    )

    optuna_trials = int(args.or_hit_weight_optuna_trials)
    or_hit_grid = _parse_optional_objective_or_hit_weights(
        args.objective_or_hit_weights,
        max_bound=float(args.or_hit_weight_max),
    )
    if optuna_trials > 0 and or_hit_grid is not None:
        msg = "--or-hit-weight-optuna-trials と --objective-or-hit-weights は同時に指定できない"
        raise ValueError(msg)
    if optuna_trials < 0:
        msg = "--or-hit-weight-optuna-trials は 0 以上である"
        raise ValueError(msg)

    supplement_payout_rows: list[PayoutRow] | None = None
    if args.settlement_payouts_csv:
        supplement_path = Path(args.settlement_payouts_csv)
        if not supplement_path.exists():
            msg = f"--settlement-payouts-csv が存在しない: {supplement_path}"
            raise ValueError(msg)
        supplement_payout_rows = load_payout_supplement_csv(supplement_path)

    or_hit_override_list: list[float | None] = [float(x) for x in or_hit_grid] if or_hit_grid is not None else [None]

    runs: list[dict[str, object]] = []
    optuna_blocks: list[dict[str, object]] = []

    for pred_path in [Path(path) for path in args.predictions]:
        df = _load_predictions(pred_path, require_settlement_columns=bool(args.with_settlement))
        if race_date_lte is not None or race_date_gte is not None:
            n_races_before = int(df["race_id"].nunique())
            df = _filter_predictions_by_race_date(df, lte=race_date_lte, gte=race_date_gte)
            logger.info(
                "predictions を race_date で絞り込み",
                predictions_path=str(pred_path),
                race_date_lte=race_date_lte.isoformat() if race_date_lte else None,
                race_date_gte=race_date_gte.isoformat() if race_date_gte else None,
                n_unique_races_before=n_races_before,
                n_unique_races_after=int(df["race_id"].nunique()),
            )
        if optuna_trials > 0:
            block = _run_or_hit_optuna_study(
                df=df,
                base_params=params,
                lgbm_weight=float(weights[0]),
                selector_mode=str(modes[0]),
                max_races=int(args.max_races),
                cover_pass=bool(args.cover_pass),
                with_settlement=bool(args.with_settlement),
                supplement_payout_rows=supplement_payout_rows,
                n_trials=optuna_trials,
                or_hit_max=float(args.or_hit_weight_max),
                seed=int(args.or_hit_optuna_seed),
                score_mode=str(args.or_hit_optuna_score),
                hit_bonus=float(args.or_hit_optuna_hit_bonus),
                composite_w_expected=float(args.or_hit_optuna_composite_w_expected),
                composite_w_realized=float(args.or_hit_optuna_composite_w_realized),
                composite_w_hit=float(args.or_hit_optuna_composite_w_hit),
                pro_race_tactic=args.pro_race_tactic,
                dd_initial_capital_jpy=int(args.dd_initial_capital_jpy),
            )
            block["predictions_path"] = str(pred_path)
            optuna_blocks.append(block)
            logger.info(
                "single_race_opt OR重み Optuna 完了",
                predictions=str(pred_path),
                best_objective_or_hit_weight=block["best_objective_or_hit_weight"],
                best_value=block["best_value"],
                score_mode=str(args.or_hit_optuna_score),
            )
            continue

        for max_tickets in max_tickets_list:
            for ticket_count_weight in ticket_count_weight_list:
                for or_w in or_hit_override_list:
                    params_run = _build_params_for_run(
                        params,
                        max_tickets_total=max_tickets,
                        ticket_count_weight=ticket_count_weight,
                        objective_or_hit_weight=float(or_w) if or_w is not None else None,
                    )
                    for weight in weights:
                        for mode in modes:
                            race_rows = _run_single_matrix(
                                df=df,
                                params=params_run,
                                lgbm_weight=weight,
                                selector_mode=mode,
                                max_races=int(args.max_races),
                                cover_pass=bool(args.cover_pass),
                                with_settlement=bool(args.with_settlement),
                                supplement_payout_rows=supplement_payout_rows,
                                pro_race_tactic=args.pro_race_tactic,
                                enforce_tactic_gates=enforce_tactic_gates,
                                scale_stakes_to_budget=scale_stakes_to_budget,
                            )
                            summary = _summarize(
                                race_rows,
                                dd_initial_capital_jpy=int(args.dd_initial_capital_jpy),
                            )
                            logger.info(
                                "single_race_opt 実験結果",
                                predictions=str(pred_path),
                                lgbm_weight=weight,
                                selector_mode=mode,
                                max_tickets_total=params_run.single_race_max_tickets_total,
                                ticket_count_weight=params_run.single_race_objective_ticket_count_weight,
                                objective_or_hit_weight=params_run.single_race_objective_or_hit_weight,
                                pro_race_tactic=args.pro_race_tactic,
                                cover_pass=bool(args.cover_pass),
                                single_race_cover_pass_enabled=params_run.single_race_cover_pass_enabled,
                                summary=summary,
                            )
                            runs.append(
                                {
                                    "predictions_path": str(pred_path),
                                    "lgbm_weight": weight,
                                    "selector_mode": mode,
                                    "max_tickets_total": int(params_run.single_race_max_tickets_total),
                                    "max_tickets_per_bet_type": int(params_run.single_race_max_tickets_per_bet_type),
                                    "ticket_count_weight": float(params_run.single_race_objective_ticket_count_weight),
                                    "objective_or_hit_weight": float(params_run.single_race_objective_or_hit_weight),
                                    "objective_or_hit_weight_from_portfolio": or_w is None,
                                    "pro_race_tactic": args.pro_race_tactic,
                                    "multi_ticket_stress": bool(args.multi_ticket_stress),
                                    "enforce_tactic_gates": enforce_tactic_gates,
                                    "scale_stakes_to_budget": scale_stakes_to_budget,
                                    "single_race_budget_jpy": args.single_race_budget_jpy,
                                    "cover_pass": bool(args.cover_pass),
                                    "single_race_cover_pass_enabled": params_run.single_race_cover_pass_enabled,
                                    "summary": summary,
                                }
                            )

    output_path = Path(args.output_json) if args.output_json else _default_output_path()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "portfolio_config_path": str(args.portfolio_config_path),
        "race_date_lte": race_date_lte.isoformat() if race_date_lte else None,
        "race_date_gte": race_date_gte.isoformat() if race_date_gte else None,
        "single_race_cover_pass_enabled_override": args.single_race_cover_pass_enabled,
        "single_race_cover_pass_enabled_effective": params.single_race_cover_pass_enabled,
        "weights": weights,
        "selector_modes": modes,
        "objective_or_hit_weights_grid": or_hit_grid,
        "or_hit_weight_max": float(args.or_hit_weight_max),
        "or_hit_optuna_trials": optuna_trials,
        "or_hit_optuna_score": str(args.or_hit_optuna_score) if optuna_trials > 0 else None,
        "or_hit_optuna_hit_bonus": float(args.or_hit_optuna_hit_bonus) if optuna_trials > 0 else None,
        "or_hit_optuna_composite_w_expected": (
            float(args.or_hit_optuna_composite_w_expected) if optuna_trials > 0 else None
        ),
        "or_hit_optuna_composite_w_realized": (
            float(args.or_hit_optuna_composite_w_realized) if optuna_trials > 0 else None
        ),
        "or_hit_optuna_composite_w_hit": float(args.or_hit_optuna_composite_w_hit) if optuna_trials > 0 else None,
        "cover_pass": bool(args.cover_pass),
        "with_settlement": bool(args.with_settlement),
        "settlement_payouts_csv": str(args.settlement_payouts_csv) if args.settlement_payouts_csv else None,
        "max_tickets_total_grid": max_tickets_grid,
        "ticket_count_weight_grid": ticket_count_weight_grid,
        "pro_race_tactic": args.pro_race_tactic,
        "multi_ticket_stress": bool(args.multi_ticket_stress),
        "enforce_tactic_gates": enforce_tactic_gates,
        "scale_stakes_to_budget": scale_stakes_to_budget,
        "ev_threshold_shift": args.ev_threshold_shift,
        "pair_topk": args.pair_topk,
        "kelly_max_bet_per_ticket_override": args.kelly_max_bet_per_ticket,
        "single_race_budget_jpy": args.single_race_budget_jpy,
        "dd_initial_capital_jpy": int(args.dd_initial_capital_jpy),
        "runs": runs,
        "or_hit_optuna": optuna_blocks if optuna_blocks else None,
    }
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("single_race_opt 実験レポートを出力", output_path=str(output_path))


if __name__ == "__main__":
    main()
