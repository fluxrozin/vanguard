# 開催日カード位置別パフォーマンス: 初回オフライン結果（2026-04-22）

> **2026-04-23 以降の主題**: カード前半/後半より **`grade_label`（級）ごとの性能**を主レンズとする。`race_half` は交絡の整理・補助に留める。

## 1. 実施内容

[`race_number_intraday_performance_verification_plan_20260422.md`](race_number_intraday_performance_verification_plan_20260422.md) の **M1（全馬 logloss）**、**M0 近似（1 レース 1 点の単勝・1 番人気代理）**、**C3 近似（レース内オッズの正規化インバース・シャノンエントロピー平均）**を、`profitability_runner` 出力の `predictions.csv` に対して一括計算した。**DB 結合時**は級のみに集約した **`grade_m1_*` / `grade_m0_*`**（§2.1）も出力する。

**スクリプト**: [`scripts/analyze_intraday_race_card_performance.py`](../../../scripts/analyze_intraday_race_card_performance.py)

**定義**:

- `race_number`: `race_id` 末尾 2 桁を整数化（1〜18 外は除外）。
- `early_1_6` / `late_7_12`: 計画書どおり 6 までを前半。
- **1 番人気代理**: レース内で `popularity == 1` の馬（複数なら最安オッズ）、無ければ **最安オッズ**の馬を 1 点として単勝 100 円相当の回収（`win_payout` 合計 / (`n_races`×100)）。
- **前半 vs 後半の的中差**: 上記 1 点/レースについて **2×2 の Pearson カイ二乗**（帰無: 前半・後半で的中率に差がない）。

## 2. 入力データ（2 系統）

| ラベル | `predictions.csv` | 行数 / レース数 |
| --- | --- | --- |
| **c02 主軸近似** | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv` | 130,493 / 9,543 |
| **D2 異種スタック** | `artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/predictions.csv` | 129,523 / 9,471 |

成果物ディレクトリ:

- `artifacts/analysis/race_card_intraday/20260421-102151/`（`--with-grade-from-db` なし）
- `artifacts/analysis/race_card_intraday/20260421-075047/`
- `artifacts/analysis/race_card_intraday/20260421-102151_grade/`（**C1/C2**・DB 結合あり）

### 2.1 級主軸（`race_half` を集約・netkeiba 補完 grade・c02）

**目的**: 前半/後半に分割せず、**級ラベル別**に M1（全馬 logloss）と M0 近似（1 番人気代理）を並べる。スクリプトは `--with-grade-from-db` 実行時に **`grade_m1_logloss_by_grade_label.csv`** と **`grade_m0_favorite_proxy_by_grade_label.csv`** を出力する（`n_rows`≥200 / `n_races`≥40 の級のみ表記）。

**M1（logloss 昇順・同一 Run・補完後）**

| grade_label | n_rows | logloss |
| --- | ---: | ---: |
| G1 | 1,074 | **0.170** |
| 未勝利 | 48,061 | 0.192 |
| 2勝 | 6,543 | 0.207 |
| G3 | 2,806 | 0.208 |
| 1勝 | 29,759 | 0.210 |
| 新馬 | 13,739 | 0.214 |
| G2 | 1,516 | 0.220 |
| 3勝 | 26,295 | 0.220 |
| OP | 700 | 0.263 |

**M0 近似（1 番人気代理、`hit_rate` 降順）**

| grade_label | n_races | hit_rate | ROI_raw |
| --- | ---: | ---: | ---: |
| G1 | 65 | **36.9%** | 0.95 |
| 2勝 | 488 | 36.7% | 0.83 |
| 未勝利 | 3,395 | 35.5% | 0.78 |
| 1勝 | 2,189 | 33.0% | 0.81 |
| 新馬 | 1,039 | 32.4% | 0.77 |
| … | … | … | … |

**読み**: **級によって logloss の水準は明らかに違う**（重賞・未勝利・OP 等で難易度が変わる）。1 番人気代理の **的中率も級で並びが変わる**が、**G1 は母数が小さい**ので解釈は慎重に。以降の追試は **級固定の下で別因子（場・馬場・四半期）**を載せる方が、前半/後半のみの議論より筋が良い。

## 3. 結果要約（c02 主軸近似）

### 3.1 全馬 logloss（`pred_proba`・`target_win`）

| `race_half` | `n_rows` | logloss |
| --- | ---: | ---: |
| early_1_6 | 65,661 | **0.1989** |
| late_7_12 | 64,832 | 0.2127 |

**解釈（M1）**: 校正後周辺確率の意味で、**前半の方が後半より明らかに予測誤差が小さい**（当該 Run・当該モデル）。

### 3.2 四分割ビン別 logloss（参考）

| `race_bin` | `n_rows` | logloss |
| --- | ---: | ---: |
| R1_3 | 33,145 | **0.1919** |
| R4_6 | 32,516 | 0.2059 |
| R7_9 | 30,819 | 0.2175 |
| R10_12 | 34,013 | 0.2084 |

朝寄り（1〜3R）が最も良く、中盤 7〜9R が最も悪い傾向。

### 3.3 1 番人気代理（単勝 1 点/レース）

| `race_half` | `n_races` | `hit_rate` | `ROI_raw`（払戻合計÷(n×100)） |
| --- | ---: | ---: | ---: |
| early_1_6 | 4,775 | **35.06%** | 0.7858 |
| late_7_12 | 4,768 | 32.07% | **0.7972** |

**2×2 カイ二乗**（的中の有無）: χ² ≈ 9.43、`p` ≈ **0.0021**（前半の方が的中は多い）。

**解釈（M0 近似）**: **1 番人気の的中率は前半で有意に高い**一方、**単純回収率は後半の方がわずかに高い**（当たりは増えるがオッズ構造が異なるため。計画書 §1.1 の「当たりやすさと回収は別物」と整合）。

### 3.4 レース内オッズエントロピー（市場の集中の代理）

| `race_half` | `n_races` | mean `odds_entropy` |
| --- | ---: | ---: |
| early_1_6 | 4,775 | **1.869** |
| late_7_12 | 4,768 | **1.996** |

前半はエントロピーが低く、**インバースオッズ正規化分布がより尖っている**（1 強型に近い市場が多い、という読み方が可能）。

## 4. C1/C2（`races.grade_cd` 結合・2026-04-22 追試）

### 4.1 手順

- `races` から `race_id` 単位で `grade_cd` / `race_number` をバッチ取得し、`predictions` に **左結合**。
- `grade_cd` が **NULL または空**のレースは **`grade_unknown`** とし、マップ不能コードは `grade_other_code`（本 Run では 0 件）と **既存の「other」混同を避ける**。
- 成果物: `artifacts/analysis/race_card_intraday/20260421-102151_grade/`（`--with-grade-from-db` 実行）。

### 4.2 C1: `race_half` × `grade_label`（レース数）

`c1_race_half_x_grade_n_races.csv` より抜粋（列は一部省略）。

| race_half | grade_unknown | 3勝 | 新馬 | 未勝利 | All |
| --- | ---: | ---: | ---: | ---: | ---: |
| early_1_6 | **4,748** | 22 | **0** | 5 | 4,775 |
| late_7_12 | 2,223 | 1,982 | **176** | 10 | 4,768 |

**要点**:

1. **前半カードの大半は `grade_cd` が NULL**（= `grade_unknown`）。DB 上、NULL は早い R に偏る（別途 SQL で `race_number` 1〜6・`grade_cd` NULL が主因）。
2. **「新馬 = 前半」仮説は本データでは成立しない**: `grade_cd='L'`（新馬）は **176 レースすべてが後半**（当該 `predictions` の期間・対象場の並び）。JRA でも新馬戦は必ずしも 1〜3R ではないが、少なくとも **この母集団では前半に新馬が乗っていない**。
3. したがって、§3.3 の **全体の 1 番人気的中差（`p`≈0.002）**は、**クラス構成（NULL 多い前半 vs 重賞・級別が多い後半）の交絡**を強く含む。

### 4.3 C2: クラス内の前半 vs 後半（1 番人気代理の χ²）

`c2_favorite_early_late_chi2_by_grade.csv` より。

| grade_label | χ² | p-value | 備考 |
| --- | ---: | ---: | --- |
| **grade_unknown** | 1.35 | **0.24** | 前半 vs 後半で **的中率に有意差なし** |
| 3勝 | 1.35 | 0.25 | 前半セルは **22 レースのみ**で母数極小 |
| 新馬 | — | — | **前半 0 レース**のため検定不可 |

**解釈**: **「NULL grade が多い前半」に閉じて見ると、1 番人気代理の的中率の前半優位は統計的に消える**（`p`≈0.24）。全体の有意差は主に **後半にしか乗らない級別・重賞・新馬**といった **別母集団とのミックス**に由来する可能性が高い。

### 4.4 C2: クラス内 logloss（参考）

`c2_logloss_by_race_half_within_grade.csv` より、`grade_unknown` のみ抜粋。

| race_half | n_rows | logloss |
| --- | ---: | ---: |
| early_1_6 | 65,329 | **0.1989** |
| late_7_12 | 30,823 | 0.2067 |

**同じ `grade_unknown` 内でも、前半の logloss は後半より低い**。つまり **交絡を一部取り除いても「予測しやすさ（モデル）」軸の差は残る**一方、**人気の当たり方（1 番人気代理）**はクラス混合の説明が効きやすい、という二重性がある。

## 5. C1 再検証（`race_name_netkeiba` による grade 補完後・2026-04-23）

§4 は **`grade_cd` の DB 値のみ**（NULL は `grade_unknown`）。ここでは [`netkeiba_race_name_grade_cd_infer_20260423.md`](netkeiba_race_name_grade_cd_infer_20260423.md) の **`resolve_grade_cd`** を用い、**空の `grade_cd` を netkeiba 短名から補完**したうえで **C1/C2 を再計算**した。

**コマンド**（いずれも `--with-grade-from-db --fill-grade-from-netkeiba-name`）:

- c02 主軸近似 → `artifacts/analysis/race_card_intraday/20260421-102151_nk_grade_fill/`（`netkeiba_fill_n_races` = **6,971**）
- D2 異種スタック → `artifacts/analysis/race_card_intraday/20260421-075047_nk_grade_fill/`（**6,920**）

### 5.1 C1 交差表（レース数・c02 主軸）

`c1_race_half_x_grade_n_races.csv` より（列は主要級のみ転記、末尾 `All` は行・列マージン）。

| race_half | 1勝 | 3勝 | OP | 新馬 | 未勝利 | All |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| early_1_6 | 589 | 22 | 63 | **862** | **3,239** | 4,775 |
| late_7_12 | 1,600 | 1,982 | 2 | **177** | **156** | 4,768 |
| All | 2,189 | 2,004 | 65 | 1,039 | 3,395 | 9,543 |

**読み替え（§4 との対照）**:

- **`grade_unknown` セルは消滅**（補完後ラベル集合に含まれない）。
- **前半は未勝利・新馬・1勝クラスが大半**（特に未勝利 3,239 / 前半 4,775 ≈ 68%）。**新馬も前半 862 に分散**し、§4.2 の「新馬は後半のみ」は **NULL `grade_cd` の付け方に起因した假象**だった。
- **後半は級別・重賞（G1〜G3）・多勝クラスが相対的に多い**従来のイメージと整合。

### 5.2 C2（級別ごとの 1 番人気代理・前半 vs 後半 χ²、c02）

`c2_favorite_early_late_chi2_by_grade.csv` より。

| grade_label | χ² | p-value |
| --- | ---: | ---: |
| 1勝 | 0.081 | **0.78** |
| 3勝 | 1.35 | 0.25 |
| **新馬** | 4.41 | **0.036** |
| 未勝利 | 2.88 | 0.089 |

**解釈**: **1 勝クラスでは前半/後半の的中差は有意でない**一方、**新馬だけは前半の方が 1 番人気代理の的中が高い**（`p`≈0.036）。未勝利は **10% 未満の周辺有意**で、サンプル再分割や FDR 併記が望ましい。

### 5.3 C1 派生: logloss（`race_half` × `grade_label`、c02）

`c1_logloss_by_race_half_and_grade.csv` より抜粋（`n_rows` ≥ 600 のセルのみ）。

| race_half | grade_label | n_rows | logloss |
| --- | --- | ---: | ---: |
| early_1_6 | 未勝利 | 45,626 | 0.1924 |
| late_7_12 | 未勝利 | 2,435 | **0.1891** |
| early_1_6 | 新馬 | 11,375 | 0.2105 |
| late_7_12 | 新馬 | 2,364 | 0.2289 |
| early_1_6 | 1勝 | 7,689 | 0.2152 |

**注意**: 補完後も **同じ級ラベル内の前半 vs 後半の母数は極端に偏る**（例: 未勝利は大半が前半）。**後半セルの logloss が良く見える**のは、単に **テスト行数が少ない後半サブセット**の影響もあり得る。

### 5.4 D2 異種（再検証の再現性）

`20260421-075047_nk_grade_fill/` の C1 は c02 と同型のマージン（未勝利・新馬の前半偏在）。C2 の **新馬** χ² `p`≈**0.040**（c02 の 0.036 と同帯）。

### 5.5 フェーズ S（層別の頑健性・2026-04-23）

計画書フェーズ S に沿い、`--with-grade-from-db`（netkeiba 補完可）時に DB から **`course_cd`・`race_date`・`track_cd`** を追加取得し、**1 番人気代理の前半 vs 後半 χ²** を層別に再計算した。成果物は各 `*_nk_grade_fill/`（および `_grade/`）直下の **`s1_favorite_chi2_stratified.csv`**。

- **層の定義**: `stratum_course_cd`（場コード）、**暦四半期** `Q1`–`Q4`（年をまたいでプール）、**芝 / ダート / 障害**（`track_cd` を `features._encode_track_type` と同型に `<30`・`30-49`・`>=50` で粗分類）。
- **FDR**: 同一 `stratum_col` かつ同一 `grade_filter` の行について、raw `p_value` に **Benjamini–Hochberg** を適用した値を `p_value_bh_fdr` に記載（例: 場コード 9 層の新馬に対して一斉補正）。
- **退化表**（前半または後半が空で χ² 不可）の層は **行を出さない**。

**新馬のみ（c02、`s1_favorite_chi2_stratified.csv` 抜粋）**

| stratum_col | stratum | p (raw) | p (BH) |
| --- | --- | ---: | ---: |
| stratum_surface | 芝 | **0.036** | **0.036** |
| stratum_quarter | Q2 | 0.058 | 0.230 |
| stratum_course_cd | 05 | 0.040 | 0.321 |

**読み**: §5.2 の「新馬で全体として周辺有意」は、**芝の新馬に限定しても同程度の raw p** が出る一方、**場コードを 9 本立てした補正後**ではいずれも **0.05 を下回らない**（最も低い BH は 05 の **0.32**）。**多重比較を踏まえると「場固有の安定した優位」までは言えない**が、**芝・新馬サブセットでは現データでも差の方向は残る**、という整理になる。

**全級（`grade_filter=ALL`）**は級別混合のため新馬単独とは別物だが、参考として **Q1** と **Q4**、および **`course_cd=06`** で全体の前半/後半 χ²の raw p が小さめ（詳細は CSV）。運用解釈は **M2（`profitability_runner`）**へ接続してから行う。

**D2**: 芝・新馬の raw `p`≈**0.040**（c02 と同帯）。BH は芝層が 1 本のため raw と一致。

### 5.6 M2（`bets_detail`・運用ポリシー一致・2026-04-23）

計画書 M2 に沿い、**`profitability_runner` が実際に採用した買い目行**（同一ランの `bets_detail.csv`）に `race_half` を付与して集計した。スクリプトは **`--include-m2-from-run-dir`**（`predictions.csv` と同じディレクトリの `bets_detail.csv`）または **`--m2-bets-detail <path>`** で有効化する。

**c02 主軸近似**（`unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/`）:

| 指標 | 値 |
| --- | --- |
| M2 ベット行数 | **236**（全レース行 130k に対し極小） |
| 前半 vs 後半 **bet 行の的中** χ² | `p` ≈ **0.96**（`m2_early_late_bet_hit_chi2.json`） |

`m2_by_race_half.csv`（投下額ベース ROI）:

| race_half | n_bets | roi_on_stake | hit_rate |
| --- | ---: | ---: | ---: |
| early_1_6 | 138 | **0.143** | 0.101 |
| late_7_12 | 98 | 0.124 | 0.112 |

**解釈**: **EV 閾値・1 レースあたり上限付きの「買う行」**では、カード前半/後半の **的中率に有意差は出ない**。M1 の 1 番人気代理で見えていた前半優位は、**運用で残る母集団では薄まる／別の交絡**として整理するのが妥当。級別内訳（`m2_by_race_half_and_grade.csv`）は **新馬 early が n=16** などセルが極小で、ROI は外れ値に敏感なため **単独の運用判断材料にはしない**。

**D2 異種**（同コマンド・`20260421-075047_nk_grade_fill`）: M2 ベット数はより少なく、前半/後半 χ² `p`≈**0.26**。

**層別 M2（`m2_s1_bet_hit_chi2_stratified.csv`）**: ベット母数が少ないため、場・四半期で **表がほぼ空**に近い。ベット数が増えるランや閾値で再掲すること。

### 5.7 M2（`portfolio_bets`・券種フィルタ・2026-04-23）

**`portfolio_simulator` の `portfolio_bets.csv`** も `--m2-bets-detail` で読める（必須列: `race_id`, `bet_amount`, `profit`, `is_hit`）。複合券を混ぜない比較には **`--m2-bet-type-filter win`**（カンマ区切りで複数可）を推奨する。

**例**（`artifacts/portfolio_opt/p44_proxy_split20250401/stage2_c02/portfolio_out/portfolio_bets.csv`、単勝のみ）:

| 指標 | 値 |
| --- | --- |
| M2 行数（win のみ） | **2,500** |
| 前半 vs 後半 **的中** χ² | `p` ≈ **0.23**（`m2_early_late_bet_hit_chi2.json`） |

`m2_by_race_half.csv`（抜粋）:

| race_half | n_bets | roi_on_stake | hit_rate |
| --- | ---: | ---: | ---: |
| early_1_6 | 1,410 | -0.224 | 0.072 |
| late_7_12 | 1,090 | -0.119 | 0.086 |

**解釈**: **profitability_runner の `bets_detail`（§5.6）**と同様、**カード位置だけでは「買い目行の的中」に安定した差は出ない**一方、ポートフォリオでは母数が増え **層別表（`m2_s1_bet_hit_chi2_stratified.csv`、DB+netkeiba 補完時）**が埋まりやすい。Q2・ALL の raw `p`≈0.055 は **BH 後 0.22** 程度で、ここでも多重比較下では断定しにくい。

成果物ディレクトリ例: `artifacts/analysis/race_card_intraday/p44_stage2_c02_portfolio_m2_win/`（フィルタ無しの全券種は比較目的に合わないことが多いので、分析では win 等を明示する）。

### 5.8 級固定の M2 内訳と層別（場・芝ダ・四半期・2026-04-23）

計画 [`race_number_intraday_performance_verification_plan_20260422.md`](race_number_intraday_performance_verification_plan_20260422.md) **§0** の「級を固定したうえでの場・芝ダ・四半期」「M2 の級別内訳」を、**同一スクリプト**で埋めた。`--with-grade-from-db`（netkeiba 補完可）で M2 行に `grade_label` と `stratum_*` が付いたとき、次を追加出力する（`n_bets`≥15 の (級, 層) セルのみを層別 CSV に含む）。

| 成果物 | 内容 |
| --- | --- |
| `m2_by_grade_label.csv` | **`race_half` を跨いで**級別に集約した `n_bets`・`roi_on_stake`・`hit_rate` |
| `m2_by_grade_and_surface.csv` | 級 × **芝 / ダート / 障害** |
| `m2_by_grade_and_quarter.csv` | 級 × **暦四半期 Q1–Q4**（`race_date_db` またはチケット CSV の `race_date`） |
| `m2_by_grade_and_course_cd.csv` | 級 × **`course_cd`**（場コード） |

**c02・`bets_detail`（236 行・`20260421-102151_nk_grade_fill/`）**: `m2_by_grade_label.csv` は参考程度。**新馬 n=17** で ROI が外れ値に引っ張られる（単発的中の影響）。級×場 CSV は **`n_bets`≥15** のセルが **未勝利に限り 3 場**しか残らず、**「場ごとの安定した優位」までは主張しない**。

**`portfolio_bets`・単勝のみ（2,500 行・`p44_stage2_c02_portfolio_m2_win_nk_grade_fill/`）**: 級別母数が読める。**`m2_by_grade_label.csv`**（抜粋・投下額ベース ROI）:

| grade_label | n_bets | roi_on_stake | hit_rate |
| --- | ---: | ---: | ---: |
| 未勝利 | 1,031 | −0.212 | 0.076 |
| 1勝 | 526 | −0.118 | 0.086 |
| 新馬 | 287 | −0.083 | 0.084 |
| G1 | 20 | **+0.862** | 0.15 |

**級 × 芝ダ（同ディレクトリ `m2_by_grade_and_surface.csv`）**: 未勝利は **芝 927 行で ROI −0.31**、**ダート 104 行で ROI +0.63** と二極化しており、**級ラベルだけでは説明できない馬場セグメント差**が乗っている（多重検定・選択バイアス未調整のため運用採否はしない）。

**読み**: 計画 §0 の伸ばし方は **オフライン証跡として満たした**。カード前半/後半の議論より、**級と芝ダ・場コードの方が M2 のばらつき説明に効く**一方、**閾値・ポートフォリオ重みの変更根拠にはまだしない**（§8.4 と同旨）。

## 6. 結果要約（D2 異種スタック）

傾向は c02 と同型。

| 観点 | early_1_6 | late_7_12 |
| --- | ---: | ---: |
| logloss | **0.2078** | 0.2197 |
| 1 番人気代理 hit_rate | **35.22%** | 32.08% |
| 1 番人気代理 ROI_raw | 0.7892 | **0.7967** |
| mean odds_entropy | **1.869** | 1.997 |
| χ²（前半 vs 後半 的中） | `p` ≈ **0.0013** | |

## 7. 限界と次ステップ

1. **本補完は分析用**: `races.grade_cd` の **ETL 本流への書き戻し**は未実施（[`netkeiba_race_name_grade_cd_infer_20260423.md`](netkeiba_race_name_grade_cd_infer_20260423.md) §3.2）。恒久利用時は誤推定とロールバック方針が必要。
2. **場別・四半期（フェーズ S）**: **§5.5**（1 番人気代理 χ²）に加え、**§5.8** で **級固定の M2×層**（`m2_by_grade_*.csv`）を実施済み。残りは **事前登録した ROI 対比**や **回帰（共変量としての race_half / 馬場）**など、仮説が固まった段階の追加実験。
3. **運用 M2**: **`bets_detail`（§5.6）**と **`portfolio_bets`（§5.7）**の経路を集計済み。**本番週次の `mvp_weekly` 系**や閾値グリッドの系統的スイープは未実施。
4. **CLI**: `uv run python scripts/analyze_intraday_race_card_performance.py --predictions <path> [--include-m2-from-run-dir] [--m2-bets-detail <path>] [--m2-bet-type-filter win] [--with-grade-from-db] [--fill-grade-from-netkeiba-name]`（`--m2-bets-detail` は `portfolio_bets.csv` 可・§5.7）。**§5.8** の級固定 M2 は **`--with-grade-from-db`** 時に M2 入力があると自動出力（`run_meta.json` の `m2_grade_breakdown_artifacts`）。

## 8. 検証クロージャ（計画 §7 対応・2026-04-23）

**目的**: 計画書 [`race_number_intraday_performance_verification_plan_20260422.md`](race_number_intraday_performance_verification_plan_20260422.md) §7 のチェックリストを、**証跡 1 枚（本書 + 成果物ディレクトリ）**で満たす。

### 8.1 再現用メタデータ

| 項目 | 内容 |
| --- | --- |
| 主軸 Run（c02 近似） | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv` |
| 対応 TOML（正本の一例） | `configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml` |
| 分析スクリプト | `scripts/analyze_intraday_race_card_performance.py` |
| 級補完・層別の成果物例 | `artifacts/analysis/race_card_intraday/20260421-102151_nk_grade_fill/`（**§5.8**: `m2_by_grade_*.csv` を含む） |
| `race_number` | `race_id` 末尾 2 桁を整数化。**1〜18 外は除外**（スクリプト内）。地方・海外の追加除外ルールは本 Run の母集団では未適用（`predictions` 由来の範囲）。 |
| コミット（証跡記録時点の例） | `76e105ca7de2bc1eaac581e85067ef6a341d8eca`（再実行時は `git rev-parse HEAD` を差し替え） |

### 8.2 実施範囲（M0 / M1 / M2）と主仮説の帰結

| 層 | 実施 | 主な結論（カード位置仮説） |
| --- | --- | --- |
| **M1** | 全馬 logloss（`race_half`・ビン・**級のみ** `grade_m1_*`） | 全体では前半が良いが、**級・欠損と交絡**。級主軸では **級で logloss 水準が明らかに異なる**（§2.1）。 |
| **M0 近似** | 1 番人気代理、`race_half`・級（`grade_m0_*`） | DB 欠損時は **級内では前半優位が消えやすい**；補完後は **新馬のみ**周辺有意など（§5.2）。 |
| **M2** | `bets_detail`（§5.6）・`portfolio_bets` win（§5.7） | **運用で残る行**では前半/後半の的中差は **実質支持されない**（`p` 高い）。 |

**カード前半 vs 後半が「当たりやすい」という素朴仮説**について: **オフライン検証としては打ち切り可能**（交絡の説明・M2・級主軸への移行で代替仮説が立った）。

### 8.3 事前登録対比（級主軸・`grade_primary_contrasts.json`）

スクリプトが **コード固定**の対比を JSON に出力する（`--with-grade-from-db`・`predictions` あり）。

- **logloss（対 未勝利）**: 新馬 **+0.021**、1勝 **+0.018**、OP **+0.071**（いずれも先頭級の logloss が高い＝当該 Run では未勝利より当てにくい水準）。
- **1 番人気代理の 2×2 同質性（対 未勝利）**: 新馬 vs 未勝利 `p`≈**0.073**、1勝 vs 未勝利 `p`≈**0.055**。**Bonferroni（k=2, α/2=0.025）**ではいずれも **0.025 を下回らない**。

### 8.4 次アクション（採否ではなく「追加実験が必要か」）

| トピック | 方針 |
| --- | --- |
| **特徴に `race_number` を入れる** | **本検証だけでは採用判断しない**（交絡が残る）。入れるなら級・場と **交互作用の事前設計**が別途必要。 |
| **前半だけ閾値を変える** | **本データでは優先度低し**（M2 で位置差が弱い）。やるなら級別 M2 とセット。 |
| **級のメカニズム** | logloss 差を「実力差」と結論しない（既述）。**能力系分散・キャリブ**は **別タスク**。 |
| **本番週次 `mvp_weekly`** | M2 の **別経路**として未実施。必要ならパス正本化後に同スクリプトへ接続。 |

---

**宣言**: **「同一開催日のカード前半 vs 後半が的中・回収で優位」という検証目的については、本書と `20260421-102151_nk_grade_fill/`（および §5–§7 で引用した関連成果物）の範囲で **計画 §7 のチェックリストを満たし、オフライン検証を完了**とする。計画 **§0** の追加項目（**級固定下の M2×場・芝ダ・四半期**）は **§5.8** および上記成果物ディレクトリの **`m2_by_grade_*.csv`** までで **同じくオフライン完了**とする。**級・運用・メカニズム**のうち、**本番ルール変更や特徴投入**は **§8.4** のとおり継続調査枠に残す。

## 9. 改訂履歴

| 日付 | 内容 |
| --- | --- |
| 2026-04-22 | 初回（スクリプト追加・2 本の `predictions` で計算・要約） |
| 2026-04-22 | §4 追加: DB `grade_cd` 結合・C1/C2・`grade_unknown` 分離・新馬の R 配置の事実整理 |
| 2026-04-23 | **§5 追加**: netkeiba 補完後の C1/C2 再検証（`_nk_grade_fill` 成果物・解釈更新） |
| 2026-04-23 | **§5.5 追加**: フェーズ S（`course_cd`・四半期・芝/ダ/障害の層別 χ² と BH）、`s1_favorite_chi2_stratified.csv` |
| 2026-04-23 | **§5.6 追加**: M2（`bets_detail`・`--include-m2-from-run-dir` / `--m2-bets-detail`）、`m2_*.csv` / `m2_early_late_bet_hit_chi2.json` |
| 2026-04-23 | **§5.7 追加**: M2（`portfolio_bets`・`--m2-bet-type-filter`・CSV 内 `grade_cd` からの級ラベル） |
| 2026-04-23 | **冒頭・§2.1**: 主レンズを級に移す旨。`grade_m1_*` / `grade_m0_*` 成果物 |
| 2026-04-23 | **§8 / §9**: 検証クロージャを **§8**、改訂履歴を **§9** とし、計画 §7 の参照先と節順を一致させる。 |
| 2026-04-23 | **§5.8**: 計画 §0 拡張（級固定の M2×場・芝ダ・四半期）を `m2_by_grade_*.csv` で実装・再集計。§7・§8 の宣言を更新。 |
