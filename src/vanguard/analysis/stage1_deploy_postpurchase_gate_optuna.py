"""PG-2: 3 系購入後ゲート Optuna (PG-1.5 CSV 入力 · MILP 再実行なし)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import combinations
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import PERFORMANCE_TEST_END, PERFORMANCE_TEST_START
from vanguard.analysis.guide_comparison_statistics import (
    bet_overlap_metrics,
    bet_selection_keys,
    pearson_return_correlation,
)
from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    PRESET_PR_REFERENCE_BANDS,
    PRODUCTION_PRESET_KEYS,
)
from vanguard.analysis.stage1_deploy_q3_condition_analysis import (
    _aggregate_purchased_slice,
    _filter_purchased_by_dates,
)
from vanguard.analysis.stage1_deploy_q3_gate_sensitivity import GateScenario, apply_gate_scenario
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_CACHE_ROOT,
)
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import (
    PRESET_CACHE_FILENAMES,
    PresetKey,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_postpurchase_gate_optuna")
DEFAULT_TRIALS = 120
DEFAULT_OPTUNA_SEED = 42
OPTUNA_STUDY_NAME = "stage1_deploy_postpurchase_gate_optuna"

PERFORMANCE_AUDIT_N_RACES = 4961

ApplyMode = Literal["global", "year_2025_only", "year_2026_only", "year_2025_q3_only"]
AdoptionTier = Literal["S", "A", "B", "C", "—"]
ObjectiveMode = Literal["v2_roi", "v3_g_band"]
CacheProfile = Literal["fpa009", "volume_v2"]
ScoringBaseline = dict[PresetKey, dict[str, float]]

SEARCH_SPACE_VERSION = "v2.1"
SEARCH_SPACE_VERSION_G_BAND = "v3.0"
DEFAULT_OUTPUT_JSON_NAME = "stage1_deploy_postpurchase_gate_optuna.json"
DEFAULT_OUTPUT_JSON_NAME_V3_G_BAND = "stage1_deploy_postpurchase_gate_optuna_v3_gband.json"
DEFAULT_OUTPUT_JSON_NAME_V3_G_BAND_VOLUME_V2 = "stage1_deploy_postpurchase_gate_optuna_v3_gband_volume_v2.json"
DEFAULT_VOLUME_V2_CACHE_ROOT = Path("artifacts/monitoring/stage1_deploy_standard_volume_v2/volume_v2_purchased_cache")
OPTUNA_STUDY_NAME_V3_G_BAND_VOLUME_V2 = "stage1_deploy_postpurchase_gate_optuna_v3_gband_volume_v2"
SEARCH_SPACE_MONTHS: tuple[int, ...] = (7, 8, 9, 10)
STAKE_SCALE_CHOICES: tuple[float, ...] = (1.0, 0.5, 0.25, 0.0)
APPLY_MODE_CHOICES: tuple[ApplyMode, ...] = (
    "global",
    "year_2025_only",
    "year_2026_only",
    "year_2025_q3_only",
)

ODDS_BAND_UNDER_3 = "〜3.0"
ODDS_BAND_3_5 = "3.0〜5.0"
ODDS_BAND_5_10 = "5.0〜10"
ODDS_BAND_10_20 = "10〜20"
ODDS_BAND_20_PLUS = "20+"

METRIC_SLICES: tuple[tuple[str, str, str, str], ...] = (
    ("overall", "全体", PERFORMANCE_TEST_START, PERFORMANCE_TEST_END),
    ("year_2025", "2025通年", "2025-01-01", "2025-12-31"),
    ("year_2026_ytd", "2026 YTD", "2026-01-01", PERFORMANCE_TEST_END),
)

PRESET_LABELS: dict[PresetKey, str] = {
    "standard": "標準",
    "focus": "集中",
    "defensive": "守備",
}

FPA009_BASELINE: dict[PresetKey, dict[str, float]] = {
    "standard": {
        "overall_recovery_rate_pct": 93.77452197665757,
        "year_2025_recovery_rate_pct": 83.11577851067523,
        "year_2026_ytd_recovery_rate_pct": 120.55385957261228,
        "purchase_rate": 0.1372707115500907,
    },
    "focus": {
        "overall_recovery_rate_pct": 91.12310879527905,
        "year_2025_recovery_rate_pct": 86.01566672601032,
        "year_2026_ytd_recovery_rate_pct": 103.34398296059636,
        "purchase_rate": 0.4281394880064503,
    },
    "defensive": {
        "overall_recovery_rate_pct": 92.54352898940944,
        "year_2025_recovery_rate_pct": 77.0479704797048,
        "year_2026_ytd_recovery_rate_pct": 134.36918990703853,
        "purchase_rate": 0.08224148357186051,
    },
}

CORR_THRESHOLD = 0.4
OVERLAP_THRESHOLD = 0.4
ROI_TARGET_PCT = 100.0
# FPA009 比で購入率がこれ未満ならスコア減点 - 極端な買い止めによる ROI 水増しを抑える
MIN_PURCHASE_RATE_RATIO_VS_FPA009 = 0.25
# v3 G-BAND では FPA009 比の減点を弱める (帯域ペナルティを主軸とする)
MIN_PURCHASE_RATE_RATIO_VS_FPA009_V3 = 0.10
V3_FPA009_RATIO_PENALTY_SCALE = 15.0
G_BAND_PENALTY_SCALE = 80.0
G_BAND_BONUS = 4.0
G_PR_ORDER_PENALTY = 8.0
G_PR_ORDER_BONUS = 3.0
# 全体窓の購入レース数がこれ未満なら ROI を信頼せず減点
MIN_OVERALL_RACES_FOR_TRUSTED_ROI = 80


@dataclass(frozen=True, slots=True)
class PresetGateConfig:
    """1 プリセット分の購入後ゲートパラメータ."""

    exclude_odds_under_3: bool = False
    exclude_odds_3_5: bool = False
    exclude_odds_5_10: bool = False
    exclude_odds_10_20: bool = False
    exclude_odds_20_plus: bool = False
    halt_month_07: bool = False
    halt_month_08: bool = False
    halt_month_09: bool = False
    halt_month_10: bool = False
    stake_scale_month_07: float = 1.0
    stake_scale_month_08: float = 1.0
    stake_scale_month_09: float = 1.0
    stake_scale_month_10: float = 1.0
    apply_mode: ApplyMode = "global"

    def excluded_odds_bands(self) -> frozenset[str]:
        """除外するオッズ帯集合."""
        bands: set[str] = set()
        if self.exclude_odds_under_3:
            bands.add(ODDS_BAND_UNDER_3)
        if self.exclude_odds_3_5:
            bands.add(ODDS_BAND_3_5)
        if self.exclude_odds_5_10:
            bands.add(ODDS_BAND_5_10)
        if self.exclude_odds_10_20:
            bands.add(ODDS_BAND_10_20)
        if self.exclude_odds_20_plus:
            bands.add(ODDS_BAND_20_PLUS)
        return frozenset(bands)

    def halt_months(self) -> frozenset[int]:
        """明示 halt の月."""
        months: set[int] = set()
        if self.halt_month_07:
            months.add(7)
        if self.halt_month_08:
            months.add(8)
        if self.halt_month_09:
            months.add(9)
        if self.halt_month_10:
            months.add(10)
        return frozenset(months)

    def effective_halt_months(self) -> frozenset[int]:
        """halt + stake_scale=0.0 の月 - 購入ゼロは買わない月と同義."""
        months = set(self.halt_months())
        scales = {
            7: self.stake_scale_month_07,
            8: self.stake_scale_month_08,
            9: self.stake_scale_month_09,
            10: self.stake_scale_month_10,
        }
        for month, scale in scales.items():
            if scale == 0.0:
                months.add(month)
        return frozenset(months)

    def stake_scale_by_month(self) -> frozenset[tuple[int, float]]:
        """月別 stake 縮小 (停止月 · 0 倍は除外)."""
        halted = self.effective_halt_months()
        scales = {
            7: self.stake_scale_month_07,
            8: self.stake_scale_month_08,
            9: self.stake_scale_month_09,
            10: self.stake_scale_month_10,
        }
        pairs: list[tuple[int, float]] = []
        for month, scale in scales.items():
            if month not in halted and scale not in (0.0, 1.0):
                pairs.append((month, scale))
        return frozenset(pairs)

    def to_dict(self) -> dict[str, Any]:
        return {
            "exclude_odds_under_3": self.exclude_odds_under_3,
            "exclude_odds_3_5": self.exclude_odds_3_5,
            "exclude_odds_5_10": self.exclude_odds_5_10,
            "exclude_odds_10_20": self.exclude_odds_10_20,
            "exclude_odds_20_plus": self.exclude_odds_20_plus,
            "halt_month_07": self.halt_month_07,
            "halt_month_08": self.halt_month_08,
            "halt_month_09": self.halt_month_09,
            "halt_month_10": self.halt_month_10,
            "stake_scale_month_07": self.stake_scale_month_07,
            "stake_scale_month_08": self.stake_scale_month_08,
            "stake_scale_month_09": self.stake_scale_month_09,
            "stake_scale_month_10": self.stake_scale_month_10,
            "apply_mode": self.apply_mode,
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> PresetGateConfig:
        """辞書からゲート設定を復元する."""
        apply_raw = payload.get("apply_mode", "global")
        apply_mode = cast(ApplyMode, apply_raw if apply_raw in APPLY_MODE_CHOICES else "global")
        return cls(
            exclude_odds_under_3=bool(payload.get("exclude_odds_under_3", False)),
            exclude_odds_3_5=bool(payload.get("exclude_odds_3_5", False)),
            exclude_odds_5_10=bool(payload.get("exclude_odds_5_10", False)),
            exclude_odds_10_20=bool(payload.get("exclude_odds_10_20", False)),
            exclude_odds_20_plus=bool(payload.get("exclude_odds_20_plus", False)),
            halt_month_07=bool(payload.get("halt_month_07", False)),
            halt_month_08=bool(payload.get("halt_month_08", False)),
            halt_month_09=bool(payload.get("halt_month_09", False)),
            halt_month_10=bool(payload.get("halt_month_10", False)),
            stake_scale_month_07=float(payload.get("stake_scale_month_07", 1.0)),
            stake_scale_month_08=float(payload.get("stake_scale_month_08", 1.0)),
            stake_scale_month_09=float(payload.get("stake_scale_month_09", 1.0)),
            stake_scale_month_10=float(payload.get("stake_scale_month_10", 1.0)),
            apply_mode=apply_mode,
        )


@dataclass(frozen=True, slots=True)
class PresetGatedMetrics:
    """ゲート適用後のプリセット指標."""

    preset_key: PresetKey
    slices: dict[str, dict[str, Any]]
    purchase_rate: float
    n_bets: int

    def recovery_pct(self, slice_id: str) -> float | None:
        row = self.slices.get(slice_id)
        if not row:
            return None
        val = row.get("recovery_rate_pct")
        return float(val) if isinstance(val, (int, float)) else None


def _volume_v2_cache_filenames() -> dict[PresetKey, str]:
    """volume_v2 購入 CSV ファイル名 (lazy import で循環参照を避ける)."""
    from vanguard.analysis.stage1_deploy_standard_volume_v2_full_window_eval import VOLUME_V2_CACHE_FILENAMES

    return VOLUME_V2_CACHE_FILENAMES


def cache_filenames_for_profile(cache_profile: CacheProfile) -> dict[PresetKey, str]:
    """キャッシュプロファイルに対応する CSV ファイル名を返す."""
    if cache_profile == "volume_v2":
        return _volume_v2_cache_filenames()
    return dict(PRESET_CACHE_FILENAMES)


def default_cache_root_for_profile(cache_profile: CacheProfile) -> Path:
    """キャッシュプロファイルの既定 root を返す."""
    if cache_profile == "volume_v2":
        return DEFAULT_VOLUME_V2_CACHE_ROOT
    return DEFAULT_CACHE_ROOT


def resolve_cache_paths(
    *,
    cache_root: Path | None = None,
    cache_profile: CacheProfile = "fpa009",
    cache_filenames: dict[PresetKey, str] | None = None,
) -> dict[PresetKey, Path]:
    """キャッシュプロファイル · root から 3 系 CSV パスを解決する."""
    root = cache_root or default_cache_root_for_profile(cache_profile)
    filenames = cache_filenames or cache_filenames_for_profile(cache_profile)
    return {key: root / filenames[key] for key in filenames}


def default_cache_paths(cache_root: Path = DEFAULT_CACHE_ROOT) -> dict[PresetKey, Path]:
    """PG-1.5 キャッシュ CSV の既定パスを返す."""
    return resolve_cache_paths(cache_root=cache_root, cache_profile="fpa009")


def load_triple_preset_purchased_cache(
    cache_paths: dict[PresetKey, Path] | None = None,
) -> dict[PresetKey, pd.DataFrame]:
    """3 系購入 CSV を読み込む."""
    paths = cache_paths or default_cache_paths()
    loaded: dict[PresetKey, pd.DataFrame] = {}
    for key, path in paths.items():
        if not path.is_file():
            msg = f"購入キャッシュが無い: {path} — PG-1.5 を先に実行すること"
            raise FileNotFoundError(msg)
        loaded[key] = pd.read_csv(path)
    return loaded


def _gated_row_mask(frame: pd.DataFrame, apply_mode: ApplyMode) -> pd.Series:
    """apply_mode に応じ、ゲートを掛ける行のマスクを返す."""
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    if apply_mode == "global":
        return pd.Series(True, index=frame.index)
    if apply_mode == "year_2025_only":
        return dates.dt.year == 2025
    if apply_mode == "year_2026_only":
        return dates.dt.year == 2026
    return (dates >= pd.Timestamp("2025-07-01")) & (dates <= pd.Timestamp("2025-09-30"))


def apply_preset_postpurchase_gate(
    purchased: pd.DataFrame,
    config: PresetGateConfig,
) -> pd.DataFrame:
    """年次限定付き購入後ゲートを 1 プリセットの購入行に適用する."""
    if purchased.empty:
        return purchased.iloc[0:0].copy()

    frame = purchased.copy()
    if "race_date" not in frame.columns:
        return frame

    gated_mask = _gated_row_mask(frame, config.apply_mode)

    inner = GateScenario(
        key="postpurchase_gate",
        label="postpurchase_gate",
        excluded_odds_bands=config.excluded_odds_bands(),
        excluded_months=config.effective_halt_months(),
        stake_scale_by_month=config.stake_scale_by_month(),
    )

    gated_part = apply_gate_scenario(frame.loc[gated_mask].copy(), inner)
    untouched = frame.loc[~gated_mask].copy()
    if gated_part.empty and untouched.empty:
        return frame.iloc[0:0].copy()
    if gated_part.empty:
        return untouched.reset_index(drop=True)
    if untouched.empty:
        return gated_part.reset_index(drop=True)
    return pd.concat([gated_part, untouched], ignore_index=True)


def evaluate_preset_gated_metrics(
    purchased: pd.DataFrame,
    config: PresetGateConfig,
    *,
    preset_key: PresetKey,
    n_total_races: int = PERFORMANCE_AUDIT_N_RACES,
) -> PresetGatedMetrics:
    """ゲート適用後のスライス指標と購入率を算出する."""
    gated = apply_preset_postpurchase_gate(purchased, config)
    slices: dict[str, dict[str, Any]] = {}
    for slice_id, slice_label, start, end in METRIC_SLICES:
        subset = _filter_purchased_by_dates(gated, start=start, end=end)
        summary = _aggregate_purchased_slice(subset)
        slices[slice_id] = {
            "slice_id": slice_id,
            "slice_label": slice_label,
            "period": {"start": start, "end": end},
            **summary,
        }
    n_races = int(gated["race_id"].nunique()) if not gated.empty and "race_id" in gated.columns else 0
    purchase_rate = float(n_races / n_total_races) if n_total_races > 0 else 0.0
    return PresetGatedMetrics(
        preset_key=preset_key,
        slices=slices,
        purchase_rate=purchase_rate,
        n_bets=len(gated),
    )


def compute_preset_pairwise_stats(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
) -> list[dict[str, Any]]:
    """プリセット間の I01 重複 · I02 相関を算出する."""
    keys = sorted(purchased_by_key.keys())
    bet_keys = {k: bet_selection_keys(purchased_by_key[k]) for k in keys}
    rows: list[dict[str, Any]] = []
    for a, b in combinations(keys, 2):
        overlap = bet_overlap_metrics(bet_keys[a], bet_keys[b])
        corr = pearson_return_correlation(purchased_by_key[a], purchased_by_key[b])
        rows.append(
            {
                "a": a,
                "b": b,
                "label": f"{PRESET_LABELS.get(a, a)} vs {PRESET_LABELS.get(b, b)}",
                "bet_overlap": overlap,
                "return_correlation": corr,
                "overlap_pct_of_a": overlap.get("overlap_pct_of_a"),
                "overlap_pct_of_b": overlap.get("overlap_pct_of_b"),
            }
        )
    return rows


def _roi_penalty(roi_pct: float | None, target: float = ROI_TARGET_PCT) -> float:
    if roi_pct is None:
        return 25.0
    if roi_pct >= target:
        return 0.0
    ratio = max(0.0, roi_pct / target)
    return (1.0 - ratio) ** 2 * 12.0


def g_pr_product_order(
    pr_foc: float,
    pr_std: float,
    pr_def: float,
    *,
    require_focus_first: bool = True,
) -> bool:
    """製品 G-PR 順位: focus > standard > defensive (デフォルト).

    ``require_focus_first=False`` のときは **標準 > 利益最大** も充足とみなす (PG-9 標準新設計 lane)。
    別券種が標準未満であることのみ要求する。
    """
    if require_focus_first:
        return pr_foc > pr_std > pr_def
    return pr_std > pr_def


def g_band_met(metrics_by_preset: dict[PresetKey, PresetGatedMetrics]) -> bool:
    """3 系すべてが PRESET_PR_REFERENCE_BANDS 内に収まるか."""
    for key in PRODUCTION_PRESET_KEYS:
        low, high = PRESET_PR_REFERENCE_BANDS[key]
        pr = metrics_by_preset[key].purchase_rate
        if not (low <= pr <= high):
            return False
    return True


def purchase_rate_band_penalty(purchase_rate: float, preset_key: PresetKey) -> tuple[float, float]:
    """購入率と参照帯の差分に基づく (penalty, bonus) を返す."""
    low, high = PRESET_PR_REFERENCE_BANDS[preset_key]
    if low <= purchase_rate <= high:
        return 0.0, G_BAND_BONUS
    if purchase_rate < low:
        return (low - purchase_rate) * G_BAND_PENALTY_SCALE, 0.0
    return (purchase_rate - high) * G_BAND_PENALTY_SCALE, 0.0


def baseline_from_gated_metrics(metrics_by_preset: dict[PresetKey, PresetGatedMetrics]) -> ScoringBaseline:
    """PresetGatedMetrics からスコアリング用 baseline 辞書を組み立てる."""
    baseline: ScoringBaseline = {}
    for key, metrics in metrics_by_preset.items():
        baseline[key] = {
            "purchase_rate": metrics.purchase_rate,
            "overall_recovery_rate_pct": metrics.recovery_pct("overall") or 0.0,
            "year_2025_recovery_rate_pct": metrics.recovery_pct("year_2025") or 0.0,
            "year_2026_ytd_recovery_rate_pct": metrics.recovery_pct("year_2026_ytd") or 0.0,
        }
    return baseline


def compute_no_gate_baseline_from_cache(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    *,
    n_total_races: int = PERFORMANCE_AUDIT_N_RACES,
) -> ScoringBaseline:
    """identity ゲート (無フィルタ) でキャッシュから volume_v2 no-gate baseline を算出する."""
    metrics = {
        key: evaluate_preset_gated_metrics(
            purchased,
            PresetGateConfig(),
            preset_key=key,
            n_total_races=n_total_races,
        )
        for key, purchased in purchased_by_key.items()
    }
    return baseline_from_gated_metrics(metrics)


def identity_gate_trial_params() -> dict[str, Any]:
    """全プリセット無フィルタ (identity) の trial params を返す."""
    params: dict[str, Any] = {}
    odds_suffixes = ("under_3", "3_5", "5_10", "10_20", "20_plus")
    for prefix in ("standard", "focus", "defensive"):
        for month in SEARCH_SPACE_MONTHS:
            params[f"{prefix}_halt_month_{month:02d}"] = False
            params[f"{prefix}_stake_scale_month_{month:02d}"] = 1.0
        for suffix in odds_suffixes:
            params[f"{prefix}_exclude_odds_{suffix}"] = False
        params[f"{prefix}_apply_mode"] = "global"
    return params


def _resolve_scoring_baseline(
    scoring_baseline: ScoringBaseline | None,
    *,
    purchased_by_key: dict[PresetKey, pd.DataFrame] | None = None,
) -> ScoringBaseline:
    if scoring_baseline is not None:
        return scoring_baseline
    return FPA009_BASELINE


def _g_pr_order_adjustments(pr_foc: float, pr_std: float, pr_def: float) -> tuple[float, float]:
    """製品 G-PR 順位に基づく (bonus, penalty)."""
    if g_pr_product_order(pr_foc, pr_std, pr_def):
        bonus = G_PR_ORDER_BONUS
        bonus += 1.5 * (pr_foc - pr_std) * 100.0
        bonus += 0.8 * (pr_std - pr_def) * 100.0
        return bonus, 0.0
    penalty = G_PR_ORDER_PENALTY
    if pr_foc <= pr_std:
        penalty += (pr_std - pr_foc) * 40.0
    if pr_std <= pr_def:
        penalty += (pr_def - pr_std) * 40.0
    return 0.0, penalty


def compute_trial_objective_score(
    metrics_by_preset: dict[PresetKey, PresetGatedMetrics],
    pairwise: list[dict[str, Any]],
    *,
    objective_mode: ObjectiveMode = "v2_roi",
    scoring_baseline: ScoringBaseline | None = None,
) -> float:
    """多目的スコア (Tier S 志向 · 1 スカラー)."""
    baseline_map = _resolve_scoring_baseline(scoring_baseline)
    keys: tuple[PresetKey, ...] = ("standard", "focus", "defensive")
    overall_rois: list[float | None] = []
    roi_vals_for_min: list[float] = []
    penalty = 0.0
    band_bonus = 0.0

    min_pr_ratio = (
        MIN_PURCHASE_RATE_RATIO_VS_FPA009_V3 if objective_mode == "v3_g_band" else MIN_PURCHASE_RATE_RATIO_VS_FPA009
    )
    pr_ratio_scale = V3_FPA009_RATIO_PENALTY_SCALE if objective_mode == "v3_g_band" else 40.0

    for key in keys:
        m = metrics_by_preset[key]
        roi = m.recovery_pct("overall")
        overall_rois.append(roi)
        n_races = int((m.slices.get("overall") or {}).get("n_races", 0))
        baseline_pr = baseline_map[key]["purchase_rate"]
        pr_ratio = m.purchase_rate / baseline_pr if baseline_pr > 0.0 else 0.0

        if pr_ratio < min_pr_ratio:
            penalty += (min_pr_ratio - pr_ratio) * pr_ratio_scale
        if n_races < MIN_OVERALL_RACES_FOR_TRUSTED_ROI:
            shortfall = MIN_OVERALL_RACES_FOR_TRUSTED_ROI - n_races
            penalty += shortfall * 0.15
            roi_for_min = min(roi or 0.0, baseline_map[key]["overall_recovery_rate_pct"])
            roi_vals_for_min.append(roi_for_min)
        else:
            roi_vals_for_min.append(roi if roi is not None else 0.0)

        for slice_id in ("overall", "year_2025", "year_2026_ytd"):
            penalty += _roi_penalty(m.recovery_pct(slice_id))
        baseline = baseline_map[key]
        roi_2026 = m.recovery_pct("year_2026_ytd")
        baseline_2026 = baseline["year_2026_ytd_recovery_rate_pct"]
        if roi_2026 is not None and roi_2026 < baseline_2026:
            penalty += (baseline_2026 - roi_2026) * 0.08

        if objective_mode == "v3_g_band":
            band_pen, band_bon = purchase_rate_band_penalty(m.purchase_rate, key)
            penalty += band_pen
            band_bonus += band_bon

    min_roi = min(roi_vals_for_min)
    pr_std = metrics_by_preset["standard"].purchase_rate
    pr_foc = metrics_by_preset["focus"].purchase_rate
    pr_def = metrics_by_preset["defensive"].purchase_rate
    pr_bonus, pr_penalty = _g_pr_order_adjustments(pr_foc, pr_std, pr_def)
    if objective_mode == "v2_roi":
        pr_bonus = 0.2 * (pr_foc - pr_std) * 100.0 if pr_foc > pr_std else 0.0

    corr_penalty = 0.0
    for row in pairwise:
        corr = row.get("return_correlation")
        if isinstance(corr, (int, float)) and abs(float(corr)) >= CORR_THRESHOLD:
            corr_penalty += (abs(float(corr)) - CORR_THRESHOLD) * 25.0
        ov_a = row.get("overlap_pct_of_a")
        if isinstance(ov_a, (int, float)) and float(ov_a) >= OVERLAP_THRESHOLD:
            corr_penalty += (float(ov_a) - OVERLAP_THRESHOLD) * 15.0

    n_above_100 = sum(1 for r in overall_rois if r is not None and r >= ROI_TARGET_PCT)
    tier_bonus = 5.0 if n_above_100 >= 2 else (1.0 if n_above_100 == 1 else 0.0)
    roi_bonus = n_above_100 * 2.0

    score = min_roi + roi_bonus + tier_bonus + pr_bonus + band_bonus - penalty - pr_penalty - corr_penalty
    return float(score)


def _roi_meets_target(roi_pct: float | None) -> bool:
    return roi_pct is not None and roi_pct >= ROI_TARGET_PCT


def assign_adoption_tier(
    metrics_by_preset: dict[PresetKey, PresetGatedMetrics],
    pairwise: list[dict[str, Any]],
    *,
    scoring_baseline: ScoringBaseline | None = None,
) -> AdoptionTier:
    """§0.6 採用検討段階を付与する."""
    baseline_map = _resolve_scoring_baseline(scoring_baseline)
    keys: tuple[PresetKey, ...] = ("standard", "focus", "defensive")

    g_roi = all(_roi_meets_target(metrics_by_preset[k].recovery_pct("overall")) for k in keys)
    g_year = all(
        _roi_meets_target(metrics_by_preset[k].recovery_pct("year_2025"))
        and _roi_meets_target(metrics_by_preset[k].recovery_pct("year_2026_ytd"))
        for k in keys
    )
    pr_std = metrics_by_preset["standard"].purchase_rate
    pr_foc = metrics_by_preset["focus"].purchase_rate
    pr_def = metrics_by_preset["defensive"].purchase_rate
    g_pr = g_pr_product_order(pr_foc, pr_std, pr_def)

    g_corr = True
    for row in pairwise:
        corr = row.get("return_correlation")
        if isinstance(corr, (int, float)) and abs(float(corr)) >= CORR_THRESHOLD:
            g_corr = False
        ov_a = row.get("overlap_pct_of_a")
        if isinstance(ov_a, (int, float)) and float(ov_a) >= OVERLAP_THRESHOLD:
            g_corr = False

    if g_roi and g_year and g_pr and g_corr:
        return "S"
    if g_roi and g_year and (not g_pr or not g_corr):
        return "A"

    n_roi = sum(1 for k in keys if _roi_meets_target(metrics_by_preset[k].recovery_pct("overall")))
    worse_than_baseline = False
    for k in keys:
        roi = metrics_by_preset[k].recovery_pct("overall")
        if roi is not None and roi < baseline_map[k]["overall_recovery_rate_pct"]:
            worse_than_baseline = True
            break
    improved_count = 0
    for k in keys:
        roi = metrics_by_preset[k].recovery_pct("overall")
        if roi is not None and roi > baseline_map[k]["overall_recovery_rate_pct"]:
            improved_count += 1

    if n_roi >= 2 and not worse_than_baseline:
        return "B"
    if n_roi == 1 and improved_count >= 1:
        return "C"
    return "—"


def suggest_preset_gate_config(trial: object, prefix: PresetKey) -> PresetGateConfig:
    """Optuna trial から 1 プリセット分のゲート設定を提案する."""
    import optuna

    t = cast(optuna.Trial, trial)
    halt: dict[int, bool] = {}
    stake: dict[int, float] = {}
    for month in SEARCH_SPACE_MONTHS:
        halt[month] = bool(t.suggest_categorical(f"{prefix}_halt_month_{month:02d}", [False, True]))
        stake[month] = float(
            t.suggest_categorical(f"{prefix}_stake_scale_month_{month:02d}", list(STAKE_SCALE_CHOICES))
        )
    return PresetGateConfig(
        exclude_odds_under_3=bool(t.suggest_categorical(f"{prefix}_exclude_odds_under_3", [False, True])),
        exclude_odds_3_5=bool(t.suggest_categorical(f"{prefix}_exclude_odds_3_5", [False, True])),
        exclude_odds_5_10=bool(t.suggest_categorical(f"{prefix}_exclude_odds_5_10", [False, True])),
        exclude_odds_10_20=bool(t.suggest_categorical(f"{prefix}_exclude_odds_10_20", [False, True])),
        exclude_odds_20_plus=bool(t.suggest_categorical(f"{prefix}_exclude_odds_20_plus", [False, True])),
        halt_month_07=halt[7],
        halt_month_08=halt[8],
        halt_month_09=halt[9],
        halt_month_10=halt[10],
        stake_scale_month_07=stake[7],
        stake_scale_month_08=stake[8],
        stake_scale_month_09=stake[9],
        stake_scale_month_10=stake[10],
        apply_mode=cast(ApplyMode, t.suggest_categorical(f"{prefix}_apply_mode", list(APPLY_MODE_CHOICES))),
    )


def gate_config_from_trial_params(params: dict[str, Any], prefix: PresetKey) -> PresetGateConfig:
    """保存済み trial params からゲート設定を復元する (v1 互換)."""
    halt: dict[int, bool] = {}
    stake: dict[int, float] = {}
    for month in SEARCH_SPACE_MONTHS:
        halt[month] = bool(params.get(f"{prefix}_halt_month_{month:02d}", False))
        stake[month] = float(params.get(f"{prefix}_stake_scale_month_{month:02d}", 1.0))
    return PresetGateConfig(
        exclude_odds_under_3=bool(params.get(f"{prefix}_exclude_odds_under_3", False)),
        exclude_odds_3_5=bool(params.get(f"{prefix}_exclude_odds_3_5", False)),
        exclude_odds_5_10=bool(params.get(f"{prefix}_exclude_odds_5_10", False)),
        exclude_odds_10_20=bool(params.get(f"{prefix}_exclude_odds_10_20", False)),
        exclude_odds_20_plus=bool(params.get(f"{prefix}_exclude_odds_20_plus", False)),
        halt_month_07=halt[7],
        halt_month_08=halt[8],
        halt_month_09=halt[9],
        halt_month_10=halt[10],
        stake_scale_month_07=stake[7],
        stake_scale_month_08=stake[8],
        stake_scale_month_09=stake[9],
        stake_scale_month_10=stake[10],
        apply_mode=cast(ApplyMode, params.get(f"{prefix}_apply_mode", "global")),
    )


def load_pg3_trial_gate_bundle(
    optuna_json_path: Path,
    *,
    trial_number: int = 200,
) -> tuple[dict[PresetKey, PresetGateConfig], dict[str, Any]]:
    """PG-3 Optuna JSON から指定 trial の 3 系ゲート設定を読み込む."""
    if not optuna_json_path.is_file():
        msg = f"PG-3 Optuna JSON が無い: {optuna_json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(optuna_json_path.read_text(encoding="utf-8"))
    best_raw = payload.get("best_trial")
    best = cast(dict[str, Any], best_raw) if isinstance(best_raw, dict) else {}
    if int(best.get("number", -1)) != trial_number:
        trials = payload.get("trials")
        trial_list = trials if isinstance(trials, list) else []
        matched: dict[str, Any] | None = None
        for row in trial_list:
            if not isinstance(row, dict):
                continue
            if int(row.get("number", -1)) == trial_number:
                matched = cast(dict[str, Any], row)
                break
        if matched is None:
            msg = f"trial #{trial_number} が Optuna JSON に無い: {optuna_json_path}"
            raise ValueError(msg)
        best = matched

    gate_configs_raw = best.get("gate_configs")
    if isinstance(gate_configs_raw, dict):
        configs: dict[PresetKey, PresetGateConfig] = {}
        for key in ("standard", "focus", "defensive"):
            row = gate_configs_raw.get(key)
            if not isinstance(row, dict):
                msg = f"trial #{trial_number} に {key} gate_configs が無い"
                raise ValueError(msg)
            configs[key] = PresetGateConfig.from_dict(cast(dict[str, Any], row))
    else:
        params_raw = best.get("params")
        params = cast(dict[str, Any], params_raw) if isinstance(params_raw, dict) else {}
        configs = cast(
            dict[PresetKey, PresetGateConfig],
            {key: gate_config_from_trial_params(params, key) for key in ("standard", "focus", "defensive")},
        )

    return configs, best


def _find_trial_record(payload: dict[str, Any], trial_number: int) -> dict[str, Any]:
    """Optuna JSON から trial 番号に一致するレコードを探す."""
    best_raw = payload.get("best_trial")
    best = cast(dict[str, Any], best_raw) if isinstance(best_raw, dict) else {}
    if int(best.get("number", -1)) == trial_number:
        return best

    for key in ("trials", "trial_summaries"):
        rows = payload.get(key)
        trial_list = rows if isinstance(rows, list) else []
        for row in trial_list:
            if not isinstance(row, dict):
                continue
            row_number = row.get("number", row.get("trial"))
            if int(row_number if row_number is not None else -1) == trial_number:
                return cast(dict[str, Any], row)

    msg = f"trial #{trial_number} が Optuna JSON に無い"
    raise ValueError(msg)


def load_pg3_trial_params(optuna_json_path: Path, trial_number: int) -> dict[str, Any]:
    """PG-3 Optuna JSON から指定 trial の params を enqueue 用に返す."""
    if not optuna_json_path.is_file():
        msg = f"PG-3 Optuna JSON が無い: {optuna_json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(optuna_json_path.read_text(encoding="utf-8"))
    record = _find_trial_record(payload, trial_number)
    params_raw = record.get("params")
    if not isinstance(params_raw, dict):
        msg = f"trial #{trial_number} に params が無い: {optuna_json_path}"
        raise ValueError(msg)
    return cast(dict[str, Any], params_raw)


def describe_search_space(*, objective_mode: ObjectiveMode = "v2_roi") -> dict[str, Any]:
    """探索空間のメタ情報を返す."""
    version = SEARCH_SPACE_VERSION_G_BAND if objective_mode == "v3_g_band" else SEARCH_SPACE_VERSION
    space: dict[str, Any] = {
        "version": version,
        "objective_mode": objective_mode,
        "odds_bands": [
            ODDS_BAND_UNDER_3,
            ODDS_BAND_3_5,
            ODDS_BAND_5_10,
            ODDS_BAND_10_20,
            ODDS_BAND_20_PLUS,
        ],
        "halt_months": list(SEARCH_SPACE_MONTHS),
        "stake_scale_choices": list(STAKE_SCALE_CHOICES),
        "apply_modes": list(APPLY_MODE_CHOICES),
        "params_per_preset": (
            5  # odds exclude
            + len(SEARCH_SPACE_MONTHS)  # halt
            + len(SEARCH_SPACE_MONTHS)  # stake scale
            + 1  # apply_mode
        ),
        "min_purchase_rate_ratio_vs_fpa009": MIN_PURCHASE_RATE_RATIO_VS_FPA009,
        "min_overall_races_for_trusted_roi": MIN_OVERALL_RACES_FOR_TRUSTED_ROI,
        "stake_scale_zero_equals_halt": True,
    }
    if objective_mode == "v3_g_band":
        space["preset_pr_reference_bands"] = {k: list(v) for k, v in PRESET_PR_REFERENCE_BANDS.items()}
        space["g_pr_product_order"] = "focus > standard > defensive"
        space["min_purchase_rate_ratio_vs_fpa009_v3"] = MIN_PURCHASE_RATE_RATIO_VS_FPA009_V3
        space["g_band_penalty_scale"] = G_BAND_PENALTY_SCALE
        space["g_band_bonus"] = G_BAND_BONUS
    return space


def evaluate_trial_gate_bundle(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    configs: dict[PresetKey, PresetGateConfig],
    *,
    objective_mode: ObjectiveMode = "v2_roi",
    scoring_baseline: ScoringBaseline | None = None,
) -> tuple[dict[PresetKey, PresetGatedMetrics], list[dict[str, Any]], float, AdoptionTier]:
    """3 系ゲートを適用し指標 · 相関 · スコア · Tier を返す."""
    metrics: dict[PresetKey, PresetGatedMetrics] = {}
    gated_frames: dict[PresetKey, pd.DataFrame] = {}
    for key, purchased in purchased_by_key.items():
        config = configs[key]
        gated_frames[key] = apply_preset_postpurchase_gate(purchased, config)
        metrics[key] = evaluate_preset_gated_metrics(purchased, config, preset_key=key)
    pairwise = compute_preset_pairwise_stats(gated_frames)
    score = compute_trial_objective_score(
        metrics,
        pairwise,
        objective_mode=objective_mode,
        scoring_baseline=scoring_baseline,
    )
    tier = assign_adoption_tier(metrics, pairwise, scoring_baseline=scoring_baseline)
    return metrics, pairwise, score, tier


def _metrics_to_dict(metrics: dict[PresetKey, PresetGatedMetrics]) -> dict[str, Any]:
    return {
        key: {
            "preset_key": m.preset_key,
            "purchase_rate": m.purchase_rate,
            "n_bets": m.n_bets,
            "slices": m.slices,
            "overall_recovery_rate_pct": m.recovery_pct("overall"),
            "year_2025_recovery_rate_pct": m.recovery_pct("year_2025"),
            "year_2026_ytd_recovery_rate_pct": m.recovery_pct("year_2026_ytd"),
        }
        for key, m in metrics.items()
    }


def run_postpurchase_gate_optuna(
    *,
    cache_paths: dict[PresetKey, Path] | None = None,
    cache_profile: CacheProfile = "fpa009",
    cache_root: Path | None = None,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str | None = None,
    objective_mode: ObjectiveMode = "v2_roi",
    warm_start_json: Path | None = None,
    warm_start_trial_number: int = 200,
    enqueue_identity_gate_trial: bool = False,
    scoring_baseline: ScoringBaseline | None = None,
    output_json_name: str | None = None,
) -> dict[str, Any]:
    """3 系購入後ゲート Optuna を実行し JSON を保存する."""
    import optuna

    resolved_cache_paths = cache_paths or resolve_cache_paths(cache_root=cache_root, cache_profile=cache_profile)
    purchased_by_key = load_triple_preset_purchased_cache(resolved_cache_paths)
    output_root.mkdir(parents=True, exist_ok=True)

    baseline_source = "fpa009_fixed"
    resolved_baseline = scoring_baseline
    if cache_profile == "volume_v2" and resolved_baseline is None:
        resolved_baseline = compute_no_gate_baseline_from_cache(purchased_by_key)
        baseline_source = "volume_v2_no_gate_from_cache"

    if study_name is None:
        study_name = (
            OPTUNA_STUDY_NAME_V3_G_BAND_VOLUME_V2
            if cache_profile == "volume_v2" and objective_mode == "v3_g_band"
            else OPTUNA_STUDY_NAME
        )

    if output_json_name is None:
        if cache_profile == "volume_v2" and objective_mode == "v3_g_band":
            output_json_name = DEFAULT_OUTPUT_JSON_NAME_V3_G_BAND_VOLUME_V2
        else:
            output_json_name = (
                DEFAULT_OUTPUT_JSON_NAME_V3_G_BAND if objective_mode == "v3_g_band" else DEFAULT_OUTPUT_JSON_NAME
            )

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        configs: dict[PresetKey, PresetGateConfig] = {
            key: suggest_preset_gate_config(trial, key) for key in ("standard", "focus", "defensive")
        }
        metrics, pairwise, score, tier = evaluate_trial_gate_bundle(
            purchased_by_key,
            configs,
            objective_mode=objective_mode,
            scoring_baseline=resolved_baseline,
        )
        pr_foc = metrics["focus"].purchase_rate
        pr_std = metrics["standard"].purchase_rate
        pr_def = metrics["defensive"].purchase_rate
        trial.set_user_attr("tier", tier)
        trial.set_user_attr("g_band_met", g_band_met(metrics))
        trial.set_user_attr("g_pr_product_order", g_pr_product_order(pr_foc, pr_std, pr_def))
        trial.set_user_attr("gate_configs", {k: v.to_dict() for k, v in configs.items()})
        trial.set_user_attr("per_preset_metrics", _metrics_to_dict(metrics))
        trial.set_user_attr("pairwise", pairwise)
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "tier": tier,
                "g_band_met": g_band_met(metrics),
                "g_pr_product_order": g_pr_product_order(pr_foc, pr_std, pr_def),
                "params": dict(trial.params),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=study_name, sampler=sampler)

    if enqueue_identity_gate_trial:
        study.enqueue_trial(identity_gate_trial_params())
        logger.info("postpurchase_gate_optuna_identity_gate_enqueued")

    if warm_start_json is not None:
        warm_params = load_pg3_trial_params(warm_start_json, warm_start_trial_number)
        study.enqueue_trial(warm_params)
        logger.info(
            "postpurchase_gate_optuna_warm_start",
            warm_start_json=str(warm_start_json),
            warm_start_trial_number=warm_start_trial_number,
        )

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_configs: dict[PresetKey, PresetGateConfig] = {
        key: gate_config_from_trial_params(best_trial.params, key) for key in ("standard", "focus", "defensive")
    }
    best_metrics, best_pairwise, best_score, best_tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        best_configs,
        objective_mode=objective_mode,
        scoring_baseline=resolved_baseline,
    )
    best_pr_foc = best_metrics["focus"].purchase_rate
    best_pr_std = best_metrics["standard"].purchase_rate
    best_pr_def = best_metrics["defensive"].purchase_rate
    best_g_band_met = g_band_met(best_metrics)
    best_g_pr_product_order = g_pr_product_order(best_pr_foc, best_pr_std, best_pr_def)

    tier_groups: dict[str, list[dict[str, Any]]] = {t: [] for t in ("S", "A", "B", "C", "—")}
    for row in trial_summaries:
        tier_key = str(row.get("tier", "—"))
        if tier_key in tier_groups:
            tier_groups[tier_key].append(row)
    for tier_key in tier_groups:
        tier_groups[tier_key] = sorted(tier_groups[tier_key], key=lambda r: float(r.get("score", 0.0)), reverse=True)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "post_purchase_gate_optuna_no_milp_replay",
        "objective_mode": objective_mode,
        "input_cache_profile": cache_profile,
        "search_space": describe_search_space(objective_mode=objective_mode),
        "cache_paths": {k: str(resolved_cache_paths[k]) for k in resolved_cache_paths},
        "fpa009_baseline": FPA009_BASELINE,
        "scoring_baseline": resolved_baseline,
        "scoring_baseline_source": baseline_source,
        "preset_pr_reference_bands": {k: list(v) for k, v in PRESET_PR_REFERENCE_BANDS.items()},
        "n_trials": n_trials,
        "seed": seed,
        "study_name": study_name,
        "warm_start_json": str(warm_start_json) if warm_start_json is not None else None,
        "warm_start_trial_number": warm_start_trial_number if warm_start_json is not None else None,
        "enqueue_identity_gate_trial": enqueue_identity_gate_trial,
        "g_band_met": best_g_band_met,
        "g_pr_product_order": best_g_pr_product_order,
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "tier": best_tier,
            "g_band_met": best_g_band_met,
            "g_pr_product_order": best_g_pr_product_order,
            "params": dict(best_trial.params),
            "gate_configs": {k: v.to_dict() for k, v in best_configs.items()},
            "per_preset_metrics": _metrics_to_dict(best_metrics),
            "pairwise": best_pairwise,
        },
        "plateau": plateau,
        "correlation_matrix": best_pairwise,
        "per_preset_metrics": _metrics_to_dict(best_metrics),
        "tier_summary": {tier: {"count": len(rows), "top_trials": rows[:10]} for tier, rows in tier_groups.items()},
        "trial_summaries": trial_summaries,
    }
    json_path = output_root / output_json_name
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "postpurchase_gate_optuna_complete",
        json_path=str(json_path),
        best_score=best_score,
        best_tier=best_tier,
        objective_mode=objective_mode,
        g_band_met=best_g_band_met,
        g_pr_product_order=best_g_pr_product_order,
    )
    artifact["json_path"] = str(json_path)
    return artifact
