"""COMP-P2 WP-3: 生存 ③ 間クラスタ · 別券種代表 0〜1 件選定."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from itertools import combinations
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.guide_comparison_statistics import bet_overlap_metrics
from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.stage1_comp_p2_def03_layer3_manifest import COMP_P2_LANE_ID
from vanguard.analysis.stage1_comp_p2_def03_survival_screen import DEFAULT_SURVIVAL_OUTPUT

logger = structlog.get_logger()

DEFAULT_ADOPTION_OUTPUT = Path("artifacts/monitoring/comp_p2/comp_p2_def03_adoption_proposal.json")
CLUSTER_DISTANCE_THRESHOLD = 0.35
REPRESENTATIVE_JACCARD_MAX = 0.40
MAX_DEFENSIVE_REPLACEMENTS = 1


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _jaccard(keys_a: set[str], keys_b: set[str]) -> float:
    overlap = bet_overlap_metrics(keys_a, keys_b)
    value = overlap.get("jaccard")
    return as_float(value) or 0.0


def cluster_survivors(
    survivors: list[dict[str, Any]],
    *,
    distance_threshold: float = CLUSTER_DISTANCE_THRESHOLD,
) -> dict[str, Any]:
    """完全連結風クラスタ — distance = 1 - jaccard <= threshold で union."""
    n = len(survivors)
    uf = _UnionFind(n)
    key_sets = [set(cast(list[str], row.get("ticket_keys", []))) for row in survivors]

    for i, j in combinations(range(n), 2):
        sim = _jaccard(key_sets[i], key_sets[j])
        if (1.0 - sim) <= distance_threshold:
            uf.union(i, j)

    clusters: dict[int, list[int]] = {}
    for idx in range(n):
        root = uf.find(idx)
        clusters.setdefault(root, []).append(idx)

    cluster_rows: list[dict[str, Any]] = []
    for members in clusters.values():
        rep_idx = max(members, key=lambda i: float(survivors[i].get("utility_pr_x_excess_roi", 0.0)))
        rep = survivors[rep_idx]
        cluster_rows.append(
            {
                "member_indices": members,
                "member_variant_ids": [survivors[i]["variant_id"] for i in members],
                "representative": {
                    "variant_id": rep["variant_id"],
                    "eval_mode": rep.get("eval_mode"),
                    "trial": rep.get("trial"),
                    "utility_pr_x_excess_roi": rep.get("utility_pr_x_excess_roi"),
                    "metrics": rep.get("metrics"),
                    "params": rep.get("params"),
                },
            }
        )

    cluster_rows.sort(
        key=lambda row: float(row["representative"].get("utility_pr_x_excess_roi", 0.0)),
        reverse=True,
    )
    return {
        "distance_threshold": distance_threshold,
        "n_clusters": len(cluster_rows),
        "clusters": cluster_rows,
    }


def select_defensive_representative(
    cluster_payload: dict[str, Any],
    survivors: list[dict[str, Any]],
    *,
    max_replacements: int = MAX_DEFENSIVE_REPLACEMENTS,
    jaccard_max: float = REPRESENTATIVE_JACCARD_MAX,
) -> dict[str, Any]:
    """クラスタ代表から別券種枠後継を最大 1 件貪欲選択する."""
    clusters = cast(list[dict[str, Any]], cluster_payload.get("clusters", []))
    survivor_by_variant = {str(row["variant_id"]): row for row in survivors}
    selected: list[dict[str, Any]] = []
    selected_keys: list[set[str]] = []

    for cluster in clusters:
        rep = cast(dict[str, Any], cluster["representative"])
        variant_id = str(rep["variant_id"])
        survivor = survivor_by_variant.get(variant_id)
        keys: set[str] = set(cast(list[str], survivor.get("ticket_keys", []))) if survivor else set()
        if selected:
            too_similar = any(_jaccard(keys, prior) > jaccard_max for prior in selected_keys if keys and prior)
            if too_similar:
                continue
        selected.append(cluster)
        selected_keys.append(keys)
        if len(selected) >= max_replacements:
            break

    n_adopt = len(selected)
    proposal = "defensive_replacement_none" if n_adopt == 0 else "defensive_replacement_one"

    return {
        "n_adopt": n_adopt,
        "proposal": proposal,
        "max_defensive_replacements": max_replacements,
        "representative_jaccard_max": jaccard_max,
        "selected_clusters": selected,
        "defensive_ui_slot": {
            "pro_race_tactic": "defensive",
            "ui_label": "別券種",
            "replacement_recommended": n_adopt >= 1,
        },
    }


def run_comp_p2_def03_adoption_proposal(
    *,
    survival_path: Path = DEFAULT_SURVIVAL_OUTPUT,
    output_path: Path = DEFAULT_ADOPTION_OUTPUT,
) -> dict[str, Any]:
    """WP-3: 生存 trial から別券種代表 0〜1 件提案 JSON を生成する."""
    if not survival_path.is_file():
        msg = f"生存スクリーン JSON が無い: {survival_path}"
        raise FileNotFoundError(msg)
    survival = cast(dict[str, Any], json.loads(survival_path.read_text(encoding="utf-8")))
    survivors = [row for row in cast(list[dict[str, Any]], survival.get("survivors", [])) if row.get("ticket_keys")]

    if not survivors:
        payload: dict[str, Any] = {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "method": "comp_p2_def03_adoption_proposal",
            "lane_id": COMP_P2_LANE_ID,
            "survival_path": str(survival_path),
            "n_survivors_with_tickets": 0,
            "clustering": {"n_clusters": 0, "clusters": []},
            "adoption_proposal": {
                "n_adopt": 0,
                "proposal": "defensive_replacement_none",
                "max_defensive_replacements": MAX_DEFENSIVE_REPLACEMENTS,
                "representative_jaccard_max": REPRESENTATIVE_JACCARD_MAX,
                "selected_clusters": [],
                "defensive_ui_slot": {
                    "pro_race_tactic": "defensive",
                    "ui_label": "別券種",
                    "replacement_recommended": False,
                },
            },
            "notes": "生存 trial 0 — 合議で別券種差替見送りを提案",
            "production_toml_auto_apply": False,
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
        logger.info("comp_p2_adoption_proposal_complete", path=str(output_path), n_adopt=0)
        return payload

    cluster_payload = cluster_survivors(survivors)
    adoption = select_defensive_representative(cluster_payload, survivors)

    payload = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "comp_p2_def03_adoption_proposal",
        "lane_id": COMP_P2_LANE_ID,
        "survival_path": str(survival_path),
        "n_survivors_with_tickets": len(survivors),
        "clustering": cluster_payload,
        "adoption_proposal": adoption,
        "production_toml_auto_apply": False,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "comp_p2_adoption_proposal_complete",
        path=str(output_path),
        n_adopt=adoption["n_adopt"],
        proposal=adoption["proposal"],
    )
    return payload
