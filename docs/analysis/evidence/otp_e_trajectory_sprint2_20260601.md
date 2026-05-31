# OTP-E Sprint 2: w19-w21 軌道特徴 IC プローブ (2026-06-01)

**正本**: [`otp_e_trajectory_sprint1_20260601.md`](otp_e_trajectory_sprint1_20260601.md) · 週次カレンダー `src/vanguard/analysis/otp_e_week_calendar.py`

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

## 実行

```bash
uv run task analysis:otp-e-trajectory-sprint2-ic
# 明示:
uv run task analysis:otp-e-trajectory-sprint2-ic -- --week-label 2026w19 --week-label 2026w20 --week-label 2026w21 --tau-minutes 30
```

機械可読出力: `artifacts/monitoring/otp_e/trajectory_sprint2_ic_w19_w21.json`

## 結果サマリ (τ=30, 2026-06-01 開発ホスト)

| 指標                                            | 値                                                                 |
| ----------------------------------------------- | ------------------------------------------------------------------ |
| 予測行数                                        | 3043                                                               |
| レース数 (unique)                               | 216                                                                |
| JOIN 率 (`odds_at_tau_now`)                     | 100%                                                               |
| Spearman IC vs `target_win` (`odds_at_tau_now`) | **-0.29** (オッズと勝率の既知相関)                                 |
| Spearman IC (`drift_60_30`)                     | -0.11                                                              |
| `late_drift` / `popularity_shift`               | カバレッジ 0% (τ=30 截止では直前 30 分ウィンドウに観測が 2 点未満) |

**解釈 (暫定)**:

- `odds_at_tau_now` の負 IC は特徴バグより **低オッズ=高勝率** の構造に近い。
- `late_drift` は **τ < 30** または履歴密度の改善が必要 (Sprint 3 候補)。
- Stage1 採用は **未判定** (単変量 IC のみ。ablation は Sprint 3)。

## Sprint 3 候補

1. `--tau-minutes 20` で `late_drift` カバレッジ再評価
2. Stage1 オフライン ablation (1 列)
3. `runtime-profile-replay` τ ストラットとの突合
