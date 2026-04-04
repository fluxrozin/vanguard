# 週次運用ヘルスチェックスナップショット

`check_weekly_operation_status.py` の `--output-json` 出力を、新週待機中 (P0-B) の基準線として保存する場所とする。

## 命名例

`YYYYMMDD_p0b_<week-label>_check_weekly_operation_status.json`

## 取得コマンド

```bash
uv run task analysis:check-weekly-operation-status -- \
  --week-label "2026w13" \
  --output-json "artifacts/monitoring/mvp_weekly/status_snapshots/YYYYMMDD_p0b_2026w13_check_weekly_operation_status.json" \
  --no-fail-on-check
```

`overall_ok=false`（例: 補正係数 NaN により `cf_drift_rate` が数値化できない週）でも JSON を残すときは **`--no-fail-on-check`** を付ける。

CI やゲートでは従来どおりフラグなしで失敗させること。

## Git 管理について

- 本ディレクトリの **`.json` は `.gitignore` の対象外**である（`artifacts/**/*.csv` 等とは異なる）。コミットするかどうかはチーム方針とする。
- **連系補助 CSV**（`artifacts/**/*.csv`）は **Git 管理外**である（再現は `execution-backlog.md` のコマンドから行う）。
