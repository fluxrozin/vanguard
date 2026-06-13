"""COMBO-87106 開発 Shadow の定期観察 (v40 V2 / v41 W3 継続)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.phase_p1_unreflected_impl_bt import _run_pro_quint_variant_bt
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

logger = structlog.get_logger()

APPROACH = "combo87106_continue_observation"
REFERENCE_U1_JSON = Path("artifacts/monitoring/combo87106_shadow_deepening_20260609.json")
REFERENCE_STANDARD_ROI_PCT = 222.6
REPRODUCTION_TOLERANCE_PP = 5.0
MIN_BETS_WARN = 150

DEFAULT_JSON = Path("artifacts/monitoring/combo87106_observation_20260613.json")
DEFAULT_MD = Path("docs/analysis/evidence/combo87106_observation_20260613.md")
PREVIOUS_JSON = Path("artifacts/monitoring/combo87106_observation_20260612.json")


class Combo87106ObservationArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    observation_round: int
    reference_u1_json: str
    previous_observation_json: str
    combo87106_standard_roi_pct: float
    reference_standard_roi_pct: float
    delta_vs_reference_pp: float
    within_5pp: bool
    baseline_standard_roi_pct: float
    delta_vs_baseline_pp: float
    n_bets_pro_quint: int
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
    reference_standard_roi_pct: float = REFERENCE_STANDARD_ROI_PCT
    skip_bt_rerun: bool = False


def _combo_spec() -> P1ComboSpec:
    for combo in P1_COMBOS:
        if combo.combo_id == "COMBO-87106":
            return combo
    msg = "COMBO-87106 が P1_COMBOS に存在しない"
    raise ValueError(msg)


def _standard_n_bets(combo_bt_path: Path) -> int:
    raw = json.loads(combo_bt_path.read_text(encoding="utf-8"))
    lt = as_dict(raw.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == "standard":
            return as_int(block.get("n_bets")) or 0
    return 0


def run_combo87106_observation(
    *,
    cfg: Combo87106ObservationConfig | None = None,
) -> Combo87106ObservationArtifact:
    """COMBO-87106 BT を再実行し、観察 JSON / evidence を生成する."""
    config = cfg or Combo87106ObservationConfig()
    combo = _combo_spec()
    window_paths = materialize_t6_eval_oof_paths()
    output_root = Path("artifacts/monitoring") / OUTPUT_SUBDIR
    output_root.mkdir(parents=True, exist_ok=True)

    baseline_path = output_root / "baseline_pro_quint_bt.json"
    combo_path = output_root / "combo87106_combo_bt.json"

    if not config.skip_bt_rerun:
        baseline_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
        _run_pro_quint_variant_bt(
            window_paths=window_paths,
            params=baseline_params,
            output_path=baseline_path,
            label="baseline",
        )
        _run_combo_bt(
            spec=combo,
            window_paths=window_paths,
            output_root=output_root,
            baseline_std_roi=as_float(_bt_summary_from_artifact_file(baseline_path).get("standard_combined_roi")),
        )

    baseline_bt = _bt_summary_from_artifact_file(baseline_path)
    combo_bt = _bt_summary_from_artifact_file(combo_path)
    combo_roi = as_float(combo_bt.get("standard_combined_roi"))
    baseline_roi = as_float(baseline_bt.get("standard_combined_roi"))
    combo_roi_pct = combo_roi * 100.0 if combo_roi is not None else None
    baseline_roi_pct = baseline_roi * 100.0 if baseline_roi is not None else None

    delta_ref_pp: float | None = None
    if combo_roi_pct is not None:
        delta_ref_pp = combo_roi_pct - config.reference_standard_roi_pct
    within_5pp = delta_ref_pp is not None and abs(delta_ref_pp) <= REPRODUCTION_TOLERANCE_PP

    delta_baseline_pp: float | None = None
    if combo_roi_pct is not None and baseline_roi_pct is not None:
        delta_baseline_pp = combo_roi_pct - baseline_roi_pct

    n_bets = _standard_n_bets(combo_path)
    reproduction = "PASS" if within_5pp else "FAIL"
    n_bets_verdict = "WARN" if n_bets < MIN_BETS_WARN else "OK"
    overall = "CONTINUE_OBSERVATION" if reproduction == "PASS" else "REVIEW_REQUIRED"

    artifact: Combo87106ObservationArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": config.approach_version,
        "observation_round": config.observation_round,
        "reference_u1_json": str(REFERENCE_U1_JSON),
        "previous_observation_json": str(config.previous_json),
        "combo87106_standard_roi_pct": combo_roi_pct or 0.0,
        "reference_standard_roi_pct": config.reference_standard_roi_pct,
        "delta_vs_reference_pp": delta_ref_pp or 0.0,
        "within_5pp": within_5pp,
        "baseline_standard_roi_pct": baseline_roi_pct or 0.0,
        "delta_vs_baseline_pp": delta_baseline_pp or 0.0,
        "n_bets_pro_quint": n_bets,
        "verdict": {
            "reproduction": reproduction,
            "n_bets": n_bets_verdict,
            "overall": overall,
            "production_toml_change": False,
        },
        "commands": [
            "COMBO-87106 combo BT re-run (phase_p1_unreflected_impl_closure._run_combo_bt)",
            f"combo artifact: {combo_path}",
        ],
        "notes": [
            f"v40 V2 / v41 W3 round {config.observation_round} — post FPA/指南書ギャップ コード状態で再実行。",
            f"U1 参照 ±{REPRODUCTION_TOLERANCE_PP}pp 以内: {within_5pp}。n_bets={n_bets}。",
            "本番 TOML 自動反映なし。次回観察は定期(月次目安)。",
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
        roi_pct=combo_roi_pct,
        within_5pp=within_5pp,
        n_bets=n_bets,
    )
    return artifact


def render_combo87106_observation_markdown(
    artifact: Combo87106ObservationArtifact,
    *,
    json_path: Path = DEFAULT_JSON,
) -> str:
    """観察 evidence Markdown を生成する."""
    round_no = artifact.get("observation_round", 0)
    roi_pct = as_float(artifact.get("combo87106_standard_roi_pct")) or 0.0
    delta_ref = as_float(artifact.get("delta_vs_reference_pp")) or 0.0
    delta_base = as_float(artifact.get("delta_vs_baseline_pp")) or 0.0
    baseline_pct = as_float(artifact.get("baseline_standard_roi_pct")) or 0.0
    n_bets = as_int(artifact.get("n_bets_pro_quint")) or 0
    verdict = as_dict(artifact.get("verdict"))
    prev = str(artifact.get("previous_observation_json", ""))
    prev_md = Path(prev).name.replace(".json", ".md") if prev else "combo87106_observation_20260612.md"
    return f"""# COMBO-87106 開発 Shadow — 継続観察記録 — 2026-06-13

- generated_at: `{artifact.get("generated_at", "")}`
- observation_round: **{round_no}**(前回: round {round_no - 1})
- 親 evidence: [`combo87106_shadow_deepening_20260609.md`](./combo87106_shadow_deepening_20260609.md)
- 前回: [`{prev_md}`](./{prev_md})

## 要点

- **目的**: 有望な買い方設定が偶然でないか **round {round_no}** で再確認する。
- **結論**: **{verdict.get("overall", "—")}** — 回収率 U1 参照 ±5pp 以内: **{artifact.get("within_5pp")}**。
- **本番 TOML 変更**: **なし**

---

## 1. 実行内容

| 項目            | コマンド / 正本                                                                                |
| --------------- | ---------------------------------------------------------------------------------------------- |
| COMBO BT 再実行 | `phase_p1_unreflected_impl_closure._run_combo_bt` — COMBO-87106 のみ(eval 窓 · L1 は U1 同一) |
| COMBO BT JSON   | `artifacts/monitoring/p1_unreflected_impl_closure_runs/combo87106_combo_bt.json`               |
| Shadow overlay  | `configs/portfolio/budget_profile_5000_180000_shadow_combo_firm_zone_race_kelly.toml`          |
| コード状態      | **post v41 起票 · DSR/PBSR · odds_at_decision 配線後**                                         |

---

## 2. COMBO-87106 再現(pro_quint 標準 preset)

| 指標                    | U1 参照 | 今回 round {round_no} | 差分 |
| ----------------------- | ------: | --------------------: | ---: |
| 標準 preset 回収率(ROI) | **222.6%** | **{roi_pct:.1f}%** | **{delta_ref:+.1f}pp** |
| baseline 比             | **+101.3pp** | **{delta_base:+.1f}pp** | — |
| baseline 標準 ROI       | — | **{baseline_pct:.1f}%** | — |

**判定: {verdict.get("reproduction", "—")}** — U1 参照 ±5pp 以内。

---

## 3. 観察所見

| 項目        | 状態                                                                        |
| ----------- | --------------------------------------------------------------------------- |
| 回収率      | **{roi_pct:.1f}%**                                                          |
| 購入母数    | **{verdict.get("n_bets", "—")}** — pro_quint 標準 **{n_bets} 件**           |
| 本番 TOML   | **変更なし**                                                                |

---

## 4. 総合判定

| 項目      | 判定                                               |
| --------- | -------------------------------------------------- |
| 再現性    | **{verdict.get("reproduction", "—")}**             |
| 母数      | **{verdict.get("n_bets", "—")}**                   |
| **推奨**  | **{verdict.get("overall", "—")}**(開発 Shadow のみ) |
| 本番 TOML | **変更なし**                                       |

---

JSON 正本: `{json_path}`
"""
