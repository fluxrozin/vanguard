"""Phase T T5-v1 失敗診断の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.phase_t_t5_dual_metric import attach_residual_labels
from vanguard.analysis.phase_t_t5_v1_failure_diagnostic import run_v1_failure_diagnostic


def _mini_oof() -> pd.DataFrame:
    rows = []
    for race in range(3):
        for horse in range(1, 4):
            odds = float(horse * 2)
            rows.append(
                {
                    "race_id": f"r{race}",
                    "horse_number": horse,
                    "race_date": "2023-08-01",
                    "odds": odds,
                    "popularity": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "post_final_position": horse,
                    "win_payout": 300.0 if horse == 1 else 0.0,
                    "place_payout": 100.0,
                    "pred_r_hat": -0.05,
                    "pred_proba": 0.1,
                }
            )
    return attach_residual_labels(pd.DataFrame(rows))


def test_run_v1_failure_diagnostic_impl_pass(tmp_path) -> None:
    """小さな OOF で residual 契約が PASS になること."""
    path = tmp_path / "oof.csv"
    _mini_oof().to_csv(path, index=False)
    artifact = run_v1_failure_diagnostic(oof_path=path)
    assert artifact["residual_contract"]["verdict"] == "PASS"
    assert "root_cause" in artifact
