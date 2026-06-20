# EXP-AI-NMF-01 — NMF コース適性特徴 — 設計計画 — 2026-06-19

Status: **closed** — EXP-AI-NMF-01 ablation **FAIL** · 採用見送り — [`paper_benchmark_alphaimpact_blog_2017_20260619.md`](../evidence/paper_benchmark_alphaimpact_blog_2017_20260619.md)  
Related: [`paper_benchmark_alphaimpact_blog_2017_20260619.md`](../evidence/paper_benchmark_alphaimpact_blog_2017_20260619.md) §G · [AlphaImpact NMF 記事](https://alphaimpact.co.jp/2017/06/22/non-negative-matrix-factorization/) · [`paper_benchmark_exp_ai_nmf01_course_key_audit_20260619.md`](../evidence/paper_benchmark_exp_ai_nmf01_course_key_audit_20260619.md)

**本番 TOML 自動反映禁止** — layer1_pure ablation · evidence 完走後にのみ採否合議。

---

## 要点

- **この文書の目的**: AlphaImpact 型 **NMF コース適性**を Vanguard Layer1 特徴として載せる前に、**コースキー**・**行列定義**・**as-of リーク境界**を固定する。
- **読者が取る判断**: 設計 OK なら **Phase 1 モジュール → I1 guard → shadow WF**。NG なら K 変更またはレーン中止。
- **いま関係あること**:
  - コースキー正本: `(course_cd, track_cd, distance)` — §I-3 監査済み
  - 既存 `horse_course_show_rate` と **情報重複の可能性** — ablation 必須
  - PR-01 は logloss **FAIL** — NMF は **独立レーン**（成功基準は slice 改善も可）

---

## 0. 背景

| 項目     | 内容                                                                                                                                         |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| 仮説     | 馬×コース複勝率行列の NMF 潜在因子が、通算コース成績・距離マッチ列では拾えない **コース固有適性** を Layer1 に足す                           |
| 根拠     | [`paper_benchmark_alphaimpact_blog_2017_20260619.md`](../evidence/paper_benchmark_alphaimpact_blog_2017_20260619.md) §G EXP-AI-NMF-01        |
| 成功基準 | 全体 `mean_logloss_calibrated` **≥1% 相対改善** **または** 芝長距離 slice（距離 ≥2000m · 平地芝）で **≥2% 相対改善** · NDCG@3 悪化 **≤0.01** |
| 母 TOML  | `layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml` 複製 · 差分のみ                                     |

---

## 1. 外部参照（AlphaImpact · AI-NMF）

[NMF 記事](https://alphaimpact.co.jp/2017/06/22/non-negative-matrix-factorization/) の写像:

| 概念         | AlphaImpact                   | 本計画（Vanguard）                                     |
| ------------ | ----------------------------- | ------------------------------------------------------ |
| 行列         | 馬 × コース · 複勝率          | 馬 × `course_key` · **複勝率**（3着以内率）            |
| コース列     | 芝 1600m+ · 約 50 コース      | **平地芝** `track_cd ∈ {10..22}` · **≈106 列**（監査） |
| 次元 K       | 5                             | **既定 K=5** · 感度 {3, 5, 8} は Phase 3 任意          |
| 未出走コース | 潜在ベクトル内積でスコア      | 行特徴 `horse_nmf_course_aptitude` = **W[h]·H[c]**     |
| 再現性       | コードなし · 単レース（宝塚） | WF + seed 固定 · sklearn `NMF`                         |

---

## 2. コースキー（正本）

[`paper_benchmark_exp_ai_nmf01_course_key_audit_20260619.md`](../evidence/paper_benchmark_exp_ai_nmf01_course_key_audit_20260619.md) に従う。

```python
course_key = f"{course_cd}_{track_cd}_{distance}"
```

| 案                      | 判定                         |
| ----------------------- | ---------------------------- |
| 三元組（正本）          | **採用**                     |
| `(course_cd, distance)` | **却下** — 芝/ダート 23 衝突 |

**行の `course_key`**: 当該レースの `(course_cd, track_cd, distance)` から算出。`load_race_entries` 列と一致させる。

**NMF 列フィルタ（Phase 1）**

- `track_cd` を int 化し **`10 <= track_cd <= 22`**（平地芝系）
- 障害 `51–59` · ダート `23–29` は **行列列から除外**（AlphaImpact「芝1600m+」に近いスコープ）

---

## 3. 行列セル定義

### 3.1 値（正本）

馬 `h` · コース列 `c` のセル:

```text
show_rate(h, c) = (3着以内回数) / (出走回数)
```

- 着順: `post_final_position <= 3` を show
- 集計対象: **`race_date < as_of`** の確定レースのみ（§4 T-1）
- 除外: `is_cancelled=false` · `exception_cd='0'`

### 3.2 平滑化（Phase 1 既定）

出走 0 回セルは **NMF 入力から欠損**（sklearn `NMF` のゼロ / マスク扱い）。  
出走 1–2 回は **ベイズ平滑**:

```text
show_rate_smooth = (shows + α) / (starts + α + β)
```

| パラメータ | 既定 | 備考                          |
| ---------- | ---- | ----------------------------- |
| α          | 1.0  | 事前 show 相当                |
| β          | 2.0  | 事前 starts 相当 · 合計 prior |

全局平均 show 率を prior に合わせる Phase 2 感度は任意。

### 3.3 最小サンプル

| ルール | 内容                                                              |
| ------ | ----------------------------------------------------------------- |
| M-1    | 列（コース）: 期間内 **≥30 出走** ない列は行列から除外            |
| M-2    | 行（馬）: as-of 時点 **≥3 走** ない馬は W 行を prior 平均で埋める |

---

## 4. 時系列カット（リーク境界）

[`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) §11 · PR-01 T-1 と同型。

| ルール ID | 内容                                                                                      |
| --------- | ----------------------------------------------------------------------------------------- |
| T-1       | 行の `race_date = D` に対し、行列は **`race_date < D`** の成績のみで構築                  |
| T-2       | 当該レースの `post_final_position` は **その行の特徴に使わない**                          |
| T-3       | **月次 as-of**（各月 1 日）で NMF を再 fit — Phase 1 正本。日次は Phase 2 任意            |
| T-4       | テスト fold 内でも as-of を維持 — 1 日目の結果が同月 2 日目以降の snap に反映（本番同型） |
| T-5       | リアルタイム推論は **発走前**の最新月次 snap — 学習と同じ T-3                             |

**禁止**: 全期間一括 fit した W/H を全行に merge（未来成績が H に混入）。

---

## 5. NMF 算出

| 項目         | 既定値                      | 備考                                 |
| ------------ | --------------------------- | ------------------------------------ |
| 実装         | `sklearn.decomposition.NMF` | `pyproject.toml` 登録済み            |
| K            | 5                           | AlphaImpact 同値                     |
| init         | `nndsvda`                   | 非負初期化                           |
| max_iter     | 400                         | `tol=1e-4`                           |
| random_state | 42                          | WF 再現                              |
| 行特徴       | `horse_nmf_course_aptitude` | **W[h] · H[c]**（当該行 course_key） |
| 任意列       | `horse_nmf_comp_0` … `_4`   | 馬側潜在因子 · Phase 2               |

**未観測 (h, c)**: W[h] と H[c] があれば内積。馬が snap に無い → aptitude = 全局平均 show 率。コース列が snap に無い → 列除外済み · 該当レースは **欠損 → 0 埋め禁止** · 全局平均で代入。

---

## 6. 出力列（Layer1 候補）

| 列名                        | 型    | Phase | 説明                          |
| --------------------------- | ----- | ----- | ----------------------------- |
| `horse_nmf_course_aptitude` | float | 1     | as-of NMF 内積スコア          |
| `horse_nmf_comp_0` … `_4`   | float | 2     | 馬ベクトル W（任意 ablation） |

**I1 確認（設計上）**

- 入力は **過去着順のみ** — 市場列なし → I1 適合（設計上）
- 実装後: `uv run task ci:layer1-pure-guard`

**既存列との関係**

| 既存列                     | 差分                                              |
| -------------------------- | ------------------------------------------------- |
| `horse_course_show_rate`   | 当該競馬場コース通算 — **NMF は全コース潜在構造** |
| `horse_distance_show_rate` | 距離帯 bin — NMF は **距離×芝/回り** 明示列       |
| `horse_turn_show_rate`     | 回り bin — 同上                                   |

Ablation: **+NMF** vs **baseline** vs **+NMF −horse_course_show_rate**（Phase 3）。

---

## 7. データソース

| 項目       | 正本                                                                                                 |
| ---------- | ---------------------------------------------------------------------------------------------------- |
| 着順・キー | `race_entries` — `horse_cd`, `course_cd`, `track_cd`, `distance`, `race_date`, `post_final_position` |
| フィルタ   | `data_division='7'` · 平地芝 `track_cd` 10–22                                                        |
| ローダ     | 新規 `load_horse_course_show_history(start, end)` または BT SQL                                      |
| モジュール | `src/vanguard/analysis/horse_course_nmf.py`（Phase 1 新規）                                          |

**DB 負荷**: 月次 snap × 106 列 × ~15k 馬 — Phase 1 は **1 年分スモーク**で fit 時間を計測してから full WF。

---

## 8. 実装フェーズ

| Phase | 内容                                  | 成果物                                                | Gate             |
| ----- | ------------------------------------- | ----------------------------------------------------- | ---------------- |
| **0** | 本計画 + 設計レビュー                 | 本ファイル · `exp_ai_nmf01_design_review_20260619.md` | **可決**         |
| **1** | 月次 as-of NMF + unit test（T-1/T-2） | `horse_course_nmf.py` · `test_horse_course_nmf.py`    | pytest **完了**  |
| **2** | `features.py` 統合 · guard            | 1 列 · `ci:layer1-pure-guard` PASS                    | I1 **完了**      |
| **3** | ablation TOML 2 本                    | baseline / +nmf                                       | **完了**         |
| **4** | evidence + slice 集計                 | `paper_benchmark_exp_ai_nmf01_20260619.md`            | logloss **FAIL** |

Phase 3 以降は **`profitability_runner` 長時間実行 = ユーザー許可必須**。

---

## 9. 実験プロトコル

| 項目    | 内容                                                                                                  |
| ------- | ----------------------------------------------------------------------------------------------------- |
| 実験 ID | EXP-AI-NMF-01                                                                                         |
| 対照    | 母 TOML（PR-01 baseline と同型）                                                                      |
| 処理    | + `horse_nmf_course_aptitude`（Phase 2 で comp 列は flag 制御）                                       |
| 指標    | Stage A: `mean_logloss_calibrated` · NDCG@3 · **slice**: 芝 & distance≥2000                           |
| 成功    | 全体 **≥1%** **or** 芝長距離 slice **≥2%** · NDCG@3 悪化 **≤0.01**                                    |
| 失敗    | 上記未達 · guard FAIL · リーク test FAIL                                                              |
| TOML 案 | `configs/backtest/layer1_pure/exp_ai_nmf01_baseline_20260619.toml` · `exp_ai_nmf01_nmf_20260619.toml` |

---

## 10. リスクと打ち切り

| リスク                        | 対策                       | 打ち切り条件                        |
| ----------------------------- | -------------------------- | ----------------------------------- |
| `horse_course_show_rate` 共線 | ablation −course_show      | SHAP 寄与 <1% · 符号不安定          |
| 月次 fit コスト               | 列フィルタ · max_iter 上限 | 1 snap 10 分超 — 四半期 snap に簡略 |
| 稀疏行列 · 新馬               | 平滑 + 全局平均代入        | 欠損率 >40%                         |
| AlphaImpact 数値再現不可      | Vanguard WF のみ           | 外部数値一致は非目標                |

---

## 11. Done 条件

1. 本ファイルが **コースキー + T-1/T-3 + K=5** で合議固定
2. Phase 1 実装 + リーク unit test PASS
3. EXP-AI-NMF-01 ablation evidence 起票
4. 採否は **層 A Gate 非代替**

---

## 12. 更新履歴

| 日付       | 内容                                         |
| ---------- | -------------------------------------------- |
| 2026-06-19 | Phase 4 完了 — ablation FAIL · evidence 起票 |
