# OTP-E Sprint 1: 軌道特徴コア (2026-06-01)

**正本**: [`odds-time-pipeline-design.md`](../../spec/odds-time-pipeline-design.md) §7.2 · [`execution-backlog.md`](../../guide/execution-backlog.md) OTP-E · 実装履歴 [`results-history.md`](../../history/results-history.md) §6.25

**前提**: 別ホスト NAS 同期完了。段階 0–3 (C/D2/D3) は本番主系。E は **研究レーン**（本番 Stage1 / Meta 非接触）。

## スコープ (Sprint 1)

| 項目                          | 状態                                                                    |
| ----------------------------- | ----------------------------------------------------------------------- |
| リーク防止 (τ 截止) コア      | **実装済** — `src/vanguard/analysis/odds_trajectory_features.py`        |
| `odds_win_history` 時系列 SQL | **実装済** — `fetch_race_pre_race_win_odds_history_series`              |
| 単体テスト                    | **実装済** — `tests/unit/analysis/test_odds_trajectory_features.py`     |
| オフラインプローブ CLI        | **実装済** — `uv run task analysis:otp-e-trajectory-probe -- <race_id>` |
| Stage1 ablation / 本番配線    | **見送り**（Sprint 3 で No-Go 確定）                                    |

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

## Sprint 2（完了）

→ [`otp_e_trajectory_sprint2_ic_w19_w21_20260601.md`](otp_e_trajectory_sprint2_ic_w19_w21_20260601.md)（週 w19–21・サンプル `202605240511`）

## Sprint 3（完了）

→ [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](otp_e_trajectory_sprint3_w19_w21_20260601.md) · `analysis:otp-e-trajectory-sprint3`  
**判定**: プロキシ ablation ゲート未達 · **本番配線 No-Go**

## 関連

- 研究スクリプト参考: `scripts/strategy2_microstructure_m1.py` (`compute_time_features`)
- D3 証跡: [`otp_d3_tau_phase_d_20260601.md`](otp_d3_tau_phase_d_20260601.md)
