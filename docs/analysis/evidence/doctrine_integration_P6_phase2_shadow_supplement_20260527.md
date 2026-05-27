# Doctrine Integration P6 — Phase 2 Shadow SKIP 週再評価 — 2026-05-27

## 目的

P6 `race_type_filter_enabled=true` Shadow で SKIP（障害・地方）レースの filter 効果を観測する。前回 w06–w14 リハーサルでは SKIP レース 0 件だったため、DB 全体を再プローブした。

## DB プローブ結果（2026-05-27）

| 条件 | 期間 | 結果 |
| --- | --- | --- |
| `track_type=2`（障害、`track_cd` 30–49） | 2024-01-01 〜 2025-12-31 | **0 行 / 0 レース** |
| `jra_track=false`（地方） | 同上 | **列なし**（JV JRA 正本 DB のため地方レース未収録） |
| 層 B replay 週 w06–w14 | 既存 CSV | SKIP **0 件**（前回と同様） |

## 結論

**現行 DB・WF 週次 CSV では SKIP filter の ROI/DD 効果を数値検証できない。** 配線自体は Merge GO 単体テスト + [P6 Phase 2 Shadow 20260527](doctrine_integration_P6_phase2_shadow_20260527.md) で担保済み。

## 代替ストラタ（Gate 2 §3.2.1 向け）

| 代替 | 内容 | 備考 |
| --- | --- | --- |
| A | 合成 SKIP 行を含む portfolio replay fixture | 単体・結合で skip 件数のみ検証（実 ROI 不可） |
| B | 障害開催週の JV データ到達後に forward 再評価 | `track_cd` 30–49 が DB に現れた週を `probe` で検知 |
| C | 地方データソース追加後 | `jra_track` 列の DB 拡張が前提 |
| D | Gate 2 合議で P6 SKIP 条件を **配線確認済み・効果数値は次クォーター** と明記 | P17 Stage 5 と同様の forward 待ち |

## 推奨次アクション

1. `uv run task analysis:probe-doctrine-forward-weeks` を週次実行し、障害レース到達週を検知
2. 到達週で `configs/portfolio/budget_profile_5000_180000_shadow_race_type_filter.toml` + 層 B replay
3. Gate 2 §3.2.1 合議で P6 数値条件の扱い（D）を三者で確定

## 参照

- [P6 Phase 2 Shadow 20260527](doctrine_integration_P6_phase2_shadow_20260527.md)
- [P6 Merge GO 20260525](doctrine_integration_P6_merge_go_20260525.md)
