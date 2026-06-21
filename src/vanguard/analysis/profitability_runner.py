"""利益見積もりバックテスト実行ランナー.

TOML 設定を入力に、以下を一気通貫で実行する。

1. バックテストデータ構築
2. Walk-Forward 予測
3. EV 閾値 + スリッページシナリオ評価
4. 成果物(CSV/Markdown/JSON)出力
"""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, cast

import numpy as np
import pandas as pd
import structlog
from pydantic import BaseModel, Field, field_validator, model_validator

from vanguard.analysis.data_loader import (
    _merge_place_payouts,
    _merge_win_payouts,
    build_backtest_dataframe,
    load_payouts,
    load_race_entries,
)
from vanguard.analysis.decision_dataset import merge_db_pre_race_odds_snapshot_into_predictions
from vanguard.analysis.features import build_features
from vanguard.analysis.metrics_utils import compute_drawdown, compute_sharpe_ratio
from vanguard.analysis.model import (
    CalibrationMethod,
    EnsembleMode,
    FoldResult,
    ModelArtifacts,
    RankingAuxMode,
    Stage1Classifier,
    TreeEnsembleBlendConfig,
    WalkForwardResult,
    _ensemble_tree_weights,
    mean_diverse_leg_logloss_over_folds,
    mean_diverse_meta_coef_by_layer,
    mean_diverse_meta_intercept,
    run_walk_forward,
)
from vanguard.analysis.pandas_datetime import as_normalized_timestamp
from vanguard.analysis.regime_metrics import RegimeMetrics, RegimeThresholds
from vanguard.analysis.regime_metrics import run as run_regime_metrics
from vanguard.analysis.run_reproducibility_meta import build_run_reproducibility_meta, merge_run_meta
from vanguard.exceptions import DbConnectionError

logger = structlog.get_logger()

RunMode = Literal["odds_time_series_dependent", "odds_time_series_independent"]
StakingMode = Literal["fixed", "fractional_kelly", "halt"]
RaceAllocationMode = Literal["none", "ev_proportional", "equal"]
BetType = Literal["win", "place"]
StructuredCommentAblationMode = Literal[
    "all",
    "sc_only",
    "ta_only",
    "gap_only",
    "kb_only",
    "nk_only",
    "kb_nk_split",
    "custom",
]


class RunConfig(BaseModel):
    name: str
    mode: RunMode
    seed: int = 42
    prefer_minimal_dataset: bool = False
    allow_fallback_minimal_dataset: bool = True
    include_previous_features: bool = False
    include_prev_loss_features: bool = False
    include_body_weight_z_3runs: bool = False
    include_jockey_change_direction: bool = False
    include_distance_change_signed: bool = False
    include_style_consistency: bool = False
    include_rest_pattern: bool = False
    include_prev_time_delta: bool = False
    include_form_peak_index: bool = False
    include_optional_joins: bool = False
    include_discourse_features: bool = True
    include_structured_comment_features: bool = False
    include_expanded_stats: bool = True
    include_bloodline_features: bool = True
    include_course_features: bool = True
    include_mining_predictions: bool = True
    db_retry_count: int = 3
    db_retry_wait_seconds: float = 5.0
    db_statement_timeout_ms: int | None = None
    promote_models_to_canonical: bool = Field(
        default=False,
        description=(
            "Walk-Forward 完走後に run 配下 models に加え artifacts/models へも反映する。"
            "Shadow / ablation 既定は false — 採用確定 Run のみ true にすること。"
        ),
    )


class PeriodConfig(BaseModel):
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    fold_size_days: int = 30


class ModelConfig(BaseModel):
    calibration_method: CalibrationMethod = "isotonic"
    include_odds: bool = False
    allow_legacy_odds_lane: bool = False
    tier2: bool = True
    include_structured_comment: bool = False
    include_structured_comment_split: bool = False
    structured_comment_ablation: StructuredCommentAblationMode = "all"
    structured_comment_keep_features: list[str] = Field(default_factory=list)
    include_expanded: bool = False
    include_cross: bool = False
    include_sire_stats: bool = False
    include_synthetic: bool = False
    include_prev_k_pilot: bool = False
    include_prev_scalar_block: bool = True
    include_interval_days: bool = True
    include_prev_position: bool = True
    include_prev_last_3f: bool = True
    include_prev_speed_nishida: bool = True
    include_prev_loss_block: bool = False
    include_prev_loss_pace: bool = False
    include_prev_loss_normal: bool = False
    include_prev_loss_position: bool = False
    include_prev_loss_trouble: bool = False
    include_prev_loss_track_bias: bool = False
    include_prev_loss_condition: bool = False
    include_prev_loss_counts: bool = False
    # Gate 2 案 B: layer1_pure では one-hot 6 列を Layer1 に載せない。研究 ablation のみ true。
    allow_prev_loss_one_hot_layer1: bool = False
    include_mining: bool = False
    include_burden: bool = True
    lgbm_params: dict[str, float | int] = Field(default_factory=dict)
    roi_proxy_weight_mode: Literal["none", "linear", "sqrt"] = "none"
    roi_proxy_max_odds_clip: float = 30.0
    roi_proxy_normalize_weights: bool = True
    importance_audit_enabled: bool = False
    importance_audit_top_n: int = 20
    permutation_n_repeats: int = 3
    shap_sample_size: int = 5000
    ensemble: bool = False
    ensemble_lgbm_weight: float = 0.5
    ensemble_mode: EnsembleMode = "blend"
    catboost_params: dict[str, float | int] = Field(default_factory=dict)
    stage1_classifier: Stage1Classifier = "lightgbm"
    xgboost_params: dict[str, float | int] = Field(default_factory=dict)
    ensemble_include_xgboost: bool = False
    ensemble_catboost_share_of_secondary: float = 0.5
    ensemble_oof_stacking: bool = False
    ensemble_oof_stacking_inner_splits: int = Field(default=3, ge=2, le=8)
    ensemble_diverse_models: list[str] = Field(default_factory=list)
    ensemble_diverse_stacking: bool = False
    ensemble_diverse_oof_inner_splits: int = Field(default=3, ge=2, le=8)
    extra_trees_params: dict[str, float | int] = Field(default_factory=dict)
    mlp_params: dict[str, Any] = Field(default_factory=dict)
    ft_transformer_params: dict[str, Any] = Field(default_factory=dict)
    node_params: dict[str, Any] = Field(default_factory=dict)
    tabnet_params: dict[str, Any] = Field(default_factory=dict)
    ensemble_diverse_meta_c: float = Field(default=1.0, gt=0)
    ensemble_diverse_ridge_c: float = Field(default=1.0, gt=0)
    ranking_aux_mode: RankingAuxMode = "none"
    ranking_aux_weight: float = 0.0
    ranking_aux_target_col: Literal["target_win", "target_show"] = "target_win"
    layer1_pure: bool = Field(
        default=False,
        description=(
            "Layer1 純粋レーン (I1)。新規 backtest TOML は true と layer1_banned_features_json を明示すること。"
            "省略時 False はレガシー互換のための既定値である。"
        ),
    )
    layer1_banned_features_json: str | None = None
    bundle_db_pre_race_odds_in_predictions: bool = False
    db_pre_race_odds_snapshot_key: str = "t6"
    use_pre_race_odds_t6_for_layer1: bool = False
    layer1_t6_market_stage: Literal["i2_0", "i2_1", "i2_2", "i2_3", "i2_4"] = "i2_0"
    include_odds_trajectory_t2_to_t6: bool = False
    include_horse_pagerank: bool = Field(
        default=False,
        description="対戦ネットワーク PageRank 特徴 (EXP-AI-PR-01 ablation)。",
    )
    include_horse_nmf: bool = Field(
        default=False,
        description="NMF コース適性特徴 (EXP-AI-NMF-01 ablation)。",
    )

    @field_validator("db_pre_race_odds_snapshot_key")
    @classmethod
    def _validate_db_pre_race_odds_snapshot_key(cls, v: str) -> str:
        from vanguard.analysis.data_loader import _validate_snapshot_key

        return _validate_snapshot_key(v)

    @model_validator(mode="after")
    def _validate_prev_loss_block(self) -> ModelConfig:
        """P10: block ON 時は少なくとも 1 列をホワイトリストに含める."""
        if not self.include_prev_loss_block:
            return self
        selected = [
            self.include_prev_loss_pace,
            self.include_prev_loss_normal,
            self.include_prev_loss_position,
            self.include_prev_loss_trouble,
            self.include_prev_loss_track_bias,
            self.include_prev_loss_condition,
            self.include_prev_loss_counts,
        ]
        if not any(selected):
            msg = "include_prev_loss_block=true のとき P10 列フラグを 1 つ以上 true にすること"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _validate_layer1_pure(self) -> ModelConfig:
        """Layer1 純粋レーン: オッズ特徴オフと禁止リスト JSON の両方を強制する."""
        if self.layer1_pure:
            if self.include_odds:
                msg = "layer1_pure=true のとき model.include_odds は false である必要がある"
                raise ValueError(msg)
            if not (self.layer1_banned_features_json and str(self.layer1_banned_features_json).strip()):
                msg = "layer1_pure=true のとき layer1_banned_features_json を指定すること"
                raise ValueError(msg)
            if self.include_prev_loss_block and not self.allow_prev_loss_one_hot_layer1:
                one_hot_enabled = (
                    self.include_prev_loss_pace
                    or self.include_prev_loss_normal
                    or self.include_prev_loss_position
                    or self.include_prev_loss_trouble
                    or self.include_prev_loss_track_bias
                    or self.include_prev_loss_condition
                )
                if one_hot_enabled:
                    msg = (
                        "layer1_pure=true かつ Gate 2 案 B により prev_loss one-hot 6 列は Layer1 禁止である。"
                        "ablation 時のみ allow_prev_loss_one_hot_layer1=true を指定すること"
                    )
                    raise ValueError(msg)
        if not self.layer1_pure and self.include_odds:
            if not self.allow_legacy_odds_lane:
                msg = (
                    "include_odds=true のレガシー別枠レーンは "
                    "model.allow_legacy_odds_lane=true の明示 opt-in が必要である"
                )
                raise ValueError(msg)
            logger.info(
                "レガシー別枠レーン (include_odds=true · allow_legacy_odds_lane=true) を使用",
                include_odds=self.include_odds,
                layer1_pure=self.layer1_pure,
            )
        return self

    @model_validator(mode="after")
    def _validate_layer1_pure_no_market_features(self) -> ModelConfig:
        """layer1_pure 時は市場由来オッズ列・軌道列を TOML フラグで混在させない."""
        if not self.layer1_pure:
            return self
        market_stage_active = self.layer1_t6_market_stage != "i2_0"
        if self.include_odds_trajectory_t2_to_t6 or market_stage_active:
            msg = (
                "layer1_pure=true のとき市場由来特徴は同時指定不可。"
                " include_odds_trajectory_t2_to_t6=true または "
                f"layer1_t6_market_stage の market stage i2_* != i2_0 (現値={self.layer1_t6_market_stage!r})。"
                " 合成特徴フェーズ I2 (H16 等) の i2 とは無関係。"
            )
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _validate_layer1_t6_market_stage(self) -> ModelConfig:
        if self.layer1_t6_market_stage != "i2_0" and not self.use_pre_race_odds_t6_for_layer1:
            msg = (
                "layer1_t6_market_stage != i2_0 のとき use_pre_race_odds_t6_for_layer1=true が必要 "
                f"(stage={self.layer1_t6_market_stage})"
            )
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _validate_diverse_ensemble(self) -> ModelConfig:
        """P5-1: GBDT アンサンブル (ensemble) と異種スタックは同時に指定しない."""
        allowed = {"ridge", "extra_trees", "mlp", "ft_transformer", "node", "tabnet"}
        for name in self.ensemble_diverse_models:
            if name not in allowed:
                msg = f"未知の ensemble_diverse_models 脚: {name}"
                raise ValueError(msg)
        if self.ensemble_diverse_models:
            if self.ensemble:
                msg = "ensemble と ensemble_diverse_models は同時に指定できない"
                raise ValueError(msg)
            if not self.ensemble_diverse_stacking:
                msg = "ensemble_diverse_models には ensemble_diverse_stacking=true が必要である"
                raise ValueError(msg)
        if self.ensemble_diverse_stacking and not self.ensemble_diverse_models:
            msg = "ensemble_diverse_stacking には ensemble_diverse_models が必要である"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _validate_ensemble_lgbm_weight_vs_submodels(self) -> ModelConfig:
        """アンサンブル時、LGBM のブレンド重みが各副系以上であることを検証する (P4-1 T1-5).

        重みは `model._ensemble_tree_weights` と同一の定義である。
        """
        if self.ensemble_include_xgboost and not self.ensemble:
            msg = "ensemble_include_xgboost は ensemble=true のときのみ指定できる"
            raise ValueError(msg)
        if not self.ensemble:
            return self
        if self.ensemble_oof_stacking:
            return self
        w_lgb, w_cat, w_xgb = _ensemble_tree_weights(
            ensemble_lgbm_weight=self.ensemble_lgbm_weight,
            ensemble_catboost_share_of_secondary=self.ensemble_catboost_share_of_secondary,
            ensemble_include_xgboost=self.ensemble_include_xgboost,
        )
        tol = 1e-9
        if w_cat > tol and w_lgb + tol < w_cat:
            msg = (
                "ensemble 時、LightGBM のブレンド重みは CatBoost 以上である必要がある (P4-1 T1-5)。"
                f" w_lgb={w_lgb:.6f}, w_cat={w_cat:.6f}。"
                " ensemble_lgbm_weight または ensemble_catboost_share_of_secondary を見直すこと。"
            )
            raise ValueError(msg)
        if w_xgb > tol and w_lgb + tol < w_xgb:
            msg = (
                "ensemble 時、LightGBM のブレンド重みは XGBoost 以上である必要がある (P4-1 T1-5)。"
                f" w_lgb={w_lgb:.6f}, w_xgb={w_xgb:.6f}。"
                " ensemble_lgbm_weight または ensemble_catboost_share_of_secondary を見直すこと。"
            )
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _validate_ensemble_oof_stacking(self) -> ModelConfig:
        if self.ensemble_oof_stacking:
            if not self.ensemble:
                msg = "ensemble_oof_stacking は ensemble=true のときのみ指定できる"
                raise ValueError(msg)
            if self.ensemble_mode != "blend":
                msg = "ensemble_oof_stacking は ensemble_mode=blend のときのみ指定できる"
                raise ValueError(msg)
        return self


class StrategyConfig(BaseModel):
    bet_types: list[BetType] = cast(list[BetType], Field(default_factory=lambda: ["win"]))
    ev_thresholds: list[float] = Field(default_factory=lambda: [0.0, 0.02, 0.04, 0.06])
    odds_slippage_rates: list[float] = Field(default_factory=lambda: [0.0, 0.01, 0.03, 0.05])
    max_bets_per_race: int = 2
    min_odds: float = 1.1
    max_odds: float = 80.0
    entry_class_change_max: float | None = Field(
        default=None,
        description=(
            "設定時、class_change がこの値未満の馬のみシナリオ評価対象とする (shadow preset · 学習は全頭)。"
            "None のときフィルタなし。"
        ),
    )


class StakingConfig(BaseModel):
    mode: StakingMode = "fixed"
    initial_bankroll: int = 100_000
    fixed_bet_amount: int = 100
    kelly_fraction: float = 0.25
    race_allocation_mode: RaceAllocationMode = "ev_proportional"
    bet_type_budget_ratio: dict[str, float] = Field(default_factory=lambda: {"win": 1.0})
    max_bet_per_ticket: int = 1000
    max_bet_per_race: int = 3000
    max_bet_per_day: int = 30000


class AcceptanceConfig(BaseModel):
    min_roi: float = 1.03
    min_roi_under_slippage_3pct: float = 1.00
    max_drawdown: float = -0.30
    min_bets: int = 1000
    rolling_min_bets: int | None = None
    best_selection_roi_weight: float = 0.6
    best_selection_drawdown_weight: float = 0.3
    best_selection_bets_weight: float = 0.1
    enable_weight_sensitivity: bool = True
    estimated_live_alpha: float = 0.90
    sensitivity_profiles: dict[str, SensitivityProfileConfig] = Field(default_factory=dict)


class RegimeDecisionConfig(BaseModel):
    enabled: bool = False
    lookback_months: int = 3
    winter_highev_min_score: float = 70.0
    neutral_min_score: float = 45.0


class SensitivityProfileConfig(BaseModel):
    roi_weight: float
    drawdown_weight: float
    bets_weight: float


class ProfitabilityConfig(BaseModel):
    run: RunConfig
    period: PeriodConfig
    model: ModelConfig = Field(default_factory=ModelConfig)
    strategy: StrategyConfig = Field(default_factory=StrategyConfig)
    staking: StakingConfig = Field(default_factory=StakingConfig)
    acceptance: AcceptanceConfig = Field(default_factory=AcceptanceConfig)
    regime: RegimeDecisionConfig = Field(default_factory=RegimeDecisionConfig)


@dataclass
class ScenarioResult:
    bet_type: str
    slippage_rate: float
    ev_threshold: float
    n_bets: int
    n_hits: int
    hit_rate: float
    total_bet: int
    total_return: int
    total_profit: int
    roi: float
    max_drawdown: float
    sharpe_ratio: float = 0.0
    selection_score: float = 0.0


@dataclass(frozen=True)
class RollingAcceptanceReport:
    """ローリングカレンダ週窓ごとの採用ゲート集計 (統合最適化 M1 用)."""

    window_weeks: int
    n_windows: int
    n_pass: int
    n_fail: int
    min_bets_per_window: int
    first_failure_reasons: tuple[str, ...]


def load_config(path: Path) -> ProfitabilityConfig:
    """TOML 設定をロードする."""
    import tomllib

    cfg_dict = tomllib.loads(path.read_text(encoding="utf-8"))
    return ProfitabilityConfig.model_validate(cfg_dict)


def ensure_legacy_odds_run_name(cfg: ProfitabilityConfig) -> ProfitabilityConfig:
    """レガシーオッズレーン実行時に run.name へ LEGACY_ODDS マーカーを付与する (M-7)."""
    if not (cfg.model.include_odds and cfg.model.allow_legacy_odds_lane):
        return cfg
    if "LEGACY_ODDS" in cfg.run.name:
        return cfg
    return cfg.model_copy(update={"run": cfg.run.model_copy(update={"name": f"{cfg.run.name}_LEGACY_ODDS"})})


@dataclass(frozen=True)
class ProfitabilityCliOverrides:
    """CLI から TOML を一時上書きする (P4-5 seed/期間感度など)."""

    seed: int | None = None
    train_start: str | None = None
    train_end: str | None = None
    test_start: str | None = None
    test_end: str | None = None
    run_name_suffix: str = ""
    single_ev_threshold: float | None = None
    single_slippage_rate: float | None = None
    promote_models_to_canonical: bool | None = None


def apply_profitability_cli_overrides(
    cfg: ProfitabilityConfig, overrides: ProfitabilityCliOverrides
) -> ProfitabilityConfig:
    """`ProfitabilityCliOverrides` を反映した設定を返す (元インスタンスは変更しない)."""
    original_run_name = cfg.run.name
    run = cfg.run
    period = cfg.period
    strategy = cfg.strategy
    if overrides.seed is not None:
        run = run.model_copy(update={"seed": overrides.seed})
    if overrides.train_start is not None:
        period = period.model_copy(update={"train_start": overrides.train_start})
    if overrides.train_end is not None:
        period = period.model_copy(update={"train_end": overrides.train_end})
    if overrides.test_start is not None:
        period = period.model_copy(update={"test_start": overrides.test_start})
    if overrides.test_end is not None:
        period = period.model_copy(update={"test_end": overrides.test_end})
    if overrides.promote_models_to_canonical is not None:
        run = run.model_copy(update={"promote_models_to_canonical": overrides.promote_models_to_canonical})
    ev_one = overrides.single_ev_threshold
    slip_one = overrides.single_slippage_rate
    if (ev_one is None) ^ (slip_one is None):
        msg = "single_ev_threshold と single_slippage_rate は両方指定するか両方省略すること"
        raise ValueError(msg)
    if ev_one is not None and slip_one is not None:
        strategy = strategy.model_copy(
            update={
                "ev_thresholds": [float(ev_one)],
                "odds_slippage_rates": [float(slip_one)],
            }
        )
    suffix = overrides.run_name_suffix.strip()
    if suffix:
        if not suffix.startswith("_"):
            suffix = f"_{suffix}"
        run = run.model_copy(update={"name": f"{original_run_name}{suffix}"})
    return cfg.model_copy(update={"run": run, "period": period, "strategy": strategy})


def _to_date(s: str) -> pd.Timestamp:
    return as_normalized_timestamp(s)


def _filter_period(df: pd.DataFrame, period: PeriodConfig) -> pd.DataFrame:
    """学習 + 評価で使う期間にデータを絞る."""
    start = _to_date(period.train_start)
    end = _to_date(period.test_end)
    race_date = pd.to_datetime(df["race_date"])
    out = df[(race_date >= start) & (race_date <= end)].copy()
    out["race_date"] = pd.to_datetime(out["race_date"]).dt.normalize()
    return out.sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)


def _build_backtest_dataframe_minimal(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """軽量フォールバック用のバックテスト DataFrame を構築する."""
    logger.warning("軽量フォールバックで DataFrame を構築")
    df = load_race_entries(
        start_date=start_date,
        end_date=end_date,
        statement_timeout_ms=statement_timeout_ms,
    )
    win_payouts, place_payouts = load_payouts(statement_timeout_ms=statement_timeout_ms)
    df = _merge_win_payouts(df, win_payouts)
    df = _merge_place_payouts(df, place_payouts)
    df = df.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
    logger.info(
        "軽量フォールバック DataFrame 構築完了",
        rows=len(df),
        columns=len(df.columns),
        races=df["race_id"].nunique(),
    )
    return df


def _ensure_minimal_feature_columns(df: pd.DataFrame) -> pd.DataFrame:
    """軽量データでも build_features が動くよう必須列を補完する.

    率・回数系は **0 ではなく NaN** とし、`build_backtest_dataframe` での left join 欠損と意味を揃える
    (仮説 5: 軽量経路と本番 DataFrame の null 方針整合)。
    """
    out = df.copy()
    default_map: dict[str, float | int | str] = {
        "jockey_course_win_rate": np.nan,
        "jockey_career_win_rate": np.nan,
        "horse_front_runner_prob": np.nan,
        "horse_show_rate": np.nan,
        "horse_race_count": np.nan,
        "grade_cd": "",
        "horse_win_rate": np.nan,
        "starter_count": 18,
        "track_condition_cd": "0",
        "horse_sex_cd": "0",
        "course_cd": "00",
        "track_cd": "00",
    }
    for col, default_value in default_map.items():
        if col not in out.columns:
            out[col] = default_value

    if "starter_count" in out.columns:
        race_size = out.groupby("race_id")["horse_number"].transform("count")
        starter = out["starter_count"].fillna(race_size)
        starter = starter.where(starter != 0, race_size)
        out["starter_count"] = starter.fillna(18)

    return out


def _build_base_dataframe_with_retry(cfg: ProfitabilityConfig) -> pd.DataFrame:
    """DB 接続失敗時にリトライしつつベース DataFrame を構築する."""
    start_date = cfg.period.train_start
    end_date = cfg.period.test_end
    last_error: DbConnectionError | None = None
    for attempt in range(1, cfg.run.db_retry_count + 1):
        try:
            if cfg.run.prefer_minimal_dataset:
                logger.warning("prefer_minimal_dataset=true のため軽量データを優先使用")
                return _build_backtest_dataframe_minimal(
                    start_date=start_date,
                    end_date=end_date,
                    statement_timeout_ms=cfg.run.db_statement_timeout_ms,
                )
            try:
                return build_backtest_dataframe(
                    start_date=start_date,
                    end_date=end_date,
                    include_previous_features=cfg.run.include_previous_features,
                    include_prev_loss_features=cfg.run.include_prev_loss_features,
                    include_body_weight_z_3runs=cfg.run.include_body_weight_z_3runs,
                    include_jockey_change_direction=cfg.run.include_jockey_change_direction,
                    include_distance_change_signed=cfg.run.include_distance_change_signed,
                    include_style_consistency=cfg.run.include_style_consistency,
                    include_rest_pattern=cfg.run.include_rest_pattern,
                    include_prev_time_delta=cfg.run.include_prev_time_delta,
                    include_form_peak_index=cfg.run.include_form_peak_index,
                    include_optional_joins=cfg.run.include_optional_joins,
                    include_discourse_features=cfg.run.include_discourse_features,
                    include_structured_comment_features=cfg.run.include_structured_comment_features,
                    include_expanded_stats=cfg.run.include_expanded_stats,
                    include_bloodline_features=cfg.run.include_bloodline_features,
                    include_course_features=cfg.run.include_course_features,
                    include_mining_predictions=cfg.run.include_mining_predictions,
                    include_sire_stats=cfg.model.include_sire_stats,
                    statement_timeout_ms=cfg.run.db_statement_timeout_ms,
                )
            except DbConnectionError as e:
                if not cfg.run.allow_fallback_minimal_dataset:
                    raise
                logger.warning("完全データ構築に失敗したため軽量フォールバックへ切替", error=str(e))
                return _build_backtest_dataframe_minimal(
                    start_date=start_date,
                    end_date=end_date,
                    statement_timeout_ms=cfg.run.db_statement_timeout_ms,
                )
        except DbConnectionError as e:
            last_error = e
            logger.warning(
                "DataFrame 構築中に DB 接続失敗。リトライ待機",
                attempt=attempt,
                max_attempts=cfg.run.db_retry_count,
                wait_seconds=cfg.run.db_retry_wait_seconds,
                error=str(e),
            )
            if attempt < cfg.run.db_retry_count:
                time.sleep(cfg.run.db_retry_wait_seconds)
                continue
    if last_error is not None:
        raise last_error
    msg = "DataFrame build failed (unknown reason)"
    raise RuntimeError(msg)


def _apply_structured_comment_ablation(
    df: pd.DataFrame,
    *,
    enabled: bool,
    mode: StructuredCommentAblationMode,
    keep_features: list[str],
) -> pd.DataFrame:
    """構造化コメント特徴量の列アブレーションを適用する."""
    if not enabled:
        return df
    if mode == "all":
        return df

    out = df.copy()
    sc_cols = [c for c in out.columns if c.startswith("sc_")]
    kb_sc_cols = [c for c in out.columns if c.startswith("kb_sc_")]
    nk_sc_cols = [c for c in out.columns if c.startswith("nk_sc_")]
    ta_cols = [c for c in out.columns if c.startswith("ta_")]
    gap_cols = [c for c in out.columns if c == "gap_confidence_vs_training"]
    all_comment_cols = sc_cols + kb_sc_cols + nk_sc_cols + ta_cols + gap_cols

    keep_cols: set[str]
    if mode == "sc_only":
        keep_cols = set(sc_cols)
    elif mode == "ta_only":
        keep_cols = set(ta_cols)
    elif mode == "gap_only":
        keep_cols = set(gap_cols)
    elif mode == "kb_only":
        keep_cols = set(kb_sc_cols)
    elif mode == "nk_only":
        keep_cols = set(nk_sc_cols)
    elif mode == "kb_nk_split":
        keep_cols = set(kb_sc_cols + nk_sc_cols)
    elif mode == "custom":
        keep_cols = {c for c in keep_features if c in all_comment_cols}
    else:
        keep_cols = set(all_comment_cols)

    drop_cols = [c for c in all_comment_cols if c not in keep_cols]
    if drop_cols:
        out = out.drop(columns=drop_cols, errors="ignore")
        logger.info(
            "構造化コメント列アブレーションを適用",
            mode=mode,
            dropped=len(drop_cols),
            kept=len(all_comment_cols) - len(drop_cols),
            custom_keep=sorted(keep_cols) if mode == "custom" else [],
        )
    return out


def _estimate_break_even_alpha(
    scenario_df: pd.DataFrame,
    *,
    bet_type: str,
    ev_threshold: float,
) -> float | None:
    """同一戦略のスリッページ曲線から ROI=1.0 となる alpha を推定する."""
    target = scenario_df[(scenario_df["bet_type"] == bet_type) & (scenario_df["ev_threshold"] == ev_threshold)][
        ["slippage_rate", "roi"]
    ].copy()
    if target.empty:
        return None
    target = target.drop_duplicates(subset=["slippage_rate"]).sort_values("slippage_rate")
    target["alpha"] = 1.0 - target["slippage_rate"]
    alphas = target["alpha"].to_numpy(dtype=float)
    rois = target["roi"].to_numpy(dtype=float)
    if len(alphas) < 2:
        return None
    for i in range(len(alphas) - 1):
        a0 = float(alphas[i])
        a1 = float(alphas[i + 1])
        r0 = float(rois[i])
        r1 = float(rois[i + 1])
        hit_exact = abs(r0 - 1.0) <= 1e-9
        cross = (r0 - 1.0) * (r1 - 1.0) < 0.0
        if hit_exact:
            return a0
        if cross:
            ratio = (1.0 - r0) / (r1 - r0)
            return a0 + (a1 - a0) * ratio
    return None


def _select_bets(candidates: pd.DataFrame, max_bets_per_race: int) -> pd.DataFrame:
    if candidates.empty:
        return candidates
    return (
        candidates.sort_values(["race_id", "ev_adj"], ascending=[True, False])
        .groupby("race_id", as_index=False, group_keys=False)
        .head(max_bets_per_race)
        .copy()
    )


def _compute_kelly_bet_amount(
    p_win: float,
    odds_adj: float,
    bankroll: float,
    *,
    kelly_fraction: float,
    max_bet_per_ticket: int,
) -> int:
    """分数 Kelly で 1 買い目のベット額を算出する."""
    b = odds_adj - 1.0
    if b <= 0:
        return 0
    f_star = ((p_win * b) - (1.0 - p_win)) / b
    f = max(0.0, f_star) * kelly_fraction
    raw = bankroll * f
    if raw <= 0:
        return 0
    return int(min(raw, max_bet_per_ticket))


def _assign_bet_amounts(bets: pd.DataFrame, staking: StakingConfig) -> pd.DataFrame:
    """設定に応じて bet_amount を付与する."""
    out = bets.copy()
    if staking.mode == "fixed":
        out["bet_amount"] = min(staking.fixed_bet_amount, staking.max_bet_per_ticket)
        return out

    out["bet_amount"] = out.apply(
        lambda row: _compute_kelly_bet_amount(
            float(row["pred_proba"]),
            float(row["odds_adj"]),
            float(staking.initial_bankroll),
            kelly_fraction=staking.kelly_fraction,
            max_bet_per_ticket=staking.max_bet_per_ticket,
        ),
        axis=1,
    )
    out = out[out["bet_amount"] > 0].copy()
    return out


def _apply_budget_caps(bets: pd.DataFrame, staking: StakingConfig) -> pd.DataFrame:
    """日次・レース上限を満たすように高 EV 順で買い目を採用する."""
    if bets.empty:
        return bets

    ordered = bets.sort_values(["race_date", "race_id", "ev_adj"], ascending=[True, True, False]).copy()
    kept_indices: list[object] = []
    race_used: dict[str, int] = {}
    day_used: dict[pd.Timestamp, int] = {}

    for idx, row in ordered.iterrows():
        race_key = str(row["race_id"])
        day_key = as_normalized_timestamp(row["race_date"])
        bet_amount = int(row["bet_amount"])
        race_total = race_used.get(race_key, 0)
        day_total = day_used.get(day_key, 0)

        if race_total + bet_amount > staking.max_bet_per_race:
            continue
        if day_total + bet_amount > staking.max_bet_per_day:
            continue

        kept_indices.append(idx)
        race_used[race_key] = race_total + bet_amount
        day_used[day_key] = day_total + bet_amount

    if not kept_indices:
        return bets.iloc[0:0].copy()
    return bets.loc[kept_indices].copy()


def _normalize_ratio_map(ratio_map: dict[str, float], active_types: set[str]) -> dict[str, float]:
    filtered = {k: v for k, v in ratio_map.items() if k in active_types and v > 0}
    total = sum(filtered.values())
    if total <= 0:
        return {k: 1.0 / len(active_types) for k in active_types} if active_types else {}
    return {k: v / total for k, v in filtered.items()}


def _allocate_bets_within_race(bets: pd.DataFrame, staking: StakingConfig) -> pd.DataFrame:
    """同一レース内で券種別予算配分を適用する.

    既に算出済みの ``bet_amount`` を上限とみなし、券種ごとの予算内に収まるよう減額する。
    """
    if bets.empty or staking.race_allocation_mode == "none":
        return bets

    out_rows: list[pd.DataFrame] = []
    for _, race_df in bets.groupby("race_id", sort=False):
        active_types = set(race_df["bet_type"].astype(str))
        ratio = _normalize_ratio_map(staking.bet_type_budget_ratio, active_types)
        if not ratio:
            continue

        race_chunks: list[pd.DataFrame] = []
        for bet_type, type_df in race_df.groupby("bet_type", sort=False):
            type_key = str(bet_type)
            type_cap = int(staking.max_bet_per_race * ratio.get(type_key, 0.0))
            if type_cap <= 0:
                continue

            requested = type_df["bet_amount"].astype(int)
            requested_sum = int(requested.sum())
            if requested_sum <= type_cap:
                race_chunks.append(type_df.copy())
                continue

            scaled = type_df.copy()
            if staking.race_allocation_mode == "equal":
                # 均等配分: 上限を件数で等分
                per_ticket = type_cap // max(len(scaled), 1)
                scaled["bet_amount"] = np.minimum(scaled["bet_amount"], per_ticket).astype(int)
            else:
                # EV 比例配分: EV が高い買い目を厚くする
                weight = scaled["ev_adj"].clip(lower=0.0) + 1e-6
                weight_sum = float(weight.sum())
                raw_alloc = type_cap * (weight / weight_sum)
                scaled["bet_amount"] = np.minimum(scaled["bet_amount"], np.floor(raw_alloc)).astype(int)

            scaled = scaled[scaled["bet_amount"] > 0].copy()
            race_chunks.append(scaled)

        if race_chunks:
            out_rows.append(pd.concat(race_chunks, ignore_index=False))

    if not out_rows:
        return bets.iloc[0:0].copy()
    return pd.concat(out_rows, ignore_index=False)


def _attach_class_change_column(
    predictions: pd.DataFrame,
    feat_df: pd.DataFrame,
    period: PeriodConfig,
) -> pd.DataFrame:
    """predictions に class_change を付与する (entry フィルタ shadow preset 用)."""
    if "class_change" not in feat_df.columns:
        return predictions
    scoped = _filter_period(feat_df, period)
    meta = scoped[["race_id", "horse_number", "class_change"]].drop_duplicates(
        subset=["race_id", "horse_number"],
        keep="first",
    )
    out = predictions.merge(meta, on=["race_id", "horse_number"], how="left")
    if out["class_change"].isna().any():
        logger.warning(
            "class_change 付与後に欠損行がある",
            n_null=int(out["class_change"].isna().sum()),
        )
    return out


def _apply_entry_class_change_filter(predictions: pd.DataFrame, strategy: StrategyConfig) -> pd.DataFrame:
    """シナリオ評価前に entry_class_change_max フィルタを適用する."""
    threshold = strategy.entry_class_change_max
    if threshold is None:
        return predictions
    if "class_change" not in predictions.columns:
        msg = "entry_class_change_max が設定されているが predictions に class_change 列が無い"
        raise ValueError(msg)
    mask = predictions["class_change"] < threshold
    filtered = predictions.loc[mask].copy()
    logger.info(
        "entry class_change フィルタを適用",
        threshold=threshold,
        n_before=len(predictions),
        n_after=len(filtered),
    )
    return filtered


def evaluate_scenario(
    predictions: pd.DataFrame,
    *,
    bet_type: BetType,
    ev_threshold: float,
    slippage_rate: float,
    strategy: StrategyConfig,
    staking: StakingConfig,
) -> tuple[ScenarioResult, pd.DataFrame, pd.DataFrame]:
    """EV 閾値 + スリッページで戦略評価する."""
    odds_adj = predictions["odds"].clip(lower=strategy.min_odds, upper=strategy.max_odds) * (1.0 - slippage_rate)

    eval_df = predictions.copy()
    eval_df["bet_type"] = bet_type
    eval_df["odds_adj"] = odds_adj
    eval_df["ev_adj"] = eval_df["pred_proba"] * eval_df["odds_adj"] - 1.0

    candidates = eval_df[
        (eval_df["ev_adj"] > ev_threshold)
        & (eval_df["odds_adj"] >= strategy.min_odds)
        & (eval_df["odds_adj"] <= strategy.max_odds)
    ].copy()
    bets = _select_bets(candidates, strategy.max_bets_per_race)

    if bets.empty:
        empty = ScenarioResult(
            bet_type=bet_type,
            slippage_rate=slippage_rate,
            ev_threshold=ev_threshold,
            n_bets=0,
            n_hits=0,
            hit_rate=0.0,
            total_bet=0,
            total_return=0,
            total_profit=0,
            roi=0.0,
            max_drawdown=0.0,
        )
        return empty, bets, pd.DataFrame()

    bets = _assign_bet_amounts(bets, staking)
    if bets.empty:
        empty = ScenarioResult(
            bet_type=bet_type,
            slippage_rate=slippage_rate,
            ev_threshold=ev_threshold,
            n_bets=0,
            n_hits=0,
            hit_rate=0.0,
            total_bet=0,
            total_return=0,
            total_profit=0,
            roi=0.0,
            max_drawdown=0.0,
        )
        return empty, bets, pd.DataFrame()

    bets = _allocate_bets_within_race(bets, staking)
    if bets.empty:
        empty = ScenarioResult(
            bet_type=bet_type,
            slippage_rate=slippage_rate,
            ev_threshold=ev_threshold,
            n_bets=0,
            n_hits=0,
            hit_rate=0.0,
            total_bet=0,
            total_return=0,
            total_profit=0,
            roi=0.0,
            max_drawdown=0.0,
        )
        return empty, bets, pd.DataFrame()

    if bet_type == "win":
        bets["is_hit"] = (bets["post_final_position"] == 1).astype(int)
        bets["payout"] = np.where(bets["is_hit"] == 1, bets["win_payout"] * bets["bet_amount"] / 100.0, 0.0)
    else:
        bets["is_hit"] = (bets["post_final_position"] <= 3).astype(int)
        bets["payout"] = np.where(bets["is_hit"] == 1, bets["place_payout"] * bets["bet_amount"] / 100.0, 0.0)
    bets["profit"] = bets["payout"] - bets["bet_amount"]

    bets = _apply_budget_caps(bets, staking)
    if bets.empty:
        empty = ScenarioResult(
            bet_type=bet_type,
            slippage_rate=slippage_rate,
            ev_threshold=ev_threshold,
            n_bets=0,
            n_hits=0,
            hit_rate=0.0,
            total_bet=0,
            total_return=0,
            total_profit=0,
            roi=0.0,
            max_drawdown=0.0,
        )
        return empty, bets, pd.DataFrame()

    daily_summary = (
        bets.groupby("race_date", as_index=False)
        .agg(
            n_bets=("race_id", "count"),
            bet_amount_sum=("bet_amount", "sum"),
            payout_sum=("payout", "sum"),
            profit_sum=("profit", "sum"),
        )
        .sort_values("race_date")
    )
    daily_summary["equity"] = daily_summary["profit_sum"].cumsum()
    daily_summary["drawdown"] = daily_summary["equity"] - daily_summary["equity"].cummax()

    total_bet = int(bets["bet_amount"].sum())
    total_return = int(bets["payout"].sum())
    total_profit = total_return - total_bet
    n_bets = len(bets)
    n_hits = int(bets["is_hit"].sum())
    hit_rate = n_hits / n_bets if n_bets > 0 else 0.0
    roi = total_return / total_bet if total_bet > 0 else 0.0
    max_drawdown = (
        compute_drawdown(
            daily_summary["profit_sum"],
            initial_capital=float(max(staking.initial_bankroll, 1)),
        )
        if not daily_summary.empty
        else 0.0
    )
    sharpe_ratio = (
        compute_sharpe_ratio(
            daily_summary["profit_sum"],
            initial_capital=float(max(staking.initial_bankroll, 1)),
        )
        if not daily_summary.empty
        else 0.0
    )

    result = ScenarioResult(
        bet_type=bet_type,
        slippage_rate=slippage_rate,
        ev_threshold=ev_threshold,
        n_bets=n_bets,
        n_hits=n_hits,
        hit_rate=hit_rate,
        total_bet=total_bet,
        total_return=total_return,
        total_profit=total_profit,
        roi=roi,
        max_drawdown=max_drawdown,
        sharpe_ratio=sharpe_ratio,
    )
    return result, bets, daily_summary


def _judge_acceptance(
    best: ScenarioResult,
    acceptance: AcceptanceConfig,
    roi_slippage_3pct: float,
    *,
    min_bets_floor: int | None = None,
) -> tuple[str, list[str]]:
    """採用ゲート判定。``min_bets_floor`` を指定すると件数下限のみそれを用いる (ローリング窓用)."""
    min_b = acceptance.min_bets if min_bets_floor is None else min_bets_floor
    reasons: list[str] = []
    if best.roi < acceptance.min_roi:
        reasons.append(f"ROI不足: {best.roi:.3f} < {acceptance.min_roi:.3f}")
    if roi_slippage_3pct < acceptance.min_roi_under_slippage_3pct:
        reasons.append(f"3%劣化時ROI不足: {roi_slippage_3pct:.3f} < {acceptance.min_roi_under_slippage_3pct:.3f}")
    if best.max_drawdown < acceptance.max_drawdown:
        reasons.append(f"DD超過: {best.max_drawdown:.1%} < {acceptance.max_drawdown:.1%}")
    if best.n_bets < min_b:
        reasons.append(f"件数不足: {best.n_bets} < {min_b}")
    return ("PASS", []) if not reasons else ("FAIL", reasons)


def _prediction_calendar_span_weeks(predictions: pd.DataFrame) -> int:
    """``race_date`` の最小〜最大を含む月曜起点カレンダ週数 (少なくとも 1)."""
    if predictions.empty:
        return 1
    rd = pd.to_datetime(predictions["race_date"], utc=False).dt.normalize()
    first = pd.Timestamp(rd.min())
    last = pd.Timestamp(rd.max())
    first_monday = first - pd.to_timedelta(int(first.weekday()), unit="D")
    span_days = (last - first_monday).days + 1
    return max(1, math.ceil(span_days / 7.0))


def resolve_rolling_min_bets_floor(
    acceptance: AcceptanceConfig,
    *,
    window_weeks: int,
    predictions: pd.DataFrame,
) -> int:
    """ローリング各窓の件数下限。``rolling_min_bets`` が無ければ ``min_bets`` を評価期間週数に比例させる."""
    if acceptance.rolling_min_bets is not None:
        return max(1, acceptance.rolling_min_bets)
    span = _prediction_calendar_span_weeks(predictions)
    return max(1, round(acceptance.min_bets * window_weeks / span))


def _iter_sliding_calendar_week_bounds(
    predictions: pd.DataFrame,
    *,
    window_weeks: int,
) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """月曜始まりの連続 ``window_weeks`` 週ぶんの [開始, 終了] (終了は日付・その日を含む) を返す.

    窓の終了日が ``race_date`` の最大日付を超えないものだけを列挙する (データ期間に収まる N 週ブロック)。
    """
    if predictions.empty or window_weeks < 1:
        return []
    rd = pd.to_datetime(predictions["race_date"], utc=False).dt.normalize()
    first = as_normalized_timestamp(rd.min())
    last = as_normalized_timestamp(rd.max())
    first_monday = first - pd.to_timedelta(int(first.weekday()), unit="D")
    window_span = pd.Timedelta(weeks=window_weeks) - pd.Timedelta(days=1)
    step = pd.Timedelta(weeks=1)
    last_valid_start = as_normalized_timestamp(last - window_span)
    if last_valid_start < first_monday:
        return []
    out: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    w_start = as_normalized_timestamp(first_monday)
    while w_start <= last_valid_start:
        w_end = as_normalized_timestamp(w_start + window_span)
        out.append((w_start, w_end))
        w_start = as_normalized_timestamp(w_start + step)
    return out


def compute_rolling_acceptance_penalty(
    predictions: pd.DataFrame,
    *,
    bet_type: BetType,
    ev_threshold: float,
    primary_slippage: float,
    strategy: StrategyConfig,
    staking: StakingConfig,
    acceptance: AcceptanceConfig,
    window_weeks: int,
    penalty_per_failed_window: float = 380.0,
) -> tuple[float, RollingAcceptanceReport]:
    """連続 ``window_weeks`` 週のカレンダスライド窓それぞれで採用ゲートを判定し、違反にペナルティを付ける.

    各窓で ``evaluate_scenario`` を **選択済みの** ``bet_type`` / ``ev_threshold`` /
    ``primary_slippage`` に固定して評価し、3% スリッページ時 ROI は ``_judge_acceptance`` に渡す。
    窓の定義は `betting-optimization-design.md` §12.1 の「週次ローリング」と整合する月曜アンカーである。

    件数ゲートは ``acceptance.rolling_min_bets`` があればその固定値、なければ
    ``round(min_bets * window_weeks / 評価期間週数)`` で全期間 ``min_bets`` と密度整合させる。
    """
    min_bets_floor = resolve_rolling_min_bets_floor(
        acceptance,
        window_weeks=window_weeks,
        predictions=predictions,
    )
    bounds = _iter_sliding_calendar_week_bounds(predictions, window_weeks=window_weeks)
    if not bounds:
        report = RollingAcceptanceReport(
            window_weeks=window_weeks,
            n_windows=0,
            n_pass=0,
            n_fail=0,
            min_bets_per_window=min_bets_floor,
            first_failure_reasons=(),
        )
        return 0.0, report

    n_pass = 0
    n_fail = 0
    first_failure: tuple[str, ...] = ()
    rd_all = pd.to_datetime(predictions["race_date"], utc=False).dt.normalize()

    for w_start, w_end in bounds:
        mask = (rd_all >= w_start) & (rd_all <= w_end)
        sub = predictions.loc[mask].copy()
        if sub.empty:
            res_empty = ScenarioResult(
                bet_type=bet_type,
                slippage_rate=primary_slippage,
                ev_threshold=ev_threshold,
                n_bets=0,
                n_hits=0,
                hit_rate=0.0,
                total_bet=0,
                total_return=0,
                total_profit=0,
                roi=0.0,
                max_drawdown=0.0,
            )
            _, reasons = _judge_acceptance(
                res_empty,
                acceptance,
                roi_slippage_3pct=0.0,
                min_bets_floor=min_bets_floor,
            )
            n_fail += 1
            if not first_failure and reasons:
                first_failure = tuple(reasons)
            continue

        res_main, _, _ = evaluate_scenario(
            sub,
            bet_type=bet_type,
            ev_threshold=float(ev_threshold),
            slippage_rate=float(primary_slippage),
            strategy=strategy,
            staking=staking,
        )
        res_3pct, _, _ = evaluate_scenario(
            sub,
            bet_type=bet_type,
            ev_threshold=float(ev_threshold),
            slippage_rate=0.03,
            strategy=strategy,
            staking=staking,
        )
        decision, reasons = _judge_acceptance(
            res_main,
            acceptance,
            roi_slippage_3pct=float(res_3pct.roi),
            min_bets_floor=min_bets_floor,
        )
        if decision == "PASS":
            n_pass += 1
        else:
            n_fail += 1
            if not first_failure and reasons:
                first_failure = tuple(reasons)

    penalty = float(n_fail) * float(penalty_per_failed_window)
    report = RollingAcceptanceReport(
        window_weeks=window_weeks,
        n_windows=len(bounds),
        n_pass=n_pass,
        n_fail=n_fail,
        min_bets_per_window=min_bets_floor,
        first_failure_reasons=first_failure,
    )
    return penalty, report


@dataclass(frozen=True)
class BestSelectionPick:
    """``selection_score`` 最大の戦略シナリオ (TOML グリッド上)."""

    bet_type: str
    ev_threshold: float
    slippage_rate: float
    selection_score: float
    result: ScenarioResult


def find_best_selection_scenario(
    predictions: pd.DataFrame,
    *,
    strategy: StrategyConfig,
    staking: StakingConfig,
    acceptance: AcceptanceConfig,
) -> BestSelectionPick | None:
    """EV 閾値・スリッページ・券種のグリッド上で ``selection_score`` が最大のシナリオを返す."""
    best_score = -1e18
    best_pick: BestSelectionPick | None = None
    for slippage in strategy.odds_slippage_rates:
        for threshold in strategy.ev_thresholds:
            for bet_type in strategy.bet_types:
                bt: BetType = bet_type
                result, _, _ = evaluate_scenario(
                    predictions,
                    bet_type=bt,
                    ev_threshold=float(threshold),
                    slippage_rate=float(slippage),
                    strategy=strategy,
                    staking=staking,
                )
                score = _compute_selection_score(result, acceptance)
                if score > best_score:
                    best_score = float(score)
                    best_pick = BestSelectionPick(
                        bet_type=str(bet_type),
                        ev_threshold=float(threshold),
                        slippage_rate=float(slippage),
                        selection_score=float(score),
                        result=result,
                    )
    return best_pick


def _compute_selection_score(result: ScenarioResult, acceptance: AcceptanceConfig) -> float:
    """ROI・DD・件数の複合スコアを算出する."""
    # ROI は 1.0 を基準にスケーリングする
    roi_component = max(0.0, result.roi - 1.0)

    # DD は負値(悪化)のため、0 に近いほど高スコア
    dd_limit = abs(acceptance.max_drawdown) if acceptance.max_drawdown < 0 else 1.0
    dd_component = 1.0 - min(abs(result.max_drawdown) / max(dd_limit, 1e-9), 1.0)

    # 件数は最低件数に対する達成率で評価(上限 1.0)
    bets_component = min(result.n_bets / max(acceptance.min_bets, 1), 1.0)

    score = (
        acceptance.best_selection_roi_weight * roi_component
        + acceptance.best_selection_drawdown_weight * dd_component
        + acceptance.best_selection_bets_weight * bets_component
    )
    return float(score)


def _compute_selection_score_with_weights(
    *,
    roi: float,
    max_drawdown: float,
    n_bets: int,
    acceptance: AcceptanceConfig,
    roi_weight: float,
    drawdown_weight: float,
    bets_weight: float,
) -> float:
    """任意重みで複合スコアを算出する."""
    roi_component = max(0.0, roi - 1.0)
    dd_limit = abs(acceptance.max_drawdown) if acceptance.max_drawdown < 0 else 1.0
    dd_component = 1.0 - min(abs(max_drawdown) / max(dd_limit, 1e-9), 1.0)
    bets_component = min(n_bets / max(acceptance.min_bets, 1), 1.0)
    return float(roi_weight * roi_component + drawdown_weight * dd_component + bets_weight * bets_component)


def _weight_profiles(acceptance: AcceptanceConfig) -> dict[str, tuple[float, float, float]]:
    """感度分析に使う重みプロファイルを返す."""

    def normalize_weights(
        *,
        name: str,
        roi_weight: float,
        drawdown_weight: float,
        bets_weight: float,
    ) -> tuple[float, float, float]:
        total = roi_weight + drawdown_weight + bets_weight
        if total <= 0:
            logger.warning(
                "重み合計が0以下のため均等重みを適用",
                profile=name,
                roi_weight=roi_weight,
                drawdown_weight=drawdown_weight,
                bets_weight=bets_weight,
            )
            return (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
        if not np.isclose(total, 1.0):
            logger.warning(
                "重み合計が1.0でないため自動正規化",
                profile=name,
                original_total=total,
                roi_weight=roi_weight,
                drawdown_weight=drawdown_weight,
                bets_weight=bets_weight,
            )
        return (roi_weight / total, drawdown_weight / total, bets_weight / total)

    profiles: dict[str, tuple[float, float, float]] = {}
    profiles["configured"] = normalize_weights(
        name="configured",
        roi_weight=acceptance.best_selection_roi_weight,
        drawdown_weight=acceptance.best_selection_drawdown_weight,
        bets_weight=acceptance.best_selection_bets_weight,
    )
    for name, p in acceptance.sensitivity_profiles.items():
        profiles[name] = normalize_weights(
            name=name,
            roi_weight=p.roi_weight,
            drawdown_weight=p.drawdown_weight,
            bets_weight=p.bets_weight,
        )
    return profiles


def _build_sensitivity_summary(scenario_df: pd.DataFrame, acceptance: AcceptanceConfig) -> pd.DataFrame:
    """重みプロファイル別の最良シナリオ要約を作成する."""
    rows: list[dict[str, object]] = []
    for profile_name, (w_roi, w_dd, w_bets) in _weight_profiles(acceptance).items():
        scored = scenario_df.copy()
        scored["profile_score"] = scored.apply(
            lambda r, w_roi=w_roi, w_dd=w_dd, w_bets=w_bets: _compute_selection_score_with_weights(
                roi=float(r["roi"]),
                max_drawdown=float(r["max_drawdown"]),
                n_bets=int(r["n_bets"]),
                acceptance=acceptance,
                roi_weight=w_roi,
                drawdown_weight=w_dd,
                bets_weight=w_bets,
            ),
            axis=1,
        )
        if scored.empty:
            continue
        best = scored.sort_values(["profile_score", "roi", "n_bets"], ascending=[False, False, False]).iloc[0]
        rows.append(
            {
                "profile": profile_name,
                "w_roi": w_roi,
                "w_drawdown": w_dd,
                "w_bets": w_bets,
                "best_bet_type": best["bet_type"],
                "best_ev_threshold": float(best["ev_threshold"]),
                "best_slippage_rate": float(best["slippage_rate"]),
                "best_roi": float(best["roi"]),
                "best_max_drawdown": float(best["max_drawdown"]),
                "best_n_bets": int(best["n_bets"]),
                "best_profile_score": float(best["profile_score"]),
            }
        )
    return pd.DataFrame(rows)


def _build_feature_importance_df(feature_importances: dict[str, float]) -> pd.DataFrame:
    """特徴量重要度辞書を rank 付き DataFrame に変換する."""
    if not feature_importances:
        return pd.DataFrame(columns=["feature", "importance", "rank"])
    rows = [{"feature": key, "importance": float(value)} for key, value in feature_importances.items()]
    out = pd.DataFrame(rows).sort_values("importance", ascending=False).reset_index(drop=True)
    out["rank"] = out.index + 1
    return out[["feature", "importance", "rank"]]


def _build_feature_importance_by_fold_df(fold_results: list[FoldResult]) -> pd.DataFrame:
    """フォールド別特徴量重要度を縦持ち DataFrame へ展開する."""
    rows: list[dict[str, float | int | str]] = []
    for fr in fold_results:
        for feature, importance in fr.feature_importances.items():
            rows.append(
                {
                    "fold_id": int(fr.fold_id),
                    "feature": str(feature),
                    "importance": float(importance),
                }
            )
    if not rows:
        return pd.DataFrame(columns=["fold_id", "feature", "importance"])
    return pd.DataFrame(rows).sort_values(["fold_id", "importance"], ascending=[True, False]).reset_index(drop=True)


def _build_diverse_leg_logloss_long_df(fold_results: list[FoldResult]) -> pd.DataFrame:
    """異種スタックの脚別 logloss をフォールド縦持ちにする."""
    rows: list[dict[str, float | int | str]] = []
    for fr in fold_results:
        for leg, ll in fr.diverse_leg_logloss_raw.items():
            rows.append({"fold_id": int(fr.fold_id), "leg": str(leg), "logloss_raw": float(ll)})
    if not rows:
        return pd.DataFrame(columns=["fold_id", "leg", "logloss_raw"])
    return pd.DataFrame(rows).sort_values(["fold_id", "leg"]).reset_index(drop=True)


def _build_diverse_meta_by_fold_df(fold_results: list[FoldResult]) -> pd.DataFrame:
    """異種メタ LogisticRegression の係数・切片をフォールド別に横持ちする."""
    rows: list[dict[str, float | int | None]] = []
    for fr in fold_results:
        if fr.diverse_meta_coef is None or fr.diverse_meta_layers is None:
            continue
        row: dict[str, float | int | None] = {
            "wf_fold_id": int(fr.fold_id),
            "meta_intercept": fr.diverse_meta_intercept,
        }
        for name, c in zip(fr.diverse_meta_layers, fr.diverse_meta_coef, strict=True):
            row[f"coef_{name}"] = float(c)
        rows.append(row)
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def _build_diverse_leg_roi_at_best_scenario(
    predictions: pd.DataFrame,
    *,
    best: ScenarioResult,
    strategy: StrategyConfig,
    staking: StakingConfig,
    acceptance: AcceptanceConfig,
) -> pd.DataFrame:
    """格子で選んだ最良シナリオと同一の閾値で、各脚の周辺確率を ``pred_proba`` に見立てた ROI を算出する."""
    leg_cols = sorted(c for c in predictions.columns if str(c).startswith("pred_leg_"))
    if not leg_cols:
        return pd.DataFrame()

    bt = cast(BetType, best.bet_type)
    ev_thr = float(best.ev_threshold)
    slip = float(best.slippage_rate)

    rows: list[dict[str, float | int | str]] = []

    def append_row(*, leg_label: str, probs: pd.Series) -> None:
        sub = predictions.copy()
        sub["pred_proba"] = probs.astype(float)
        res, _, _ = evaluate_scenario(
            sub,
            bet_type=bt,
            ev_threshold=ev_thr,
            slippage_rate=slip,
            strategy=strategy,
            staking=staking,
        )
        sel = _compute_selection_score(res, acceptance)
        rows.append(
            {
                "leg": leg_label,
                "bet_type": str(best.bet_type),
                "ev_threshold": ev_thr,
                "slippage_rate": slip,
                "roi": float(res.roi),
                "n_bets": int(res.n_bets),
                "n_hits": int(res.n_hits),
                "hit_rate": float(res.hit_rate),
                "total_bet": int(res.total_bet),
                "total_return": int(res.total_return),
                "total_profit": int(res.total_profit),
                "max_drawdown": float(res.max_drawdown),
                "sharpe_ratio": float(res.sharpe_ratio),
                "selection_score": float(sel),
            }
        )

    append_row(leg_label="__stacked_final__", probs=predictions["pred_proba"])

    for col in leg_cols:
        short = str(col)[len("pred_leg_") :] if str(col).startswith("pred_leg_") else str(col)
        append_row(leg_label=short, probs=predictions[col])

    return pd.DataFrame(rows)


def _diverse_inner_oof_leg_correlation(inner_oof: pd.DataFrame, *, method: str) -> pd.DataFrame:
    """inner OOF の `oof_leg_*` 列間の相関行列。"""
    cols = [c for c in inner_oof.columns if str(c).startswith("oof_leg_")]
    if len(cols) < 2:
        return pd.DataFrame()
    return inner_oof[cols].corr(method=method)


def _build_metric_importance_by_fold_df(
    fold_results: list[FoldResult],
    *,
    metric: Literal["permutation", "shap", "shap_signed"],
) -> pd.DataFrame:
    """フォールド別の監査重要度を縦持ち DataFrame へ展開する."""
    rows: list[dict[str, float | int | str]] = []
    for fr in fold_results:
        if metric == "permutation":
            source = fr.permutation_importances
        elif metric == "shap_signed":
            source = fr.shap_signed_importances
        else:
            source = fr.shap_importances
        for feature, importance in source.items():
            rows.append(
                {
                    "fold_id": int(fr.fold_id),
                    "feature": str(feature),
                    "importance": float(importance),
                }
            )
    if not rows:
        return pd.DataFrame(columns=["fold_id", "feature", "importance"])
    return pd.DataFrame(rows).sort_values(["fold_id", "importance"], ascending=[True, False]).reset_index(drop=True)


def save_model_artifacts(artifacts: ModelArtifacts, output_dir: Path) -> Path:
    """リアルタイム推論用のモデルアーティファクトを保存する.

    保存ファイル:
        - stage1_model.joblib: 第1段ツリー分類器 (LightGBM または XGBoost)
        - stage1_calibrator.joblib: キャリブレーター (Isotonic/Platt)
        - stage1_te_maps.joblib: Target Encoding マッピング + 全体平均
        - stage1_feature_columns.json: 特徴量カラムリスト
        - stage1_ranker.joblib: 補助 LambdaRank (`ranking_aux_mode=blend` かつ非アンサンブル時のみ)
        - stage1_ranking_aux.json: `ranking_aux_mode` / `ranking_aux_weight`
        - stage1_tree_ensemble.json / stage1_catboost_model.joblib / stage1_xgboost_model.joblib:
          `ModelArtifacts.tree_ensemble_blend` があるとき (LGBM+CatBoost+任意で XGB の blend。T1-6)
    """
    import joblib

    output_dir.mkdir(parents=True, exist_ok=True)

    blend = artifacts.tree_ensemble_blend
    tol = 1e-9
    if blend is not None:
        if not isinstance(blend, TreeEnsembleBlendConfig):
            msg = f"tree_ensemble_blend は TreeEnsembleBlendConfig である必要がある: {type(blend)}"
            raise TypeError(msg)
        if blend.w_cat > tol and artifacts.catboost_model is None:
            msg = "tree_ensemble_blend で w_cat>0 のとき catboost_model が必要である"
            raise ValueError(msg)
        if blend.w_xgb > tol and artifacts.xgboost_model is None:
            msg = "tree_ensemble_blend で w_xgb>0 のとき xgboost_model が必要である"
            raise ValueError(msg)

    model_path = output_dir / "stage1_model.joblib"
    joblib.dump(artifacts.lgbm_model, model_path)
    logger.info("第1段ツリー分類器を保存", path=str(model_path))

    calibrator_path = output_dir / "stage1_calibrator.joblib"
    joblib.dump(
        {
            "calibrator": artifacts.calibrator,
            "method": artifacts.calibration_method,
        },
        calibrator_path,
    )
    logger.info("キャリブレーターを保存", path=str(calibrator_path), method=artifacts.calibration_method)

    te_path = output_dir / "stage1_te_maps.joblib"
    joblib.dump(
        {
            "te_maps": artifacts.te_maps,
            "global_mean": artifacts.te_global_mean,
        },
        te_path,
    )
    logger.info("TE マッピングを保存", path=str(te_path), n_keys=len(artifacts.te_maps))

    columns_path = output_dir / "stage1_feature_columns.json"
    columns_path.write_text(
        json.dumps(artifacts.feature_columns, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("特徴量カラムリストを保存", path=str(columns_path), n_columns=len(artifacts.feature_columns))

    if artifacts.ranking_ranker is not None:
        ranker_path = output_dir / "stage1_ranker.joblib"
        joblib.dump(artifacts.ranking_ranker, ranker_path)
        aux_path = output_dir / "stage1_ranking_aux.json"
        aux_path.write_text(
            json.dumps(
                {
                    "ranking_aux_mode": artifacts.ranking_aux_mode,
                    "ranking_aux_weight": float(artifacts.ranking_aux_weight),
                    "ranking_aux_target_col": artifacts.ranking_aux_target_col,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        logger.info(
            "補助 ranker を保存",
            path=str(ranker_path),
            ranking_aux_mode=artifacts.ranking_aux_mode,
            ranking_aux_weight=float(artifacts.ranking_aux_weight),
        )

    if blend is not None:
        ensemble_payload = {
            "schema_version": 1,
            "ensemble_mode": "blend",
            "w_lgb": float(blend.w_lgb),
            "w_cat": float(blend.w_cat),
            "w_xgb": float(blend.w_xgb),
        }
        ens_path = output_dir / "stage1_tree_ensemble.json"
        ens_path.write_text(json.dumps(ensemble_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("ツリーアンサンブル重みを保存", path=str(ens_path), **ensemble_payload)
        if artifacts.catboost_model is not None:
            cb_path = output_dir / "stage1_catboost_model.joblib"
            joblib.dump(artifacts.catboost_model, cb_path)
            logger.info("CatBoost モデルを保存", path=str(cb_path))
        if artifacts.xgboost_model is not None:
            xgb_path = output_dir / "stage1_xgboost_model.joblib"
            joblib.dump(artifacts.xgboost_model, xgb_path)
            logger.info("XGBoost モデルを保存", path=str(xgb_path))

    if artifacts.stack_meta is not None:
        stack_path = output_dir / "stage1_stack_meta.joblib"
        joblib.dump(artifacts.stack_meta, stack_path)
        stack_meta_path = output_dir / "stage1_stack_meta.json"
        stack_meta_path.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "include_xgboost": bool(artifacts.stack_meta_include_xgboost),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        logger.info(
            "OOF スタックメタを保存",
            path=str(stack_path),
            include_xgboost=artifacts.stack_meta_include_xgboost,
        )

    return output_dir


def _profitability_build_walk_forward_predictions(cfg: ProfitabilityConfig) -> tuple[WalkForwardResult, pd.DataFrame]:
    """特徴量構築から Walk-Forward 予測までを実行し、コピー済み予測 DataFrame を返す."""
    base_df = _build_base_dataframe_with_retry(cfg)
    base_df = _ensure_minimal_feature_columns(base_df)
    if cfg.model.use_pre_race_odds_t6_for_layer1:
        from vanguard.analysis.oof_odds_contract import apply_pre_race_odds_t6_to_backtest_dataframe

        base_df, t6_summary = apply_pre_race_odds_t6_to_backtest_dataframe(
            base_df,
            snapshot_key=cfg.model.db_pre_race_odds_snapshot_key,
            statement_timeout_ms=cfg.run.db_statement_timeout_ms,
        )
        logger.info(
            "Layer1 用 odds を t6 に差し替え",
            coverage=t6_summary["t6_coverage_rate"],
            snapshot_key=t6_summary["snapshot_key"],
        )
    feat_df = build_features(
        base_df,
        layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
        layer1_pure=cfg.model.layer1_pure,
        include_horse_pagerank=cfg.model.include_horse_pagerank,
        include_horse_nmf=cfg.model.include_horse_nmf,
    )
    if cfg.model.include_prev_k_pilot and not cfg.run.include_previous_features:
        logger.warning(
            "include_prev_k_pilot が真だが include_previous_features が偽のため、"
            "前走パイロット列が DataFrame に無い可能性がある",
        )
    if cfg.model.include_prev_loss_block and not cfg.run.include_prev_loss_features:
        msg = "include_prev_loss_block=true のとき run.include_prev_loss_features=true が必要"
        raise ValueError(msg)
    if cfg.run.include_prev_loss_features and not cfg.run.include_previous_features:
        msg = "include_prev_loss_features=true のとき include_previous_features=true が必要"
        raise ValueError(msg)
    if cfg.run.include_body_weight_z_3runs and not cfg.run.include_previous_features:
        msg = "include_body_weight_z_3runs=true のとき include_previous_features=true が必要"
        raise ValueError(msg)
    if cfg.run.include_jockey_change_direction and not cfg.run.include_previous_features:
        msg = "include_jockey_change_direction=true のとき include_previous_features=true が必要"
        raise ValueError(msg)
    if cfg.run.include_distance_change_signed and not cfg.run.include_previous_features:
        msg = "include_distance_change_signed=true のとき include_previous_features=true が必要"
        raise ValueError(msg)
    if cfg.run.include_style_consistency and not cfg.run.include_previous_features:
        msg = "include_style_consistency=true のとき include_previous_features=true が必要"
        raise ValueError(msg)
    if cfg.run.include_rest_pattern and not cfg.run.include_previous_features:
        msg = "include_rest_pattern=true のとき include_previous_features=true が必要"
        raise ValueError(msg)
    if cfg.run.include_prev_time_delta and not cfg.run.include_previous_features:
        msg = "include_prev_time_delta=true のとき include_previous_features=true が必要"
        raise ValueError(msg)
    if cfg.run.include_form_peak_index and not cfg.run.include_previous_features:
        msg = "include_form_peak_index=true のとき include_previous_features=true が必要"
        raise ValueError(msg)
    feat_df = _apply_structured_comment_ablation(
        feat_df,
        enabled=cfg.model.include_structured_comment,
        mode=cfg.model.structured_comment_ablation,
        keep_features=cfg.model.structured_comment_keep_features,
    )
    scoped_df = _filter_period(feat_df, cfg.period)

    layer1_ban_path: Path | None = None
    if cfg.model.layer1_banned_features_json:
        _bp = Path(cfg.model.layer1_banned_features_json)
        layer1_ban_path = _bp.resolve() if _bp.is_absolute() else (Path.cwd() / _bp).resolve()

    wf = run_walk_forward(
        scoped_df,
        target_col="target_win",
        fold_size_days=cfg.period.fold_size_days,
        calibration_method=cfg.model.calibration_method,
        include_odds=cfg.model.include_odds,
        tier2=cfg.model.tier2,
        include_structured_comment=cfg.model.include_structured_comment,
        include_structured_comment_split=cfg.model.include_structured_comment_split,
        include_expanded=cfg.model.include_expanded,
        include_cross=cfg.model.include_cross,
        include_sire_stats=cfg.model.include_sire_stats,
        include_synthetic=cfg.model.include_synthetic,
        include_prev_k_pilot=cfg.model.include_prev_k_pilot,
        include_prev_scalar_block=cfg.model.include_prev_scalar_block,
        include_interval_days=cfg.model.include_interval_days,
        include_prev_position=cfg.model.include_prev_position,
        include_prev_last_3f=cfg.model.include_prev_last_3f,
        include_prev_speed_nishida=cfg.model.include_prev_speed_nishida,
        include_prev_loss_block=cfg.model.include_prev_loss_block,
        include_prev_loss_pace=cfg.model.include_prev_loss_pace,
        include_prev_loss_normal=cfg.model.include_prev_loss_normal,
        include_prev_loss_position=cfg.model.include_prev_loss_position,
        include_prev_loss_trouble=cfg.model.include_prev_loss_trouble,
        include_prev_loss_track_bias=cfg.model.include_prev_loss_track_bias,
        include_prev_loss_condition=cfg.model.include_prev_loss_condition,
        include_prev_loss_counts=cfg.model.include_prev_loss_counts,
        include_body_weight_z_3runs=cfg.run.include_body_weight_z_3runs,
        include_jockey_change_direction=cfg.run.include_jockey_change_direction,
        include_distance_change_signed=cfg.run.include_distance_change_signed,
        include_style_consistency=cfg.run.include_style_consistency,
        include_rest_pattern=cfg.run.include_rest_pattern,
        include_prev_time_delta=cfg.run.include_prev_time_delta,
        include_form_peak_index=cfg.run.include_form_peak_index,
        include_horse_pagerank=cfg.model.include_horse_pagerank,
        include_horse_nmf=cfg.model.include_horse_nmf,
        include_mining=cfg.model.include_mining,
        include_burden=cfg.model.include_burden,
        importance_audit_enabled=cfg.model.importance_audit_enabled,
        importance_audit_top_n=cfg.model.importance_audit_top_n,
        permutation_n_repeats=cfg.model.permutation_n_repeats,
        shap_sample_size=cfg.model.shap_sample_size,
        lgbm_params=(cfg.model.lgbm_params if cfg.model.lgbm_params else None),
        roi_proxy_weight_mode=cfg.model.roi_proxy_weight_mode,
        roi_proxy_max_odds_clip=cfg.model.roi_proxy_max_odds_clip,
        roi_proxy_normalize_weights=cfg.model.roi_proxy_normalize_weights,
        ensemble=cfg.model.ensemble,
        ensemble_lgbm_weight=cfg.model.ensemble_lgbm_weight,
        ensemble_mode=cfg.model.ensemble_mode,
        catboost_params=(cfg.model.catboost_params if cfg.model.catboost_params else None),
        stage1_classifier=cfg.model.stage1_classifier,
        xgboost_params=(cfg.model.xgboost_params if cfg.model.xgboost_params else None),
        ensemble_include_xgboost=cfg.model.ensemble_include_xgboost,
        ensemble_catboost_share_of_secondary=cfg.model.ensemble_catboost_share_of_secondary,
        ranking_aux_mode=cfg.model.ranking_aux_mode,
        ranking_aux_weight=cfg.model.ranking_aux_weight,
        ranking_aux_target_col=cfg.model.ranking_aux_target_col,
        ensemble_oof_stacking=cfg.model.ensemble_oof_stacking,
        ensemble_oof_stacking_inner_splits=cfg.model.ensemble_oof_stacking_inner_splits,
        ensemble_diverse_models=tuple(cfg.model.ensemble_diverse_models),
        ensemble_diverse_stacking=cfg.model.ensemble_diverse_stacking,
        ensemble_diverse_oof_inner_splits=cfg.model.ensemble_diverse_oof_inner_splits,
        extra_trees_params=(cfg.model.extra_trees_params if cfg.model.extra_trees_params else None),
        mlp_params=(cfg.model.mlp_params if cfg.model.mlp_params else None),
        ft_transformer_params=(cfg.model.ft_transformer_params if cfg.model.ft_transformer_params else None),
        node_params=(cfg.model.node_params if cfg.model.node_params else None),
        tabnet_params=(cfg.model.tabnet_params if cfg.model.tabnet_params else None),
        ensemble_diverse_meta_c=cfg.model.ensemble_diverse_meta_c,
        ensemble_diverse_ridge_c=cfg.model.ensemble_diverse_ridge_c,
        layer1_pure=cfg.model.layer1_pure,
        layer1_banned_features_json=(layer1_ban_path if cfg.model.layer1_pure else None),
        layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
        random_state=cfg.run.seed,
    )
    predictions = wf.predictions.copy()
    predictions = _attach_class_change_column(predictions, feat_df, cfg.period)
    if cfg.model.bundle_db_pre_race_odds_in_predictions:
        logger.info(
            "predictions に DB 発走前オッズ列を同梱 (export 専用・学習特徴には未使用)",
            snapshot_key=cfg.model.db_pre_race_odds_snapshot_key,
        )
        predictions = merge_db_pre_race_odds_snapshot_into_predictions(
            predictions,
            snapshot_key=cfg.model.db_pre_race_odds_snapshot_key,
            statement_timeout_ms=cfg.run.db_statement_timeout_ms,
        )
        wf.predictions = predictions
    return wf, predictions.copy()


def _profitability_run_scenario_evaluation(
    predictions: pd.DataFrame,
    cfg: ProfitabilityConfig,
    run_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, ScenarioResult | None]:
    """EV 閾値・スリッページ・券種の格子評価と scenario_summary 出力."""
    scenario_predictions = _apply_entry_class_change_filter(predictions, cfg.strategy)
    scenario_rows: list[ScenarioResult] = []
    best_bets = pd.DataFrame()
    best_daily = pd.DataFrame()
    best_result: ScenarioResult | None = None

    for slippage in cfg.strategy.odds_slippage_rates:
        for threshold in cfg.strategy.ev_thresholds:
            for bet_type in cfg.strategy.bet_types:
                result, bets, daily = evaluate_scenario(
                    scenario_predictions,
                    bet_type=bet_type,
                    ev_threshold=threshold,
                    slippage_rate=slippage,
                    strategy=cfg.strategy,
                    staking=cfg.staking,
                )
                result.selection_score = _compute_selection_score(result, cfg.acceptance)
                scenario_rows.append(result)
                if best_result is None or result.selection_score > best_result.selection_score:
                    best_result = result
                    best_bets = bets
                    best_daily = daily

    scenario_df = pd.DataFrame([asdict(x) for x in scenario_rows]).sort_values(
        ["selection_score", "roi", "n_bets", "bet_type", "ev_threshold"],
        ascending=[False, False, False, True, True],
    )
    scenario_df.to_csv(run_dir / "scenario_summary.csv", index=False)
    return scenario_df, best_bets, best_daily, best_result


def _save_wf_model_artifacts(
    artifacts: ModelArtifacts,
    run_dir: Path,
    *,
    promote_models_to_canonical: bool,
    canonical_models_dir: Path | None = None,
) -> None:
    """Walk-Forward モデル成果物を run 配下へ保存し、明示時のみ canonical へ反映する."""
    save_model_artifacts(artifacts, run_dir / "models")
    if not promote_models_to_canonical:
        logger.info(
            "モデルアーティファクトを run 配下のみ保存",
            run_copy=str(run_dir / "models"),
            promote_models_to_canonical=False,
        )
        return
    models_dir = canonical_models_dir or Path("artifacts/models")
    save_model_artifacts(artifacts, models_dir)
    logger.info(
        "モデルアーティファクトを保存完了",
        canonical=str(models_dir),
        run_copy=str(run_dir / "models"),
        promote_models_to_canonical=True,
    )


def _profitability_export_wf_csv_bundle(
    wf: WalkForwardResult,
    run_dir: Path,
    *,
    best_bets: pd.DataFrame,
    best_daily: pd.DataFrame,
    predictions: pd.DataFrame,
    promote_models_to_canonical: bool = False,
    canonical_models_dir: Path | None = None,
) -> tuple[pd.DataFrame, dict[str, float], dict[str, float] | None, float | None]:
    """フォールド要約・重要度・予測 CSV とモデルアーティファクトを書き出す."""
    fold_summary = pd.DataFrame(
        [
            {
                "fold_id": fr.fold_id,
                "train_start": fr.train_start,
                "train_end": fr.train_end,
                "test_start": fr.test_start,
                "test_end": fr.test_end,
                "n_train": fr.n_train,
                "n_test": fr.n_test,
                "logloss": fr.logloss,
                "logloss_calibrated": fr.logloss_calibrated,
            }
            for fr in wf.fold_results
        ]
    )
    if not fold_summary.empty:
        fold_summary.to_csv(run_dir / "fold_summary.csv", index=False)

    diverse_leg_long_df = _build_diverse_leg_logloss_long_df(wf.fold_results)
    diverse_leg_mean = mean_diverse_leg_logloss_over_folds(wf.fold_results)
    if not diverse_leg_long_df.empty:
        diverse_leg_long_df.to_csv(run_dir / "diverse_leg_logloss_by_fold.csv", index=False)
        (run_dir / "diverse_leg_logloss_mean.json").write_text(
            json.dumps(diverse_leg_mean, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )

    diverse_meta_by_fold_df = _build_diverse_meta_by_fold_df(wf.fold_results)
    meta_mean_coef = mean_diverse_meta_coef_by_layer(wf.fold_results)
    meta_mean_intercept = mean_diverse_meta_intercept(wf.fold_results)
    if not diverse_meta_by_fold_df.empty:
        diverse_meta_by_fold_df.to_csv(run_dir / "diverse_meta_by_fold.csv", index=False)
    if meta_mean_coef or meta_mean_intercept is not None:
        meta_summary: dict[str, Any] = {
            "meta_intercept_mean": meta_mean_intercept,
            "meta_coef_mean_by_layer": meta_mean_coef,
        }
        (run_dir / "diverse_meta_coef_mean.json").write_text(
            json.dumps(meta_summary, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )

    if wf.diverse_inner_oof is not None and not wf.diverse_inner_oof.empty:
        wf.diverse_inner_oof.to_csv(run_dir / "diverse_inner_oof_predictions.csv", index=False)
        corr_p = _diverse_inner_oof_leg_correlation(wf.diverse_inner_oof, method="pearson")
        if not corr_p.empty:
            corr_p.to_csv(run_dir / "diverse_inner_oof_leg_correlation_pearson.csv")
        corr_s = _diverse_inner_oof_leg_correlation(wf.diverse_inner_oof, method="spearman")
        if not corr_s.empty:
            corr_s.to_csv(run_dir / "diverse_inner_oof_leg_correlation_spearman.csv")

    feature_importance_df = _build_feature_importance_df(wf.feature_importances)
    feature_importance_df.to_csv(run_dir / "feature_importance.csv", index=False)

    feature_importance_by_fold_df = _build_feature_importance_by_fold_df(wf.fold_results)
    feature_importance_by_fold_df.to_csv(run_dir / "feature_importance_by_fold.csv", index=False)

    permutation_importance_df = _build_feature_importance_df(wf.permutation_importances)
    permutation_importance_df.to_csv(run_dir / "feature_importance_permutation.csv", index=False)

    permutation_importance_by_fold_df = _build_metric_importance_by_fold_df(
        wf.fold_results,
        metric="permutation",
    )
    permutation_importance_by_fold_df.to_csv(run_dir / "feature_importance_permutation_by_fold.csv", index=False)

    shap_importance_df = _build_feature_importance_df(wf.shap_importances)
    shap_importance_df.to_csv(run_dir / "feature_importance_shap.csv", index=False)

    shap_importance_by_fold_df = _build_metric_importance_by_fold_df(
        wf.fold_results,
        metric="shap",
    )
    shap_importance_by_fold_df.to_csv(run_dir / "feature_importance_shap_by_fold.csv", index=False)

    if wf.shap_signed_importances:
        shap_signed_df = _build_feature_importance_df(wf.shap_signed_importances)
        shap_signed_df.to_csv(run_dir / "feature_importance_shap_signed.csv", index=False)
        shap_signed_by_fold_df = _build_metric_importance_by_fold_df(
            wf.fold_results,
            metric="shap_signed",
        )
        shap_signed_by_fold_df.to_csv(run_dir / "feature_importance_shap_signed_by_fold.csv", index=False)

    if not best_bets.empty:
        best_bets.to_csv(run_dir / "bets_detail.csv", index=False)
    if not best_daily.empty:
        best_daily.to_csv(run_dir / "daily_summary.csv", index=False)
    predictions.to_csv(run_dir / "predictions.csv", index=False)

    if wf.model_artifacts is not None:
        _save_wf_model_artifacts(
            wf.model_artifacts,
            run_dir,
            promote_models_to_canonical=promote_models_to_canonical,
            canonical_models_dir=canonical_models_dir,
        )

    return feature_importance_df, diverse_leg_mean, meta_mean_coef, meta_mean_intercept


def run(
    config_path: Path,
    output_root: Path,
    *,
    cli_overrides: ProfitabilityCliOverrides | None = None,
) -> Path:
    """利益見積もりバックテストを実行する."""
    cfg = load_config(config_path)
    if cli_overrides is not None:
        cfg = apply_profitability_cli_overrides(cfg, cli_overrides)
    cfg = ensure_legacy_odds_run_name(cfg)
    started_at = datetime.now()

    logger.info(
        "再学習段 R1 入出力パス (T3-3)",
        phase="R1",
        config_path=str(config_path.resolve()),
        output_root=str(output_root.resolve()),
        run_name=cfg.run.name,
        test_end=cfg.period.test_end,
    )
    logger.info("利益見積もりラン開始", run_name=cfg.run.name, mode=cfg.run.mode)
    wf, predictions = _profitability_build_walk_forward_predictions(cfg)

    run_dir = output_root / cfg.run.name / started_at.strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    logger.info(
        "再学習段 R1 実行ディレクトリ確定 (T3-3)",
        phase="R1",
        run_dir=str(run_dir.resolve()),
        predictions_csv=str((run_dir / "predictions.csv").resolve()),
    )

    scenario_df, best_bets, best_daily, best_result = _profitability_run_scenario_evaluation(
        predictions,
        cfg,
        run_dir,
    )

    sensitivity_df = pd.DataFrame()
    if cfg.acceptance.enable_weight_sensitivity:
        sensitivity_df = _build_sensitivity_summary(scenario_df, cfg.acceptance)
        if not sensitivity_df.empty:
            sensitivity_df.to_csv(run_dir / "sensitivity_summary.csv", index=False)

    feature_importance_df, diverse_leg_mean, meta_mean_coef, meta_mean_intercept = _profitability_export_wf_csv_bundle(
        wf,
        run_dir,
        best_bets=best_bets,
        best_daily=best_daily,
        predictions=predictions,
        promote_models_to_canonical=cfg.run.promote_models_to_canonical,
    )

    regime_metrics: RegimeMetrics | None = None
    if cfg.regime.enabled and not best_bets.empty and not best_daily.empty:
        regime_metrics = run_regime_metrics(
            run_dir,
            months=cfg.regime.lookback_months,
            output_dir=run_dir,
            thresholds=RegimeThresholds(
                winter_highev_min_score=cfg.regime.winter_highev_min_score,
                neutral_min_score=cfg.regime.neutral_min_score,
            ),
        )

    roi_3pct = 0.0
    row_3pct = scenario_df[scenario_df["slippage_rate"] == 0.03]
    if not row_3pct.empty:
        roi_3pct = float(row_3pct.sort_values("roi", ascending=False).iloc[0]["roi"])
    if best_result is None:
        msg = "評価結果が空である"
        raise ValueError(msg)

    diverse_leg_roi_df = _build_diverse_leg_roi_at_best_scenario(
        predictions,
        best=best_result,
        strategy=cfg.strategy,
        staking=cfg.staking,
        acceptance=cfg.acceptance,
    )
    if not diverse_leg_roi_df.empty:
        diverse_leg_roi_df.to_csv(run_dir / "diverse_leg_roi_at_best_scenario.csv", index=False)

    decision, reasons = _judge_acceptance(best_result, cfg.acceptance, roi_3pct)
    break_even_alpha = _estimate_break_even_alpha(
        scenario_df,
        bet_type=best_result.bet_type,
        ev_threshold=best_result.ev_threshold,
    )
    safety_margin = break_even_alpha - cfg.acceptance.estimated_live_alpha if break_even_alpha is not None else None
    top_features_df = feature_importance_df.head(10).copy()
    top_features_map = {str(row["feature"]): float(row["importance"]) for _, row in top_features_df.iterrows()}

    report_lines = [
        f"# Profitability Report: {cfg.run.name}",
        "",
        "## Summary",
        "",
        f"- mode: `{cfg.run.mode}`",
        f"- staking_mode: `{cfg.staking.mode}`",
        f"- best_bet_type: `{best_result.bet_type}`",
        f"- rows(predictions): `{len(predictions)}`",
        f"- best_threshold: `{best_result.ev_threshold:.2f}`",
        f"- best_slippage: `{best_result.slippage_rate:.2%}`",
        f"- best_roi: `{best_result.roi:.3f}`",
        f"- best_n_bets: `{best_result.n_bets}`",
        f"- best_max_drawdown: `{best_result.max_drawdown:.1%}`",
        f"- best_sharpe_ratio: `{best_result.sharpe_ratio:.3f}`",
        f"- best_selection_score: `{best_result.selection_score:.4f}`",
        f"- roi_proxy_weight_mode: `{cfg.model.roi_proxy_weight_mode}`",
        f"- roi_proxy_max_odds_clip: `{cfg.model.roi_proxy_max_odds_clip:.2f}`",
        f"- roi_proxy_normalize_weights: `{cfg.model.roi_proxy_normalize_weights}`",
        f"- ranking_aux_mode: `{cfg.model.ranking_aux_mode}`",
        f"- ranking_aux_weight: `{cfg.model.ranking_aux_weight:.3f}`",
        f"- ranking_aux_target_col: `{cfg.model.ranking_aux_target_col}`",
        f"- roi_slippage_3pct: `{roi_3pct:.3f}`",
        f"- estimated_live_alpha: `{cfg.acceptance.estimated_live_alpha:.3f}`",
        (
            f"- break_even_alpha: `{break_even_alpha:.3f}`"
            if break_even_alpha is not None
            else "- break_even_alpha: `N/A`"
        ),
        (
            f"- safety_margin_alpha: `{safety_margin:+.3f}`"
            if safety_margin is not None
            else "- safety_margin_alpha: `N/A`"
        ),
        f"- decision: `{decision}`",
        "",
        "## Decision Reasons",
        "",
    ]
    if reasons:
        report_lines.extend([f"- {r}" for r in reasons])
    else:
        report_lines.append("- 採用基準を満たす")

    if diverse_leg_mean:
        report_lines.extend(
            [
                "",
                "## Diverse stack: per-leg logloss (test fold)",
                "",
                "各脚の周辺勝率に対する当該テスト折の logloss (メタ合成・校正前)。"
                "`predictions.csv` の `pred_leg_*` と対応。",
                "",
                "| leg | mean logloss_raw |",
                "| ---: | ---: |",
            ]
        )
        for leg in sorted(diverse_leg_mean.keys()):
            report_lines.append(f"| `{leg}` | {diverse_leg_mean[leg]:.4f} |")
        report_lines.extend(
            [
                "",
                "- 詳細: `diverse_leg_logloss_by_fold.csv` / `diverse_leg_logloss_mean.json`",
            ]
        )

    if not diverse_leg_roi_df.empty:
        report_lines.extend(
            [
                "",
                "## Diverse stack: leg ROI (best scenario fixed)",
                "",
                "シナリオ格子で選ばれた **最良の** `bet_type` / `ev_threshold` / `slippage_rate` を固定し、"
                "各脚の周辺確率 (`pred_leg_*`) を `pred_proba` に差し替えて再評価した ROI。"
                "`__stacked_final__` は差し替えなしの最終予測列 (整合確認用)。"
                "脚はメタ前の周辺確率・最終列は校正後などでスケールが異なる場合がある。",
                "",
                "| leg | roi | n_bets | hit_rate | max_dd | sharpe | sel_score |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for _, r in diverse_leg_roi_df.iterrows():
            report_lines.append(
                f"| `{r['leg']}` | {r['roi']:.3f} | {int(r['n_bets'])} | "
                f"{r['hit_rate']:.1%} | {r['max_drawdown']:.1%} | "
                f"{r['sharpe_ratio']:.3f} | {r['selection_score']:.4f} |"
            )
        report_lines.extend(
            [
                "",
                "- 詳細: `diverse_leg_roi_at_best_scenario.csv`",
            ]
        )

    if meta_mean_coef or meta_mean_intercept is not None:
        report_lines.extend(
            [
                "",
                "## Diverse meta (LogisticRegression)",
                "",
            ]
        )
        if meta_mean_intercept is not None:
            report_lines.append(f"- mean `meta_intercept`: `{meta_mean_intercept:.6f}`")
        if meta_mean_coef:
            report_lines.extend(
                [
                    "",
                    "| layer | mean coef |",
                    "| ---: | ---: |",
                ]
            )
            for lyr in sorted(meta_mean_coef.keys()):
                report_lines.append(f"| `{lyr}` | {meta_mean_coef[lyr]:.6f} |")
        report_lines.extend(
            [
                "",
                "- 詳細: `diverse_meta_by_fold.csv` / `diverse_meta_coef_mean.json`",
            ]
        )

    if wf.diverse_inner_oof is not None and not wf.diverse_inner_oof.empty:
        report_lines.extend(
            [
                "",
                "## Diverse inner OOF (stack features for meta)",
                "",
                "学習窓 `fit_df` 各行の、inner CV による OOF 周辺確率。`wf_fold_id` は Walk-Forward の外側折。",
                "",
                "- `diverse_inner_oof_predictions.csv`",
                "- `diverse_inner_oof_leg_correlation_pearson.csv` / `diverse_inner_oof_leg_correlation_spearman.csv`",
            ]
        )

    report_lines.extend(
        [
            "",
            "## Feature Importance (Top 10)",
            "",
        ]
    )
    if top_features_df.empty:
        report_lines.append("- 特徴量重要度を算出できなかった")
    else:
        report_lines.extend(
            [
                "| rank | feature | importance |",
                "| ---: | ------- | ---------: |",
            ]
        )
        for _, row in top_features_df.iterrows():
            report_lines.append(f"| {int(row['rank'])} | `{row['feature']}` | {float(row['importance']):.2f} |")
        report_lines.extend(
            [
                "",
                "- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`",
            ]
        )

    if cfg.model.importance_audit_enabled:
        report_lines.extend(
            [
                "",
                "## Importance Audit (Permutation / SHAP)",
                "",
                f"- importance_audit_top_n: `{cfg.model.importance_audit_top_n}`",
                f"- permutation_n_repeats: `{cfg.model.permutation_n_repeats}`",
                f"- shap_sample_size: `{cfg.model.shap_sample_size}`",
            ]
        )
        report_lines.extend(
            [
                "- 詳細CSV: "
                "`feature_importance_permutation.csv` / "
                "`feature_importance_permutation_by_fold.csv` / "
                "`feature_importance_shap.csv` / "
                "`feature_importance_shap_by_fold.csv`",
            ]
        )

    if not sensitivity_df.empty:
        report_lines.extend(
            [
                "",
                "## Weight Sensitivity (Top by Profile)",
                "",
            ]
        )
        for _, row in sensitivity_df.iterrows():
            report_lines.append(
                "- "
                f"{row['profile']}: "
                f"score={row['best_profile_score']:.4f}, "
                f"bet_type={row['best_bet_type']}, "
                f"ev={row['best_ev_threshold']:.2f}, "
                f"slip={row['best_slippage_rate']:.2%}, "
                f"roi={row['best_roi']:.3f}, "
                f"n_bets={int(row['best_n_bets'])}"
            )

    if regime_metrics is not None:
        window_text = (
            f"{regime_metrics.window_start.date().isoformat()} ~ {regime_metrics.window_end.date().isoformat()}"
        )
        threshold_text = f"winter={cfg.regime.winter_highev_min_score:.1f}, neutral={cfg.regime.neutral_min_score:.1f}"
        report_lines.extend(
            [
                "",
                "## Regime Decision",
                "",
                f"- lookback_months: `{cfg.regime.lookback_months}`",
                f"- regime_score: `{regime_metrics.regime_score:.1f}`",
                f"- suggested_mode: `{regime_metrics.suggested_mode}`",
                f"- window: `{window_text}`",
                f"- roi: `{regime_metrics.roi:.3f}`",
                f"- max_drawdown: `{regime_metrics.max_drawdown:.1%}`",
                f"- hit_rate: `{regime_metrics.hit_rate:.1%}`",
                f"- avg_odds: `{regime_metrics.avg_odds:.2f}`",
                f"- bet_density(件/日): `{regime_metrics.bet_density:.2f}`",
                f"- thresholds: `{threshold_text}`",
            ]
        )

    (run_dir / "report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    meta = {
        "run_name": cfg.run.name,
        "seed": cfg.run.seed,
        "period": {
            "train_start": cfg.period.train_start,
            "train_end": cfg.period.train_end,
            "test_start": cfg.period.test_start,
            "test_end": cfg.period.test_end,
            "fold_size_days": cfg.period.fold_size_days,
        },
        "mode": cfg.run.mode,
        "started_at": started_at.isoformat(),
        "finished_at": datetime.now().isoformat(),
        "config_path": str(config_path),
        "decision": decision,
        "reasons": reasons,
        "estimated_live_alpha": cfg.acceptance.estimated_live_alpha,
        "break_even_alpha": break_even_alpha,
        "safety_margin_alpha": safety_margin,
        "top_features": top_features_map,
        "roi_proxy_weighting": {
            "mode": cfg.model.roi_proxy_weight_mode,
            "max_odds_clip": cfg.model.roi_proxy_max_odds_clip,
            "normalize_weights": cfg.model.roi_proxy_normalize_weights,
        },
        "ranking_aux": {
            "mode": cfg.model.ranking_aux_mode,
            "weight": cfg.model.ranking_aux_weight,
        },
        "diverse_leg_logloss_mean": diverse_leg_mean,
        "diverse_leg_roi_at_best_scenario": (
            diverse_leg_roi_df.to_dict("records") if not diverse_leg_roi_df.empty else None
        ),
        "diverse_meta_coef_mean": meta_mean_coef,
        "diverse_meta_intercept_mean": meta_mean_intercept,
        "regime_decision": (
            {
                "enabled": True,
                "lookback_months": cfg.regime.lookback_months,
                "regime_score": regime_metrics.regime_score,
                "suggested_mode": regime_metrics.suggested_mode,
                "window_start": regime_metrics.window_start.date().isoformat(),
                "window_end": regime_metrics.window_end.date().isoformat(),
                "threshold_winter_highev_min_score": cfg.regime.winter_highev_min_score,
                "threshold_neutral_min_score": cfg.regime.neutral_min_score,
            }
            if regime_metrics is not None
            else {"enabled": False}
        ),
        "strategy_scenario_grid": {
            "bet_types": [str(b) for b in cfg.strategy.bet_types],
            "ev_thresholds": [float(x) for x in cfg.strategy.ev_thresholds],
            "odds_slippage_rates": [float(x) for x in cfg.strategy.odds_slippage_rates],
        },
    }
    repro = build_run_reproducibility_meta(
        config_path=config_path,
        config_dict=cfg.model_dump(mode="json"),
        run_dir=run_dir,
        banned_features_json=cfg.model.layer1_banned_features_json,
        input_row_counts_by_period={"predictions_rows": len(predictions)},
    )
    meta = merge_run_meta(cast("dict[str, object]", meta), repro)
    (run_dir / "run_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    logger.info("利益見積もりラン完了", run_dir=str(run_dir), decision=decision)
    return run_dir


def parse_args() -> argparse.Namespace:
    """CLI 引数をパースする."""
    parser = argparse.ArgumentParser(description="利益見積もりバックテストを実行する")
    parser.add_argument(
        "--config",
        default="configs/backtest/profitability_estimation.toml",
        help="実行設定 TOML パス",
    )
    parser.add_argument(
        "--output-root",
        default="artifacts/backtest",
        help="成果物出力ルート",
    )
    parser.add_argument("--seed", type=int, default=None, help="[run].seed を上書きする (未指定時は TOML 従う)")
    parser.add_argument("--train-start", default=None, help="[period].train_start を上書きする")
    parser.add_argument("--train-end", default=None, help="[period].train_end を上書きする")
    parser.add_argument("--test-start", default=None, help="[period].test_start を上書きする")
    parser.add_argument("--test-end", default=None, help="[period].test_end を上書きする")
    parser.add_argument(
        "--run-name-suffix",
        default="",
        help="[run].name に追記するサフィックス (例: _p45sens_s42)。成果物は output_root/<追記後name>/ に出力される",
    )
    parser.add_argument(
        "--single-ev-threshold",
        type=float,
        default=None,
        help="[strategy].ev_thresholds をこの 1 値のみに置き換える (--single-slippage-rate と併用)",
    )
    parser.add_argument(
        "--single-slippage-rate",
        type=float,
        default=None,
        help="[strategy].odds_slippage_rates をこの 1 値のみに置き換える (--single-ev-threshold と併用)",
    )
    parser.add_argument(
        "--promote-models-to-canonical",
        action="store_true",
        help="Walk-Forward 完走後に artifacts/models へ stage1 成果物を反映する (既定: 反映しない)",
    )
    return parser.parse_args()


def _cli_overrides_from_args(args: argparse.Namespace) -> ProfitabilityCliOverrides | None:
    if (
        args.seed is None
        and args.train_start is None
        and args.train_end is None
        and args.test_start is None
        and args.test_end is None
        and not str(args.run_name_suffix or "").strip()
        and args.single_ev_threshold is None
        and args.single_slippage_rate is None
        and not args.promote_models_to_canonical
    ):
        return None
    return ProfitabilityCliOverrides(
        seed=args.seed,
        train_start=args.train_start,
        train_end=args.train_end,
        test_start=args.test_start,
        test_end=args.test_end,
        run_name_suffix=str(args.run_name_suffix or ""),
        single_ev_threshold=args.single_ev_threshold,
        single_slippage_rate=args.single_slippage_rate,
        promote_models_to_canonical=True if args.promote_models_to_canonical else None,
    )


def main() -> None:
    """CLI エントリーポイント."""
    args = parse_args()
    run(Path(args.config), Path(args.output_root), cli_overrides=_cli_overrides_from_args(args))


if __name__ == "__main__":
    main()
