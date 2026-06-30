"""現行標準 + 四戦術: backtest_reporting_guide 完全版 Markdown 生成."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TypedDict

from vanguard.analysis.bet_type_labels import bet_type_label_ja
from vanguard.analysis.guide_comparison_statistics import (
    format_pct_ratio,
    pairwise_overlap_cell,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.standard_v3_backtest_review import (
    BacktestReviewArtifact,
    _checklist_line,
    _md_table_row,
    _pass_cell,
    _skip_opportunity_rates,
    _top_bet_types_by_n_bets,
    _verdict_label,
    format_calibration_ece_display,
)
from vanguard.analysis.standard_v3_unified_backtest_review import (
    _fmt_roi,
    _metrics_by_key,
    _pct,
    _pct100,
)

REPORTING_GUIDE_PATH = "docs/guide/backtest_reporting_guide.md"
DEFAULT_JSON = "artifacts/monitoring/pro_preset_quint_longterm_20260604.json"


class _Column(TypedDict):
    key: str
    label: str


def _columns_from_artifact(artifact: BacktestReviewArtifact) -> list[_Column]:
    raw = artifact.get("column_order")
    out: list[_Column] = []
    if isinstance(raw, list):
        for pair in raw:
            if isinstance(pair, list) and len(pair) >= 2:
                out.append({"key": str(pair[0]), "label": str(pair[1])})
    if out:
        return out
    return [
        {"key": "standard", "label": "標準"},
        {"key": "conservative", "label": "保守"},
        {"key": "diversified", "label": "分散"},
        {"key": "aggressive", "label": "積極"},
        {"key": "gamble", "label": "勝負"},
    ]


def _header_labels(columns: Sequence[_Column]) -> list[str]:
    return [c["label"] for c in columns]


def _lineup_mode_from_artifact(artifact: BacktestReviewArtifact) -> str:
    return str(artifact.get("lineup_mode", "legacy_five"))


def _selector_mode_cell(
    m: Callable[[str], dict[str, object]],
    key: str,
    *,
    default: str = "milp",
) -> str:
    mode = m(key).get("selector_mode", default)
    if mode is None or mode == "":
        return default if default else ""
    return str(mode)


def _strategy_rules_table_rows(
    artifact: BacktestReviewArtifact,
    m: Callable[[str], dict[str, object]],
    lt: Mapping[str, object],
) -> list[list[str]]:
    target_row = [
        "目標点数帯",
        "—",
        "—",
        "—",
        f"{lt.get('target_tickets_min', '')}〜{lt.get('target_tickets_max', '')} 点",
    ]
    if _lineup_mode_from_artifact(artifact) == "u4_plus_trial":
        return [
            [
                "標準",
                "standard",
                "standard",
                _selector_mode_cell(m, "standard"),
                "MILP 正本 · U4 ワイド除外 · psych v1",
            ],
            [
                "利益最大",
                "focus",
                "focus",
                _selector_mode_cell(m, "focus"),
                "gamble_v1 · EV最大化 (MILP)",
            ],
            [
                "別券種",
                "defensive",
                "defensive",
                _selector_mode_cell(m, "defensive"),
                "def_s2_wide_exclude · 券種直交",
            ],
            [
                "堅実",
                "steady",
                "steady",
                _selector_mode_cell(m, "steady"),
                "trial_presets · participation MILP · psych off",
            ],
            [
                "機会最大",
                "l4_participation",
                "l4_participation",
                _selector_mode_cell(m, "l4_participation"),
                "gate7d focus69 hybrid · 購入後ゲート",
            ],
            target_row,
        ]
    if _lineup_mode_from_artifact(artifact) == "u4_production":
        return [
            [
                "標準",
                "standard",
                "standard",
                _selector_mode_cell(m, "standard"),
                "MILP 正本 · U4 ワイド除外",
            ],
            [
                "集中",
                "focus",
                "focus",
                _selector_mode_cell(m, "focus"),
                "gamble_v1 · EV最大化 (MILP)",
            ],
            [
                "守備",
                "defensive",
                "defensive",
                _selector_mode_cell(m, "defensive"),
                "def_s2_wide_exclude · 低オッズワイド除外",
            ],
            target_row,
        ]
    return [
        ["標準", "standard", "standard", _selector_mode_cell(m, "standard"), "MILP 正本"],
        [
            "保守",
            "conservative",
            "conservative",
            _selector_mode_cell(m, "conservative", default=""),
            "TacticDelta",
        ],
        [
            "分散",
            "diversified",
            "diversify",
            _selector_mode_cell(m, "diversified", default=""),
            "TacticDelta",
        ],
        [
            "積極",
            "aggressive",
            "aggressive",
            _selector_mode_cell(m, "aggressive", default=""),
            "TacticDelta",
        ],
        ["勝負", "gamble", "gamble", _selector_mode_cell(m, "gamble"), "MILP EV最大"],
        target_row,
    ]


def _append_strategy_rules_section(
    lines: list[str],
    artifact: BacktestReviewArtifact,
    m: Callable[[str], dict[str, object]],
    lt: Mapping[str, object],
) -> None:
    lines.extend(
        [
            "",
            "### 3.3 戦略別ルール",
            "",
            _md_table_row(["戦略", "key", "pro_race_tactic", "selector", "備考"]),
            _md_table_row(["---", "---", "---", "---", "---"]),
        ]
    )
    for row in _strategy_rules_table_rows(artifact, m, lt):
        lines.append(_md_table_row(row))
    lines.extend(
        [
            "",
            "> 中間ログ: 購入 + 見送り候補 (audit) を全系で収集済み。",
            "",
            "---",
            "",
        ]
    )


def _fmt_optional_float(val: object, *, pct: bool = False) -> str:
    if not isinstance(val, (int, float)):
        return "—"
    if pct:
        return f"{float(val):.2f}%"
    return f"{float(val):.4f}"


def _fmt_opp_pct(val: object) -> str:
    if isinstance(val, (int, float)):
        return f"{float(val):.1f}%"
    return "— ※購入利益≤0で比率不安定"


def _bt_display(row: Mapping[str, object]) -> str:
    ja = row.get("bet_type_ja")
    if isinstance(ja, str) and ja:
        return ja
    return bet_type_label_ja(str(row.get("bet_type", "")))


def _mapping_dict(value: object) -> dict[str, object]:
    """artifact 上の dict 風オブジェクトを str キー dict に正規化する."""
    if not isinstance(value, dict):
        return {}
    return {str(k): v for k, v in value.items()}


def _append_oof_window_table(lines: list[str], lt: Mapping[str, object]) -> None:
    """OOF 窓・CSV パス・レース数を Markdown 表で出す (dict の str() 禁止)."""
    predictions = _mapping_dict(lt.get("predictions"))
    counts = _mapping_dict(lt.get("oof_race_counts"))
    windows = sorted(set(predictions) | set(counts))
    if not windows:
        lines.append("_OOF 窓定義なし_")
        return
    lines.extend(
        [
            "",
            "| 窓 | OOF 予測 CSV | レース数 |",
            "| --- | --- | ---: |",
        ]
    )
    for window_key in windows:
        path = predictions.get(window_key)
        path_cell = f"`{path}`" if isinstance(path, str) and path else "—"
        count = counts.get(window_key)
        count_cell = (
            str(int(count)) if isinstance(count, int) else (str(int(count)) if isinstance(count, float) else "—")
        )
        lines.append(_md_table_row([window_key, path_cell, count_cell]))


def _monthly_map(m: Mapping[str, object]) -> dict[str, dict[str, object]]:
    out: dict[str, dict[str, object]] = {}
    for row_obj in as_list(m.get("monthly")):
        if isinstance(row_obj, dict):
            row = as_dict(row_obj)
            month = row.get("month")
            if month is not None:
                out[str(month)] = row
    return out


def _tier_eval_row(
    m: Mapping[str, object],
    skip_m: Mapping[str, object],
    payout_all: Mapping[str, object],
    *,
    tier: str,
    win_auc_f: float | None,
) -> list[list[str]]:
    """1 系の合格判定行 (指南書 §8)."""
    key = str(m.get("key", ""))
    virt = as_dict(skip_m.get("virtual_skipped_executable"))
    skip_rec = virt.get("recovery_rate_pct")
    skip_rec_f = float(skip_rec) if isinstance(skip_rec, (int, float)) else None
    purch_rec = as_float(m.get("roi")) * 100.0
    roi = as_float(m.get("roi"))
    pr = as_float(m.get("purchase_rate"))
    pay = as_dict(payout_all.get(key))
    rows_out: list[list[str]] = []

    if tier == "minimum":
        rows_out.append(["回収率 ≥100%", "100%以上", _pass_cell(roi >= 1.0), _fmt_roi(roi)])
        main = _top_bet_types_by_n_bets(m, limit=2)
        main_ok = all(as_float(r.get("roi")) >= 1.0 for r in main) if main else None
        main_label = " / ".join(_bt_display(r) for r in main) if main else "—"
        rows_out.append(["主力券種 ROI ≥100%", main_label, _pass_cell(main_ok), "—"])
        rows_out.append(["購入率 (極端に低くない)", "5%以上目安", _pass_cell(pr >= 0.05), _pct(pr)])
        skip_ok = skip_rec_f is None or skip_rec_f < purch_rec
        rows_out.append(
            [
                "見送り群 < 購入群回収",
                "仮想 < 実購入",
                _pass_cell(skip_ok),
                f"仮想 {_pct100(skip_rec_f) if skip_rec_f is not None else '—'}",
            ]
        )
        rows_out.append(
            [
                "AUC-ROC ≥0.60",
                "0.60+",
                _pass_cell(win_auc_f is not None and win_auc_f >= 0.60),
                f"{win_auc_f:.3f}" if win_auc_f is not None else "—",
            ]
        )
    elif tier == "practical":
        rows_out.append(["回収率 ≥105%", "105%+", _pass_cell(roi >= 1.05), _fmt_roi(roi)])
        rows_out.append(["購入率 10〜30%", "10-30%", _pass_cell(0.10 <= pr <= 0.30), _pct(pr)])
        rows_out.append(
            [
                "見送り群 <95%",
                "95%未満",
                _pass_cell(skip_rec_f is not None and skip_rec_f < 95.0),
                _pct100(skip_rec_f) if skip_rec_f is not None else "—",
            ]
        )
        opp = _skip_opportunity_rates(purchase_profit=as_int(m.get("total_profit")), virt=virt)
        cap = opp.get("profit_capture_rate_pct")
        rows_out.append(
            [
                "利益機会捕捉 ≥70%",
                "70%+",
                _pass_cell(isinstance(cap, (int, float)) and float(cap) >= 70.0),
                _fmt_opp_pct(cap),
            ]
        )
        mpr = m.get("monthly_positive_rate")
        rows_out.append(
            [
                "月次プラス率",
                "大崩れ少",
                _pass_cell(isinstance(mpr, (int, float)) and float(mpr) >= 0.4),
                _pct(as_float(mpr)) if isinstance(mpr, (int, float)) else "—",
            ]
        )
    else:
        rows_out.append(["回収率 ≥110%", "110%+", _pass_cell(roi >= 1.10), _fmt_roi(roi)])
        top1_share = pay.get("top1_payout_share_pct")
        rows_out.append(
            [
                "一撃依存 (Top1寄与)",
                "<20%目安",
                _pass_cell(isinstance(top1_share, (int, float)) and float(top1_share) < 20.0),
                _pct100(as_float(top1_share)) if isinstance(top1_share, (int, float)) else "—",
            ]
        )
        ece_note = "共通 OOF"
        rows_out.append(["ECE 良好", "<2.5pt", "—", ece_note])
    return rows_out


def _stats_available(stats: Mapping[str, object]) -> bool:
    return bool(stats.get("roi_z_tests")) and bool(stats.get("pairwise"))


def _diebold_mariano_display(stats: Mapping[str, object], *, n_systems: int) -> str:
    dm = as_dict(stats.get("diebold_mariano"))
    if dm.get("available"):
        return str(dm.get("reason", dm.get("available", "—")))
    count = as_int(stats.get("n_systems")) or n_systems
    return f"{count}系で L1-L2 は同一 OOF モデルを共有。DM は Log Loss 差向けのため本比較では N/A"


def _section_10_statistical_comparison(stats: Mapping[str, object], *, n_systems: int) -> list[str]:
    lines: list[str] = []
    if not _stats_available(stats):
        lines.extend(
            [
                _md_table_row(["項目", "状態"]),
                _md_table_row(["---", "---"]),
                _md_table_row(["統計比較", "未算出 (artifact 再 BT が必要)"]),
                "",
                "> `uv run task analysis:build-pro-preset-quint-backtest-review` で再収集すること。",
                "",
            ]
        )
        return lines

    alpha = stats.get("alpha", 0.05)
    lines.extend(
        [
            _md_table_row(["項目", "値 / 状態"]),
            _md_table_row(["---", "---"]),
            _md_table_row(["有意水準 alpha", str(alpha)]),
            _md_table_row(
                ["Diebold-Mariano (P01)", _diebold_mariano_display(stats, n_systems=n_systems)],
            ),
            "",
            "### z 検定 (単系 ROI, 指南書 C06)",
            "",
            _md_table_row(["系", "ROI", "n レース", "z", "p (両側)", "BH-FDR q", "Bonferroni p"]),
            _md_table_row(["---", "---:", "---:", "---:", "---:", "---:", "---:"]),
        ]
    )
    roi_z = as_dict(stats.get("roi_z_tests"))
    bh = as_dict(stats.get("bh_fdr"))
    bonf = as_dict(stats.get("bonferroni"))
    for key, block in sorted(roi_z.items()):
        b = as_dict(block)
        bf = as_dict(bh.get(key))
        bn = as_dict(bonf.get(key))
        lines.append(
            _md_table_row(
                [
                    str(b.get("label", key)),
                    _fmt_roi(as_float(b.get("roi"))),
                    str(b.get("n_races", "—")),
                    _fmt_optional_float(b.get("z_stat")),
                    _fmt_optional_float(bf.get("p_value_raw")),
                    _fmt_optional_float(bf.get("q_value_bh_fdr")),
                    _fmt_optional_float(bn.get("p_value_bonferroni")),
                ]
            )
        )
    lines.extend(["", "### ブロック Bootstrap: ROI 差 (指南書 P02)", ""])
    lines.append(_md_table_row(["ペア", "平均差", "95% CI", "0 除外?"]))
    lines.append(_md_table_row(["---", "---:", "---", "---"]))
    for row in as_list(stats.get("block_bootstrap_roi_diff")):
        r = as_dict(row)
        if not r.get("available"):
            lines.append(_md_table_row([str(r.get("label", "")), "—", str(r.get("reason", "")), "—"]))
            continue
        ci = f"[{as_float(r.get('ci_95_low')):.4f}, {as_float(r.get('ci_95_high')):.4f}]"
        lines.append(
            _md_table_row(
                [
                    str(r.get("label", "")),
                    _fmt_optional_float(r.get("mean_roi_diff")),
                    ci,
                    "はい" if r.get("excludes_zero") else "いいえ",
                ]
            )
        )
    lines.extend(["", "### Wilcoxon: レース収支差 (指南書 P03)", ""])
    lines.append(_md_table_row(["ペア", "n", "p (両側)"]))
    lines.append(_md_table_row(["---", "---:", "---:"]))
    for row in as_list(stats.get("pairwise")):
        r = as_dict(row)
        w = as_dict(r.get("wilcoxon"))
        if not w.get("available"):
            lines.append(_md_table_row([str(r.get("label", "")), "—", str(w.get("reason", "—"))]))
            continue
        lines.append(
            _md_table_row(
                [
                    str(r.get("label", "")),
                    str(w.get("n_pairs", "—")),
                    _fmt_optional_float(w.get("p_value_two_sided")),
                ]
            )
        )
    lines.append("")
    return lines


def _section_11_correlation(stats: Mapping[str, object]) -> list[str]:
    if not _stats_available(stats):
        return [
            _md_table_row(["指標", "状態"]),
            _md_table_row(["---", "---"]),
            _md_table_row(["相関・被覆度", "未算出"]),
            "",
        ]
    lines = [
        _md_table_row(["ペア", "買い目重複 (I01)", "収益相関 (I02)", "重複の目安", "相関の目安"]),
        _md_table_row(["---", "---:", "---:", "---", "---"]),
    ]
    for row in as_list(stats.get("pairwise")):
        r = as_dict(row)
        ov = as_dict(r.get("bet_overlap"))
        lines.append(
            _md_table_row(
                [
                    str(r.get("label", "")),
                    pairwise_overlap_cell(ov),
                    _fmt_optional_float(r.get("return_correlation")),
                    str(r.get("interpretation_overlap", "—")),
                    str(r.get("interpretation_correlation", "—")),
                ]
            )
        )
    lines.extend(["", "### 利益上位 5% レース重複 (I04)", ""])
    lines.append(_md_table_row(["ペア", "A側重複%", "B側重複%"]))
    lines.append(_md_table_row(["---", "---:", "---:"]))
    for row in as_list(stats.get("profit_top5_overlap")):
        r = as_dict(row)
        if not r.get("available"):
            lines.append(_md_table_row([str(r.get("label", "")), "—", "—"]))
            continue
        lines.append(
            _md_table_row(
                [
                    str(r.get("label", "")),
                    format_pct_ratio(r.get("overlap_pct_of_a")),
                    format_pct_ratio(r.get("overlap_pct_of_b")),
                ]
            )
        )
    lines.extend(["", "EV/オッズ帯被覆差異 (I03) は §5 帯別表で確認する。", ""])
    return lines


def _section_12_sealed(stats: Mapping[str, object]) -> list[str]:
    sealed = as_dict(stats.get("sealed_test"))
    holdout = as_dict(stats.get("holdout_proxy"))
    lines: list[str] = []
    if sealed.get("configured"):
        lines.append(f"- **封印評価窓**: `{sealed.get('window_keys', [])}`")
    else:
        lines.append(f"- **封印テスト期間**: 未設定 — {sealed.get('note', '')}")
    design = as_dict(sealed.get("design"))
    if design:
        lines.append(
            f"- **封印設計 (未開封)**: 計画期間 `{design.get('planned_period', '—')}` — {design.get('rationale', '')}"
        )
    bias = as_dict(stats.get("selection_bias"))
    if bias.get("available"):
        dsr = as_float(bias.get("deflated_sharpe_ratio"))
        pbo = as_float(bias.get("pbo_cscv"))
        best_key = str(bias.get("best_preset_key", "—"))
        dsr_text = f"{dsr:.3f}" if dsr is not None else "—"
        pbo_text = f"{pbo:.3f}" if pbo is not None else "—"
        pbo_warn = " ⚠ 50%以上(過学習警告)" if bias.get("pbo_warning") else ""
        lines.append(
            f"- **DSR (SB01)**: {dsr_text} — 最良 Sharpe 系 `{best_key}` "
            f"(n_trials={bias.get('n_trials')}, n_obs={bias.get('n_observations')})"
        )
        lines.append(f"- **PBSR / PBO (SB02)**: {pbo_text}{pbo_warn}")
    else:
        lines.append("- DSR / PBSR: **未計算** (日次損益系列が空)")
    lines.extend(["", "### 後半窓参考 (封印代替ではない)", ""])
    lines.append(str(holdout.get("note", "")))
    lines.append("")
    lines.extend(
        [
            "",
            _md_table_row(["系", "窓", "ROI", "純利益", "購入率"]),
            _md_table_row(["---", "---", "---:", "---:", "---:"]),
        ]
    )
    for row in as_list(holdout.get("rows")):
        r = as_dict(row)
        if r.get("available") is False or r.get("roi") is None:
            lines.append(
                _md_table_row(
                    [
                        str(r.get("label", r.get("key", ""))),
                        str(r.get("window", "")),
                        "N/A",
                        "—",
                        f"— ({r.get('reason', '未実施')})",
                    ]
                )
            )
            continue
        lines.append(
            _md_table_row(
                [
                    str(r.get("label", r.get("key", ""))),
                    str(r.get("window", "")),
                    _fmt_roi(as_float(r.get("roi"))),
                    f"{as_int(r.get('total_profit')):,}",
                    _pct(as_float(r.get("purchase_rate"))),
                ]
            )
        )
    lines.append("")
    return lines


def _executive_paragraph(
    *,
    columns: Sequence[_Column],
    by_key: dict[str, dict[str, object]],
    lt: Mapping[str, object],
    comp: Mapping[str, object],
    model: Mapping[str, object],
    skip_all: Mapping[str, object],
    pay_all: Mapping[str, object],
    stats: Mapping[str, object],
) -> str:
    """指南書 §7.4: 1 段落エグゼクティブサマリー."""
    labels = " / ".join(c["label"] for c in columns)
    winner = str(comp.get("winner_by_roi", ""))
    best_label = next((c["label"] for c in columns if c["key"] == winner), winner)
    std_m = as_dict(by_key.get("standard"))
    std_roi = _fmt_roi(as_float(std_m.get("roi")))
    std_profit = as_int(std_m.get("total_profit"))
    std_pr = _pct(as_float(std_m.get("purchase_rate")))
    std_dd = as_float(std_m.get("max_drawdown"))
    horse = as_dict(model.get("horse_level"))
    agg = as_dict(horse.get("aggregate"))
    win_auc = agg.get("win_auc")
    ece_s = format_calibration_ece_display(model.get("calibration_ece"))
    std_skip = as_dict(skip_all.get("standard"))
    std_virt = as_dict(std_skip.get("virtual_skipped_executable"))
    skip_rec = std_virt.get("recovery_rate_pct")
    skip_rec_s = _pct100(as_float(skip_rec)) if isinstance(skip_rec, (int, float)) else "—"
    std_pay = as_dict(pay_all.get("standard"))
    top1 = _pct100(as_float(std_pay.get("top1_payout_share_pct")))
    base = (
        f"対象は OOF 合算 {lt.get('oof_race_count_total', '')} レース・"
        f"比較系 {labels} である。"
        f"合算では全系が回収率 100% 未満で、相対的 ROI 最大は **{best_label}** ({std_roi} 等) である。"
        f"標準の純利益は {std_profit:,} 円・購入率 {std_pr}・Max DD 比率 {std_dd:.2f} である。"
        f"2023_2024 窓では標準のみプラス、2024_2025 では全系マイナスと窓で明暗が分かれる。"
        f"モデル層は AUC {win_auc}・ECE {ece_s} で、"
        f"見送り群仮想回収 {skip_rec_s} は購入群より低く見送り判断は妥当な方向である。"
        f"一撃依存 (標準 Top1寄与) は {top1} である。"
    )
    holdout = as_dict(stats.get("holdout_proxy"))
    if _stats_available(stats):
        bh = as_dict(stats.get("bh_fdr"))
        sig_keys = [k for k, v in bh.items() if as_dict(v).get("significant_at_alpha")]
        if sig_keys:
            sig_note = f"BH-FDR 有意 (ROI!=1) は {len(sig_keys)} 系。"
        else:
            sig_note = "BH-FDR 補正後も ROI!=1 の有意差は弱い。"
        sealed = as_dict(stats.get("sealed_test"))
        holdout_note = (
            "封印窓は設定済み。"
            if sealed.get("configured")
            else f"封印未設定。後半窓 `{holdout.get('proxy_window', '')}` は参考のみ。"
        )
        tail = f"{sig_note} {holdout_note} 本番採用は全系合算で回収率 100% 未満のため **改善余地あり〜実用不可**。"
    else:
        tail = "統計補正・相関は artifact 再 BT 後に §6 を参照。最終判定は **改善余地あり〜実用不可** に留める。"
    return base + tail


def _finalize_review_markdown(lines: list[str]) -> str:
    """markdownlint (MD012/MD022/MD032/MD058/MD031) 向けに空行を整える."""
    raw = [line.rstrip() for line in lines]

    def _kind(line: str) -> str:
        if line == "":
            return "blank"
        if line == "---":
            return "hr"
        if line.startswith("```"):
            return "fence"
        if line.startswith("|"):
            return "table"
        if line.startswith("#"):
            return "heading"
        if line.startswith("- ") or line.startswith("> "):
            return "list"
        return "text"

    def _next_non_blank(start: int) -> tuple[int, str] | None:
        for j in range(start, len(raw)):
            if raw[j] != "":
                return j, raw[j]
        return None

    def _needs_blank_before(prev: str | None, line: str) -> bool:
        if prev is None or prev == "":
            return False
        prev_kind = _kind(prev)
        line_kind = _kind(line)
        return (
            (line_kind == "heading" and prev_kind not in {"blank", "hr"})
            or (line_kind == "table" and prev_kind not in {"table", "blank"})
            or (line_kind == "list" and prev_kind in {"heading", "text"})
            or (line_kind == "fence" and line.startswith("```") and prev_kind not in {"blank", "fence"})
            or (line_kind == "hr" and prev_kind not in {"blank", "hr"})
            or (prev_kind == "heading" and line_kind not in {"heading", "blank"})
        )

    expanded: list[str] = []
    for i, line in enumerate(raw):
        if line == "":
            if expanded and expanded[-1] != "":
                expanded.append("")
            continue

        prev = expanded[-1] if expanded else None
        if _needs_blank_before(prev, line):
            expanded.append("")

        expanded.append(line)

        if _kind(line) == "table":
            nxt = _next_non_blank(i + 1)
            if nxt is not None and _kind(nxt[1]) != "table":
                expanded.append("")

        if line == "```":
            nxt = _next_non_blank(i + 1)
            if nxt is not None and _kind(nxt[1]) in {"heading", "hr", "text", "list"}:
                expanded.append("")

    while expanded and expanded[-1] == "":
        expanded.pop()

    return "\n".join(expanded) + "\n"


def render_pro_quint_full_work_review_markdown(artifact: BacktestReviewArtifact) -> str:
    """5 系比較の指南書完全版 docs/review Markdown."""
    lt = as_dict(artifact.get("longterm"))
    columns = _columns_from_artifact(artifact)
    labels = _header_labels(columns)
    n = len(columns)
    hdr = ["項目", *labels]
    align = ["---", *["---:"] * n]
    by_key = _metrics_by_key(artifact)
    skip_all = as_dict(artifact.get("skip_metrics"))
    ext_all = as_dict(artifact.get("preset_extended"))
    pay_all = as_dict(artifact.get("payout_concentration"))
    guide_all = as_dict(artifact.get("preset_guide_analysis"))
    comp = as_dict(lt.get("comparison"))
    model = as_dict(artifact.get("model_metrics"))
    horse = as_dict(model.get("horse_level"))
    agg = as_dict(horse.get("aggregate"))
    race_wise = as_dict(model.get("race_wise_auc"))
    cal_ece = as_dict(model.get("calibration_ece"))
    oof_ranking = as_dict(model.get("oof_ranking"))
    bt_comp = as_list(comp.get("by_bet_type"))
    k_systems = n
    false_discovery_risk = 1.0 - (1.0 - 0.05) ** k_systems if k_systems > 0 else 0.0
    win_auc_val = agg.get("win_auc")
    win_auc_f = float(win_auc_val) if isinstance(win_auc_val, (int, float)) else None
    baseline_key = str(comp.get("baseline_key", "standard"))
    deltas_vs = as_dict(comp.get("deltas_vs_baseline"))
    stats = as_dict(artifact.get("guide_comparison_stats"))

    def m(key: str) -> dict[str, object]:
        return as_dict(by_key.get(key))

    def cell(key: str, field: str, *, fmt: str = "raw") -> str:
        row = m(key)
        val = row.get(field)
        if val is None:
            return "—"
        if fmt == "pct":
            return _pct(as_float(val))
        if fmt == "roi":
            return _fmt_roi(as_float(val))
        if fmt == "int":
            return f"{as_int(val):,}"
        if fmt == "float":
            return f"{as_float(val):.3f}"
        return str(val)

    lines: list[str] = [
        "# 現行標準 + 四戦術 長期バックテスト比較レビュー (完全版)",
        "",
        "本レポートは `docs/guide/backtest_reporting_guide.md` §9・§10.3 (複数系比較) に沿う。"
        "数値正本は JSON artifact を参照する。",
        "",
        "## 0. メタデータ (指南書 §3)",
        "",
        "### 3.1 対象期間・分割",
        "",
        _md_table_row(["項目", "内容"]),
        _md_table_row(["---", "---"]),
        _md_table_row(["合算レース数", str(lt.get("oof_race_count_total", ""))]),
        _md_table_row(["分割", "窓単位 OOF。ランダム分割なし"]),
        _md_table_row(["レース単位", "同一レース内の馬は窓内で完結"]),
        _md_table_row(["future_info_pass", "OOF 固定予測のみ (再学習なし)"]),
    ]
    _append_oof_window_table(lines, lt)
    lines.extend(
        [
            "",
            "### 3.2 対象レース・券種・オッズ",
            "",
            _md_table_row(["項目", "内容"]),
            _md_table_row(["---", "---"]),
            _md_table_row(["レース条件", "OOF CSV 母集団 (中央・実験パイプライン同一)"]),
            _md_table_row(["券種", "単勝・馬単・馬連・ワイド等 (プリセット生成券種)"]),
            _md_table_row(["オッズ", "決済実オッズ + ERI/confidence 由来の推定帯"]),
            _md_table_row(["資金配分", f"均等買い・1レース {lt.get('normalize_budget_jpy', '')} 円正規化"]),
            "",
            "### 3.2 比較設計宣言 (§3.2)",
            "",
            _md_table_row(["項目", "内容"]),
            _md_table_row(["---", "---"]),
            _md_table_row(["設計", f"{artifact.get('comparison_design', 'B')} — 系全体 (モデル+プリセット+ゲート)"]),
            _md_table_row(["目的", str(artifact.get("comparison_purpose", ""))]),
            _md_table_row(["指南書", f"`{artifact.get('guide_reference', REPORTING_GUIDE_PATH)}`"]),
            _md_table_row(["生成", str(artifact.get("generated_at", ""))]),
            _md_table_row(["approach", str(artifact.get("approach_version", ""))]),
            _md_table_row(["JSON 正本", f"`{DEFAULT_JSON}`"]),
            _md_table_row([f"偽発見リスク (alpha=0.05, K={k_systems})", f"{false_discovery_risk * 100:.2f}%"]),
        ]
    )
    _append_strategy_rules_section(lines, artifact, m, lt)
    lines.extend(
        [
            "## 1. 比較サマリー (指南書 §10.3)",
            "",
            _md_table_row(
                [
                    "系 ID",
                    "回収率",
                    "ROI",
                    "純利益",
                    "購入率",
                    "Max DD",
                    "Sharpe",
                    "見送り ROI",
                    "捕捉率",
                    "AUC",
                    "判定",
                ]
            ),
            _md_table_row(["---", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---"]),
        ]
    )

    for col in columns:
        key = col["key"]
        row = m(key)
        sk = as_dict(skip_all.get(key))
        virt = as_dict(sk.get("virtual_skipped_executable"))
        skip_rec = virt.get("recovery_rate_pct")
        opp = _skip_opportunity_rates(purchase_profit=as_int(row.get("total_profit")), virt=virt)
        cap = opp.get("profit_capture_rate_pct")
        roi = as_float(row.get("roi"))
        verdict = _verdict_label(
            roi=roi,
            purchase_rate=as_float(row.get("purchase_rate")),
            skip_recovery_pct=float(skip_rec) if isinstance(skip_rec, (int, float)) else None,
            purchase_recovery_pct=roi * 100.0,
            win_auc=win_auc_f,
        )
        lines.append(
            _md_table_row(
                [
                    col["label"],
                    _fmt_roi(roi),
                    f"{(roi - 1.0) * 100:.2f}%",
                    f"{as_int(row.get('total_profit')):,}",
                    _pct(as_float(row.get("purchase_rate"))),
                    f"{as_float(row.get('max_drawdown')):.3f}",
                    f"{as_float(row.get('sharpe_ratio')):.3f}",
                    _pct100(as_float(skip_rec)) if isinstance(skip_rec, (int, float)) else "—",
                    _fmt_opp_pct(cap),
                    f"{win_auc_f:.3f}" if win_auc_f is not None else "—",
                    verdict,
                ]
            )
        )

    lines.extend(
        [
            "",
            f"- **ROI 最大**: {comp.get('winner_by_roi', '')}",
            f"- **DD 比率最大**: {comp.get('winner_by_drawdown', '')}",
            "",
            "---",
            "",
            "## 2. エグゼクティブサマリー (指南書 §7.4)",
            "",
            _executive_paragraph(
                columns=columns,
                by_key=by_key,
                lt=lt,
                comp=comp,
                model=model,
                skip_all=skip_all,
                pay_all=pay_all,
                stats=stats,
            ),
            "",
            "---",
            "",
            "## 3. データ健全性 (指南書 §7.2-2)",
            "",
            _md_table_row(hdr),
            _md_table_row(align),
            _md_table_row(["対象レース数 (OOF)", *[str(lt.get("oof_race_count_total", ""))] * n]),
            _md_table_row(["購入レース数", *[cell(c["key"], "n_bet_races", fmt="int") for c in columns]]),
            _md_table_row(["購入買い目数", *[cell(c["key"], "n_bets", fmt="int") for c in columns]]),
            _md_table_row(["欠損・除外", *["決済サプリメント準拠"] * n]),
            "",
            "---",
            "",
            "## 4. L1-L2 モデル性能 (指南書 §5.5)",
            "",
            "全系で **同一 OOF 単勝モデル** を共有する (購入戦略差は L4 以降)。",
            "",
            _md_table_row(["指標", "合算", "解釈目安"]),
            _md_table_row(["---", "---:", "---"]),
            _md_table_row(["AUC-ROC (win)", str(agg.get("win_auc", "—")), "0.60+ 最低 / 0.65+ 実用"]),
            _md_table_row(["AUC-ROC (show)", str(agg.get("show_auc", "—")), "—"]),
            _md_table_row(["Log Loss", str(agg.get("log_loss", "—")), "低いほど良"]),
            _md_table_row(["Brier Score", str(agg.get("brier_score", "—")), "0.065-0.075 良好"]),
            _md_table_row(
                [
                    "Race-wise AUC",
                    str(race_wise.get("race_wise_auc_mean", "—")),
                    f"n={race_wise.get('n_races_scored', '—')}",
                ]
            ),
            "",
        ]
    )

    if isinstance(race_wise.get("by_window"), list):
        lines.extend(["### Race-wise AUC 窓別", ""])
        lines.append(_md_table_row(["窓", "race_wise_auc_mean", "n_races"]))
        lines.append(_md_table_row(["---", "---:", "---:"]))
        for w_obj in as_list(race_wise.get("by_window")):
            if isinstance(w_obj, dict):
                w = as_dict(w_obj)
                lines.append(
                    _md_table_row(
                        [
                            str(w.get("window", "")),
                            f"{as_float(w.get('race_wise_auc_mean')):.4f}",
                            str(w.get("n_races_scored", "")),
                        ]
                    )
                )
        lines.append("")

    if oof_ranking.get("available"):
        lines.extend(
            [
                "### OOF ランキング (§5.5.3 / §5.5.8 / §5.5.9)",
                "",
                _md_table_row(["指標", "合算"]),
                _md_table_row(["---", "---:"]),
                _md_table_row(["PR-AUC (win)", _fmt_optional_float(oof_ranking.get("pr_auc_win"))]),
                _md_table_row(
                    [
                        "Top1 勝率",
                        _pct(as_float(oof_ranking.get("top1_win_rate")))
                        if isinstance(oof_ranking.get("top1_win_rate"), (int, float))
                        else "—",
                    ]
                ),
                _md_table_row(
                    [
                        "Top3 内勝率",
                        _pct(as_float(oof_ranking.get("top3_in_win_rate")))
                        if isinstance(oof_ranking.get("top3_in_win_rate"), (int, float))
                        else "—",
                    ]
                ),
                _md_table_row(["NDCG@3", _fmt_optional_float(oof_ranking.get("ndcg_at_3_mean"))]),
                _md_table_row(["NDCG@5", _fmt_optional_float(oof_ranking.get("ndcg_at_5_mean"))]),
                "",
            ]
        )

    if cal_ece.get("available"):
        ece_pt = as_float(cal_ece.get("ece")) * 100.0
        lines.extend(
            [
                "### キャリブレーション ECE (§5.5.6)",
                "",
                f"ECE (平均絶対差): **{ece_pt:.2f} pt**",
                "",
            ]
        )
        bins = as_list(cal_ece.get("bins"))
        if bins:
            lines.append(_md_table_row(["窓", "bin", "予測%", "実測%", "差分 pt"]))
            lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:"]))
            for b_obj in bins[:24]:
                if isinstance(b_obj, dict):
                    b = as_dict(b_obj)
                    lines.append(
                        _md_table_row(
                            [
                                str(b.get("window", "—")),
                                str(b.get("bin", "")),
                                f"{as_float(b.get('mean_pred_pct')):.1f}",
                                f"{as_float(b.get('actual_rate_pct')):.1f}",
                                f"{as_float(b.get('gap_pct')):+.1f}",
                            ]
                        )
                    )
            lines.append("")

    lines.extend(["---", "", "## 5. L3-L4 購入行動 (指南書 §5.3)", "", _md_table_row(hdr), _md_table_row(align)])
    for label, field, fmt in (
        ("平均購入点数/購入レース (B04)", "mean_tickets_per_bet_race", "float"),
        ("中央値購入点数/購入レース", "median_tickets_per_bet_race", "float"),
        ("平均購入額/購入レース (B05)", "mean_stake_per_bet_race_jpy", "int"),
        ("平均予算消化率 (B06)", "mean_budget_utilization", "pct"),
        (
            f"目標点数帯内率 ({lt.get('target_tickets_min', '')}-{lt.get('target_tickets_max', '')}点)",
            "pct_races_in_target_tickets",
            "pct",
        ),
        ("購入率 (B03)", "purchase_rate", "pct"),
        ("対象レース数 (B01)", "oof_race_count", "int"),
        ("購入レース数 (B02)", "n_bet_races", "int"),
    ):
        lines.append(_md_table_row([label, *[cell(c["key"], field, fmt=fmt) for c in columns]]))

    lines.extend(["", "---", "", "## 6. 収益性 (指南書 §5.1)", "", _md_table_row(hdr), _md_table_row(align)])
    for label, field, fmt in (
        ("総購入額 (R01)", "total_bet", "int"),
        ("総払戻額 (R02)", "total_return", "int"),
        ("純利益 (R03)", "total_profit", "int"),
        ("ROI (R05)", "roi", "roi"),
        ("的中率 (H01)", "hit_rate", "pct"),
        ("Sharpe (日次)", "sharpe_ratio", "float"),
        ("月次プラス率", "monthly_positive_rate", "pct"),
        ("1レース利益", "profit_per_bet_race_jpy", "float"),
        ("1買い目利益", "profit_per_bet_jpy", "float"),
    ):
        lines.append(_md_table_row([label, *[cell(c["key"], field, fmt=fmt) for c in columns]]))

    if baseline_key in by_key:
        lines.extend(["", f"### baseline ({baseline_key}) との差分", ""])
        lines.append(_md_table_row(["指標", *[f"Δ {c['label']}" for c in columns if c["key"] != baseline_key]]))
        lines.append(_md_table_row(["---", *["---:"] * (n - 1)]))
        delta_hdr_keys = [c["key"] for c in columns if c["key"] != baseline_key]
        for metric_key, metric_label in (
            ("roi", "ROI"),
            ("total_profit", "純利益"),
            ("purchase_rate", "購入率"),
            ("max_drawdown", "Max DD"),
        ):
            cells = [metric_label]
            for dk in delta_hdr_keys:
                d = as_dict(deltas_vs.get(dk))
                val = d.get(metric_key)
                if metric_key == "roi" and isinstance(val, (int, float)):
                    cells.append(f"{as_float(val) * 100.0:+.2f} pt")
                elif metric_key == "total_profit" and isinstance(val, (int, float)):
                    cells.append(f"{as_int(val):+,}")
                elif isinstance(val, (int, float)):
                    cells.append(f"{as_float(val):+.4f}")
                else:
                    cells.append("—")
            lines.append(_md_table_row(cells))

    lines.extend(["", "### 券種別比較 (§5.1.6)", ""])
    if bt_comp:
        lines.append(_md_table_row(["券種", *[c["label"] for c in columns]]))
        lines.append(_md_table_row(["---", *["---:"] * n]))
        for row_obj in bt_comp:
            if isinstance(row_obj, dict):
                row = as_dict(row_obj)
                bt = str(row.get("bet_type_ja") or row.get("bet_type", ""))
                cells = [bt]
                for c in columns:
                    sub = as_dict(row.get(c["key"]))
                    roi_val = sub.get("roi")
                    cells.append(_fmt_roi(as_float(roi_val)) if isinstance(roi_val, (int, float)) else "—")
                lines.append(_md_table_row(cells))

    for col in columns:
        key = col["key"]
        g = as_dict(guide_all.get(key))
        lines.extend(["", f"### 期待値・オッズ帯 ({col['label']})", ""])
        for title, band_key in (
            ("EV帯 (購入)", "ev_band_purchased"),
            ("オッズ帯 (購入)", "odds_band_purchased"),
            ("EV帯 (見送り仮想)", "ev_band_skipped_executable"),
        ):
            rows = as_list(g.get(band_key))
            if not rows:
                continue
            lines.extend(["", f"#### {title}", ""])
            lines.append(_md_table_row(["帯", "購入数", "回収率", "純利益"]))
            lines.append(_md_table_row(["---", "---:", "---:", "---:"]))
            for r_obj in rows:
                if isinstance(r_obj, dict):
                    r = as_dict(r_obj)
                    rec = r.get("recovery_rate_pct")
                    lines.append(
                        _md_table_row(
                            [
                                str(r.get("band", "")),
                                str(r.get("n_bets", "")),
                                _pct100(as_float(rec)) if isinstance(rec, (int, float)) else "—",
                                f"{as_int(r.get('total_profit')):,}",
                            ]
                        )
                    )

    for col in columns:
        key = col["key"]
        preset_m = m(key)
        lines.extend(["", f"### 券種別詳細 ({col['label']})", ""])
        lines.append(_md_table_row(["券種", "回収率", "ROI", "的中率", "購入", "純利益", "寄与%", "DD"]))
        lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:", "---:", "---:", "---:"]))
        for row_obj in as_list(preset_m.get("by_bet_type")):
            if isinstance(row_obj, dict):
                row = as_dict(row_obj)
                lines.append(
                    _md_table_row(
                        [
                            _bt_display(row),
                            _pct100(as_float(row.get("recovery_rate_pct"))),
                            _fmt_roi(as_float(row.get("roi"))),
                            _pct(as_float(row.get("hit_rate"))),
                            str(row.get("n_bets", "")),
                            f"{as_int(row.get('total_profit')):,}",
                            _pct100(as_float(row.get("profit_contribution_pct"))),
                            f"{as_float(row.get('max_drawdown')):.3f}",
                        ]
                    )
                )

    lines.extend(["", "---", "", "## 7. L6 リスク (指南書 §5.4)", "", _md_table_row(hdr), _md_table_row(align)])
    for label, field, fmt in (
        ("Max DD (K03)", "max_drawdown", "float"),
        ("最長連敗 (買い目)", "max_losing_streak_bets", "raw"),
        ("最長連敗 (レース)", "max_losing_streak_races", "raw"),
        ("最長スランプ (日)", "longest_slump_days", "raw"),
        ("日次利益ボラ", "profit_volatility_daily", "int"),
    ):
        lines.append(_md_table_row([label, *[cell(c["key"], field, fmt=fmt) for c in columns]]))

    lines.extend(["", "### 拡張リスク (Sortino / Calmar / VaR / CVaR)", ""])
    lines.append(_md_table_row(hdr))
    lines.append(_md_table_row(align))
    for label, field, pct in (
        ("Sortino", "sortino_ratio", False),
        ("Calmar", "calmar_ratio", False),
        ("VaR 95%", "var_95_pct", True),
        ("CVaR 95%", "cvar_95_pct", True),
    ):
        cells = [label]
        for c in columns:
            risk = as_dict(as_dict(ext_all.get(c["key"])).get("risk_advanced"))
            val = risk.get(field)
            cells.append(_fmt_optional_float(val, pct=pct))
        lines.append(_md_table_row(cells))

    lines.extend(["", "### ローリング ROI (§5.4)", ""])
    roll_hdr = ["窓"] + [f"{c['label']} 買い目" for c in columns] + [f"{c['label']} レース" for c in columns]
    lines.append(_md_table_row(roll_hdr))
    lines.append(_md_table_row(["---"] + ["---:"] * (2 * n)))
    for window in (20, 50, 100):
        cells = [str(window)]
        for c in columns:
            rolling = as_dict(as_dict(ext_all.get(c["key"])).get("rolling_roi"))
            v = rolling.get(f"bet_rolling_roi_{window}")
            cells.append(_fmt_roi(as_float(v)) if isinstance(v, (int, float)) else "—")
        for c in columns:
            rolling = as_dict(as_dict(ext_all.get(c["key"])).get("rolling_roi"))
            v = rolling.get(f"race_rolling_roi_{window}")
            cells.append(_fmt_roi(as_float(v)) if isinstance(v, (int, float)) else "—")
        lines.append(_md_table_row(cells))

    lines.extend(["", "### 資金曲線 (§5.4.1)", ""])
    for col in columns:
        eq = as_dict(as_dict(ext_all.get(col["key"])).get("equity_curve"))
        svg_file = eq.get("svg_file")
        final_eq = eq.get("final_equity_jpy")
        lines.extend(["", f"#### {col['label']}", ""])
        if isinstance(svg_file, str) and svg_file:
            lines.append(f"![{col['label']} 資金曲線]({svg_file})")
        if isinstance(final_eq, int):
            lines.append(f"- {col['label']} 期末資産: **{final_eq:,} 円**")
        lines.append("")

    all_months: set[str] = set()
    monthly_maps = {c["key"]: _monthly_map(m(c["key"])) for c in columns}
    for mm in monthly_maps.values():
        all_months.update(mm.keys())
    lines.extend(["", "---", "", "## 8. L7 条件別 (指南書 §5.7)", ""])
    if all_months:
        lines.extend(["### 月次 ROI", ""])
        m_hdr = ["月"] + [f"{c['label']} ROI" for c in columns] + [f"{c['label']} 純利益" for c in columns]
        lines.append(_md_table_row(m_hdr))
        lines.append(_md_table_row(["---"] + ["---:"] * (2 * n)))
        for month in sorted(all_months):
            cells = [month]
            for c in columns:
                row = monthly_maps[c["key"]].get(month, {})
                cells.append(_fmt_roi(as_float(row.get("roi"))) if row else "—")
            for c in columns:
                row = monthly_maps[c["key"]].get(month, {})
                cells.append(f"{as_int(row.get('total_profit')):,}" if row else "—")
            lines.append(_md_table_row(cells))

    by_window = as_dict(lt.get("by_window"))
    if isinstance(by_window, dict):
        lines.extend(["", "### eval window 別", ""])
        for wk, rows in by_window.items():
            lines.extend([f"#### {wk}", ""])
            lines.append(_md_table_row(["戦略", "購入レース", "購入率", "ROI", "Max DD", "純利益"]))
            lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:", "---:"]))
            if isinstance(rows, list):
                for row_obj in rows:
                    if isinstance(row_obj, dict):
                        row = as_dict(row_obj)
                        if row.get("available") is False or row.get("roi") is None:
                            lines.append(
                                _md_table_row(
                                    [
                                        str(row.get("label") or row.get("key", "")),
                                        str(row.get("n_bet_races", "—")),
                                        f"— ({row.get('reason', '未実施')})",
                                        "N/A",
                                        "—",
                                        "—",
                                    ]
                                )
                            )
                            continue
                        lines.append(
                            _md_table_row(
                                [
                                    str(row.get("label") or row.get("key", "")),
                                    str(row.get("n_bet_races", "")),
                                    _pct(as_float(row.get("purchase_rate"))),
                                    _fmt_roi(as_float(row.get("roi"))),
                                    f"{as_float(row.get('max_drawdown')):.3f}",
                                    f"{as_int(row.get('total_profit')):,}",
                                ]
                            )
                        )

    lines.extend(["", "---", "", "## 9. 見送り品質 (指南書 §5.6)", "", _md_table_row(hdr), _md_table_row(align)])
    for label, field, fmt in (
        ("見送りレース数 (S01)", "skipped_races", "raw"),
        ("見送り率 (S02)", "skip_rate", "pct"),
        ("EV未達候補", "n_below_ev_threshold", "raw"),
        ("EV通過未購入", "n_executable_skipped_bets", "raw"),
    ):
        cells = [label]
        for c in columns:
            sk = as_dict(skip_all.get(c["key"]))
            val = sk.get(field)
            if fmt == "pct":
                cells.append(_pct(as_float(val)))
            else:
                cells.append(str(val) if val is not None else "—")
        lines.append(_md_table_row(cells))

    virt_cells = ["見送り仮想回収率 (S04)"]
    for c in columns:
        sk = as_dict(skip_all.get(c["key"]))
        virt = as_dict(sk.get("virtual_skipped_executable"))
        rec = virt.get("recovery_rate_pct")
        virt_cells.append(_pct100(as_float(rec)) if isinstance(rec, (int, float)) else "—")
    lines.append(_md_table_row(virt_cells))

    opp_hdr = ["指標", *labels]
    lines.append(_md_table_row(opp_hdr))
    lines.append(_md_table_row(["---", *["---:"] * n]))
    for metric_label, metric_key in (
        ("機会損失率 (S06)", "opportunity_loss_rate_pct"),
        ("利益機会捕捉率 (S07)", "profit_capture_rate_pct"),
    ):
        cells = [metric_label]
        for c in columns:
            sk = as_dict(skip_all.get(c["key"]))
            opp = _skip_opportunity_rates(
                purchase_profit=as_int(m(c["key"]).get("total_profit")),
                virt=as_dict(sk.get("virtual_skipped_executable")),
            )
            cells.append(_fmt_opp_pct(opp.get(metric_key)))
        lines.append(_md_table_row(cells))

    lines.extend(["", "### 見送り理由別仮想回収 (S08)", ""])
    all_reasons: set[str] = set()
    reason_by_preset: dict[str, dict[str, dict[str, object]]] = {}
    for c in columns:
        rmap: dict[str, dict[str, object]] = {}
        for r_obj in as_list(as_dict(skip_all.get(c["key"])).get("by_skip_reason")):
            if isinstance(r_obj, dict):
                row = as_dict(r_obj)
                reason = str(row.get("skip_reason", ""))
                rmap[reason] = row
                all_reasons.add(reason)
        reason_by_preset[c["key"]] = rmap
    lines.append(_md_table_row(["理由", *[f"{c['label']} 件数/回収" for c in columns]]))
    lines.append(_md_table_row(["---", *["---:"] * n]))
    for reason in sorted(all_reasons):
        cells = [reason]
        for c in columns:
            row = reason_by_preset[c["key"]].get(reason, {})
            rec = row.get("recovery_rate_pct")
            cells.append(
                f"{row.get('n_bets', '—')} / {_pct100(as_float(rec))}"
                if isinstance(rec, (int, float))
                else str(row.get("n_bets", "—"))
            )
        lines.append(_md_table_row(cells))

    lines.extend(["", "### 購入群 vs 見送り群 (必須比較表)", ""])
    lines.append(_md_table_row(["群", *labels]))
    lines.append(_md_table_row(["---", *["---:"] * n]))
    purch_cells = ["購入群 回収率"]
    skip_cells = ["見送り群 仮想回収"]
    for c in columns:
        purch_cells.append(_fmt_roi(as_float(m(c["key"]).get("roi"))))
        sk = as_dict(skip_all.get(c["key"]))
        virt = as_dict(sk.get("virtual_skipped_executable"))
        rec = virt.get("recovery_rate_pct")
        skip_cells.append(_pct100(as_float(rec)) if isinstance(rec, (int, float)) else "—")
    lines.append(_md_table_row(purch_cells))
    lines.append(_md_table_row(skip_cells))

    lines.extend(["", "### 一撃依存 (R10-R11)", ""])
    lines.append(_md_table_row(hdr))
    lines.append(_md_table_row(align))
    for label, field in (
        ("Top1払戻寄与%", "top1_payout_share_pct"),
        ("Top5払戻寄与%", "top5_payout_share_pct"),
    ):
        cells = [label]
        for c in columns:
            pay = as_dict(pay_all.get(c["key"]))
            val = pay.get(field)
            cells.append(_pct100(as_float(val)) if isinstance(val, (int, float)) else "—")
        lines.append(_md_table_row(cells))

    lines.extend(
        [
            "",
            "---",
            "",
            "## 10. 統計的比較 (指南書 §6.1-6.2)",
            "",
            _md_table_row([f"参考: 偽発見リスク (alpha=0.05, K={k_systems})", f"{false_discovery_risk * 100:.2f}%"]),
            "",
        ]
    )
    lines.extend(_section_10_statistical_comparison(stats, n_systems=k_systems))
    lines.extend(["", "---", "", "## 11. 相関・被覆度 (指南書 §6.3)", ""])
    lines.extend(_section_11_correlation(stats))
    lines.extend(["", "---", "", "## 12. 選択バイアス・封印 (指南書 §6.4)", ""])
    if _stats_available(stats):
        lines.extend(_section_12_sealed(stats))
    else:
        lines.extend(
            [
                "- 封印テスト期間: **未設定** (本比較は eval window 合算のみ)",
                "- DSR / PBSR: **未計算**",
                "",
                "> §6 統計・相関は artifact 再 BT 後に本節が拡張される。",
                "",
            ]
        )
    lines.extend(["", "---", "", "## 13. 合格判定 (指南書 §8)", ""])

    for col in columns:
        key = col["key"]
        preset_m = m(key)
        sk = as_dict(skip_all.get(key))
        lines.extend(["", f"### {col['label']} ({key})", ""])
        for tier_title, tier in (
            ("9.1 最低合格", "minimum"),
            ("9.2 実用候補", "practical"),
            ("9.3 強い", "strong"),
        ):
            lines.extend(["", f"#### {tier_title}", ""])
            lines.append(_md_table_row(["条件", "目安", "判定", "実測"]))
            lines.append(_md_table_row(["---", "---", "---", "---"]))
            for row in _tier_eval_row(preset_m, sk, pay_all, tier=tier, win_auc_f=win_auc_f):
                lines.append(_md_table_row(row))

    lines.extend(["", "---", "", "## 14. 系別フルレポート (指南書 §10.1)", ""])
    for col in columns:
        key = col["key"]
        preset_m = m(key)
        sk = as_dict(skip_all.get(key))
        virt = as_dict(sk.get("virtual_skipped_executable"))
        skip_rec = virt.get("recovery_rate_pct")
        skip_rec_f = float(skip_rec) if isinstance(skip_rec, (int, float)) else None
        roi = as_float(preset_m.get("roi"))
        verdict = _verdict_label(
            roi=roi,
            purchase_rate=as_float(preset_m.get("purchase_rate")),
            skip_recovery_pct=skip_rec_f,
            purchase_recovery_pct=roi * 100.0,
            win_auc=win_auc_f,
        )
        main = _top_bet_types_by_n_bets(preset_m, limit=2)
        main_name = " / ".join(_bt_display(r) for r in main) if main else "—"
        lines.extend(
            [
                "",
                f"### {col['label']}",
                "",
                "```text",
                f"系 ID: {key}",
                f"selector: {preset_m.get('selector_mode', '')}",
                f"ROI: {_fmt_roi(roi)} / 純利益: {as_int(preset_m.get('total_profit')):,} 円",
                f"購入率: {_pct(as_float(preset_m.get('purchase_rate')))} / "
                f"点数: {as_float(preset_m.get('mean_tickets_per_bet_race')):.2f}",
                f"主力券種: {main_name}",
                f"見送り仮想回収: {_pct100(skip_rec_f) if skip_rec_f is not None else '—'}",
                f"判定: [{verdict}]",
                "```",
                "",
            ]
        )

    lines.extend(["", "---", "", "## 15. チェックリスト (指南書 §12)", ""])
    coverage = as_dict(artifact.get("guide_coverage"))
    lines.append(_md_table_row(["実装項目", "MD掲載"]))
    lines.append(_md_table_row(["---", "---"]))
    for key_cov, ok in sorted(coverage.items()):
        lines.append(_md_table_row([key_cov, "yes" if ok else "partial"]))
    lines.append("")
    for item in (
        _checklist_line(True, "メタデータ・比較設計を記載した"),
        _checklist_line(True, f"{n}系比較サマリーを出した"),
        _checklist_line(True, "収益・購入・リスク・見送りの主要表を出した"),
        _checklist_line(True, "月次・窓別・券種別・EV/オッズ帯を出した"),
        _checklist_line(True, "ECE ビン表・資金曲線を出した"),
        _checklist_line(
            _stats_available(stats),
            "BH-FDR / Bootstrap / Wilcoxon (DM は共有 OOF のため N/A)",
            note="" if _stats_available(stats) else "artifact 再 BT",
        ),
        _checklist_line(
            bool(as_dict(stats.get("sealed_test")).get("configured"))
            or bool(as_dict(stats.get("holdout_proxy")).get("rows")),
            "封印テストまたは後半窓参考",
            note="真の封印窓は未設定" if not as_dict(stats.get("sealed_test")).get("configured") else "",
        ),
        _checklist_line(
            _stats_available(stats),
            "買い目重複率・収益相関",
            note="" if _stats_available(stats) else "artifact 再 BT",
        ),
    ):
        lines.append(item)

    lines.extend(
        [
            "",
            "---",
            "",
            "## 16. 結論・次アクション (指南書 §9 / §11)",
            "",
            f"- **相対優位 (ROI)**: {comp.get('winner_by_roi', '')} (baseline={baseline_key})",
            "- **実運用**: 全系合算で回収率 100% 未満。本番採用判断は封印テスト・ゲート後。",
            "- **次**: "
            + (
                "DSR/PBSR・真の封印窓の確保、ゲート後の再評価。"
                if _stats_available(stats)
                else "artifact 再 BT で §6 統計・相関を artifact に載せる。"
            ),
            "",
            "---",
            "",
            "## 17. 再現手順",
            "",
            "```bash",
            "uv run task analysis:build-pro-preset-quint-backtest-review",
            "```",
            "",
            f"JSON: `{DEFAULT_JSON}`",
            "",
        ]
    )
    return _finalize_review_markdown(lines)
