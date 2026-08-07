# CAL-LIVE-1 shadow_dual — round 3 / 4 観測 — 2026-07-29

## 要点

- **観測窓**: round 3 = 2026-07-18 · 2026-07-19（**72** レース）· round 4 = 2026-07-25 · 2026-07-26（**72** レース）
- **環境**: `VANGUARD_STAGE1_CALIBRATION_LAYER=shadow_dual`（`app:verify-cal-live-1-shadow-dual --require-shadow-dual` **PASS**）
- **判定**: **CONTINUE_SHADOW_OBSERVATION** — 本番 `eval_lomo_platt` 採用は **保留**（Q-CAL-LIVE-2 維持）
- **本番 TOML**: **変更なし**

---

## 1. サマリ

| 指標               | round 3 (07-18/19) | round 4 (07-25/26) |
| ------------------ | -----------------: | -----------------: |
| n_races            |                 72 |                 72 |
| gap 改善レース     |      69/72 (95.8%) |      71/72 (98.6%) |
| WF gap P50         |              0.023 |              0.035 |
| eval_lomo gap P50  |              0.053 |              0.077 |
| WF gap=0 率        |              19.4% |              11.1% |
| eval_lomo gap=0 率 |                 0% |                 0% |

- JSON round 3: `artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260729_round3.json`
- JSON round 4: `artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260729_round4.json`
- manifest: `artifacts/monitoring/cal_live_1/cal_live_1_shadow_pilot_manifest.json`（`observation_round=4`）

---

## 2. ホスト作業

| 項目              | 状態                                                               |
| ----------------- | ------------------------------------------------------------------ |
| 開発ホスト `.env` | `shadow_dual` · 検証 PASS                                          |
| eval_lomo 成果物  | `artifacts/models/stage1_calibrator_eval_lomo_platt.joblib` 配置済 |
| 本番 TOML         | **未変更**                                                         |

---

## 3. 次アクション

1. 次開催週で round 5 観測、または eval_lomo 本番採用の再合議
2. AUD-26 週次メモへ NO_BET / shadow リンクを継続
3. 本番 `eval_lomo_platt` への切替は **合議可決まで禁止**

---

## 4. 参照

- round 1: `artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260709.json`
- round 2: [`stage1_live_calibration_shadow_round2_20260717.md`](./stage1_live_calibration_shadow_round2_20260717.md)
- 合議: [`stage1_live_calibration_council_minutes_20260709.md`](./stage1_live_calibration_council_minutes_20260709.md)
