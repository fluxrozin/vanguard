# FPA005 レーン B 完走 — 監査レポート整備 — 2026-06-27

## 要点

- **この文書の目的**: FPA005 性能監査レビューの **未完了項目 4 件**をコード修正と再監査で閉じる記録である。
- **読者が取る判断**: **レーン B は closed** — 封印設計記載 · 後半窓表 · チェックリスト · 機会最大購入率バグを解消した。
- **いま関係あること**:
  - 正本 JSON: [`stage1_fpa005_lane_b_closure.json`](../../artifacts/monitoring/stage1_fpa005_lane_b/stage1_fpa005_lane_b_closure.json)
  - 再実行: `uv run task analysis:stage1-fpa005-lane-b-closure`
  - FPA005 再監査: `uv run task analysis:run-u4-plus-trial-presets-performance-audit -- --review-id 20260625_u4_plus_trial_presets_performance_audit_fpa005`

---

## 1. 総合判定

| 項目           | 値         |
| -------------- | ---------- |
| lane_b_verdict | **closed** |

---

## 2. 項目別完走表

| 項目               | 課題                              | 完走方法                                                                          | 状態       |
| ------------------ | --------------------------------- | --------------------------------------------------------------------------------- | ---------- |
| **封印テスト設計** | `sealed_test_period: null` のみ   | `SEALED_TEST_DESIGN` を artifact / stats に記載（未開封・計画期間 2026-07 以降）  | **closed** |
| **後半窓参考表**   | §12 の `2024_2025` 表が空         | `append_holdout_proxy_window_metrics` で 4 系 BT · 機会最大はキャッシュ制約で N/A | **closed** |
| **チェックリスト** | `bet_type_breakdown` 等が partial | `guide_coverage` 正本を §15 にそのまま反映                                        | **closed** |
| **機会最大購入率** | eval window 行で 0.00%            | L4 `window` 列を `performance_audit_202501_20260607` へ正規化                     | **closed** |

---

## 3. コード修正

| 変更           | ファイル                                     | 内容                                                 |
| -------------- | -------------------------------------------- | ---------------------------------------------------- |
| L4 窓正規化    | `u4_plus_trial_presets_performance_audit.py` | `_normalize_l4_window_column` · orphan キー統合      |
| 後半窓 BT      | 同上                                         | `append_holdout_proxy_window_metrics`                |
| 封印設計       | 同上                                         | `SEALED_TEST_DESIGN` を performance_audit / stats へ |
| チェックリスト | `pro_preset_quint_full_report.py`            | `guide_coverage` を yes/partial の正本に             |
| レーン B 判定  | `stage1_fpa005_lane_b_closure.py`            | 4 項目の自動完走検証                                 |

---

## 4. 再現

```bash
uv run task analysis:run-u4-plus-trial-presets-performance-audit -- --review-id 20260625_u4_plus_trial_presets_performance_audit_fpa005
uv run task analysis:stage1-fpa005-lane-b-closure
```

**本番 TOML 自動反映**: **禁止**（継続）

---

## 5. 更新履歴

| 日付       | 内容                       |
| ---------- | -------------------------- |
| 2026-06-27 | 初版 — レーン B 4 項目完走 |
