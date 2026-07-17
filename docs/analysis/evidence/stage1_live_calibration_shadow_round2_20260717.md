# CAL-LIVE-1 shadow_dual — round 2 観測 — 2026-07-17

## 要点

- **観測窓**: 2026-07-11 · 2026-07-12（36 レース × 2 日 = **72**）
- **環境**: `VANGUARD_STAGE1_CALIBRATION_LAYER=shadow_dual`（開発ホスト `.env` 正規化 · `app:verify-cal-live-1-shadow-dual --require-shadow-dual` **PASS**）
- **判定**: **CONTINUE_SHADOW_OBSERVATION** — 本番 `eval_lomo_platt` 採用は **保留**（Q-CAL-LIVE-2 維持）
- **本番 TOML**: **変更なし**

---

## 1. サマリ（round 2）

| 指標           | WF 既定 |  eval_lomo shadow |    差分 |
| -------------- | ------: | ----------------: | ------: |
| gap P50        |   0.022 |             0.049 |  +0.027 |
| gap=0 率       |   16.7% |                0% | −16.7pp |
| gap 改善レース |       — | **66/72** (91.7%) |       — |

- JSON: `artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260717_round2.json`
- manifest: `artifacts/monitoring/cal_live_1/cal_live_1_shadow_pilot_manifest.json`（`observation_round=2`）

---

## 2. ホスト作業

| 項目              | 状態                                                                |
| ----------------- | ------------------------------------------------------------------- |
| 開発ホスト `.env` | `shadow_dual` を 1 行に正規化 · 検証 PASS                           |
| Docker API        | **未起動**（本ホスト）— NAS 本番は運用者が `docker compose restart` |
| eval_lomo 成果物  | `artifacts/models/stage1_calibrator_eval_lomo_platt.joblib` 配置済  |

---

## 3. 次アクション

1. NAS 本番ホストで同 env を確認し API 再起動（未実施なら手動）
2. 次開催週で round 3 観測、または eval_lomo 本番採用の再合議
3. AUD-26 週次メモへ NO_BET / shadow リンクを継続

---

## 4. 参照

- round 1: `artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260709.json`
- 合議: [`stage1_live_calibration_council_minutes_20260709.md`](./stage1_live_calibration_council_minutes_20260709.md)
