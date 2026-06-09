# Phase Q Q6 — 封印窓（2026 Q1）レース母数確認

- verified_at: **2026-06-04**
- plan: [`v36_phase_q_execution_remediation.md`](../../history/plans/phase-remediation/v36_phase_q_execution_remediation.md)
- 合議: [`phase_q_q0_consensus_20260604.md`](./phase_q_q0_consensus_20260604.md) §Q0-3
- 目的: 封印窓 **2026-01-01 〜 2026-03-31** の OOF 予測 · 決済サプリメント母数が G-Q6 holdout に足るか確認する（目安 **500 レース以上**）

## 1. 判定サマリー

| 項目                       | 結果                                                              |
| -------------------------- | ----------------------------------------------------------------- |
| 封印期間                   | 2026-01-01 〜 2026-03-31                                          |
| OOF ユニークレース数       | **858**                                                           |
| 目安 500 レース            | **PASS**（171.6%）                                                |
| 決済サプリメントカバレッジ | **858 / 858（100%）**                                             |
| eval 窓との非重複          | **PASS**（正本 eval CSV に 2026 データなし）                      |
| **verdict**                | **`holdout_race_count_ok`** — Q6 封印窓 BT 実行の母数前提は満たす |

## 2. データ源

### 2.1 OOF 予測（holdout 候補）

| パス                                                              | 全体                                    | 2026 Q1        |
| ----------------------------------------------------------------- | --------------------------------------- | -------------- |
| `artifacts/baseline_t6_native/i5/oof_predictions_eval_2026H1.csv` | 1458 レース（2026-01-04 〜 2026-05-31） | **858 レース** |

- `window` 列: `eval_2026H1`
- Q6 実行時は `race_date <= 2026-03-31` でフィルタし、**eval 窓 CSV を holdout に流用しない**（Q0 決議）

### 2.2 正本 eval 窓（参考 · holdout 対象外）

| パス                                               | レース数 | 日付範囲                 | 2026 Q1 |
| -------------------------------------------------- | -------- | ------------------------ | ------- |
| `artifacts/baseline/oof_predictions_2023_2024.csv` | 2160     | 2023-07-15 〜 2024-02-25 | 0       |
| `artifacts/baseline/oof_predictions_2024_2025.csv` | 2038     | 2024-07-20 〜 2025-02-23 | 0       |

pro_preset_quint 正本 BT（4198 レース）は上記 2 窓の合算である。

### 2.3 決済サプリメント

| パス                                                                       | 全 race_id 数 | 2026 Q1 OOF カバー |
| -------------------------------------------------------------------------- | ------------- | ------------------ |
| `artifacts/backtest/settlement_payouts_supplement_t67_20260407-194420.csv` | 9399          | **858 / 858**      |
| `artifacts/backtest/settlement_payouts_supplement_t67_20260407.csv`        | 9399          | **858 / 858**      |
| `artifacts/backtest/settlement_payouts_supplement_t67_20260405.csv`        | 9351          | **858 / 858**      |
| `artifacts/backtest/settlement_payouts_supplement_p0b_verify_20260404.csv` | 9351          | **858 / 858**      |

サプリメント CSV は `race_id` · `payout_type` · `horse_numbers` · `payout_amount` 列のみ（日付列なし）。2026 Q1 の race_id は OOF から取得し突合した。

## 3. 月別内訳（2026 Q1）

| 月       | ユニークレース数 |
| -------- | ---------------- |
| 2026-01  | 276              |
| 2026-02  | 282              |
| 2026-03  | 300              |
| **合計** | **858**          |

eval 窓参考: 2023_2024 は 2160 レース / 225 日、2024_2025 は 2038 レース / 218 日。2026 Q1 は 3 暦月で 858 レースと、密度は eval 窓と同程度である。

## 4. Q6 実装時の注意

1. **窓キー**: 正本 `DEFAULT_OOF_WINDOWS`（2023_2024 · 2024_2025）に 2026 は含まれない。Q6 では `eval_2026Q1`（仮）等の **専用窓キー** と t6_native OOF パスを `window_to_path` に追加する。
2. **日付フィルタ**: `oof_predictions_eval_2026H1.csv` は 2026 上半期全体を含む。BT 実行時は **2026-03-31 まで** に限定する。
3. **校正モデル**: Q2 で確定した校正出力の 2026H1 版 OOF を holdout 入力とする（生 OOF の直接流用は Q6 設計で禁止する場合は Q6 evidence に追記）。
4. **不足時ポリシー**（Q0 決議）: 母数不足なら採用判断延期。eval 窓への holdout 流用は禁止 — **本確認では該当せず**。

## 5. 再現手順

```bash
uv run python - <<'PY'
from pathlib import Path
import pandas as pd

SEALED_START, SEALED_END = "2026-01-01", "2026-03-31"
OOF = Path("artifacts/baseline_t6_native/i5/oof_predictions_eval_2026H1.csv")
SUP = Path("artifacts/backtest/settlement_payouts_supplement_t67_20260407-194420.csv")

oof = pd.read_csv(OOF, usecols=["race_id", "race_date"])
oof["race_date"] = pd.to_datetime(oof["race_date"])
q1 = oof[(oof["race_date"] >= SEALED_START) & (oof["race_date"] <= SEALED_END)]
q1_ids = set(q1["race_id"].astype(str).unique())

sup = pd.read_csv(SUP)
sup_ids = set(sup["race_id"].astype(str).unique())
covered = q1_ids & sup_ids

print(f"2026 Q1 unique races (OOF): {len(q1_ids)}")
print(f"Settlement coverage: {len(covered)}/{len(q1_ids)}")
print(q1.drop_duplicates("race_id").groupby(q1["race_date"].dt.to_period("M"))["race_id"].nunique())
PY
```

## 6. 関連 · 次アクション

- チェックリスト: [`v36_phase_q_checklist.md`](../../history/plans/phase-remediation/v36_phase_q_checklist.md) §Q6 — 母数確認 ✅
- **未着手（Q6）**: 封印窓 BT 専用実行 · DSR / PBSR · G-Q6 判定
- 正本 BT: [`pro_preset_quint_backtest_review_20260604.md`](../../review/archives/pro_preset_quint_backtest_review_20260604.md)（sealed_test: なし）
