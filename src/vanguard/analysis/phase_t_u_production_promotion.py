"""Phase T U — 本番全面昇格 (v2c L1 + 標準 TOML 再最適化 + 戦術 v1)."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.doctrine_gate1_forward import adoption_gate_pass, compute_p20_weekly_bets
from vanguard.analysis.object_coercion import as_dict
from vanguard.services.tactic_profile import (
    Q4_SEALED_TACTICS,
    conservative_wide_odds_v1_overrides,
    diversified_compound_v1_overrides,
    is_tactic_sealed_for_q4,
)

logger = structlog.get_logger()

APPROACH = "phase_t_u_production_promotion"
APPROACH_VERSION = "u_prod_promotion_v1"

# v2c baseline (U0 正本 · ECE 基準)
V2C_OOF_ROOT = Path("artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c")
V2C_OOF_FULL = V2C_OOF_ROOT / "oof_predictions_full.csv"
V2C_OOF_EVAL_2023_2024 = V2C_OOF_ROOT / "oof_predictions_eval_2023_2024.csv"
V2C_OOF_EVAL_2024_2025 = V2C_OOF_ROOT / "oof_predictions_eval_2024_2025.csv"

PRODUCTION_TOML = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
PRODUCTION_TOML_BACKUP_SUFFIX = ".pre_phase_t_u_promotion.bak"

DEFAULT_REOPT_ROOT = Path("artifacts/portfolio_opt/phase_t_u_v2c_standard_reopt_20260610")
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u_production_promotion_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u_production_promotion_20260610.md")

U0_SPLIT_DATE = "2025-08-01"

ADOPTION_GATE_LATE_SUMMARY_FILENAME = "adoption_gate_late_window_summary.json"
PORTFOLIO_LATE_WINDOW_LABEL = "2024_2025"


class ProductionPromotionArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    status: str
    policy: dict[str, str]
    l1_model: dict[str, object]
    standard_toml: dict[str, object]
    tactic_presets: dict[str, object]
    auto_predict: dict[str, str]
    checks: dict[str, bool]
    violations: list[str]
    notes: list[str]
    next_actions: list[str]


def verify_tactic_v1_code() -> tuple[list[str], dict[str, object]]:
    """戦術 v1 がコード正本として有効か."""
    violations: list[str] = []
    if is_tactic_sealed_for_q4("diversify"):
        violations.append("diversify_still_q4_sealed")
    if Q4_SEALED_TACTICS:
        violations.append(f"q4_sealed_nonempty:{sorted(Q4_SEALED_TACTICS)}")
    conservative = conservative_wide_odds_v1_overrides()
    diversified = diversified_compound_v1_overrides()
    if conservative.get("min_odds_wide") != 3.0:
        violations.append("conservative_v1_min_odds_wide")
    if diversified.get("min_odds_wide") != 2.5:
        violations.append("diversified_v1_min_odds_wide")
    return violations, {
        "conservative_v1": dict(conservative),
        "diversified_v1_base": dict(diversified),
        "diversified_v1_wide_ev_add": 0.10,
        "q4_sealed_tactics": sorted(Q4_SEALED_TACTICS),
    }


def _p20_weekly_bets_from_daily_summary(daily_path: Path) -> float | None:
    import pandas as pd

    if not daily_path.is_file():
        return None
    frame = pd.read_csv(daily_path)
    if frame.empty or "n_bets" not in frame.columns:
        return None
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    frame = frame.dropna(subset=["race_date"])
    if frame.empty:
        return None
    iso = frame["race_date"].dt.isocalendar()
    frame["week_key"] = iso.year.astype(str) + "w" + iso.week.astype(str).str.zfill(2)
    weekly = frame.groupby("week_key", sort=True)["n_bets"].sum().astype(int).tolist()
    return compute_p20_weekly_bets(weekly)


def build_adoption_gate_late_window_summary(
    reopt_root: Path,
    *,
    late_window: str = PORTFOLIO_LATE_WINDOW_LABEL,
) -> dict[str, object] | None:
    """reopt 成果物の後期窓 metrics から採用ゲート用 summary を組み立てる."""
    import pandas as pd

    metrics_path = reopt_root / "portfolio_metrics.csv"
    if not metrics_path.is_file():
        return None
    metrics = pd.read_csv(metrics_path)
    late = metrics[metrics["window"].astype(str) == late_window]
    if late.empty:
        return None
    row = late.iloc[0]
    summary: dict[str, object] = {
        "window": late_window,
        "roi_proxy_corrected": float(row["roi_slippage_3pct"]),
        "max_drawdown": float(row["max_drawdown"]),
        "n_bets": int(row["n_bets"]),
        "source": "portfolio_metrics.csv",
    }
    p20 = _p20_weekly_bets_from_daily_summary(reopt_root / f"daily_summary_{late_window}.csv")
    if p20 is not None:
        summary["p20_weekly_bets"] = p20
    return summary


def write_adoption_gate_late_window_summary(
    reopt_root: Path,
    *,
    late_window: str = PORTFOLIO_LATE_WINDOW_LABEL,
) -> Path | None:
    """採用ゲート用 summary JSON を reopt_root に書き出す."""
    summary = build_adoption_gate_late_window_summary(reopt_root, late_window=late_window)
    if summary is None:
        return None
    out_path = reopt_root / ADOPTION_GATE_LATE_SUMMARY_FILENAME
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("adoption_gate_late_summary_written", path=str(out_path), window=late_window)
    return out_path


def load_adoption_gate_late_window_summary(reopt_root: Path) -> dict[str, object] | None:
    """採用ゲート summary を読み込む (JSON 優先 · metrics から組み立て可)."""
    path = reopt_root / ADOPTION_GATE_LATE_SUMMARY_FILENAME
    if path.is_file():
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else None
    return build_adoption_gate_late_window_summary(reopt_root)


def verify_adoption_gate(reopt_root: Path) -> tuple[list[str], dict[str, object]]:
    """後期窓 summary に対する採用ゲート (composite DD -0.30)."""
    violations: list[str] = []
    summary = load_adoption_gate_late_window_summary(reopt_root)
    if summary is None:
        violations.append("adoption_gate_summary_missing")
        return violations, {"available": False, "passed": False}
    passed = adoption_gate_pass(summary, composite_portfolio=True)
    if not passed:
        violations.append("adoption_gate_failed")
    summary_path = reopt_root / ADOPTION_GATE_LATE_SUMMARY_FILENAME
    return violations, {
        "available": True,
        "passed": passed,
        "summary": summary,
        "summary_path": str(summary_path) if summary_path.is_file() else None,
    }


def verify_reopt_output(reopt_root: Path) -> tuple[list[str], dict[str, object]]:
    """portfolio 再最適化成果物."""
    violations: list[str] = []
    best = reopt_root / "best_portfolio_config.toml"
    if not best.is_file():
        violations.append(f"reopt_toml_missing:{best}")
        return violations, {"available": False, "path": str(best)}
    return violations, {
        "available": True,
        "path": str(best),
        "size_bytes": best.stat().st_size,
    }


def slice_u0_oof_for_reopt(
    *,
    full_oof: Path = V2C_OOF_FULL,
    output_root: Path,
    split_date: str = U0_SPLIT_DATE,
) -> tuple[Path, Path]:
    """U0 正本 full OOF を portfolio_optimizer 用 2 窓に分割する."""
    import pandas as pd

    if not full_oof.is_file():
        msg = f"full OOF missing: {full_oof}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(full_oof)
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    split_ts = pd.Timestamp(split_date)
    early = frame[frame["race_date"] < split_ts]
    late = frame[frame["race_date"] >= split_ts]
    output_root.mkdir(parents=True, exist_ok=True)
    early_path = output_root / "oof_predictions_u0_early.csv"
    late_path = output_root / "oof_predictions_u0_late.csv"
    early.to_csv(early_path, index=False)
    late.to_csv(late_path, index=False)
    logger.info(
        "u0_oof_sliced_for_reopt",
        split_date=split_date,
        early_rows=len(early),
        late_rows=len(late),
        early_races=int(early["race_id"].nunique()),
        late_races=int(late["race_id"].nunique()),
    )
    return early_path, late_path


def promote_standard_toml(
    *,
    reopt_root: Path,
    production_toml: Path = PRODUCTION_TOML,
    backup: bool = True,
) -> Path:
    """再最適化 TOML を本番正本へ昇格 (旧ファイルは .bak)."""
    source = reopt_root / "best_portfolio_config.toml"
    if not source.is_file():
        msg = f"reopt result missing: {source}"
        raise FileNotFoundError(msg)
    if backup and production_toml.is_file():
        backup_path = production_toml.with_suffix(production_toml.suffix + PRODUCTION_TOML_BACKUP_SUFFIX)
        shutil.copy2(production_toml, backup_path)
        logger.info("production_toml_backed_up", backup=str(backup_path))
    production_toml.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "# promoted by phase_t_u_production_promotion\n"
        f"# source: {source}\n"
        f"# promoted_at: {datetime.now(tz=UTC).isoformat()}\n"
        "# l1_model: v2c_baseline · evaluation: U0 full_202501_202602 split\n"
    )
    body = source.read_text(encoding="utf-8")
    if not body.startswith("#"):
        production_toml.write_text(header + body, encoding="utf-8")
    else:
        production_toml.write_text(header + "\n".join(body.splitlines()[1:]) + "\n", encoding="utf-8")
    logger.info("production_toml_promoted", path=str(production_toml))
    return production_toml


def build_production_promotion_artifact(
    *,
    reopt_root: Path = DEFAULT_REOPT_ROOT,
    promoted: bool = False,
) -> ProductionPromotionArtifact:
    """本番昇格 evidence."""
    tactic_violations, tactic_state = verify_tactic_v1_code()
    reopt_violations, reopt_state = verify_reopt_output(reopt_root)
    gate_violations, gate_state = verify_adoption_gate(reopt_root)
    violations = tactic_violations + reopt_violations + gate_violations
    if promoted and not reopt_state.get("available"):
        violations.append("promoted_flag_set_but_reopt_missing")

    status = "ready_to_promote" if not violations else "blocked"
    if promoted and not violations:
        status = "promoted"

    return ProductionPromotionArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        status=status,
        policy={
            "standard_baseline": "reopt_on_u0_window_v2c_oof",
            "l1_model": "v2c_all",
            "auto_predict": "standard_only",
            "production_toml_target": str(PRODUCTION_TOML),
        },
        l1_model={
            "candidate_id": "t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c",
            "oof_root": str(V2C_OOF_ROOT),
            "live_models_dir": "artifacts/models (VANGUARD_MODELS_DIR)",
            "note": "OOF は v2c 正本。live 推論は v2c 学習済み stage1 成果物を models へ配置すること",
        },
        standard_toml={
            "reopt_root": str(reopt_root),
            "reopt_result": reopt_state,
            "adoption_gate": gate_state,
            "production_toml": str(PRODUCTION_TOML),
            "promoted": promoted,
            "u0_split_date": U0_SPLIT_DATE,
        },
        tactic_presets=tactic_state,
        auto_predict={
            "mode": "standard_only",
            "pro_race_tactic": "null",
            "strategy_mode": "long_horizon",
        },
        checks={
            "tactic_v1_in_code": not tactic_violations,
            "diversify_unsealed": not is_tactic_sealed_for_q4("diversify"),
            "reopt_toml_present": bool(reopt_state.get("available")),
            "adoption_gate_pass": bool(gate_state.get("passed")) if gate_state.get("available") else False,
            "production_toml_promoted": promoted,
        },
        violations=violations,
        notes=[
            "U レーン v1 (保守 3.0 / 分散 compound) は tactic_profile コード正本。TOML には書かない。",
            "標準 TOML のみ portfolio_optimizer 再最適化で差し替える。",
            "v2c へ統一するには artifacts/models を v2c 学習成果物で上書きする運用作業が別途必要。",
            "自動予測は標準固定のまま — 新 TOML と v2c L1 のみ反映される。",
        ],
        next_actions=[
            "uv run task analysis:run-phase-t-u-production-portfolio-reopt",
            "v2c stage1 モデルを VANGUARD_MODELS_DIR に配置",
            "uv run task analysis:run-phase-t-u-production-promotion --promote",
            "prediction_service キャッシュ再起動 · 手動/自動予測スモーク",
            "分散 v1 accumulate 監視を継続",
        ],
    )


def render_production_promotion_markdown(artifact: ProductionPromotionArtifact) -> str:
    """本番昇格 evidence Markdown."""
    policy = as_dict(artifact.get("policy"))
    l1 = as_dict(artifact.get("l1_model"))
    toml = as_dict(artifact.get("standard_toml"))
    tactic = as_dict(artifact.get("tactic_presets"))
    auto = as_dict(artifact.get("auto_predict"))
    checks = as_dict(artifact.get("checks"))
    note_lines = [f"- {n}" for n in artifact.get("notes", [])]
    next_lines = [f"- {a}" for a in artifact.get("next_actions", [])]
    violation_lines = [f"- `{v}`" for v in artifact.get("violations", [])]

    return f"""# Phase T U — 本番全面昇格プラン

## 要点

- **目的**: 標準 TOML を U0 窓 + v2c OOF で再最適化し、L1 を v2c に統一、戦術 v1 を本番コード正本として使う。
- **自動予測**: 標準固定のまま（TOML + v2c L1 のみ反映）。
- **status**: **`{artifact.get("status")}`**

- generated_at: `{artifact.get("generated_at")}`

## 1. 方針 (合意)

| 項目 | 選択 |
| --- | --- |
| 標準ベース | `{policy.get("standard_baseline")}` |
| L1 | `{policy.get("l1_model")}` |
| 自動予測 | `{policy.get("auto_predict")}` |
| 本番 TOML | `{policy.get("production_toml_target")}` |

## 2. L1 (v2c 統一)

| 項目 | 値 |
| --- | --- |
| candidate_id | `{l1.get("candidate_id")}` |
| OOF root | `{l1.get("oof_root")}` |
| live models | `{l1.get("live_models_dir")}` |

{l1.get("note")}

## 3. 標準 TOML 再最適化

| 項目 | 値 |
| --- | --- |
| reopt_root | `{toml.get("reopt_root")}` |
| U0 split | `{toml.get("u0_split_date")}` |
| reopt 完了 | **{as_dict(toml.get("reopt_result")).get("available")}** |
| 本番昇格済 | **{toml.get("promoted")}** |

## 4. 戦術プリセット (コード正本 · TOML 外)

| 項目 | 値 |
| --- | --- |
| conservative_v1 | `{tactic.get("conservative_v1")}` |
| diversified_v1 | `{tactic.get("diversified_v1_base")}` + EV +{tactic.get("diversified_v1_wide_ev_add")} |
| Q4 sealed | `{tactic.get("q4_sealed_tactics")}` |

## 5. 自動予測

| 項目 | 値 |
| --- | --- |
| mode | `{auto.get("mode")}` |
| pro_race_tactic | `{auto.get("pro_race_tactic")}` |

## 6. Checks

- tactic_v1_in_code: **{checks.get("tactic_v1_in_code")}**
- diversify_unsealed: **{checks.get("diversify_unsealed")}**
- reopt_toml_present: **{checks.get("reopt_toml_present")}**
- adoption_gate_pass: **{checks.get("adoption_gate_pass")}**
- production_toml_promoted: **{checks.get("production_toml_promoted")}**

{"## 7. Violations" + chr(10) + chr(10) + chr(10).join(violation_lines) + chr(10) if violation_lines else ""}## 実行手順

{chr(10).join(next_lines)}

{chr(10).join(note_lines)}

JSON 正本: `{DEFAULT_JSON}`
"""


def run_phase_t_u_production_promotion(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    reopt_root: Path = DEFAULT_REOPT_ROOT,
    production_toml: Path = PRODUCTION_TOML,
    promote: bool = False,
) -> ProductionPromotionArtifact:
    """本番昇格 evidence を生成。promote=True は gate 合格後のみ TOML 昇格."""
    promoted = False
    if promote:
        preview = build_production_promotion_artifact(reopt_root=reopt_root, promoted=False)
        if preview.get("status") != "blocked":
            promote_standard_toml(reopt_root=reopt_root, production_toml=production_toml)
            promoted = True
        else:
            logger.warning(
                "production_promotion_blocked",
                violations=preview.get("violations"),
                reopt_root=str(reopt_root),
            )
    artifact = build_production_promotion_artifact(reopt_root=reopt_root, promoted=promoted)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_production_promotion_markdown(artifact), encoding="utf-8")
    logger.info("phase_t_u_production_promotion_complete", status=artifact.get("status"), promoted=promoted)
    return artifact
