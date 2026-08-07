# 連続 stop 診断 — ガードレール連敗ブレーキ — 2026-07-30

## 要点

- **目的**: w24 以降の連続 `stop`（`rollback_guardrail_streak`）の根因を切り分ける。
- **結論**: **計測スコープの不一致が主因**である。週次 JSON のガードレール発火は **当週ではなく全期間シナリオ** 由来であり、2026-05-30 の 6 連敗以降、毎週 `triggered=True` が固定される。
- **副因**: 当週の見送り率 ≈ 100%（主因 `min_confidence_gap`）により、`no_bet_rate_stop_streak` も独立に `stop` を維持しうる。
- **本番 TOML / 閾値**: **変更していない**（調査のみ）。

JSON 正本: `artifacts/monitoring/guardrail_streak_diagnosis/guardrail_streak_diagnosis_20260730.json`

---

## 1. 観測サマリ（w24–w30）

| 週      | action | rollback_reason                          | 全期間 triggered | 全期間初回 streak≥6 | 当週 max 連敗 | 当週で連敗6発火? | no_bet_rate | no_bet_status |
| ------- | ------ | ---------------------------------------- | ---------------- | ------------------- | ------------- | ---------------- | ----------- | ------------- |
| 2026w24 | stop   | rollback_roi_streak_and_guardrail_streak | True             | 2024-10-06（別鎖）  | 0             | No               | 0.86        | stop          |
| 2026w25 | stop   | rollback_guardrail_streak                | True             | **2026-05-30**      | 2             | **No**           | 1.0         | stop          |
| 2026w26 | stop   | rollback_guardrail_streak                | True             | 2026-05-30          | 1             | **No**           | 1.0         | stop          |
| 2026w27 | stop   | rollback_guardrail_streak                | True             | 2026-05-30          | 0             | **No**           | 1.0         | stop          |
| 2026w28 | stop   | rollback_guardrail_streak                | True             | 2026-05-30          | 4             | **No**           | 1.0         | stop          |
| 2026w29 | stop   | rollback_guardrail_streak                | True             | 2026-05-30          | 1             | **No**           | 1.0         | stop          |
| 2026w30 | stop   | rollback_guardrail_streak                | True             | 2026-05-30          | 3             | **No**           | 1.0         | stop          |

c02 系（w25–w30）の当週ローカル連敗は **最大 4** であり、閾値 6 には **一度も届いていない**。

---

## 2. 根因 F1 — 週次が全期間シナリオを読んでいる（P0）

### 事実

`scripts/mvp_weekly_summary.py` の `_extract_guardrail_monitoring` は、当該週の meta run 配下 `scenario_summary.csv` **先頭行**を読む。

- そのシナリオの `bets_detail` 期間例（w30）: **2026-02-07〜2026-07-26**（約 5 か月）
- `guardrail_triggered=True` · `guardrail_reasons=daily_stop_consecutive_losses` · `guardrail_blocked_races=7`
- `operation_checks.max_consecutive_losses=10`

週次 rollback は `guardrail_triggered` の連続週数で `stop` にする（3 週連続）。  
全期間フラグが毎週 True のため、`rollback_consecutive_guardrail_weeks` は **9 まで増加し、自然には戻らない**。

### 初回 6 連敗（w30 bets_detail）

| race_date      | race_id          | profit | streak       |
| -------------- | ---------------- | ------ | ------------ |
| 2026-05-16     | …0809            | -1     | …            |
| 2026-05-17     | 202605170801     | -1     | …            |
| 2026-05-23     | 202605230402     | -1     | …            |
| 2026-05-23     | 202605230801     | -1     | …            |
| 2026-05-23     | 202605230806     | -1     | …            |
| **2026-05-30** | **202605300504** | **-1** | **6 ← 発火** |

以降の ISO 週を延ばしても、この履歴が test 窓に残り続ける。

---

## 3. 根因 F3 — 見送り率 stop が副経路（P1）

w25–w30:

| 項目              | 値                                    |
| ----------------- | ------------------------------------- |
| no_bet_rate       | **1.0**（当該週レースほぼ全て見送り） |
| no_bet_reason_top | **min_confidence_gap**                |
| 併記              | `allocation_zero` · `race_type_skip`  |
| no_bet_status     | **stop**（`no_bet_rate_stop_streak`） |

`_merge_operation_recommendation` は rollback `stop` を優先表示するが、  
**F1 を直しても F3 が残れば `stop` は継続しうる**。

CAL-LIVE-1（shadow_dual · gap 改善観測）と問題領域は同じ（confidence gap）である。

---

## 4. 根因 F4 — 「日次」連敗カウンタが日をまたぐ（P2）

`meta_model_runner` のシミュレーション:

- 日付切替で `day_bet` / `day_profit` / `halted_today` はリセットする
- **`loss_streak` はリセットしない**

名称は `daily_stop_consecutive_losses` だが、実装は **カレンダー日をまたぐ連敗カウンタ**である。  
F1 の計測バグとは独立に、全期間シナリオでの発火しやすさに寄与する。

---

## 5. 打ち手案（合議用 · 未実施）

| ID     | 案                                                             | 効果                        | リスク                         | 推奨          |
| ------ | -------------------------------------------------------------- | --------------------------- | ------------------------------ | ------------- |
| **A1** | 週次 rollback 用の guardrail を **ISO 週ローカル**で再計算する | F1 解消 · streak が戻りうる | 実装・再集計・テスト必須       | **第一候補**  |
| **A2** | 全期間 / 当週の 2 系統を JSON に併記し、運用正本を当週に切替   | 監査容易                    | フィールド追加                 | A1 とセット可 |
| **A3** | `loss_streak` を日付境界でリセット（真の日次連敗）             | F4 解消                     | シナリオ数値・過去比較が変わる | 合議後        |
| **A4** | `min_confidence_gap` / 見送り率の戦略見直し（CAL-LIVE 連携）   | F3 解消の本丸               | 本番挙動に影響 · 合議必須      | P1 並行       |
| **A5** | 閾値（連敗 6 · no_bet 0.35）の緩和                             | 対症療法                    | **非推奨**（合議なし禁止）     | 却下寄り      |
| **A6** | Gate 1 waiver で通過扱い                                       | 見た目だけ解消              | 既存合議で否決済み             | 却下          |

### 推奨シーケンス

1. **A1+A2** を開発実装 → 単体テスト → w25–w30 を再集計（本番 TOML 不変）
2. 再集計後の `action` / `no_bet_status` を表で比較し、F3 残りを確認
3. 残りが F3 なら **A4** を CAL-LIVE 合議に接続
4. **A3** は A1 完了後に別合議（シナリオ定義変更のため）

---

## 6. やっていないこと

- 閾値・auto_halt・本番 TOML の変更
- 週次 JSON の書き換え / progress 改ざん
- Gate 1 の再招集（A1 再集計後が前提）

---

## 7. 参照

- コード: `scripts/mvp_weekly_summary.py`（`_extract_guardrail_monitoring` · `_count_recent_guardrail_trigger_streak` · `_merge_operation_recommendation`）
- コード: `src/vanguard/analysis/meta_model_runner.py`（連敗シミュレーション）
- 運用閾値: [`operations-guide.md`](../../guide/operations-guide.md) §4.2.1
- 関連: [`stage1_live_calibration_shadow_round3_20260729.md`](./stage1_live_calibration_shadow_round3_20260729.md)

---

## 8. 更新履歴

| 日付       | 内容        |
| ---------- | ----------- |
| 2026-07-30 | 初版 — 診断 |
