"""race-meta pace_scenario Brier 改善の ablation 実験 (Plan §5.9 / Gate 3 向け)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, TypedDict

import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
from sklearn.model_selection import GroupKFold

from vanguard.analysis.race_meta import PACE_SCENARIO_LABELS
from vanguard.analysis.race_meta_labels import (
    PACE_INDEX_HIGH,
    PACE_INDEX_MIDDLE_LOW,
    PACE_INDEX_SLOW,
    PACE_INDEX_SUPER_HIGH,
    multiclass_brier_score,
    pace_scenario_to_index,
)
from vanguard.analysis.race_meta_train import _prepare_feature_matrix, _scaled_lgbm_params

logger = structlog.get_logger()

AblationKind = Literal[
    "baseline_5class",
    "class_weight_balanced",
    "merge_3class_fast_middle_slow",
    "threshold_relaxed_middle",
    "threshold_tight_middle",
    "merge_3class_plus_class_weight",
]


class PaceAblationResult(TypedDict):
    """単一 ablation の OOF 結果."""

    kind: str
    n_classes: int
    class_labels: list[str]
    pace_scenario_brier: float
    pace_scenario_distribution: dict[str, int]
    lgbm_params_extra: dict[str, Any]
    threshold_note: str


@dataclass(frozen=True)
class PaceThresholds:
    """pace_index → 5 値ラベル閾値."""

    super_high: float = PACE_INDEX_SUPER_HIGH
    high: float = PACE_INDEX_HIGH
    middle_low: float = PACE_INDEX_MIDDLE_LOW
    slow: float = PACE_INDEX_SLOW


DEFAULT_THRESHOLDS = PaceThresholds()
RELAXED_THRESHOLDS = PaceThresholds(super_high=1.25, high=1.08, middle_low=0.92, slow=0.78)
TIGHT_THRESHOLDS = PaceThresholds(super_high=1.15, high=1.02, middle_low=0.98, slow=0.85)

MERGE_3CLASS_MAP: dict[str, str] = {
    "SUPER_HIGH": "FAST",
    "HIGH": "FAST",
    "MIDDLE": "MIDDLE",
    "SLOW": "SLOW",
    "SUPER_SLOW": "SLOW",
}

MERGE_3CLASS_LABELS: tuple[str, ...] = ("FAST", "MIDDLE", "SLOW")


def classify_pace_scenario_with_thresholds(pace_index: float, thresholds: PaceThresholds) -> str | None:
    """可変閾値で 5 値 pace_scenario を返す."""
    if not np.isfinite(pace_index):
        return None
    if pace_index > thresholds.super_high:
        return "SUPER_HIGH"
    if pace_index > thresholds.high:
        return "HIGH"
    if pace_index >= thresholds.middle_low:
        return "MIDDLE"
    if pace_index >= thresholds.slow:
        return "SLOW"
    return "SUPER_SLOW"


def merge_pace_label(label: str, merge_map: dict[str, str]) -> str:
    """5 値ラベルを統合クラスに写像する."""
    merged = merge_map.get(label)
    if merged is None:
        msg = f"未知の pace_scenario: {label!r}"
        raise ValueError(msg)
    return merged


def merged_label_to_index(label: str, class_labels: tuple[str, ...]) -> int:
    """統合ラベルを LightGBM 用整数に変換する."""
    try:
        return class_labels.index(label)
    except ValueError as exc:
        msg = f"未知の統合 pace_scenario: {label!r}"
        raise ValueError(msg) from exc


def _apply_label_strategy(
    race_df: pd.DataFrame,
    *,
    kind: AblationKind,
) -> tuple[pd.DataFrame, tuple[str, ...], dict[str, Any], str]:
    """ablation 種別に応じて学習ラベル列とクラス定義を返す."""
    work = race_df.copy()
    params_extra: dict[str, Any] = {}
    threshold_note = "Vol.II §06 既定閾値"

    if kind == "threshold_relaxed_middle":
        thresholds = RELAXED_THRESHOLDS
        threshold_note = "MIDDLE 帯拡大 (super_high=1.25, high=1.08, middle_low=0.92, slow=0.78)"
        work["pace_label"] = work["pace_index"].map(lambda v: classify_pace_scenario_with_thresholds(v, thresholds))
        class_labels = PACE_SCENARIO_LABELS
    elif kind == "threshold_tight_middle":
        thresholds = TIGHT_THRESHOLDS
        threshold_note = "MIDDLE 帯縮小 (super_high=1.15, high=1.02, middle_low=0.98, slow=0.85)"
        work["pace_label"] = work["pace_index"].map(lambda v: classify_pace_scenario_with_thresholds(v, thresholds))
        class_labels = PACE_SCENARIO_LABELS
    elif kind in {"merge_3class_fast_middle_slow", "merge_3class_plus_class_weight"}:
        work["pace_label"] = work["pace_scenario"].map(lambda v: merge_pace_label(str(v), MERGE_3CLASS_MAP))
        class_labels = MERGE_3CLASS_LABELS
        threshold_note = "SUPER_HIGH+HIGH→FAST, SLOW+SUPER_SLOW→SLOW"
        if kind == "merge_3class_plus_class_weight":
            params_extra["class_weight"] = "balanced"
    elif kind == "class_weight_balanced":
        work["pace_label"] = work["pace_scenario"]
        class_labels = PACE_SCENARIO_LABELS
        params_extra["class_weight"] = "balanced"
    else:
        work["pace_label"] = work["pace_scenario"]
        class_labels = PACE_SCENARIO_LABELS

    work = work.dropna(subset=["pace_label"]).copy()
    return work, class_labels, params_extra, threshold_note


def run_pace_scenario_ablation(
    race_df: pd.DataFrame,
    kind: AblationKind,
    *,
    n_splits: int = 5,
    random_state: int = 42,
) -> PaceAblationResult:
    """単一 ablation で pace_scenario OOF Brier を算出する."""
    labeled = race_df.dropna(subset=["pace_scenario", "pace_index"]).copy()
    if labeled.empty:
        msg = "pace_scenario ラベル付きレースが空である"
        raise ValueError(msg)

    labeled_with_labels, class_labels, params_extra, threshold_note = _apply_label_strategy(labeled, kind=kind)
    labeled = labeled_with_labels.sort_values("race_date").reset_index(drop=True)

    if kind in {"merge_3class_fast_middle_slow", "merge_3class_plus_class_weight"}:
        y_pace = labeled["pace_label"].map(lambda v: merged_label_to_index(str(v), class_labels)).astype(int).to_numpy()
    else:
        y_pace = labeled["pace_label"].map(pace_scenario_to_index).astype(int).to_numpy()

    x = _prepare_feature_matrix(labeled)
    groups = labeled["race_date"].dt.to_period("M").astype(str).to_numpy()
    n_classes = len(class_labels)

    base_params: dict[str, Any] = {
        "objective": "multiclass",
        "num_class": n_classes,
        "metric": "multi_logloss",
        "num_leaves": 31,
        "max_depth": 6,
        "min_child_samples": 30,
        "learning_rate": 0.05,
        "n_estimators": 300,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "verbose": -1,
        **params_extra,
    }
    pace_params = _scaled_lgbm_params(base_params, len(labeled))

    oof_pace_prob = np.zeros((len(labeled), n_classes), dtype=float)
    splitter = GroupKFold(n_splits=min(n_splits, len(np.unique(groups))))
    for fold_idx, (train_idx, valid_idx) in enumerate(splitter.split(x, y_pace, groups)):
        x_train, x_valid = x.iloc[train_idx], x.iloc[valid_idx]
        pace_model = lgb.LGBMClassifier(**pace_params, random_state=random_state + fold_idx)
        pace_model.fit(x_train, y_pace[train_idx])
        fold_proba = pace_model.predict_proba(x_valid)
        aligned = np.zeros((len(valid_idx), n_classes), dtype=float)
        for col_idx, cls in enumerate(pace_model.classes_):
            aligned[:, int(cls)] = fold_proba[:, col_idx]
        oof_pace_prob[valid_idx] = aligned
        logger.info("pace ablation fold 完了", kind=kind, fold=fold_idx + 1)

    pace_brier = multiclass_brier_score(y_pace, oof_pace_prob, n_classes=n_classes)
    dist = labeled["pace_label"].value_counts().to_dict()

    return PaceAblationResult(
        kind=kind,
        n_classes=n_classes,
        class_labels=list(class_labels),
        pace_scenario_brier=pace_brier,
        pace_scenario_distribution={str(k): int(v) for k, v in dist.items()},
        lgbm_params_extra=params_extra,
        threshold_note=threshold_note,
    )


def run_all_pace_ablations(
    race_df: pd.DataFrame,
    *,
    n_splits: int = 5,
    random_state: int = 42,
) -> list[PaceAblationResult]:
    """定義済み ablation を順に実行する."""
    kinds: tuple[AblationKind, ...] = (
        "baseline_5class",
        "class_weight_balanced",
        "merge_3class_fast_middle_slow",
        "threshold_relaxed_middle",
        "threshold_tight_middle",
        "merge_3class_plus_class_weight",
    )
    results: list[PaceAblationResult] = []
    for kind in kinds:
        results.append(
            run_pace_scenario_ablation(
                race_df,
                kind,
                n_splits=n_splits,
                random_state=random_state,
            )
        )
    return results
