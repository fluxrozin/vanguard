"""stage1_deploy_model_diagnostics の単体テスト."""

from __future__ import annotations

from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.stage1_deploy_calibration_diagnostics import load_deploy_rescore_frame
from vanguard.analysis.stage1_deploy_model_diagnostics import run_deploy_model_diagnostics


def _sample_csv(tmp_path):  # type: ignore[no-untyped-def]
    import pandas as pd

    rows: list[dict[str, object]] = []
    for day, date in enumerate(["2025-03-15", "2025-09-15", "2026-03-15"]):
        for i in range(80):
            target = 1 if i == 0 else 0
            raw = 0.6 if target else 0.08 + 0.01 * (i % 10)
            rows.append(
                {
                    "race_id": f"2025{day:02d}010101",
                    "horse_number": i + 1,
                    "race_date": date,
                    "fold_id": day,
                    DEPLOY_PROBA_COLUMN: raw,
                    "target_win": target,
                    "odds": 5.0 + i,
                    "win_payout": 500 if target else 0,
                }
            )
    path = tmp_path / "sample.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


class TestDeployModelDiagnostics:
    """L3 モデル診断."""

    def test_run_writes_json(self, tmp_path) -> None:
        """JSON 成果物が生成されること."""
        csv_path = _sample_csv(tmp_path)
        out_root = tmp_path / "out"
        result = run_deploy_model_diagnostics(
            input_path=csv_path,
            output_root=out_root,
            comparison_start="2025-01-01",
            comparison_end="2026-06-07",
        )
        assert result["score_col"] == DEPLOY_PROBA_COLUMN
        assert "conclusions" in result
        assert (out_root / "stage1_deploy_l3_period_diagnostics.json").is_file()

    def test_load_frame(self, tmp_path) -> None:
        """サンプル CSV を読み込めること."""
        csv_path = _sample_csv(tmp_path)
        frame = load_deploy_rescore_frame(csv_path)
        assert DEPLOY_PROBA_COLUMN in frame.columns
