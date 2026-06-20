# EXP-AI-NMF-01 — 設計レビュー — 2026-06-19

## 要点

- **対象**: [`exp_ai_nmf01_course_aptitude_design_20260619.md`](../plans/exp_ai_nmf01_course_aptitude_design_20260619.md) v1（2026-06-19）
- **判定**: **条件付き可決** — T-3 月次 as-of を Phase 1 正本とし、Phase 1 実装に進む
- **Phase 1 スコープ**: `horse_course_nmf.py` + unit test のみ（`features.py` 統合は Phase 2）

---

## チェック結果

| ID    | 項目                   | 判定            | 所見                                                                       |
| ----- | ---------------------- | --------------- | -------------------------------------------------------------------------- |
| DR-1  | コースキー             | **PASS**        | §I-3 監査済み `(course_cd, track_cd, distance)` · naive 23 衝突却下        |
| DR-2  | 芝/ダート分離          | **PASS**        | `track_cd 10–22` フィルタ · ダート 23–29 除外                              |
| DR-3  | リーク T-1/T-2         | **PASS**        | `race_date < as_of` · 当該レース post 不使用 — PR-01 と同型                |
| DR-4  | as-of スナップショット | **要修正→採択** | 日次 fit は PR-01 で 15 分超の教訓 — **月次 as-of を Phase 1 正本**（T-3） |
| DR-5  | 既存列冗長性           | **PASS**        | `horse_course_show_rate` ablation を Phase 3 で必須と計画に明記            |
| DR-6  | I1 / 市場列            | **PASS**        | 入力は過去着順のみ · 設計上 I1 適合                                        |
| DR-7  | 依存パッケージ         | **PASS**        | `scikit-learn>=1.8` · `NMF` 利用可                                         |
| DR-8  | I1 チェックコマンド    | **PASS**        | Phase 2 以降 `uv run task ci:layer1-pure-guard`                            |
| DR-9  | 成功基準（slice 代替） | **PASS**        | 親 evidence §G どおり · 芝長距離 slice ≥2% を許容                          |
| DR-10 | DB / fit 負荷          | **PASS**        | Phase 1 は 1 年スモーク計測 · full WF はユーザー許可後                     |

---

## 採択した修正案

1. **T-3 月次 as-of**: 各月 1 日時点で NMF を fit。行の `race_date` は **その月以前の最新 snap** を merge（PR-01 日次キャッシュの簡略版）。
2. **出力列 Phase 1**: `horse_nmf_course_aptitude` のみ。`horse_nmf_comp_*` は Phase 2。
3. **平滑化**: α=1, β=2 を Phase 1 既定。感度は Phase 3 前。

---

## 次アクション

- [x] 設計レビュー evidence 起票（本ファイル）
- [x] 計画 Status を **approved** に更新（本レビュー反映後）
- [x] Phase 2 統合 + `uv run task ci:layer1-pure-guard` PASS + integration test 4 passed
- [x] Phase 3–4 ablation 完走 — logloss **FAIL** · evidence 起票

---

## 更新履歴

| 日付       | 内容                 |
| ---------- | -------------------- |
| 2026-06-19 | Phase 1 実装記録追加 |
