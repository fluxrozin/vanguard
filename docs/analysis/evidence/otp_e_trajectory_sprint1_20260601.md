# OTP-E Sprint 1: 軌道特徴コア (2026-06-01)

**正本**: [`odds-time-pipeline-design.md`](../../spec/odds-time-pipeline-design.md) 段階 4 (E) · [`execution-backlog.md`](../../guide/execution-backlog.md) OTP-E

**前提**: 別ホスト NAS 同期完了。段階 0–3 (C/D2/D3) は本番主系。E は **研究レーン**（本番 Stage1 / Meta 非接触）。

## スコープ (Sprint 1)

| 項目                          | 状態                                                                    |
| ----------------------------- | ----------------------------------------------------------------------- |
| リーク防止 (τ 截止) コア      | **実装済** — `src/vanguard/analysis/odds_trajectory_features.py`        |
| `odds_win_history` 時系列 SQL | **実装済** — `fetch_race_pre_race_win_odds_history_series`              |
| 単体テスト                    | **実装済** — `tests/unit/analysis/test_odds_trajectory_features.py`     |
| オフラインプローブ CLI        | **実装済** — `uv run task analysis:otp-e-trajectory-probe -- <race_id>` |
| Stage1 ablation / 本番配線    | **未着手** (Sprint 2+)                                                  |

## 特徴列 (設計 §5.3 準拠)

| 列                  | 意味                                          |
| ------------------- | --------------------------------------------- |
| `odds_at_tau_now`   | 実行 τ に最も近い観測オッズ                   |
| `drift_60_30`       | 60 分前 → 30 分前アンカー間の相対変動         |
| `late_drift`        | 発走 30 分以内ウィンドウの先頭→末尾変動       |
| `popularity_shift`  | 60 分前人気 − τ 近傍人気 (系列がある場合のみ) |
| `otp_e_n_snapshots` | τ 截止後の有効観測数                          |

**τ 截止**: `minutes_before_start >= tau_minutes` の告知のみ使用（それより発走に近い観測は未来リークとして除外）。

## 実行例

```bash
uv run task analysis:otp-e-trajectory-probe -- 202605010101 --tau-minutes 30
uv run task analysis:otp-e-trajectory-probe -- 202605010101 --tau-minutes 20 --output-json artifacts/monitoring/otp_e_probe_sample.json
```

DB 未接続・履歴 0 行の場合は exit 1。カバレッジ (非 NaN 率) は structlog に出力する。

## Sprint 2 (完了)

証跡: [`otp_e_trajectory_sprint2_20260601.md`](otp_e_trajectory_sprint2_20260601.md) · `analysis:otp-e-trajectory-sprint2-ic` · JSON `artifacts/monitoring/otp_e/trajectory_sprint2_ic_w19_w21.json`

## Sprint 3 候補

1. `--tau-minutes 20` で `late_drift` カバレッジ再評価
2. Stage1 オフライン ablation (1 列ずつ) — 採用は別 ADR
3. `runtime-profile-replay` との τ ストラット突合

## 関連

- 研究スクリプト参考: `scripts/strategy2_microstructure_m1.py` (`compute_time_features`)
- D3 証跡: [`otp_d3_tau_phase_d_20260601.md`](otp_d3_tau_phase_d_20260601.md)
