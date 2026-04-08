# P4-5 Stage1 バッチ中断の再確認（2026-04-08）

対象ログ: `artifacts/p45_runs/p45_stage1_steps_1_and_2_20260407T104418Z.log`

## プロセス

- `artifacts/p45_runs/p45_stage1_steps_1_and_2.pid` に記録された **PID は実体の子プロセスではない**（起動直後のシェル `$!` の取り違えの可能性）。**ログで進捗を見ること**。
- 再確認時点では当該 PID は存在しない。

## ログ上の完了状況

| 順番 | `run_name`                                                     | ログ上の結果                                                                                                              |
| ---- | -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| 1    | `unified_opt_best_t67_fsd21`（セル A）                         | `利益見積もりラン完了`・`decision=PASS`（`20260407-194420`）                                                              |
| 2    | `unified_opt_best_t67_fsd21_p45_cell_b_expanded_off`（セル B） | `利益見積もりラン完了`・`decision=FAIL`（採用ゲート。ラン自体は完走）（`20260407-233239`）                                |
| 3    | `unified_opt_best_t67_fsd21_p45_cell_c_odds_off`（セル C）     | **未完了**。最終行は `fold_id=14` の `Fold 学習開始` の直後で途切れている（`Fold 学習完了`・`利益見積もりラン完了` なし） |

ログ末尾に **Traceback / OOM / Killed の記載はない**。外部要因（端末切断・スリープ・手動終了・OOM 等）でプロセスが落ちた可能性が高い。

## 成果物（ディスク）

- セル A: `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194420/predictions.csv` あり。
- セル B: `.../20260407-233239/predictions.csv` あり（FAIL だが完走）。
- セル C: **`unified_opt_best_t67_fsd21_p45_cell_c_odds_off` ディレクトリ自体なし** → 当該ランは成果物未出力。

## 再開方法

セル C から Step 2 までを続けて実行する:

```bash
chmod +x scripts/run_p45_steps_1_and_2_resume_from_cell_c.sh
OUTPUT_ROOT=artifacts/backtest ./scripts/run_p45_steps_1_and_2_resume_from_cell_c.sh
```

長時間・DB 要。ログは `nohup ... >> artifacts/p45_runs/p45_resume.log 2>&1 &` 等で保存することを推奨する。
