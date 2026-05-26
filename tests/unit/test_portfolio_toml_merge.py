"""予算 TOML 正本のマージ."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.portfolio_toml import merge_toml_experiment_with_budget, runtime_override_delta_from_effective


def test_runtime_override_delta_persists_only_diff_from_budget_base() -> None:
    """runtime override は予算正本との差分キーのみ永続化する。"""
    budget_base = {
        "max_bet_per_race": 5000,
        "max_bet_per_day": 180_000,
        "kelly_bankroll": 100_000,
        "staking_mode": "fractional_kelly",
    }
    effective = {
        **budget_base,
        "max_bet_per_race": 6000,
        "temporary_bet_size_scale": 0.5,
    }
    delta = runtime_override_delta_from_effective(effective, budget_base=budget_base)
    assert delta == {"max_bet_per_race": 6000, "temporary_bet_size_scale": 0.5}


def test_runtime_override_delta_empty_when_effective_matches_budget_base() -> None:
    """有効予算が正本と一致するとき override 差分は空である。"""
    budget_base = {"max_bet_per_race": 5000, "max_bet_per_day": 180_000}
    delta = runtime_override_delta_from_effective(budget_base, budget_base=budget_base)
    assert delta == {}


def test_scale_budget_profile_cap_scales_with_pro_max_bet() -> None:
    """正本 cap が PRO 有効 max_bet 変更に追随してスケールされること。"""
    from vanguard.analysis.portfolio_toml import scale_budget_profile_cap

    assert (
        scale_budget_profile_cap(
            cap=1875,
            base_total=5000,
            effective_total=8000,
        )
        == 3000
    )
    assert (
        scale_budget_profile_cap(
            cap=1875,
            base_total=5000,
            effective_total=5000,
        )
        == 1875
    )


def test_merge_skips_experiment_keys_that_are_in_profile_set() -> None:
    """実験 TOML に BUDGET 専用キーが重複しても、マージは正本側の値に置き換える (実験値は捨てる)。"""
    b = {
        "max_bet_per_race": 5000,
        "max_bet_per_day": 180_000,
        "max_tickets_per_race_per_type": 5,
        "fixed_bet_amount": 1500,
        "staking_mode": "fixed",
        "kelly_fraction": 0.25,
        "kelly_bankroll": 1,
        "kelly_max_bet_per_ticket": 5000,
        "grade_special": {
            "enabled": False,
            "target_grade_cds": ["A"],
            "relaxable_no_bet_reasons": [],
            "bet_amount_multiplier": 1.0,
            "max_bet_per_ticket_grade": 0,
            "max_bet_per_race_grade": 0,
            "max_bet_per_day_grade": 0,
            "grade_budget_ratio_per_day": 0.0,
        },
    }
    e: dict = {
        "w_win": 0.5,
        "w_show": 0.5,
        "kelly_max_bet_per_ticket": 999,
        "max_bet_per_race": 1,
    }
    out = merge_toml_experiment_with_budget(b, e)
    assert out["kelly_max_bet_per_ticket"] == 5000
    assert out["max_bet_per_race"] == 5000
    assert out["w_win"] == 0.5


def test_load_params_merges_repo_budget_profile() -> None:
    """同梱の best 実験 TOML が予算正本の max_bet を取り込むこと (マージ有効)。"""
    bpath = Path("configs/portfolio/budget_profile_5000_180000.toml")
    tpath = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    if not bpath.is_file() or not tpath.is_file():
        pytest.skip("予算正本 or best toml なし")
    from vanguard.analysis.portfolio_simulator import load_params_from_toml

    p = load_params_from_toml(tpath, use_default_budget_profile=True)
    assert p.max_bet_per_race == 5000
    assert p.max_bet_per_day == 180_000
    assert p.grade_special.max_bet_per_race_grade == 1875


def test_load_params_applies_runtime_override(tmp_path: Path) -> None:
    """runtime override の max_bet_per_race が load_params_from_toml 経由で反映されること。"""
    budget_path = tmp_path / "budget.toml"
    budget_path.write_text(
        "max_bet_per_race = 5000\nmax_bet_per_day = 180000\n",
        encoding="utf-8",
    )
    experiment_path = tmp_path / "experiment.toml"
    experiment_path.write_text("w_win = 0.5\nw_show = 0.5\n", encoding="utf-8")
    override_path = tmp_path / "active_overrides.toml"
    override_path.write_text("max_bet_per_race = 3000\n", encoding="utf-8")

    from vanguard.analysis.portfolio_simulator import load_params_from_toml

    params = load_params_from_toml(
        experiment_path,
        budget_profile_path=budget_path,
        runtime_override_path=override_path,
    )
    assert params.max_bet_per_race == 3000
    assert params.max_bet_per_day == 180_000
    assert params.w_win == 0.5


def test_prediction_service_loads_runtime_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """_load_portfolio_params が runtime override をマージすること。"""
    budget_path = tmp_path / "budget.toml"
    budget_path.write_text(
        "max_bet_per_race = 5000\nmax_bet_per_day = 180000\n",
        encoding="utf-8",
    )
    experiment_path = tmp_path / "best.toml"
    experiment_path.write_text("w_win = 0.5\nw_show = 0.5\n", encoding="utf-8")
    override_path = tmp_path / "active_overrides.toml"
    override_path.write_text("max_bet_per_race = 2500\n", encoding="utf-8")

    monkeypatch.setenv("VANGUARD_PORTFOLIO_CONFIG_PATH", str(experiment_path))
    monkeypatch.setattr(
        "vanguard.analysis.portfolio_toml.budget_profile_toml_path",
        lambda: budget_path,
    )

    from vanguard.config import settings_api
    from vanguard.services import prediction_service

    monkeypatch.setattr(settings_api, "portfolio_runtime_override_path", override_path)

    prediction_service.invalidate_portfolio_params_cache()
    params = prediction_service._load_portfolio_params()
    assert params.max_bet_per_race == 2500


def test_prediction_service_cache_reloads_on_override_mtime_change(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """override 更新後、明示 invalidate なしでも mtime 監視で再読込されること。"""
    budget_path = tmp_path / "budget.toml"
    budget_path.write_text(
        "max_bet_per_race = 5000\nmax_bet_per_day = 180000\n",
        encoding="utf-8",
    )
    experiment_path = tmp_path / "best.toml"
    experiment_path.write_text("w_win = 0.5\nw_show = 0.5\n", encoding="utf-8")
    override_path = tmp_path / "active_overrides.toml"
    override_path.write_text("max_bet_per_race = 2500\n", encoding="utf-8")

    monkeypatch.setenv("VANGUARD_PORTFOLIO_CONFIG_PATH", str(experiment_path))
    monkeypatch.setattr(
        "vanguard.analysis.portfolio_toml.budget_profile_toml_path",
        lambda: budget_path,
    )

    from vanguard.config import settings_api
    from vanguard.services import prediction_service

    monkeypatch.setattr(settings_api, "portfolio_runtime_override_path", override_path)

    prediction_service.invalidate_portfolio_params_cache()
    assert prediction_service._load_portfolio_params().max_bet_per_race == 2500

    override_path.write_text("max_bet_per_race = 4200\n", encoding="utf-8")
    assert prediction_service._load_portfolio_params().max_bet_per_race == 4200


def test_load_params_applies_runtime_override_when_merge_branch_skipped(tmp_path: Path) -> None:
    """マージ分岐を通らない場合でも active_overrides が overlay で反映されること。"""
    budget_path = tmp_path / "budget.toml"
    budget_path.write_text(
        "max_bet_per_race = 5000\nmax_bet_per_day = 180000\n",
        encoding="utf-8",
    )
    # 実験 TOML を予算正本と同一パスに置き、従来は merge 分岐がスキップされる
    experiment_path = budget_path
    override_path = tmp_path / "active_overrides.toml"
    override_path.write_text("max_bet_per_race = 9100\n", encoding="utf-8")

    from vanguard.analysis.portfolio_simulator import load_params_from_toml

    params = load_params_from_toml(
        experiment_path,
        use_default_budget_profile=True,
        budget_profile_path=budget_path,
        runtime_override_path=override_path,
    )
    assert params.max_bet_per_race == 9100


def test_overlay_effective_budget_on_params_reads_docker_style_absolute_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """絶対パス (/app/var/...) の active_overrides が PortfolioParams に反映されること。"""
    override_dir = tmp_path / "var" / "portfolio_runtime"
    override_dir.mkdir(parents=True)
    override_path = override_dir / "active_overrides.toml"
    override_path.write_text("max_bet_per_race = 6400\n", encoding="utf-8")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "vanguard.config.settings_api.portfolio_runtime_override_path",
        override_path,
    )

    from vanguard.analysis.portfolio_simulator import PortfolioParams
    from vanguard.analysis.portfolio_toml import overlay_effective_budget_on_params

    params = overlay_effective_budget_on_params(PortfolioParams())
    assert params.max_bet_per_race == 6400


def test_load_params_without_budget_profile_falls_back_to_experiment_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Docker 想定: 予算正本・override が無いときは実験 TOML のみ読む (旧挙動)."""
    experiment_path = tmp_path / "best.toml"
    experiment_path.write_text("w_win = 0.5\nw_show = 0.5\n", encoding="utf-8")
    missing_budget = tmp_path / "missing_budget.toml"
    monkeypatch.setattr(
        "vanguard.analysis.portfolio_toml.budget_profile_toml_path",
        lambda: missing_budget,
    )

    from vanguard.analysis.portfolio_simulator import load_params_from_toml

    params = load_params_from_toml(experiment_path, use_default_budget_profile=True)
    assert params.w_win == 0.5
    assert params.max_bet_per_race == 2000


def test_load_params_budget_profile_path_overrides_to_800() -> None:
    """``budget_profile_path`` で旧 800/21000 円プロファイルを取り込めること。"""
    b800 = Path("configs/portfolio/budget_profile_800_21000.toml")
    tpath = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    if not b800.is_file() or not tpath.is_file():
        pytest.skip("予算プロファイル or best toml なし")
    from vanguard.analysis.portfolio_simulator import load_params_from_toml

    p = load_params_from_toml(tpath, budget_profile_path=b800)
    assert p.max_bet_per_race == 800
    assert p.max_bet_per_day == 21_000
    assert p.fixed_bet_amount == 240
