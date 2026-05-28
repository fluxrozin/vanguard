# Doctrine Integration P6 — SKIP 週 Shadow 準備完結（DB 待ち）— 2026-05-28

## 目的

データ到達前タスク **§3 P6 Prod GO 準備**として、SKIP 含有週の Shadow replay 可否を再確認する。

## 実行

```bash
uv run task analysis:probe-p6-skip-races
```

正本: `artifacts/monitoring/doctrine_p6/p6_skip_probe_latest.json`（**2026-05-28T07:55 UTC**）

## 結果

| 項目                         | 値                                      |
| ---------------------------- | --------------------------------------- |
| `any_skip_races_in_db`       | **false**                               |
| `track_cd_30_49`（全期間）   | **0 レース**                            |
| `jra_track` 列               | **なし**（JV 正本 DB）                  |
| 推奨                         | `gate2_council_waiver_path_D`（維持）   |

## 結論

**SKIP 週 Shadow replay は実行不可**（対象レース 0 件）。配線・層 B 単体テストは [Phase 2 Shadow](./doctrine_integration_P6_phase2_shadow_20260527.md) および **2026-05-27 案 D waiver** で充足済みである。

## 到達後トリガ

1. `probe-p6-skip-races` で `any_skip_races_in_db=true` を検知
2. `configs/portfolio/budget_profile_5000_180000_shadow_race_type_filter.toml` で当該週 `--no-sync-run-meta` replay
3. Gate 2 再合議で P6 数値条件を評価（Prod GO は checklist 延期のまま）

## 関連

- [supplement](./doctrine_integration_P6_phase2_shadow_supplement_20260527.md)
- [minutes](./doctrine_integration_gate2_p6_council_minutes_20260527.md)
