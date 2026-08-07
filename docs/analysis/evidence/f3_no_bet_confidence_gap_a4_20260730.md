# F3 / A4 — 見送り率 stop 診断（confidence gap）— 2026-07-30

## 要点

- **目的**: A1 後も残る `stop`（`no_bet_rate_stop_streak`）の根因を切り分ける。
- **結論**: 主因は **信頼度ギャップ閾値 ≈ 0.10** と **EV 下限 ≈ 0.097** の二重ゲート。予測の 1位-2位差が閾値未満のレースが多く、通過しても EV で落ちる。
- **CAL-LIVE**: `eval_lomo` は gap 通過率を改善するが、**単独本番採用では見送りは解消しない**（gap 通過後も `min_race_ev` が主）。
- **実装**: 週次 JSON に `confidence_gap_monitoring` を追加（監視のみ · 閾値変更なし）。

JSON: `artifacts/monitoring/guardrail_streak_diagnosis/f3_no_bet_confidence_gap_20260730.json`

---

## 1. 事実関係

### 1.1 本番ゲート（週次 portfolio 正本）

| 項目                 |                                値 | 正本                                                 |
| -------------------- | --------------------------------: | ---------------------------------------------------- |
| `min_confidence_gap` |                       **0.09964** | `artifacts/portfolio_opt/best_portfolio_config.toml` |
| `min_race_ev`        |                       **0.09684** | 同上                                                 |
| 見送り stop          | `no_bet_rate >= 0.35` が 2 週連続 | `operations-guide.md` §4.2.1                         |

### 1.2 週次メタ予測のギャップ（A1 後も stop の週）

| 週      | gap P50 | 閾値通過率 | no_bet_rate | action |
| ------- | ------: | ---------: | ----------: | ------ |
| 2026w24 |   0.041 |      15.3% |       86.1% | stop   |
| 2026w25 |   0.061 |      27.8% |        100% | stop   |
| 2026w26 |   0.076 |      37.5% |        100% | stop   |
| 2026w27 |   0.076 |      26.4% |        100% | stop   |
| 2026w28 |   0.035 |      19.4% |        100% | stop   |
| 2026w29 |   0.039 |      23.6% |        100% | stop   |
| 2026w30 |   0.063 |      27.8% |        100% | stop   |

ギャップ通過は最大でも約 4 割。見送り率 100% は **ギャップ以外のゲート（EV · allocation_zero · race_type_skip）が残レースを潰している**。

### 1.3 見送り理由トークン（週次 · 代表）

| 週  | 上位理由                                                    |
| --- | ----------------------------------------------------------- |
| w25 | `min_confidence_gap` · `allocation_zero` · `race_type_skip` |
| w26 | `allocation_zero` · `min_confidence_gap`                    |
| w30 | `min_confidence_gap` · `allocation_zero` · `race_type_skip` |

---

## 2. CAL-LIVE 接続（round 3+4 · 144 レース）

| 指標           |  WF 既定 | eval_lomo shadow |
| -------------- | -------: | ---------------: |
| gap 閾値通過率 | **6.9%** |        **35.4%** |
| gap P50        |    0.027 |            0.063 |

eval_lomo で gap 通過した 51 レースのうち:

| 残ゲート         |   件数 |
| ---------------- | -----: |
| `min_race_ev`    | **45** |
| `race_type_skip` |      6 |

→ **gap 改善だけでは NO_BET はほぼ残る**。Q-CAL-LIVE-2（eval_lomo 本番）単独では F3 は解けない。

合議既決:

- Q-CAL-LIVE-2 eval_lomo 本番: **保留**
- Q-CAL-LIVE-3 閾値のみ緩和: **却下**

---

## 3. 打ち手案（A4）

| ID       | 案                                                | 効果見込み    | 推奨                                                      |
| -------- | ------------------------------------------------- | ------------- | --------------------------------------------------------- |
| **A4-1** | 週次 `confidence_gap_monitoring` を継続記録       | 可視化        | ✅ **実装済**                                             |
| **A4-2** | eval_lomo + EV ゲートの **同時 shadow**（joint）  | F3 の本丸検証 | ✅ **実施済** — [joint](./f3_a4_joint_shadow_20260730.md) |
| **A4-3** | `min_race_ev` / チケット再計算の感度（EV レーン） | 採否判断材料  | **次合議の第一候補**                                      |
| **A4-4** | 閾値のみ緩和                                      | 見送り減      | **非推奨**（Q-CAL-LIVE-3 却下維持）                       |
| **A4-5** | eval_lomo 本番単独切替                            | gap 改善のみ  | **否決**（A4-2: 最終 BET 0%）                             |

### 推奨シーケンス

1. A4-1 で毎週 gap P50 / 通過率を監視（済）
2. A4-2 joint shadow 実施（済 · 最終 BET 0% · eval 単独否決）
3. A4-3 EV レーン実施（済 · BET 26%）。**次**: 買い目作り直し付き Q-CAL-LIVE-2 再表決

---

## 4. コード変更

| 項目   | 内容                                                                                   |
| ------ | -------------------------------------------------------------------------------------- |
| 監視   | `confidence_gap_monitoring.py` · 週次 JSON                                             |
| A4-2   | `f3_a4_joint_shadow.py` · `scripts/run_f3_a4_joint_shadow.py`                          |
| テスト | `tests/unit/analysis/test_confidence_gap_monitoring.py` · `test_f3_a4_joint_shadow.py` |

---

## 5. 参照

- A1: [`guardrail_week_local_a1_20260730.md`](./guardrail_week_local_a1_20260730.md)
- 診断 F1: [`guardrail_streak_stop_diagnosis_20260730.md`](./guardrail_streak_stop_diagnosis_20260730.md)
- 合議: [`f3_cal_live_joint_council_pack_20260730.md`](./f3_cal_live_joint_council_pack_20260730.md)
- A4-2 結果: [`f3_a4_joint_shadow_20260730.md`](./f3_a4_joint_shadow_20260730.md)
- CAL-LIVE: [`stage1_live_calibration_shadow_round3_20260729.md`](./stage1_live_calibration_shadow_round3_20260729.md)

---

## 6. 更新履歴

| 日付       | 内容                                                 |
| ---------- | ---------------------------------------------------- |
| 2026-07-30 | F3 診断 · 監視実装 · 合議向け打ち手                  |
| 2026-07-30 | A4-2 joint 完了を反映 · 次は EV レーン               |
| 2026-07-30 | A4-3 EV レーン完了 · Q-CAL-LIVE-2 条件付き再表決推奨 |
