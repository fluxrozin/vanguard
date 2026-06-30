"""trial_presets 開発 Shadow の定期観察 (P3 · preset 試験スロット)."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    EVAL_WINDOW_KEY,
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    _ensure_fresh_settlement_supplements,
    load_performance_audit_oof,
)
from vanguard.analysis.guide_comparison_statistics import bet_overlap_metrics
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    apply_preset_postpurchase_gate,
)
from vanguard.analysis.stage1_deploy_remediation import load_deploy_remediation_config
from vanguard.analysis.stage1_l4_gate7d_combo_audit import (
    load_gate7d_bundle_from_json,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_MILP_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import load_l4_milp_purchased_cache
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRODUCTION_LINEUP_SLOTS,
    collect_u4_production_audit_run,
)
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

METHOD = "stage1_preset_trial_observation"
DEFAULT_MANIFEST = Path("artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json")
DEFAULT_STEADY_REMEDIATION = Path("artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json")
DEFAULT_L4_HYBRID_JSON = Path(
    "artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo/focus69_gate7d21_hybrid_combo_audit.json"
)
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_preset_p3_lane")
DEFAULT_JSON = DEFAULT_OUTPUT_ROOT / "stage1_preset_trial_observation_20260620_round1.json"
DEFAULT_MD = Path("docs/analysis/evidence/stage1_preset_trial_observation_20260620_round1.md")
P2_COUNCIL_EVIDENCE = "docs/analysis/evidence/stage1_preset_p2_lane_closure_20260620.md"
REPRODUCTION_TOLERANCE_PP = 0.5
AUDIT_RACE_COUNT = 4961
# P1/P2 manifest の psych_profile=v1 は 2026-06-19 時点の保守 psych + legacy BT を指す。
# 2026-06-21 以降 BT CLI の v1 は U0 積極正本へ再定義されたため、凍結再現には off を使う。
STEADY_TRIAL_MANIFEST_PSYCH_LABEL = "v1"
STEADY_TRIAL_BT_PSYCH_PROFILE: StandardPsychProfile = "off"


def steady_trial_bt_psych_profile(manifest_steady: dict[str, Any]) -> StandardPsychProfile:
    """trial_presets.steady の manifest から Shadow BT 用 psych プロファイルを解決する."""
    explicit = manifest_steady.get("bt_psych_profile")
    if explicit in {"off", "v1", "v2"}:
        return cast(StandardPsychProfile, explicit)
    if manifest_steady.get("psych_profile") == STEADY_TRIAL_MANIFEST_PSYCH_LABEL:
        return STEADY_TRIAL_BT_PSYCH_PROFILE
    return cast(StandardPsychProfile, manifest_steady.get("psych_profile", STEADY_TRIAL_BT_PSYCH_PROFILE))


def preset_trial_observation_paths_for_round(round_no: int) -> dict[str, Path | str | None]:
    """観測ラウンド番号から JSON / MD / 前回 / steady run_id の既定パスを返す."""
    if round_no < 1:
        msg = f"observation_round は 1 以上である必要がある: {round_no}"
        raise ValueError(msg)
    date_tag = datetime.now(tz=UTC).strftime("%Y%m%d")
    json_path = DEFAULT_OUTPUT_ROOT / f"stage1_preset_trial_observation_{date_tag}_round{round_no}.json"
    md_path = Path(f"docs/analysis/evidence/stage1_preset_trial_observation_{date_tag}_round{round_no}.md")
    prior: Path | None = None
    if round_no > 1:
        candidates = sorted(
            DEFAULT_OUTPUT_ROOT.glob(f"stage1_preset_trial_observation_*_round{round_no - 1}.json"),
            reverse=True,
        )
        prior = candidates[0] if candidates else None
    return {
        "json_path": json_path,
        "md_path": md_path,
        "prior_observation": prior,
        "steady_run_id": f"trial_steady_obs_r{round_no}",
    }


class PresetTrialObservationArtifact(TypedDict, total=False):
    generated_at: str
    method: str
    observation_round: int
    status: str
    production_toml_auto_apply: bool
    manifest_path: str
    prior_observation: str | None
    tolerance_pp: float
    commands: dict[str, str]
    trial_presets: dict[str, Any]
    jaccard_steady_vs_l4: dict[str, Any]
    verdict: dict[str, Any]


@dataclass(frozen=True)
class PresetTrialObservationConfig:
    observation_round: int = 1
    manifest_path: Path = DEFAULT_MANIFEST
    steady_remediation: Path = DEFAULT_STEADY_REMEDIATION
    l4_hybrid_json: Path = DEFAULT_L4_HYBRID_JSON
    json_path: Path = DEFAULT_JSON
    md_path: Path = DEFAULT_MD
    prior_observation: Path | None = None
    skip_steady_bt: bool = False
    skip_l4_refresh: bool = False
    skip_live_collect: bool = False
    steady_run_id: str = "trial_steady_obs_r1"


def _ticket_keys(frame: pd.DataFrame) -> set[str]:
    if frame.empty:
        return set()
    keys: set[str] = set()
    for _, row in frame.iterrows():
        keys.add(
            f"{row['race_id']}|{row['bet_type']}|{int(row['horse_number'])}|"
            f"{int(row.get('horse_number_2', 0) or 0)}|{int(row.get('horse_number_3', 0) or 0)}"
        )
    return keys


def _load_json_metrics(path: Path, preset_key: str = "standard") -> dict[str, float | int]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "presets" in payload:
        for preset in payload.get("presets", []):
            if isinstance(preset, dict) and preset.get("key") == preset_key:
                return {
                    "purchase_rate": float(preset.get("purchase_rate", 0.0)),
                    "roi_pct": float(preset.get("roi", 0.0)) * 100.0,
                    "n_bets": int(preset.get("n_bets", 0)),
                    "total_profit_jpy": int(preset.get("total_profit", 0)),
                }
    per_preset = payload.get("per_preset_metrics", {})
    if isinstance(per_preset, dict) and preset_key in per_preset:
        std = cast(dict[str, Any], per_preset[preset_key])
        slices = std.get("slices", {})
        overall = cast(dict[str, Any], slices.get("overall", {})) if isinstance(slices, dict) else {}
        return {
            "purchase_rate": float(std.get("purchase_rate", 0.0)),
            "roi_pct": float(std.get("overall_recovery_rate_pct", 0.0)),
            "n_bets": int(std.get("n_bets", 0)),
            "total_profit_jpy": int(overall.get("total_profit_jpy", 0)),
        }
    msg = f"標準メトリクスが見つからない: {path}"
    raise ValueError(msg)


def _band_assessment(purchase_rate: float, band_low_pct: float, band_high_pct: float) -> str:
    pr_pct = purchase_rate * 100.0
    if band_low_pct <= pr_pct <= band_high_pct:
        return "in_band"
    if pr_pct < band_low_pct:
        return "below_band"
    return "above_band"


def _delta_pp(observed: float, baseline: float) -> float:
    return observed - baseline


def _reproduction_pass(delta_pp: dict[str, float], tolerance_pp: float) -> bool:
    return all(abs(value) <= tolerance_pp for value in delta_pp.values())


def _run_steady_shadow_bt(
    *,
    run_id: str,
    remediation_path: Path,
    psych_profile: StandardPsychProfile,
) -> Path:
    cmd = [
        "uv",
        "run",
        "python",
        "scripts/run_u4_triple_preset_shadow_bt.py",
        "--run-id",
        run_id,
        "--remediation-config",
        str(remediation_path),
        "--psych-profile",
        psych_profile,
    ]
    logger.info("steady_trial_shadow_bt_start", command=" ".join(cmd))
    subprocess.run(cmd, check=True)
    return Path(f"artifacts/monitoring/u4_triple_preset_shadow_bt_{run_id}.json")


def _run_l4_hybrid_refresh() -> None:
    cmd = ["uv", "run", "task", "analysis:stage1-l4-fpa016-combo-audit", "--", "--refresh"]
    logger.info("l4_hybrid_refresh_start", command=" ".join(cmd))
    subprocess.run(cmd, check=True)


def _collect_shadow_standard_tickets(
    remediation_path: Path,
    *,
    psych_profile: StandardPsychProfile = STEADY_TRIAL_BT_PSYCH_PROFILE,
) -> pd.DataFrame:
    cfg = PerformanceAuditConfig(
        oof_path=V2C_CALIBRATED_OOF,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    work_root = Path("artifacts/monitoring/_work_preset_p3_observation_steady")
    eval_paths = write_eval_set_oof_window(oof_df, output_root=work_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=work_root / "settlement",
    )
    remediation = load_deploy_remediation_config(remediation_path)
    standard_slot = next(s for s in U4_PRODUCTION_LINEUP_SLOTS if s.key == "standard")
    run = collect_u4_production_audit_run(
        window_to_path=eval_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=LongtermRunConfig(normalize_budget_jpy=3000),
        slots=[standard_slot],
        remediation=remediation,
        standard_psych_profile=psych_profile,
        standard_force_milp=False,
    )
    return run.purchased_frames["standard"]


def _collect_l4_hybrid_gated_standard(
    *,
    l4_hybrid_json: Path,
    l4_cache_root: Path = DEFAULT_L4_MILP_CACHE_ROOT,
) -> pd.DataFrame:
    """hybrid 監査 JSON から参戦（standard ゲート後）買い目を収集する."""
    payload = json.loads(l4_hybrid_json.read_text(encoding="utf-8"))
    gate_configs_inline = payload.get("gate_configs")
    if isinstance(gate_configs_inline, dict) and "standard" in gate_configs_inline:
        gate_config = PresetGateConfig.from_dict(
            cast(dict[str, Any], gate_configs_inline["standard"]),
        )
    else:
        optuna_json = Path(str(payload["gate7d_optuna_json"]))
        trial_number = int(payload["gate7d_trial_number"])
        gate_configs, _gate_meta = load_gate7d_bundle_from_json(
            optuna_json,
            trial_number=trial_number,
        )
        gate_config = gate_configs["standard"]
    purchased_by_key = load_l4_milp_purchased_cache(l4_cache_root)
    raw_standard = purchased_by_key["standard"]
    return apply_preset_postpurchase_gate(raw_standard, gate_config)


def _preset_observation_block(
    *,
    key: str,
    baseline: dict[str, Any],
    observed_metrics: dict[str, float | int],
    observed_json: Path,
    tolerance_pp: float,
) -> dict[str, Any]:
    baseline_metrics = cast(dict[str, Any], baseline["metrics"])
    band = cast(list[float], baseline["reference_band_pct"])
    baseline_roi = float(baseline_metrics["roi_pct"])
    baseline_pr = float(baseline_metrics["purchase_rate"]) * 100.0
    observed_roi = float(observed_metrics["roi_pct"])
    observed_pr = float(observed_metrics["purchase_rate"]) * 100.0
    delta = {
        "roi_pct": _delta_pp(observed_roi, baseline_roi),
        "purchase_rate_pct": _delta_pp(observed_pr, baseline_pr),
        "n_bets": int(observed_metrics["n_bets"]) - int(baseline_metrics["n_bets"]),
    }
    reproduction = _reproduction_pass(
        {"roi_pct": delta["roi_pct"], "purchase_rate_pct": delta["purchase_rate_pct"]},
        tolerance_pp,
    )
    band_status = _band_assessment(float(observed_metrics["purchase_rate"]), band[0], band[1])
    return {
        "key": key,
        "ui_label": baseline.get("ui_label"),
        "tier": baseline.get("tier", "trial"),
        "baseline": {
            "purchase_rate_pct": baseline_pr,
            "roi_pct": baseline_roi,
            "n_bets": int(baseline_metrics["n_bets"]),
            "total_profit_jpy": int(baseline_metrics.get("total_profit_jpy", 0)),
        },
        "observed": {
            "purchase_rate_pct": observed_pr,
            "roi_pct": observed_roi,
            "n_bets": int(observed_metrics["n_bets"]),
            "total_profit_jpy": int(observed_metrics["total_profit_jpy"]),
        },
        "delta": delta,
        "reproduction_pass": reproduction,
        "band_assessment": band_status,
        "reference_band_pct": band,
        "json_path": str(observed_json),
    }


def run_preset_trial_observation(
    *,
    cfg: PresetTrialObservationConfig | None = None,
) -> PresetTrialObservationArtifact:
    """trial_presets の shadow 観測を実行し JSON / evidence を生成する."""
    config = cfg or PresetTrialObservationConfig()
    if not config.manifest_path.is_file():
        msg = f"trial manifest が無い: {config.manifest_path}"
        raise FileNotFoundError(msg)

    manifest = json.loads(config.manifest_path.read_text(encoding="utf-8"))
    trial_presets = cast(dict[str, Any], manifest["trial_presets"])
    steady_baseline = cast(dict[str, Any], trial_presets["steady"])
    l4_baseline = cast(dict[str, Any], trial_presets["l4_participation"])
    steady_bt_psych = steady_trial_bt_psych_profile(steady_baseline)

    l4_hybrid_json = config.l4_hybrid_json
    manifest_hybrid = l4_baseline.get("hybrid_json")
    if config.l4_hybrid_json == DEFAULT_L4_HYBRID_JSON and manifest_hybrid:
        l4_hybrid_json = Path(str(manifest_hybrid))

    commands: dict[str, str] = {}
    if not config.skip_steady_bt:
        steady_json = _run_steady_shadow_bt(
            run_id=config.steady_run_id,
            remediation_path=config.steady_remediation,
            psych_profile=steady_bt_psych,
        )
        commands["steady"] = (
            f"uv run python scripts/run_u4_triple_preset_shadow_bt.py "
            f"--run-id {config.steady_run_id} --remediation-config {config.steady_remediation} "
            f"--psych-profile {steady_bt_psych}"
        )
    else:
        steady_json = Path(f"artifacts/monitoring/u4_triple_preset_shadow_bt_{config.steady_run_id}.json")
        if not steady_json.is_file():
            baseline_json = Path(str(steady_baseline["shadow_bt_json"]))
            steady_json = baseline_json

    if not config.skip_l4_refresh:
        _run_l4_hybrid_refresh()
        commands["l4_participation"] = "uv run task analysis:stage1-l4-fpa016-combo-audit -- --refresh"
    else:
        commands["l4_participation"] = f"cached: {l4_hybrid_json}"

    if not steady_json.is_file():
        msg = f"堅実 Shadow BT JSON が無い: {steady_json}"
        raise FileNotFoundError(msg)
    if not l4_hybrid_json.is_file():
        msg = f"L4 hybrid JSON が無い: {l4_hybrid_json}"
        raise FileNotFoundError(msg)

    steady_metrics = _load_json_metrics(steady_json)
    l4_metrics = _load_json_metrics(l4_hybrid_json)

    jaccard_block: dict[str, Any] = {"skipped": True}
    if not config.skip_live_collect:
        steady_tickets = _collect_shadow_standard_tickets(
            config.steady_remediation,
            psych_profile=steady_bt_psych,
        )
        l4_tickets = _collect_l4_hybrid_gated_standard(l4_hybrid_json=l4_hybrid_json)
        jaccard_block = bet_overlap_metrics(_ticket_keys(steady_tickets), _ticket_keys(l4_tickets))
        jaccard_block["skipped"] = False

    steady_block = _preset_observation_block(
        key="steady",
        baseline=steady_baseline,
        observed_metrics=steady_metrics,
        observed_json=steady_json,
        tolerance_pp=REPRODUCTION_TOLERANCE_PP,
    )
    l4_block = _preset_observation_block(
        key="l4_participation",
        baseline=l4_baseline,
        observed_metrics=l4_metrics,
        observed_json=l4_hybrid_json,
        tolerance_pp=REPRODUCTION_TOLERANCE_PP,
    )

    steady_block["roi_target_pct"] = float(steady_baseline.get("roi_target_pct", 200.0))
    steady_block["roi_met"] = float(steady_metrics["roi_pct"]) >= steady_block["roi_target_pct"]
    l4_block["participation_10pct_met"] = float(l4_metrics["purchase_rate"]) >= 0.10

    reproduction_ok = steady_block["reproduction_pass"] and l4_block["reproduction_pass"]
    bands_ok = steady_block["band_assessment"] == "in_band" and l4_block["band_assessment"] == "in_band"
    independence_ok = jaccard_block.get("skipped") is True or (
        as_float(jaccard_block.get("jaccard")) is not None and (as_float(jaccard_block.get("jaccard")) or 1.0) < 0.5
    )
    overall = "CONTINUE_OBSERVATION" if reproduction_ok and bands_ok and independence_ok else "REVIEW_REQUIRED"

    artifact: PresetTrialObservationArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": METHOD,
        "observation_round": config.observation_round,
        "status": "continue_observation" if overall == "CONTINUE_OBSERVATION" else "review_required",
        "production_toml_auto_apply": False,
        "manifest_path": str(config.manifest_path),
        "prior_observation": str(config.prior_observation) if config.prior_observation else None,
        "tolerance_pp": REPRODUCTION_TOLERANCE_PP,
        "commands": commands,
        "trial_presets": {
            "steady": steady_block,
            "l4_participation": l4_block,
        },
        "jaccard_steady_vs_l4": jaccard_block,
        "verdict": {
            "reproduction": "PASS" if reproduction_ok else "FAIL",
            "reference_bands": "PASS" if bands_ok else "FAIL",
            "independence": "PASS" if independence_ok else "FAIL",
            "recommendation": overall,
            "production_toml_change": False,
            "notes": (
                f"round {config.observation_round} — manifest 基準 ±{REPRODUCTION_TOLERANCE_PP}pp · "
                f"堅実 band {steady_baseline['reference_band_pct']} · "
                f"参戦 L4 band {l4_baseline['reference_band_pct']}"
            ),
        },
    }

    config.json_path.parent.mkdir(parents=True, exist_ok=True)
    config.json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    config.md_path.parent.mkdir(parents=True, exist_ok=True)
    config.md_path.write_text(
        render_preset_trial_observation_markdown(artifact, json_path=config.json_path),
        encoding="utf-8",
    )
    logger.info(
        "preset_trial_observation_complete",
        round=config.observation_round,
        recommendation=overall,
        json_path=str(config.json_path),
    )
    return artifact


def render_preset_trial_observation_markdown(
    artifact: PresetTrialObservationArtifact,
    *,
    json_path: Path = DEFAULT_JSON,
) -> str:
    """観察 evidence Markdown を生成する."""
    round_no = as_int(artifact.get("observation_round")) or 1
    verdict = artifact.get("verdict", {})
    presets = artifact.get("trial_presets", {})
    steady = cast(dict[str, Any], presets.get("steady", {}))
    l4 = cast(dict[str, Any], presets.get("l4_participation", {}))
    steady_base = cast(dict[str, Any], steady.get("baseline", {}))
    steady_obs = cast(dict[str, Any], steady.get("observed", {}))
    steady_delta = cast(dict[str, Any], steady.get("delta", {}))
    l4_base = cast(dict[str, Any], l4.get("baseline", {}))
    l4_obs = cast(dict[str, Any], l4.get("observed", {}))
    l4_delta = cast(dict[str, Any], l4.get("delta", {}))
    jaccard = artifact.get("jaccard_steady_vs_l4", {})
    prior = artifact.get("prior_observation")
    prior_line = f"- 前回: `{prior}`" if prior else "- 前回: **なし**（初回）"
    tol = as_float(artifact.get("tolerance_pp")) or REPRODUCTION_TOLERANCE_PP
    date_tag = datetime.now(tz=UTC).strftime("%Y-%m-%d")
    return f"""# trial_presets 開発 Shadow — 観測記録 round {round_no} — {date_tag}

- generated_at: `{artifact.get("generated_at", "")}`
- observation_round: **{round_no}**
{prior_line}
- 親 manifest: [`stage1_preset_trial_manifest.json`](../../artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json)
- 合議根拠: [`stage1_preset_p2_lane_closure_20260620.md`](./stage1_preset_p2_lane_closure_20260620.md)

## 要点

- **この文書の目的**: 試験用プリセット（堅実 · 参戦 L4）が P1/P2 登録時と同じ数値で再現できるか確認する。
- **結論**: **{verdict.get("recommendation", "—")}** — 再現 {verdict.get("reproduction")} · 参考帯 {verdict.get("reference_bands")}。
- **本番 TOML 変更**: **なし**

---

## 1. 実行内容

| 項目              | コマンド / 正本                                                                 |
| ----------------- | ------------------------------------------------------------------------------- |
| 堅実 trial 再現   | `uv run task analysis:stage1-preset-p3-trial-observation`                       |
| 参戦 L4 再現      | `uv run task analysis:stage1-l4-fpa016-combo-audit -- --refresh`（ラウンド内） |
| 正本 JSON         | `{json_path}`                                                                 |
| 許容差            | ±{tol}pp（ROI · 購入率）                                                        |

---

## 2. 堅実（trial_presets.steady）

| 指標       | manifest 基準 | round {round_no} | 差分      |
| ---------- | ------------: | ---------------: | --------: |
| 回収率(ROI) | **{steady_base.get("roi_pct", 0):.1f}%** | **{steady_obs.get("roi_pct", 0):.1f}%** | **{steady_delta.get("roi_pct", 0):+.1f}pp** |
| 購入率     | **{steady_base.get("purchase_rate_pct", 0):.2f}%** | **{steady_obs.get("purchase_rate_pct", 0):.2f}%** | **{steady_delta.get("purchase_rate_pct", 0):+.2f}pp** |
| n_bets     | **{steady_base.get("n_bets", 0)}** | **{steady_obs.get("n_bets", 0)}** | **{steady_delta.get("n_bets", 0):+d}** |

**参考帯**: {steady.get("reference_band_pct")} — **{steady.get("band_assessment")}** · 再現 **{"PASS" if steady.get("reproduction_pass") else "FAIL"}**

---

## 3. 参戦 L4（trial_presets.l4_participation）

| 指標       | manifest 基準 | round {round_no} | 差分      |
| ---------- | ------------: | ---------------: | --------: |
| 回収率(ROI) | **{l4_base.get("roi_pct", 0):.1f}%** | **{l4_obs.get("roi_pct", 0):.1f}%** | **{l4_delta.get("roi_pct", 0):+.1f}pp** |
| 購入率     | **{l4_base.get("purchase_rate_pct", 0):.2f}%** | **{l4_obs.get("purchase_rate_pct", 0):.2f}%** | **{l4_delta.get("purchase_rate_pct", 0):+.2f}pp** |
| n_bets     | **{l4_base.get("n_bets", 0)}** | **{l4_obs.get("n_bets", 0)}** | **{l4_delta.get("n_bets", 0):+d}** |

**参考帯**: {l4.get("reference_band_pct")} — **{l4.get("band_assessment")}** · 参戦 10% **{"達成" if l4.get("participation_10pct_met") else "未達"}** · 再現 **{"PASS" if l4.get("reproduction_pass") else "FAIL"}**

---

## 4. 独立性（Jaccard）

| 指標    | 値 |
| ------- | -- |
| Jaccard | **{jaccard.get("jaccard", "—")}** |
| overlap | **{jaccard.get("overlap_n", "—")}** 点 |

---

## 5. 総合判定

| 項目      | 判定 |
| --------- | ---- |
| 再現性    | **{verdict.get("reproduction")}** |
| 参考帯    | **{verdict.get("reference_bands")}** |
| 独立性    | **{verdict.get("independence")}** |
| **推奨**  | **{verdict.get("recommendation")}** |
| 本番 TOML | **変更なし** |
| 次回      | **月次目安** round {round_no + 1} |

---

JSON 正本: `{json_path}`
"""
