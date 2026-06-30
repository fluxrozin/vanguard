# Release B — production TOML baseline 再同期 — 2026-06-23

## 要点

- **原因**: Phase T U 本番昇格（2026-06-10）で `best_portfolio_config.toml` が更新されたが、Release B 監査 baseline は 2026-06-06 dry-run 時点のままだった。
- **対応**: `phase_t_release_b_dry_run_activation_20260605.json` の `production_toml_sha256` を現行正本に再同期。
- **本番 TOML は変更していない** — 監査の比較基準のみ更新。

## ハッシュ

| 項目        | sha256（先頭 16）  |
| ----------- | ------------------ |
| 旧 baseline | `a6acc300e80a6a51` |
| 現行正本    | `afc09623e3e9b14c` |

現行 TOML ヘッダ: `# promoted by phase_t_u_production_promotion` · `2026-06-10`

## 更新ファイル

- `artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json` — `production_unchanged.production_toml_sha256` ×2

## 再監査

```bash
uv run task analysis:run-phase-t-release-b-live-micro-ops -- --mode review --race-date 2026-06-08
```

| 項目                              | 結果      |
| --------------------------------- | --------- |
| **release_b_manual_purchase_ops** | **PASS**  |
| **live_micro_ops_readiness**      | **ready** |

証跡: [`phase_t_release_b_live_micro_ops_review_20260608.md`](./phase_t_release_b_live_micro_ops_review_20260608.md)

## 判定

Release B 手動購入ログ監査は **再開可能**。以降の review は現行本番 TOML を baseline とする。

**追記（2026-06-25）**: 本 JSON への SHA 反映は同日の [`phase_t_release_b_log_remediation_20260625.md`](./phase_t_release_b_log_remediation_20260625.md) で実施。dry-run 再監査 **PASS**。
