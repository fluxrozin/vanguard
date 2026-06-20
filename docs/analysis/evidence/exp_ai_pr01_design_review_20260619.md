# EXP-AI-PR-01 — 設計レビュー — 2026-06-19

## 要点

- **この文書の目的**: [`exp_ai_pr01_pagerank_feature_design_20260619.md`](../plans/exp_ai_pr01_pagerank_feature_design_20260619.md) の設計を spec · 実装パターンと突合し、Phase 1 着手可否を記録する。
- **読者が取る判断**: **条件付き可決** — T-4 fold 固定を **T-1 日次 as-of** に修正後、Phase 1 実装に進む。
- **いま関係あること**: Phase 1 は `horse_pagerank.py` + unit test のみ（`features.py` 統合は Phase 2）

---

## レビュー条件

| 項目     | 内容                                                                     |
| -------- | ------------------------------------------------------------------------ |
| 対象     | EXP-AI-PR-01 設計計画 v1（2026-06-19）                                   |
| 正本     | `feature-selection-protocol.md` §11 · `layer1-decision-layer-spec.md` §2 |
| 外部参照 | [AlphaImpact PageRank](https://alphaimpact.co.jp/2017/07/13/pagerank/)   |
| 判定     | **条件付き可決**                                                         |

---

## チェック結果

| ID    | 項目                       | 判定       | 所見                                                                                                                     |
| ----- | -------------------------- | ---------- | ------------------------------------------------------------------------------------------------------------------------ |
| DR-1  | エッジ向き（案 A）         | **PASS**   | 負け馬 → 勝ち馬。AlphaImpact 記事と一致。PageRank 高 = 強い馬                                                            |
| DR-2  | I1 / 市場列                | **PASS**   | 入力は過去 `post_final_position` のみ。Layer1 特徴として設計上 I1 適合                                                   |
| DR-3  | 当該レース post\_\* 排除   | **PASS**   | T-2 · `race_date < as_of` で当該レース成績はグラフに入らない                                                             |
| DR-4  | WF スナップショット時点    | **要修正** | 計画 T-4（fold 全体で train_end 固定）はテスト窓後半で本番より古い PR になる。**T-1 日次 as-of を正本**とする（§修正案） |
| DR-5  | 同日レース                 | **PASS**   | `race_date < as_of` のみ — 同日早走結果を使わない保守側。Phase 2 で `race_id` 順拡張は任意                               |
| DR-6  | 未接続ノード               | **要修正** | §3「平均代入」と §4「NaN」の記述が矛盾。**グローバル平均代入**に統一                                                     |
| DR-7  | 既存列冗長性               | **PASS**   | `horse_win_rate` との ablation（Phase 2/3）は計画どおり必須                                                              |
| DR-8  | check-layer1-pure コマンド | **要修正** | 計画記載 `analysis:check-layer1-pure` は **未登録**。正本は `uv run task ci:layer1-pure-guard`                           |
| DR-9  | DB 負荷                    | **PASS**   | 日次スナップショットキャッシュで fold 数 × 日数に抑制。Phase 1 は DB 非依存                                              |
| DR-10 | 依存パッケージ             | **PASS**   | `scipy.sparse` 利用（`networkx` 追加不要）                                                                               |

---

## 採択した修正案

1. **T-1 正本化**: 各行の `race_date` に対し、`race_date` **より前**の確定レースのみで PageRank を計算する。実装は **日付ごと 1 スナップショット**をキャッシュして merge する。
2. **T-4 の位置づけ**: fold 固定スナップショットは **削除**（近似として文書化しない — 本番乖離が大きいため）。
3. **未接続ノード**: スナップショット内の PageRank 平均値を代入。グラフ未参加馬（初出走）も同値。
4. **I1 チェックコマンド**: Phase 2 以降は `uv run task ci:layer1-pure-guard`。

---

## Phase 1 スコープ（本レビュー後）

| 含む                                    | 含まない                  |
| --------------------------------------- | ------------------------- |
| `horse_pagerank.py`                     | `features.py` 列追加      |
| エッジ生成 · PageRank · as-of 付与      | `profitability_runner` BT |
| unit test（向き · リーク · 既知グラフ） | banned JSON 更新          |

---

## Phase 2 スコープ（完了）

| 含む                                                              | 含まない        |
| ----------------------------------------------------------------- | --------------- |
| `features.py` · `get_feature_columns` · `build_features` 統合     | ablation BT     |
| `profitability_runner` · `model.py` · manifest audit 配線         | TOML 新規作成   |
| `tests/unit/analysis/test_horse_pagerank_features_integration.py` | Phase 3 BT 実行 |
| `uv run task ci:layer1-pure-guard` PASS（2026-06-19）             |                 |

---

## 次アクション

- [x] 設計レビュー evidence 起票（本ファイル）
- [x] 計画書 §2.3–§2.4 を修正案で更新
- [x] Phase 1 実装 + `uv run pytest tests/unit/analysis/test_horse_pagerank.py` (7 passed)
- [x] Phase 2 統合 + `uv run task ci:layer1-pure-guard` PASS + integration test 4 passed

---

## 更新履歴

| 日付       | 内容                                          |
| ---------- | --------------------------------------------- |
| 2026-06-19 | EXP-AI-PR-01 ablation 完走記録 · Phase 2 完了 |
