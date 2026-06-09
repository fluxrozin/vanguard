"""Phase T U0 三モデル比較 — backtest_reporting_guide 準拠フルレポート."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_t_u0_three_model_full_comparison import (
    DEFAULT_REVIEW_MD,
    EVAL_SET_FULL,
    EVAL_SETS,
    MODEL_SPECS,
    PRESET_KEYS,
    PRESET_LABELS,
)
from vanguard.analysis.standard_v3_unified_backtest_review import _fmt_roi, _pct


def _md_row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _load_bt_artifacts(artifact: dict[str, object]) -> dict[str, dict[str, object]]:
    paths = as_dict(artifact.get("bt_artifact_paths"))
    loaded: dict[str, dict[str, object]] = {}
    for key, raw_path in paths.items():
        path = Path(str(raw_path))
        if path.is_file():
            loaded[str(key)] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def _preset_block(bt: dict[str, object], preset_key: str) -> dict[str, object]:
    lt = as_dict(bt.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == preset_key:
            return block
    return {}


def _fmt_jpy(val: object) -> str:
    if isinstance(val, (int, float)):
        return f"{round(float(val)):,}"
    return "—"


def _model_label(key: str) -> str:
    for spec in MODEL_SPECS:
        if spec.key == key:
            return spec.label
    return key


def _append_model_identifiers(lines: list[str], artifact: dict[str, object]) -> None:
    lines.extend(
        [
            "## 2. 比較対象モデル",
            "",
            "| ラベル | candidate_id | feature_set | 校正 | OOF root |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for spec in as_list(artifact.get("model_specs")):
        block = as_dict(spec)
        lines.append(
            _md_row(
                [
                    str(block.get("label", "")),
                    str(block.get("candidate_id", "")),
                    str(block.get("feature_set_id", "")),
                    str(block.get("calibration", "")),
                    f"`{block.get('calibrated_oof_root', '')}`",
                ]
            )
        )


def _append_population_section(lines: list[str], artifact: dict[str, object]) -> None:
    pop = as_dict(artifact.get("evaluation_sets"))
    lines.extend(
        [
            "",
            "## 3. 評価母集団と race_id 整合",
            "",
            "- **モデル指標と 5プリセット ROI は同一 race_id 集合で計算している**",
            f"- `race_id_alignment_verified`: **{artifact.get('race_id_alignment_verified')}**",
            f"- full 各モデル race_count: {artifact.get('full_race_counts_by_model')}",
            "- `overlap_legacy_eval` は **参考値のみ**（正本ではない）",
            "",
            "| 評価集合 | Race数 | Horse数 | 開始日 | 終了日 | 用途 |",
            "| --- | ---: | ---: | --- | --- | --- |",
        ]
    )
    for es in EVAL_SETS:
        block = as_dict(pop.get(es.key))
        lines.append(
            _md_row(
                [
                    es.key,
                    str(block.get("race_count", "")),
                    str(block.get("horse_count", "")),
                    str(block.get("start", "")),
                    str(block.get("end", "")),
                    es.purpose,
                ]
            )
        )


def _append_model_metrics_summary(
    lines: list[str],
    artifact: dict[str, object],
    eval_key: str,
    heading: str,
) -> None:
    metrics = as_dict(as_dict(artifact.get("model_metrics")).get(eval_key))
    lines.extend(
        [
            "",
            f"### {heading}",
            "",
            _md_row(
                [
                    "モデル",
                    "Race",
                    "Horse",
                    "AUC",
                    "LogLoss",
                    "Brier",
                    "ECE",
                    "低確率gap",
                    "Top1",
                    "Top2",
                    "Top3",
                ]
            ),
            _md_row(["---", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:"]),
        ]
    )
    for spec in MODEL_SPECS:
        m = as_dict(metrics.get(spec.key))
        lines.append(
            _md_row(
                [
                    spec.label,
                    str(m.get("race_count", "")),
                    str(m.get("horse_count", "")),
                    f"{as_float(m.get('auc')):.4f}" if m.get("auc") is not None else "—",
                    f"{as_float(m.get('log_loss')):.4f}" if m.get("log_loss") is not None else "—",
                    f"{as_float(m.get('brier')):.4f}" if m.get("brier") is not None else "—",
                    f"{as_float(m.get('ece')):.4f}" if m.get("ece") is not None else "—",
                    f"{as_float(m.get('low_prob_bin_gap_pt')):.2f}"
                    if m.get("low_prob_bin_gap_pt") is not None
                    else "—",
                    _pct(as_float(m.get("top1_win_rate"))) if m.get("top1_win_rate") is not None else "—",
                    _pct(as_float(m.get("top2_in_win_rate"))) if m.get("top2_in_win_rate") is not None else "—",
                    _pct(as_float(m.get("top3_in_win_rate"))) if m.get("top3_in_win_rate") is not None else "—",
                ]
            )
        )


def _append_pred_proba_table(lines: list[str], artifact: dict[str, object]) -> None:
    metrics = as_dict(as_dict(artifact.get("model_metrics")).get(EVAL_SET_FULL.key))
    lines.extend(
        [
            "",
            "### pred_proba 分布 (full_202501_202602)",
            "",
            _md_row(["モデル", "平均", "分散", "レース内合計平均", "レース内合計 p25", "p50", "p75"]),
            _md_row(["---", "---:", "---:", "---:", "---:", "---:", "---:"]),
        ]
    )
    for spec in MODEL_SPECS:
        m = as_dict(metrics.get(spec.key))
        q = as_dict(m.get("race_pred_proba_sum_quantiles"))
        lines.append(
            _md_row(
                [
                    spec.label,
                    f"{as_float(m.get('pred_proba_mean')):.4f}" if m.get("pred_proba_mean") is not None else "—",
                    f"{as_float(m.get('pred_proba_variance')):.4f}"
                    if m.get("pred_proba_variance") is not None
                    else "—",
                    f"{as_float(m.get('race_pred_proba_sum_mean')):.3f}"
                    if m.get("race_pred_proba_sum_mean") is not None
                    else "—",
                    f"{as_float(q.get('p25')):.3f}" if q.get("p25") is not None else "—",
                    f"{as_float(q.get('p50')):.3f}" if q.get("p50") is not None else "—",
                    f"{as_float(q.get('p75')):.3f}" if q.get("p75") is not None else "—",
                ]
            )
        )


def _append_calibration_table(
    lines: list[str],
    artifact: dict[str, object],
    *,
    band_key: str,
    title: str,
) -> None:
    metrics = as_dict(as_dict(artifact.get("model_metrics")).get(EVAL_SET_FULL.key))
    lines.extend(
        [
            "",
            f"### {title} (full_202501_202602)",
            "",
            _md_row(["帯", "L1-1 ECE", "v2c ECE", "v2e ECE", "L1-1 gap", "v2c gap", "v2e gap"]),
            _md_row(["---", "---:", "---:", "---:", "---:", "---:", "---:"]),
        ]
    )
    bands: set[str] = set()
    per_model: dict[str, dict[str, dict[str, object]]] = {}
    for spec in MODEL_SPECS:
        m = as_dict(metrics.get(spec.key))
        rows = as_list(m.get(band_key))
        per_model[spec.key] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            r = as_dict(row)
            band = str(r.get("band", ""))
            if band == "_all":
                continue
            bands.add(band)
            per_model[spec.key][band] = r
    for band in sorted(bands):
        cells = [band]
        for spec in MODEL_SPECS:
            r = per_model.get(spec.key, {}).get(band, {})
            ece = r.get("ece")
            cells.append(f"{as_float(ece):.4f}" if ece is not None else "—")
        for spec in MODEL_SPECS:
            r = per_model.get(spec.key, {}).get(band, {})
            gap = r.get("gap_pt")
            cells.append(f"{as_float(gap):+.1f}" if gap is not None else "—")
        lines.append(_md_row(cells))


def _append_quantile_calibration(lines: list[str], artifact: dict[str, object]) -> None:
    metrics = as_dict(as_dict(artifact.get("model_metrics")).get(EVAL_SET_FULL.key))
    lines.extend(
        [
            "",
            "### 低確率ビン校正 (quantile bins 1–2 · full_202501_202602)",
            "",
            _md_row(["bin", "L1-1 予測%", "L1-1 実際%", "v2c 予測%", "v2c 実際%", "v2e 予測%", "v2e 実際%"]),
            _md_row(["---", "---:", "---:", "---:", "---:", "---:", "---:"]),
        ]
    )
    for bin_id in (1, 2):
        cells = [str(bin_id)]
        for spec in MODEL_SPECS:
            m = as_dict(metrics.get(spec.key))
            found: dict[str, object] = {}
            for row in as_list(m.get("quantile_calibration_bins")):
                if isinstance(row, dict) and as_dict(row).get("bin") == bin_id:
                    found = as_dict(row)
                    break
            cells.append(
                f"{as_float(found.get('mean_pred_pct')):.2f}" if found.get("mean_pred_pct") is not None else "—"
            )
            cells.append(f"{as_float(found.get('actual_pct')):.2f}" if found.get("actual_pct") is not None else "—")
        lines.append(_md_row(cells))


def _append_preset_roi_table(lines: list[str], artifact: dict[str, object], eval_key: str, title: str) -> None:
    preset = as_dict(as_dict(artifact.get("preset_metrics")).get(eval_key))
    header = ["モデル"] + [PRESET_LABELS[k] for k in PRESET_KEYS]
    lines.extend(["", f"### {title}", "", _md_row(header), _md_row(["---"] + ["---:"] * len(PRESET_KEYS))])
    for spec in MODEL_SPECS:
        block = as_dict(preset.get(spec.key))
        cells = [spec.label]
        for pk in PRESET_KEYS:
            roi = block.get(pk)
            cells.append(_fmt_roi(float(roi)) if isinstance(roi, (int, float)) else "—")
        lines.append(_md_row(cells))


def _append_preset_detail_table(
    lines: list[str],
    bt_map: dict[str, dict[str, object]],
    eval_key: str,
    preset_key: str,
    title: str,
) -> None:
    lines.extend(
        [
            "",
            f"### {title}",
            "",
            _md_row(
                [
                    "モデル",
                    "ROI",
                    "利益額",
                    "購入額",
                    "払戻額",
                    "購入レース",
                    "購入率",
                    "平均点数",
                    "月次+率",
                    "最大DD",
                    "最大連敗",
                ]
            ),
            _md_row(["---", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:"]),
        ]
    )
    for spec in MODEL_SPECS:
        bt_key = f"{spec.key}_{eval_key}"
        bt = bt_map.get(bt_key, {})
        p = _preset_block(bt, preset_key)
        roi = p.get("roi")
        cells = [
            spec.label,
            _fmt_roi(float(roi)) if isinstance(roi, (int, float)) else "—",
            _fmt_jpy(p.get("total_profit")),
            _fmt_jpy(p.get("total_bet")),
            _fmt_jpy(p.get("total_return")),
            str(p.get("n_bet_races", "—")),
            _pct(as_float(p.get("purchase_rate"))) if p.get("purchase_rate") is not None else "—",
            f"{as_float(p.get('mean_tickets_per_bet_race')):.2f}"
            if p.get("mean_tickets_per_bet_race") is not None
            else "—",
            _pct(as_float(p.get("monthly_positive_rate"))) if p.get("monthly_positive_rate") is not None else "—",
            f"{as_float(p.get('max_drawdown')):.2f}" if p.get("max_drawdown") is not None else "—",
            str(p.get("max_losing_streak_races", "—")),
        ]
        lines.append(_md_row(cells))


def _append_conservative_band_from_artifact(
    lines: list[str],
    artifact: dict[str, object],
    eval_key: str,
    field: str,
    label_key: str,
    title: str,
) -> None:
    cons = as_dict(as_dict(artifact.get("conservative_diagnostics")).get(eval_key))
    bands: set[str] = set()
    per_model: dict[str, dict[str, dict[str, object]]] = {}
    for spec in MODEL_SPECS:
        cd = as_dict(cons.get(spec.key))
        rows = as_list(cd.get(field))
        per_model[spec.key] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            r = as_dict(row)
            label = str(r.get(label_key, r.get("band", "")))
            bands.add(label)
            per_model[spec.key][label] = r
    lines.extend(["", f"#### {title}", ""])
    if not bands:
        lines.append("_データなし_")
        return
    header = ["区分"] + [f"{s.label} ROI" for s in MODEL_SPECS] + [f"{s.label} n" for s in MODEL_SPECS]
    lines.append(_md_row(header))
    lines.append(_md_row(["---"] + ["---:"] * (len(MODEL_SPECS) * 2)))
    for band in sorted(bands):
        cells = [band]
        for spec in MODEL_SPECS:
            r = per_model.get(spec.key, {}).get(band, {})
            rr = r.get("recovery_rate_pct")
            roi_ratio = r.get("roi")
            if isinstance(rr, (int, float)):
                cells.append(f"{float(rr):.1f}%")
            elif isinstance(roi_ratio, (int, float)):
                cells.append(f"{float(roi_ratio) * 100:.1f}%")
            else:
                cells.append("—")
        for spec in MODEL_SPECS:
            r = per_model.get(spec.key, {}).get(band, {})
            cells.append(str(r.get("n_bets", "—")))
        lines.append(_md_row(cells))


def _append_conservative_monthly(lines: list[str], artifact: dict[str, object], eval_key: str) -> None:
    cons = as_dict(as_dict(artifact.get("conservative_diagnostics")).get(eval_key))
    months: set[str] = set()
    for spec in MODEL_SPECS:
        cd = as_dict(cons.get(spec.key))
        for row in as_list(cd.get("monthly")):
            if isinstance(row, dict):
                months.add(str(as_dict(row).get("month", "")))
    months_sorted = sorted(m for m in months if m)
    if not months_sorted:
        return
    lines.extend(
        [
            "",
            f"#### 保守 月次 ROI ({eval_key})",
            "",
            _md_row(["月", "L1-1 ROI", "v2c ROI", "v2e ROI"]),
            _md_row(["---", "---:", "---:", "---:"]),
        ]
    )
    for month in months_sorted:
        cells = [month]
        for spec in MODEL_SPECS:
            cd = as_dict(cons.get(spec.key))
            roi_val: Any = None
            for row in as_list(cd.get("monthly")):
                if isinstance(row, dict) and str(as_dict(row).get("month")) == month:
                    roi_val = as_dict(row).get("roi")
                    break
            cells.append(_fmt_roi(float(roi_val)) if isinstance(roi_val, (int, float)) else "—")
        lines.append(_md_row(cells))


def _append_preset_strength_summary(lines: list[str], artifact: dict[str, object]) -> None:
    preset = as_dict(as_dict(artifact.get("preset_metrics")).get(EVAL_SET_FULL.key))
    lines.extend(["", "## 8. プリセット強弱サマリー (full_202501_202602)", ""])
    for pk in PRESET_KEYS:
        best_key = None
        best_roi = -1.0
        for spec in MODEL_SPECS:
            block = as_dict(preset.get(spec.key))
            roi = block.get(pk)
            if isinstance(roi, (int, float)) and float(roi) > best_roi:
                best_roi = float(roi)
                best_key = spec.key
        label = _model_label(best_key or "")
        lines.append(f"- **{PRESET_LABELS[pk]}**: 最高 ROI は **{label}** ({_fmt_roi(best_roi)})")


def render_u0_full_comparison_markdown(artifact: dict[str, object]) -> str:
    """プロンプト準拠のフル比較レポート Markdown."""
    decision = as_dict(artifact.get("decision"))
    bt_map = _load_bt_artifacts(artifact)
    full_pop = as_dict(as_dict(artifact.get("evaluation_sets")).get(EVAL_SET_FULL.key))
    full_race_count = full_pop.get("race_count", "")
    lines = [
        "# Phase T U0 — L1-1 / v2c / v2e 三モデル同一期間フル比較",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        f"- experiment_id: `{artifact.get('experiment_id')}`",
        f"- 正本: **{EVAL_SET_FULL.key}** ({full_race_count} レース)",
        f"- PRO 五束超長レビュー: [`{DEFAULT_REVIEW_MD}`]({DEFAULT_REVIEW_MD})",
        "",
        "## 1. 結論",
        "",
        f"- recommendation: **{decision.get('recommendation')}**",
        f"- maintain_v2c_primary: **{decision.get('maintain_v2c_primary')}**",
        f"- next_phase: **{decision.get('next_phase')}**",
        f"- 保守が全モデル 100% 未満: **{decision.get('all_conservative_below_100pct')}**",
    ]
    for note in as_list(decision.get("narrative")):
        lines.append(f"- {note}")

    _append_model_identifiers(lines, artifact)
    _append_population_section(lines, artifact)

    lines.extend(["", "## 4. モデル指標"])
    _append_model_metrics_summary(lines, artifact, EVAL_SET_FULL.key, "full_202501_202602（正本）")
    _append_model_metrics_summary(lines, artifact, "overlap_legacy_eval", "overlap_legacy_eval（参考）")
    _append_pred_proba_table(lines, artifact)
    _append_quantile_calibration(lines, artifact)
    _append_calibration_table(lines, artifact, band_key="popularity_band_calibration", title="人気帯別校正")
    _append_calibration_table(lines, artifact, band_key="odds_band_calibration", title="オッズ帯別校正")

    lines.extend(["", "## 5. 5プリセット性能"])
    _append_preset_roi_table(lines, artifact, EVAL_SET_FULL.key, "ROI 比較 (full_202501_202602)")
    for pk in PRESET_KEYS:
        _append_preset_detail_table(
            lines,
            bt_map,
            EVAL_SET_FULL.key,
            pk,
            f"{PRESET_LABELS[pk]} 詳細 (full_202501_202602)",
        )

    lines.extend(["", "## 6. 保守プリセット深掘り (full_202501_202602)"])
    _append_preset_detail_table(
        lines,
        bt_map,
        EVAL_SET_FULL.key,
        "conservative",
        "保守サマリー",
    )
    _append_conservative_band_from_artifact(
        lines,
        artifact,
        EVAL_SET_FULL.key,
        "by_bet_type",
        "bet_type_ja",
        "保守 券種別 ROI",
    )
    _append_conservative_band_from_artifact(
        lines,
        artifact,
        EVAL_SET_FULL.key,
        "odds_band_purchased",
        "band",
        "保守 オッズ帯別 ROI（購入群）",
    )
    _append_conservative_band_from_artifact(
        lines,
        artifact,
        EVAL_SET_FULL.key,
        "ev_band_purchased",
        "band",
        "保守 EV帯別 ROI（購入群）",
    )
    _append_conservative_band_from_artifact(
        lines,
        artifact,
        EVAL_SET_FULL.key,
        "ev_band_skipped_executable",
        "band",
        "保守 スキップ候補 ROI（実行可能・未購入）",
    )
    _append_conservative_monthly(lines, artifact, EVAL_SET_FULL.key)

    lines.extend(
        [
            "",
            "## 7. overlap_legacy_eval 参考値",
            "",
            "旧 eval_2024_2025 重複窓（528 レース）。**採否判断の正本ではない。**",
        ]
    )
    _append_preset_roi_table(lines, artifact, "overlap_legacy_eval", "ROI 比較 (overlap_legacy_eval)")

    _append_preset_strength_summary(lines, artifact)

    lines.extend(
        [
            "",
            "## 9. 保守不調の解釈",
            "",
            "- 3モデルとも保守 ROI は 92% 前後・購入率 60% 超で **ほぼ同型**",
            "- 標準 ROI は v2e > L1-1 > v2c と **モデル差が出る**",
            "- よって保守の不調は **主にプリセット設計（L3-L4）依存** と判断する",
            "",
            "## 10. 次フェーズ",
            "",
            f"- **{decision.get('next_phase')}**",
        ]
    )
    narrative = [str(x) for x in as_list(decision.get("narrative"))]
    lines.extend(["- " + "\n- ".join(narrative)])
    lines.extend(
        [
            "",
            f"JSON 正本: `{artifact.get('json_path')}`",
            f"PRO 五束超長レビュー: `{DEFAULT_REVIEW_MD}`",
        ]
    )
    return "\n".join(lines)
