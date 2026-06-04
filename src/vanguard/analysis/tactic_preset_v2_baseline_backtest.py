"""戦術プリセット v2 対照用 MILP BT artifact 生成.

v3 四戦術 BT との H2 / pipeline drift 比較用に、v2 定義の 4 preset
(標準 + 保守 + 分散 + 積極) のみを現行コード上で再実行する。
v2 の「積極」は v3 の ``gamble`` (MILP 期待値最大化) に相当する。
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    PresetMetrics,
    resolve_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    PresetBacktestMilpArtifact,
    portfolio_params_for_preset_milp,
    resolve_settlement_supplements,
    simulate_preset_milp_backtest,
    write_preset_backtest_milp_artifact,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.services.tactic_profile import is_tactic_profile_v2_enabled

logger = structlog.get_logger()

# 2026-05-29 生成の historical 退避 (O2 初回比較用)
DEFAULT_V2_BASELINE_HISTORICAL_PATH = Path("artifacts/monitoring/preset_backtest_milp_v2_baseline_20260530.json")

# 現行パイプラインで再生成した v2 対照正本 (M6 · O2 フォロー)
DEFAULT_V2_BASELINE_PATH = Path("artifacts/monitoring/preset_backtest_milp_v2_baseline_rerun_20260604.json")

# (artifact 出力 key, 表示ラベル, simulate 用 dashboard preset key)
V2_BASELINE_PRESET_RUNS: tuple[tuple[str, str, str], ...] = (
    ("standard", "標準", "standard"),
    ("conservative", "保守", "conservative"),
    ("diversified", "分散", "diversified"),
    ("aggressive", "積極", "gamble"),
)

V2_BASELINE_NOTE = "OOF 固定予測 + v3 TacticProfile (v2 対照: 4 preset · aggressive=gamble/MILP · 新積極は含まない)."


def build_v2_baseline_preset_backtest_milp_artifact(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    settlement_supplements: dict[str, Path] | None = None,
    max_races_per_window: int = 0,
) -> PresetBacktestMilpArtifact:
    """v2 定義 4 preset の MILP フル BT 結果を生成する."""
    resolved_windows = resolve_oof_window_paths(windows=window_to_path)
    if resolved_windows is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    presets: list[PresetMetrics] = []
    selector_by_preset: dict[str, str] = {}

    for output_key, label, simulate_key in V2_BASELINE_PRESET_RUNS:
        logger.info(
            "v2 baseline MILP BT 開始",
            output_key=output_key,
            simulate_key=simulate_key,
        )
        preset_params = portfolio_params_for_preset_milp(base_params, simulate_key)
        selector_by_preset[output_key] = str(preset_params.single_race_selector_mode)
        metrics = simulate_preset_milp_backtest(
            preset_key=simulate_key,
            label=label,
            window_to_path=resolved_windows,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            max_races_per_window=max_races_per_window,
        )
        metrics_out: PresetMetrics = {**metrics, "key": output_key, "label": label}
        presets.append(metrics_out)
        logger.info(
            "v2 baseline MILP BT 完了",
            output_key=output_key,
            n_bets=metrics_out.get("n_bets"),
            roi=metrics_out.get("roi"),
        )

    supplement_meta = {key: str(path) for key, path in (settlement_supplements or {}).items()}
    v2_enabled = is_tactic_profile_v2_enabled()
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "single_race_milp",
        "approach_version": "B",
        "note": V2_BASELINE_NOTE,
        "params_toml": str(params_toml),
        "selector_mode": "per_tactic",
        "selector_per_tactic": True,
        "selector_by_preset": selector_by_preset,
        "tactic_profile_v2": v2_enabled,
        "windows": {key: str(path) for key, path in resolved_windows.items()},
        "settlement_supplements": supplement_meta,
        "presets": presets,
    }


def run_and_save_v2_baseline_preset_backtest_milp(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    settlement_dir: Path = DEFAULT_SETTLEMENT_DIR,
    export_settlement: bool = False,
    force_settlement_export: bool = False,
    max_races_per_window: int = 0,
    output_path: Path = DEFAULT_V2_BASELINE_PATH,
) -> PresetBacktestMilpArtifact:
    """v2 baseline BT を実行して artifact を保存する."""
    resolved_windows = resolve_oof_window_paths(windows=window_to_path)
    if resolved_windows is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)

    supplements = resolve_settlement_supplements(
        window_to_path=resolved_windows,
        settlement_dir=settlement_dir,
        export_missing=export_settlement,
        force_export=force_settlement_export,
    )
    artifact = build_v2_baseline_preset_backtest_milp_artifact(
        params_toml=params_toml,
        window_to_path=resolved_windows,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
    )
    write_preset_backtest_milp_artifact(artifact, output_path=output_path)
    return artifact
