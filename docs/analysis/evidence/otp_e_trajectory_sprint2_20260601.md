# OTP-E Sprint 2: w19-w21 軌道特徴 IC プローブ (2026-06-01)

> **正本は [`otp_e_trajectory_sprint2_ic_w19_w21_20260601.md`](otp_e_trajectory_sprint2_ic_w19_w21_20260601.md)** である。本ファイルは週カレンダー補足と初期プローブ（τ=30 固定）の記録を残す。

**前提**: [`otp_e_trajectory_sprint1_20260601.md`](otp_e_trajectory_sprint1_20260601.md) · 週次カレンダー `src/vanguard/analysis/otp_e_week_calendar.py`

## サンプル週 w19-w21 の日付範囲

プロジェクトの週次ラベルは **ISO 週 (月曜始まり)** である。`mvp_weekly/{week}.json` の `traceability.target_week` と一致する。

| 週ラベル    | week_start          | week_end            | 備考                     |
| ----------- | ------------------- | ------------------- | ------------------------ |
| **2026w19** | **2026-05-04** (月) | **2026-05-10** (日) | P0 `test_end=2026-05-10` |
| **2026w20** | **2026-05-11** (月) | **2026-05-17** (日) | P0 `test_end=2026-05-17` |
| **2026w21** | **2026-05-18** (月) | **2026-05-24** (日) | P0 `test_end=2026-05-24` |

**3 週結合 (Sprint 2 既定)**: **2026-05-04 〜 2026-05-24** (inclusive)

**注意**:

- カレンダー上の 7 日間と、**実際にレースがある日**は一致しない (例: w19 の予測行は主に 2026-05-09〜05-10 の 2 開催日)。
- バックテストの **累積 `test_end`** は各週の `week_end` と揃えているが、ウォークフォワードの学習窓はそれ以前を含む。

## 実行（正本）

```bash
uv run task analysis:otp-e-trajectory-ic-w19-w21
```

機械可読出力: `artifacts/monitoring/otp_e/trajectory_sprint2_ic_w19_w21.json`

## 初期プローブ（τ=30 固定・参考）

`late_drift` / `popularity_shift` カバレッジ 0% だったが、**正本 Sprint 2** では行単位 `applied_minutes_before` と **R-τ-E1 フォールバック**により `late_drift` 100%・IC **+0.075** まで改善済み。

## Sprint 3（完了）

→ [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](otp_e_trajectory_sprint3_w19_w21_20260601.md)
