"""ticket_gates · FPA010 config の単体テスト."""

from __future__ import annotations

import tempfile
from pathlib import Path

from vanguard.analysis.phase_t_u4_focus_design_v31 import FOCUS_V0_SPECS
from vanguard.analysis.stage1_deploy_remediation import (
    FPA010_Q3_TICKET_GATES,
    DeployFocusRemediation,
    DeployRemediationConfig,
    load_deploy_remediation_config,
    save_deploy_remediation_config,
    ticket_gate_params_from_saved_dict,
    ticket_gate_params_to_dict,
)


def _sample_focus_spec():
    return FOCUS_V0_SPECS[0]


class TestDeployTicketGateParams:
    """ticket_gates JSON 往復."""

    def test_roundtrip(self) -> None:
        gates = FPA010_Q3_TICKET_GATES
        payload = ticket_gate_params_to_dict(gates)
        loaded = ticket_gate_params_from_saved_dict(payload)
        assert loaded == gates

    def test_save_in_focus_config(self) -> None:
        cfg = DeployRemediationConfig(
            focus=DeployFocusRemediation(
                focus_spec=_sample_focus_spec(),
                gamble_min_eri_extra=0.1,
                ticket_gates=FPA010_Q3_TICKET_GATES,
            ),
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "cfg.json"
            save_deploy_remediation_config(path, cfg)
            loaded = load_deploy_remediation_config(path)
        assert loaded.focus is not None
        assert loaded.focus.ticket_gates == FPA010_Q3_TICKET_GATES
