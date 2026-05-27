# Doctrine Integration P9 — Phase 1 学習完了 — 2026-05-27

## 概要

Plan §5.9 / runbook §9 Phase 1（race-meta 学習のみ）の本格実装完了証跡である。Decision 配線は Phase 2 で行う。

## 実装

| 成果物           | パス                                        | 状態                           |
| ---------------- | ------------------------------------------- | ------------------------------ |
| ラベル算出       | `src/vanguard/analysis/race_meta_labels.py` | 完了                           |
| 学習パイプライン | `src/vanguard/analysis/race_meta_train.py`  | 完了                           |
| 学習 CLI         | `scripts/train_race_meta.py`                | 完了                           |
| 契約 API         | `src/vanguard/analysis/race_meta.py`        | Phase 1 スタブ（モデル未接続） |
| 単体テスト       | `tests/unit/analysis/test_race_meta*.py`    | 12 ケース PASS                 |

## データロード

- PostgreSQL `192.168.1.10` — 接続成功
- 軽量 loader: `load_race_entries` + `load_entry_stats` + `load_courses` → `build_features`
- 学習範囲: **2024-01-01 〜 2025-12-31**
- レース数: **6,863**（ラベル付き）

## OOF メトリクス

| 指標                       | 値        | runbook 参考             |
| -------------------------- | --------- | ------------------------ |
| pace_scenario Brier        | **0.328** | < 0.20（参考）— **未達** |
| track_bias inner_outer MAE | **0.144** | —                        |
| track_bias front_back MAE  | **0.162** | —                        |

## pace_scenario 分布

| ラベル     | 件数  |
| ---------- | ----- |
| MIDDLE     | 4,704 |
| HIGH       | 2,153 |
| SLOW       | 4     |
| SUPER_SLOW | 0     |
| SUPER_HIGH | 2     |

**所見**: SUPER_SLOW / SLOW が極端に少なく、5 値分類のクラス不均衡が Brier 劣化の主因と考えられる。Phase 2 前に閾値調整またはラベル定義の再検討を Gate 3 合議で扱う。

## 成果物パス

- メタ JSON: `artifacts/race_meta/phase1/race_meta_phase1_20260527.json`（`status=trained`、再実行 2026-05-27 21:54 UTC）
- モデル pickle: `artifacts/race_meta/phase1/models/*.pkl`

## 再確認（2026-05-27 タスク 4）

```bash
uv run python scripts/train_race_meta.py --start 2024-01-01 --end 2025-12-31
```

| 指標                         | 値    |
| ---------------------------- | ----- |
| `n_races_labeled`            | 6863  |
| `pace_scenario_brier`        | 0.328 |
| `track_bias_inner_outer_mae` | 0.144 |
| `track_bias_front_back_mae`  | 0.162 |

## 検証コマンド

```bash
uv run pytest tests/unit/analysis/test_race_meta.py tests/unit/analysis/test_race_meta_labels.py tests/unit/analysis/test_race_meta_train.py -v
uv run python scripts/train_race_meta.py --start 2024-01-01 --end 2025-12-31
```

## 未了（Phase 3 本番）

- [x] `predict_race_meta` への学習済みモデル接続 — [Phase 2](./doctrine_integration_P9_phase2_20260527.md)
- [x] `banned_feature_columns.json` に race-meta prefix 追加 — [Phase 2 prep](./doctrine_integration_P9_phase2_prep_20260527.md)
- [x] Decision 層 DECISION READ 01 / 02 配線 — [Phase 2](./doctrine_integration_P9_phase2_20260527.md)
- [x] Brier 参考値 (< 0.20) — **2026-05-27 部分合議 案 A 可決**（0.328 記録・ハードゲート対象外）

## 設計契約

per-horse Layer1 入力に race-meta 出力を **混入しない**（Plan §5.9.2 因果方向保護）。
