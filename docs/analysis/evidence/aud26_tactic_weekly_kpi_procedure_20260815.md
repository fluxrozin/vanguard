# AUD-26 戦術別週次 KPI 集計手順 — 2026-08-15

## 要点

- これまで「未整備」だった **戦術別 bet / ROI** の影集計を用意した。
- Operator UI の本線 3 択（標準 / 利益最大 / 別券種）を、同じ週次予測に重ねて監査する。
- 単体レース画面の完全再現ではない。本番 TOML には載せない。
- 初回結果（w30–w32）: 標準が合算回収がいちばん良い。利益最大・別券種は買い方も変わるが合算回収は下回る。

タスク: `uv run task ops:aud26-tactic-weekly-kpi`  
生 JSON（初回）: `artifacts/monitoring/aud26_tactic_weekly_kpi_20260815/aud26_tactic_weekly_kpi.json`  
生 JSON（直近 w31–w33）: `artifacts/monitoring/aud26_tactic_weekly_kpi_20260819/aud26_tactic_weekly_kpi.json`

---

## 1. 手順（運用チェックリスト）

| 順  | 作業          | コマンド / 確認                                                                   |
| --- | ------------- | --------------------------------------------------------------------------------- |
| 1   | 機械 smoke    | `uv run task app:smoke-tactic-preset-v3-staging`                                  |
| 2   | 戦術別 KPI 影 | `uv run task ops:aud26-tactic-weekly-kpi`                                         |
| 3   | 週次メモ更新  | `docs/analysis/evidence/tactic_preset_v3_operator_observation_YYYYMMDD_weekly.md` |
| 4   | 新週 DB       | `2026w34` は **未到達**（2026-08-19 時点）                                        |

任意の週:

```bash
uv run task ops:aud26-tactic-weekly-kpi -- --week-labels 2026w32
```

---

## 2. 初回結果（2026w30–w32 合算）

| 戦術                 | n_bets | 賭け金 |   回収 |   ROI |
| -------------------- | -----: | -----: | -----: | ----: |
| 標準                 |    168 | 106200 | 124517 | 1.172 |
| 利益最大             |    119 | 154700 | 119194 | 0.770 |
| 別券種               |    152 | 143900 | 107612 | 0.748 |
| 本番 primary（参照） |    168 | 106200 | 124517 | 1.172 |

読み: この窓では **標準＝本番 primary**。他 2 戦術は賭け金が増えても合算 ROI は落ちる。AUD-26 の正式 GO 根拠にはしない（影・近似）。

---

## 3. 制約

| 項目 | 内容                                                                   |
| ---- | ---------------------------------------------------------------------- |
| 予測 | 週次 `*_predictions_meta_week.csv` 固定                                |
| 戦術 | PortfolioParams への写像のみ（単体レース MILP 経路の完全再現ではない） |
| 本番 | TOML 自動反映禁止 · Phase Q 正式 GO ではない                           |

---

## 4. 更新履歴

| 日付       | 内容                                                                                  |
| ---------- | ------------------------------------------------------------------------------------- |
| 2026-08-15 | 集計手順追加 · 初回 w30–w32 実行                                                      |
| 2026-08-19 | w31–w33 再実行 — [weekly](./tactic_preset_v3_operator_observation_20260819_weekly.md) |
