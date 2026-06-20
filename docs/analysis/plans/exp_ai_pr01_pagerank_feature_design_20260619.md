# EXP-AI-PR-01 — PageRank 対戦ネットワーク特徴 — 設計計画 — 2026-06-19

Status: **closed** — EXP-AI-PR-01 ablation **FAIL** · 採用見送り — [`paper_benchmark_alphaimpact_blog_2017_20260619.md`](../evidence/paper_benchmark_alphaimpact_blog_2017_20260619.md)  
Related: [`paper_benchmark_alphaimpact_blog_2017_20260619.md`](../evidence/paper_benchmark_alphaimpact_blog_2017_20260619.md) §G · §I-1 · [AlphaImpact PageRank 記事](https://alphaimpact.co.jp/2017/07/13/pagerank/) · [`exp_ai_pr01_design_review_20260619.md`](../evidence/exp_ai_pr01_design_review_20260619.md)

**本番 TOML 自動反映禁止** — layer1_pure ablation · evidence 完走後にのみ採否合議。

---

## 要点

- **この文書の目的**: AlphaImpact 型 **PageRank 馬強度**を Vanguard Layer1 特徴として載せる前に、**対戦エッジ定義**と**時系列カット**を固定する。
- **読者が取る判断**: 設計 OK なら **実装 → I1 チェック → shadow WF** の順で進める。設計 NG ならエッジ案 B/C を捨てるかレーン中止。
- **いま関係あること**:
  - 外部参照: 負けた馬 A → 勝った馬 B への有向エッジ · d=0.85 · 単レースデモのみ
  - 既存 `horse_win_rate` と **情報が重なる可能性** — ablation で差分を見る
  - 当該レース `post_*` は **グラフ構築の入力に使わない**（§2.3）

---

## 0. 背景

| 項目     | 内容                                                                                                                                |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| 仮説     | 同レース間接対戦を集約した PageRank が、通算勝率だけでは拾えない **相手質** を Layer1 に足す                                        |
| 根拠     | [`paper_benchmark_alphaimpact_blog_2017_20260619.md`](../evidence/paper_benchmark_alphaimpact_blog_2017_20260619.md) — 最大ギャップ |
| 成功基準 | `mean_logloss_calibrated` **≥1% 相対改善** · NDCG@3 **非悪化**（Gate は別途）                                                       |
| 母 TOML  | `configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml` を複製して差分のみ        |

---

## 1. 外部参照（AlphaImpact · AI-PR）

[PageRank 記事](https://alphaimpact.co.jp/2017/07/13/pagerank/) の写像:

| 概念         | AlphaImpact                         | 本計画（Vanguard）                                 |
| ------------ | ----------------------------------- | -------------------------------------------------- |
| ノード       | 競走馬                              | `horse_cd`（血統登録番号）                         |
| 有向エッジ   | A が B に **負けた** → A → B        | **案 A（正本）** — §2.1                            |
| 強さ         | PageRank スコアが高いほど強い       | 同一解釈                                           |
| ダンピング d | 0.85                                | **既定 0.85** · 感度 {0.80, 0.85, 0.90} は Phase 2 |
| グラフ範囲   | 宝塚出走馬 + 8 頭以上対戦した過去馬 | **全 JRA 平地** · `data_division='7'` · 取消除外   |
| 再現性       | コードなし · 単レース               | WF + seed 固定 · 本計画で補完                      |

---

## 2. 対戦エッジ定義

### 2.1 案 A — 同レース着順ペア（**正本**）

1 レース内の確定着順 `post_final_position`（**過去レースのみ** — §2.3）から:

- 馬 `i` と `j` が同走し、`pos_i > pos_j`（数値が大きい = 着順が悪い）なら **i は j に負けた**
- 有向エッジ **i → j** を 1 本追加
- 同着（同一着順）は **エッジなし**（タイは無視）
- 競走除外・取消 (`exception_cd != '0'`) の馬は **そのレースから除外**

**重み（任意 · Phase 2）**

| 重み案 | 式                                     | 意図               |
| ------ | -------------------------------------- | ------------------ |
| W0     | 1.0                                    | AlphaImpact 最接近 |
| W1     | `1 / (pos_i - pos_j)`                  | 大差負けを弱める   |
| W2     | `exp(-margin_sec)`（走破差秒があれば） | 接戦負けを強調     |

Phase 1 は **W0 のみ**。

### 2.2 案 B — 勝者 → 敗者（**不採用**）

勝ち馬から負け馬へのエッジ。PageRank の意味が逆転するため **案 A のみ** を正本とする。

### 2.3 時系列カット（リーク境界）

[`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) §11 に従う。

| ルール ID | 内容                                                                                                                        |
| --------- | --------------------------------------------------------------------------------------------------------------------------- |
| T-1       | 行 `(race_id, horse_cd)` の特徴量 `pagerank_strength` は、**当該 `race_date` より前**に確定したレースだけでグラフを構築する |
| T-2       | 当該レースの `post_final_position` は **その行の特徴計算に使わない**（B 区分 · ラベルのみ）                                 |
| T-3       | 各 `race_date` ごとに **その日より前**の全レースで PageRank を再計算（日次 as-of スナップショット · キャッシュ可）          |
| T-4       | ~~fold 固定 train_end~~ **削除** — [設計レビュー](../evidence/exp_ai_pr01_design_review_20260619.md) DR-4 にて T-1 に統合   |
| T-5       | リアルタイム推論は **発走前時点**のグラフ（前日までの確定成績）— 学習と同じ T-1                                             |

**禁止**: 全期間一括 PageRank を各行に merge（未来の対戦が混ざる）。

### 2.4 Walk-Forward との接続

```
各行 (race_date = D, horse_cd = h):
  G_D = グラフ( race_date < D の全レース )
  PR_D = PageRank(G_D)
  特徴 = PR_D[h]  （当該レース D の成績は G_D に含めない — T-2）
```

実装正本: `src/vanguard/analysis/horse_pagerank.py` — `build_pagerank_snapshot` · `attach_horse_pagerank_features`（日次スナップショットをキャッシュ）。

WF fold 内でも **行単位 as-of** を維持する。テスト期間の 2 日目以降は、1 日目の確定結果が PageRank に反映される（本番と同型）。

---

## 3. PageRank 算出

| 項目         | 既定値                                       | 備考                                        |
| ------------ | -------------------------------------------- | ------------------------------------------- |
| アルゴム     | べき乗法（power iteration）                  | `scipy.sparse` または `networkx.pagerank`   |
| d            | 0.85                                         | AlphaImpact 同値                            |
| max_iter     | 100                                          | 収束 tol=1e-6                               |
| 正規化       | 全ノード和=1 後、log1p 変換可                | Phase 1 は **生 PR** と **log1p(PR)** の2列 |
| 未接続ノード | スナップショット内 PageRank **平均値**を代入 | 初出走 · エッジ未参加馬も同値（§4 と統一）  |
| ノード集合   | スナップショット期間内に 1 走以上            | 履歴ゼロ日は raw=0 · log1p=0                |

---

## 4. 出力列（Layer1 候補）

| 列名                    | 型    | `get_feature_columns` | 説明                                  |
| ----------------------- | ----- | --------------------- | ------------------------------------- |
| `horse_pagerank_raw`    | float | Phase 1 で追加        | T-4 時点スナップショットの生 PageRank |
| `horse_pagerank_log1p`  | float | Phase 1 で追加        | `log1p(horse_pagerank_raw)`           |
| `horse_pagerank_zscore` | float | Phase 2（任意）       | スナップショット内 Z スコア           |

**I1 確認（設計時点）**

- 入力は **過去の着順のみ** — 市場列・当該レース `post_*` 直接入力なし → **I1 適合（設計上）**
- 実装後: `uv run task ci:layer1-pure-guard`（evidence §I-2 · 計画 DR-8 修正済み）
- `configs/layer1_pure/banned_feature_columns.json` に **追加のみ**（削除禁止）

**既存列との関係**

| 既存列             | 差分                                                             |
| ------------------ | ---------------------------------------------------------------- |
| `horse_win_rate`   | 通算勝率 — 対戦相手の強さを無視                                  |
| `relative_ability` | レース内平均との差 — **レース内** · PageRank は **全履歴グラフ** |
| LambdaRank 補助    | 学習時順位最適化 — PageRank は **事前計算特徴**                  |

Ablation: **+PR** vs **baseline** vs **+PR −horse_win_rate**（冗長性確認 · Phase 2）。

---

## 5. データソース

| 項目     | 正本                                                                     |
| -------- | ------------------------------------------------------------------------ |
| 着順     | `race_entries.post_final_position` · `data_division='7'`                 |
| 馬 ID    | `race_entries.horse_cd`                                                  |
| 日付     | `race_entries.race_date`                                                 |
| 除外     | `is_cancelled=false` · `exception_cd='0'`                                |
| ローダ   | 新規 `load_race_finish_pairs(start, end)` または BT 専用 SQL             |
| スコープ | JRA 平地（既存 BT と同じ `build_backtest_dataframe` フィルタに合わせる） |

**DB 負荷**: 全期間ペア展開は O(Σ n² per race)。スナップショットは **月次または fold 終了日** に限定し、長時間フルスキャンは **ユーザー明示許可後**。

---

## 6. 実装フェーズ（設計 → 実装の順）

| Phase | 内容                                        | 成果物                                                                                                    | Gate                 |
| ----- | ------------------------------------------- | --------------------------------------------------------------------------------------------------------- | -------------------- |
| **0** | 本計画レビュー                              | 本ファイル · [`exp_ai_pr01_design_review_20260619.md`](../evidence/exp_ai_pr01_design_review_20260619.md) | **可決**             |
| **1** | スナップショット生成 + unit test（T-1/T-2） | `src/vanguard/analysis/horse_pagerank.py` · `tests/unit/analysis/test_horse_pagerank.py`                  | pytest               |
| **2** | `features.py` 2 列追加 · banned チェック    | PR 列 · `ci:layer1-pure-guard` PASS                                                                       | I1 **完了**          |
| **3** | layer1_pure ablation TOML 2 本              | baseline / +pagerank                                                                                      | ユーザー BT **完了** |
| **4** | evidence 起票                               | `paper_benchmark_exp_ai_pr01_20260619.md`                                                                 | logloss **FAIL**     |

Phase 3 以降は **`analysis:profitability` 長時間実行 = ユーザー許可必須**（ops-safety）。

---

## 7. 実験プロトコル（EXP-AI-PR-01）

| 項目       | 内容                                                                                                                        |
| ---------- | --------------------------------------------------------------------------------------------------------------------------- |
| 実験 ID    | EXP-AI-PR-01                                                                                                                |
| 対照       | `layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml`                                    |
| 処理       | 上記 + `horse_pagerank_raw` · `horse_pagerank_log1p`                                                                        |
| 指標       | Stage A: `mean_logloss_calibrated` · NDCG@3 · Stage B: `roi_proxy_corrected`（参考のみ）                                    |
| 成功       | logloss **≥1% 相対改善** · NDCG@3 悪化 **≤0.01 絶対**                                                                       |
| 失敗       | 上記未達 · または check-layer1-pure FAIL · または train/test リークテスト FAIL                                              |
| コマンド案 | `uv run task analysis:profitability --config configs/backtest/layer1_pure/exp_ai_pr01_pagerank.toml`（**未作成 · 許可後**） |

---

## 8. リスクと打ち切り

| リスク                      | 対策                               | 打ち切り条件                      |
| --------------------------- | ---------------------------------- | --------------------------------- |
| `horse_win_rate` と完全共線 | ablation −win_rate                 | 係数符号不安定 · SHAP 寄与 <1%    |
| 計算コスト                  | fold 終了日のみスナップショット    | 1 fold 30 分超 — アルゴリム簡略化 |
| 新馬 NaN 多発               | グローバル平均代入                 | 欠損率 >40% — 設計見直し          |
| AlphaImpact 再現不可        | 本計画は **Vanguard WF 基準** のみ | 外部数値一致は **非目標**         |

---

## 9. Done 条件（本計画レーン）

1. 本ファイルが **案 A + T-1〜T-5** で合議固定されている
2. Phase 1 実装 + リーク unit test PASS
3. EXP-AI-PR-01 ablation 完走 evidence 起票
4. 採否は **層 A Gate 非代替** — Stage A 改善のみでは本番反映しない

---

## 10. 更新履歴

| 日付       | 内容                                                          |
| ---------- | ------------------------------------------------------------- |
| 2026-06-19 | 初版 — evidence §I-1 対応 · 設計のみ                          |
| 2026-06-19 | Phase 3–4 完了 — ablation BT 完走 · logloss FAIL（rel 0.04%） |
