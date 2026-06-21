"""COMBO-87106 開発 Shadow の定期観察 (v40 V2 / v41 W3 継続)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.phase_p1_unreflected_impl_bt import (
    FIRM_BOUNDED_CONFIG,
    _run_pro_quint_variant_bt,
)
from vanguard.analysis.phase_p1_unreflected_impl_closure import (
    DEFAULT_PARAMS_TOML,
    OUTPUT_SUBDIR,
    P1_COMBOS,
    P1ComboSpec,
    _bt_summary_from_artifact_file,
    _run_combo_bt,
)
from vanguard.analysis.phase_t_t6_q_asset_reconnect import materialize_t6_eval_oof_paths
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.promoted_l1_oof_backup import (
    PromotedL1OofBackupConfig,
    backup_promoted_l1_oof,
)

logger = structlog.get_logger()

APPROACH = "combo87106_continue_observation"
REFERENCE_U1_JSON = Path("artifacts/monitoring/combo87106_shadow_deepening_20260609.json")
HISTORICAL_U1_ROI_PCT = 222.6
REFERENCE_MODE = "firm_bounded_dual_track"
BASELINE_TOLERANCE_PP = 5.0
MIN_BETS_WARN = 150
AGGRESSIVE_PRESET_KEY = "aggressive"
STANDARD_PRESET_KEY = "standard"

DEFAULT_JSON = Path("artifacts/monitoring/combo87106_observation_20260613.json")
DEFAULT_MD = Path("docs/analysis/evidence/combo87106_observation_20260613.md")
PREVIOUS_JSON = Path("artifacts/monitoring/combo87106_observation_20260612.json")


class PresetObservationMetrics(TypedDict):
    roi_pct: float | None
    n_bets: int
    n_races: int


class Combo87106ObservationArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    observation_round: int
    reference_u1_json: str
    previous_observation_json: str
    reference_mode: str
    histor_u1_historical_roi_pct: float
    default_baseline_standard_roi_pct: float
    firm_bounded_baseline_standard_roi_pct: float
    firm_bounded_baseline_aggressive_roi_pct: float
    combo87106_standard_roi_pct: float
    combo87106_aggressive_roi_pct: float
    delta_vs_default_baseline_pp: float
    delta_vs_firm_bounded_aggressive_pp: float
    within_firm_bounded_aggressive_tolerance: bool
    structural_standard_zero: bool
    delta_vs_historical_u1_pp: float
    n_bets_standard: int
    n_bets_aggressive: int
    verdict: dict[str, object]
    commands: list[str]
    notes: list[str]


@dataclass(frozen=True)
class Combo87106ObservationConfig:
    observation_round: int = 4
    approach_version: str = "observation_v4"
    json_path: Path = DEFAULT_JSON
    md_path: Path = DEFAULT_MD
    previous_json: Path = PREVIOUS_JSON
    histor_u1_historical_roi_pct: float = HISTORICAL_U1_ROI_PCT
    skip_bt_rerun: bool = False
    backup_oof_first: bool = False
    backup_reason: str = "pre_combo_monthly_observation"


def _combo_spec() -> P1ComboSpec:
    for combo in P1_COMBOS:
        if combo.combo_id == "COMBO-87106":
            return combo
    msg = "COMBO-87106 が P1_COMBOS に存在しない"
    raise ValueError(msg)


def _preset_metrics_from_artifact(path: Path, preset_key: str) -> PresetObservationMetrics:
    """BT artifact から preset 指標を抽出する."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    lt = as_dict(raw.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") != preset_key:
            continue
        roi = block.get("roi")
        return PresetObservationMetrics(
            roi_pct=float(roi) * 100.0 if isinstance(roi, (int, float)) else None,
            n_bets=as_int(block.get("n_bets")) or 0,
            n_races=as_int(block.get("n_races")) or 0,
        )
    return PresetObservationMetrics(roi_pct=None, n_bets=0, n_races=0)


def run_combo87106_observation(
    *,
    cfg: Combo87106ObservationConfig | None = None,
) -> Combo87106ObservationArtifact:
    """COMBO-87106 BT を再実行し、観察 JSON / evidence を生成する."""
    config = cfg or Combo87106ObservationConfig()
    combo = _combo_spec()
    if config.backup_oof_first and not config.skip_bt_rerun:
        backup_promoted_l1_oof(cfg=PromotedL1OofBackupConfig(reason=config.backup_reason))

    window_paths = materialize_t6_eval_oof_paths()
    output_root = Path("artifacts/monitoring") / OUTPUT_SUBDIR
    output_root.mkdir(parents=True, exist_ok=True)

    default_baseline_path = output_root / "baseline_pro_quint_bt.json"
    firm_baseline_path = output_root / "firm_bounded_baseline_pro_quint_bt.json"
    combo_path = output_root / "combo87106_combo_bt.json"

    if not config.skip_bt_rerun:
        default_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
        firm_params = load_params_from_toml(FIRM_BOUNDED_CONFIG)
        _run_pro_quint_variant_bt(
            window_paths=window_paths,
            params=default_params,
            output_path=default_baseline_path,
            label="default_baseline",
        )
        _run_pro_quint_variant_bt(
            window_paths=window_paths,
            params=firm_params,
            output_path=firm_baseline_path,
            label="firm_bounded_baseline",
        )
        _run_combo_bt(
            spec=combo,
            window_paths=window_paths,
            output_root=output_root,
            baseline_std_roi=as_float(_bt_summary_from_artifact_file(firm_baseline_path).get("standard_combined_roi")),
        )

    default_std = _preset_metrics_from_artifact(default_baseline_path, STANDARD_PRESET_KEY)
    firm_std = _preset_metrics_from_artifact(firm_baseline_path, STANDARD_PRESET_KEY)
    firm_aggressive = _preset_metrics_from_artifact(firm_baseline_path, AGGRESSIVE_PRESET_KEY)
    combo_std = _preset_metrics_from_artifact(combo_path, STANDARD_PRESET_KEY)
    combo_aggressive = _preset_metrics_from_artifact(combo_path, AGGRESSIVE_PRESET_KEY)

    combo_std_roi = combo_std["roi_pct"]
    combo_aggressive_roi = combo_aggressive["roi_pct"]
    firm_aggressive_roi = firm_aggressive["roi_pct"]

    delta_default_pp: float | None = None
    if combo_std_roi is not None and default_std["roi_pct"] is not None:
        delta_default_pp = combo_std_roi - default_std["roi_pct"]

    delta_historical_u1_pp: float | None = None
    if combo_std_roi is not None:
        delta_historical_u1_pp = combo_std_roi - config.histor_u1_historical_roi_pct

    delta_firm_aggressive_pp: float | None = None
    if combo_aggressive_roi is not None and firm_aggressive_roi is not None:
        delta_firm_aggressive_pp = combo_aggressive_roi - firm_aggressive_roi

    within_firm_aggressive_tolerance = (
        delta_firm_aggressive_pp is not None and delta_firm_aggressive_pp >= -BASELINE_TOLERANCE_PP
    )
    structural_standard_zero = combo_std["n_bets"] == 0
    aggressive_n_bets_ok = combo_aggressive["n_bets"] > 0
    aggressive_reproduction = "PASS" if within_firm_aggressive_tolerance and aggressive_n_bets_ok else "FAIL"
    n_bets_verdict = "WARN" if combo_aggressive["n_bets"] < MIN_BETS_WARN else "OK"
    overall = "CONTINUE_OBSERVATION" if aggressive_reproduction == "PASS" else "REVIEW_REQUIRED"

    histor_u1_note = (
        f"U1 歴史参照 {config.histor_u1_historical_roi_pct}% は判定に使わない (参考: {delta_historical_u1_pp:+.1f}pp)。"
        if delta_historical_u1_pp is not None
        else f"U1 歴史参照 {config.histor_u1_historical_roi_pct}% は判定に使わない (参考: n/a)。"
    )

    artifact: Combo87106ObservationArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": config.approach_version,
        "observation_round": config.observation_round,
        "reference_u1_json": str(REFERENCE_U1_JSON),
        "previous_observation_json": str(config.previous_json),
        "reference_mode": REFERENCE_MODE,
        "histor_u1_historical_roi_pct": config.histor_u1_historical_roi_pct,
        "default_baseline_standard_roi_pct": default_std["roi_pct"] or 0.0,
        "firm_bounded_baseline_standard_roi_pct": firm_std["roi_pct"] or 0.0,
        "firm_bounded_baseline_aggressive_roi_pct": firm_aggressive_roi or 0.0,
        "combo87106_standard_roi_pct": combo_std_roi or 0.0,
        "combo87106_aggressive_roi_pct": combo_aggressive_roi or 0.0,
        "delta_vs_default_baseline_pp": delta_default_pp or 0.0,
        "delta_vs_firm_bounded_aggressive_pp": delta_firm_aggressive_pp or 0.0,
        "within_firm_bounded_aggressive_tolerance": within_firm_aggressive_tolerance,
        "structural_standard_zero": structural_standard_zero,
        "delta_vs_historical_u1_pp": delta_historical_u1_pp or 0.0,
        "n_bets_standard": combo_std["n_bets"],
        "n_bets_aggressive": combo_aggressive["n_bets"],
        "verdict": {
            "aggressive_reproduction": aggressive_reproduction,
            "structural_standard_zero": structural_standard_zero,
            "n_bets": n_bets_verdict,
            "overall": overall,
            "production_toml_change": False,
        },
        "commands": [
            "COMBO-87106 combo BT re-run (phase_p1_unreflected_impl_closure._run_combo_bt)",
            f"combo artifact: {combo_path}",
            f"firm_bounded baseline: {firm_baseline_path}",
        ],
        "notes": [
            f"v43 B1 round {config.observation_round} — firm_bounded_dual_track 判定。",
            f"積極 preset firm_bounded 比 ±{BASELINE_TOLERANCE_PP}pp: {within_firm_aggressive_tolerance}。",
            f"標準 preset 0 件は構造的非適合として記録 (expected={structural_standard_zero})。",
            histor_u1_note,
            "本番 TOML 自動反映なし。",
        ],
    }

    config.json_path.parent.mkdir(parents=True, exist_ok=True)
    config.json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    config.md_path.parent.mkdir(parents=True, exist_ok=True)
    md_text = render_combo87106_observation_markdown(artifact, json_path=config.json_path)
    config.md_path.write_text(md_text, encoding="utf-8")
    logger.info(
        "combo87106_observation_complete",
        round=config.observation_round,
        combo_aggressive_roi=combo_aggressive_roi,
        within_tolerance=within_firm_aggressive_tolerance,
        structural_standard_zero=structural_standard_zero,
    )
    return artifact


def _fmt_roi_pct(value: float | None) -> str:
    """ROI パーセント表示。None は n/a。"""
    return f"{value:.1f}%" if value is not None else "n/a"


def render_combo87106_observation_markdown(
    artifact: Combo87106ObservationArtifact,
    *,
    json_path: Path = DEFAULT_JSON,
) -> str:
    """観察 evidence Markdown を生成する."""
    round_no = artifact.get("observation_round", 0)
    combo_std_roi = as_float(artifact.get("combo87106_standard_roi_pct"))
    combo_aggressive_roi = as_float(artifact.get("combo87106_aggressive_roi_pct"))
    firm_aggressive_roi = as_float(artifact.get("firm_bounded_baseline_aggressive_roi_pct"))
    default_std_roi = as_float(artifact.get("default_baseline_standard_roi_pct"))
    delta_firm_aggressive = as_float(artifact.get("delta_vs_firm_bounded_aggressive_pp")) or 0.0
    delta_historical_u1 = as_float(artifact.get("delta_vs_historical_u1_pp"))
    histor_u1_pct = as_float(artifact.get("histor_u1_historical_roi_pct")) or HISTORICAL_U1_ROI_PCT
    within_tolerance = artifact.get("within_firm_bounded_aggressive_tolerance")
    structural_zero = artifact.get("structural_standard_zero")
    reference_mode = str(artifact.get("reference_mode", REFERENCE_MODE))
    n_bets_std = as_int(artifact.get("n_bets_standard")) or 0
    n_bets_aggressive = as_int(artifact.get("n_bets_aggressive")) or 0
    verdict = as_dict(artifact.get("verdict"))
    prev = str(artifact.get("previous_observation_json", ""))
    prev_md = Path(prev).name.replace(".json", ".md") if prev else "combo87106_observation_20260612.md"
    firm_std_roi = as_float(artifact.get("firm_bounded_baseline_standard_roi_pct"))
    delta_historical_label = (
        f"{delta_historical_u1:+.1f}pp" if delta_historical_u1 is not None and n_bets_std > 0 else "n/a"
    )
    combo_std_display = _fmt_roi_pct(combo_std_roi if n_bets_std > 0 else None)
    default_std_cell = _fmt_roi_pct(default_std_roi)
    firm_std_cell = _fmt_roi_pct(firm_std_roi)
    firm_aggressive_cell = _fmt_roi_pct(firm_aggressive_roi)
    combo_aggressive_cell = _fmt_roi_pct(combo_aggressive_roi)
    return f"""# COMBO-87106 開発 Shadow — 継続観察記録 — round {round_no}

- generated_at: `{artifact.get("generated_at", "")}`
- observation_round: **{round_no}**
- 前回: [`{prev_md}`](./{prev_md})

## 要点

- **目的**: COMBO stack の健全性を **firm_bounded + 積極 preset** 軸で再確認する。
- **結論**: **{verdict.get("overall", "—")}** — 積極 preset firm_bounded 比 ±5pp: **{within_tolerance}**
- **標準 0 件**: **構造的非適合** (expected={structural_zero}) — 単独 REVIEW 理由にしない
- **本番 TOML 変更**: **なし**

---

## 1. 比較表

| 指標 | default baseline | firm_bounded baseline | COMBO-87106 |
| ---- | ---------------: | --------------------: | ----------: |
| 標準 ROI | **{default_std_cell}** | **{firm_std_cell}** | **{combo_std_display}** (n={n_bets_std}) |
| 積極 ROI | — | **{firm_aggressive_cell}** | **{combo_aggressive_cell}** (n={n_bets_aggressive}) |

**主判定**: 積極 preset 差分 **{delta_firm_aggressive:+.1f}pp**

U1 歴史 **{histor_u1_pct:.1f}%** (参考 {delta_historical_label})

参照モード: `{reference_mode}`

---

## 2. 総合判定

| 項目 | 判定 |
| ---- | ---- |
| 積極 preset 再現 | **{verdict.get("aggressive_reproduction", "—")}** |
| 標準 0 件 (構造) | **{structural_zero}** |
| 母数 | **{verdict.get("n_bets", "—")}** |
| **推奨** | **{verdict.get("overall", "—")}** |

JSON 正本: `{json_path}`
"""
