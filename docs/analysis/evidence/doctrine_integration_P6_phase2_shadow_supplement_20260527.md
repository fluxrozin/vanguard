# Doctrine Integration P6 — Phase 2 Shadow SKIP 週再評価（拡張プローブ）— 2026-05-27

## 目的

P6 `race_type_filter_enabled=true` Shadow で SKIP（障害・地方）レースの filter 効果を観測する。前回 w06–w14 リハーサルでは SKIP 0 件だったため、**2020–2023 および全表スキャン**を追加プローブした。

## 実行

```bash
uv run task analysis:probe-p6-skip-races
```

成果物: `artifacts/monitoring/doctrine_p6/p6_skip_probe_latest.json`

## DB プローブ結果（2026-05-27 拡張）

| 期間                             | track_cd 30–49（障害） | jra_track=false（地方） | SKIP 検出 |
| -------------------------------- | ---------------------- | ----------------------- | --------- |
| 2024-01-01 〜 2025-12-31         | **0 レース**           | **列なし**              | なし      |
| 2020-01-01 〜 2023-12-31         | **0 レース**           | **列なし**              | なし      |
| 1900-01-01 〜 2099-12-31（全表） | **0 レース**           | **列なし**              | なし      |

- `jra_track` 列: `race_entries` に **存在しない**（JV JRA 正本 DB）
- 層 B replay 週 w06–w14: SKIP **0 件**（前回と同様）

## 結論（確定ブロッカー）

**現行 DB・全期間スキャン・WF 週次 CSV では SKIP filter の ROI/DD 効果を数値検証できない。** 配線自体は Merge GO 単体テスト + [P6 Phase 2 Shadow 20260527](doctrine_integration_P6_phase2_shadow_20260527.md) で担保済み。

## Gate 2 合議 waiver パス（推奨案 D）

| 項目         | 内容                                                                                                                                                         |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 条件         | P6 SKIP filter **配線確認済み**・効果数値は **次クォーター forward 待ち**                                                                                    |
| 根拠         | P17 Stage 5 と同型（DB 未到達で数値ゲート不可）                                                                                                              |
| 合議         | **2026-05-27 可決** — [minutes](doctrine_integration_gate2_p6_council_minutes_20260527.md) / [ballot](doctrine_integration_gate2_council_ballot_20260527.md) |
| 再評価トリガ | `track_cd` 30–49 が DB に出現した週を `probe-p6-skip-races` で検知 → Shadow replay                                                                           |

## 推奨次アクション

1. `uv run task analysis:probe-p6-skip-races` を週次実行（障害到達検知）
2. `uv run task analysis:probe-doctrine-forward-weeks` と併用
3. 到達週で `race_type_filter_enabled=true` 層 B replay
4. Gate 2 合議で P6 数値条件 waiver（D）を確定

## 参照

- [P6 Phase 2 Shadow 20260527](doctrine_integration_P6_phase2_shadow_20260527.md)
- [P6 Merge GO 20260525](doctrine_integration_P6_merge_go_20260525.md)
