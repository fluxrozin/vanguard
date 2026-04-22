# 開催日カード位置（1〜6R vs 後半）と的中・回収の検証計画（2026-04-22）

## 0. 分析焦点の移行（2026-04-23）

当初は **同一開催日の前半 vs 後半**を主軸に置いたが、オフライン結果では **`race_half` と級構成の交絡**が大きいことが分かった。以降の整理では **主題を「級（`grade_label` / `grade_cd`）ごとの市場・校正・運用の差」**に置き、**`race_half` は補助軸**（交絡の説明・感度分析）とする。

**正本となる集計（スクリプト）**: `--with-grade-from-db`（netkeiba 補完可）時の **`grade_m1_logloss_by_grade_label.csv`**（全馬 logloss・級のみ集約）と **`grade_m0_favorite_proxy_by_grade_label.csv`**（1 番人気代理・級のみ集約）。既存の `c1_*`（前半×級の交差表）は交絡可視化用として残す。

**§0 拡張（級固定 × 場・芝ダ・四半期 × M2）**: **2026-04-23 完了**。`--with-grade-from-db` かつ M2 行に `grade_label` と層列が付くとき、スクリプトが **`m2_by_grade_label.csv`**（級別に `race_half` をプールした ROI・的中率）および **`m2_by_grade_and_surface.csv` / `m2_by_grade_and_quarter.csv` / `m2_by_grade_and_course_cd.csv`**（各層で `n_bets`≥15 のセルのみ）を出力する。要約・解釈の正本は [`race_number_intraday_verification_results_20260422.md`](race_number_intraday_verification_results_20260422.md) **§5.8**。`run_meta.json` の **`m2_grade_breakdown_artifacts`** にファイル名を列挙する。

---

## 1. 仮説と問いの言い換え

**体感仮説**: 同一開催日のうち、**前半（目安 1〜6R）**のレースの方が、**後半（7R 以降）**より **的中率**や **回収率（ROI）**が高い。

本計画では、次の **3 層**に分けて別々に答える（混同すると結論が壊れる）。

| 層 | 問い | 解釈の注意 |
| --- | --- | --- |
| **M0: 市場・結果のみ** | カード位置別に、**単純な勝ちやすさ**（例: 1 人気の単勝回収、全馬の勝率分布）は前半と後半で違うか。 | **モデル無関係**。データ生成過程（前半に新馬・未勝利が寄る等）の差かもしれない。 |
| **M1: モデル校正** | 同一モデル・同一特徴で、`race_number` ビン別の **logloss / Brier** は違うか。 | 「当たりやすい」ではなく **確率の当たり方**の話。 |
| **M2: 運用ポリシー** | **固定した賭けルール**（例: `profitability_runner` の `[strategy]`、または週次ポートフォリオ相当）で実際に買うレースについて、前半 vs 後半で **ROI・的中率・件数**は違うか。 | **閾値・券種・1 日あたり上限**と相互作用する。前半だけ件数が少ないと偶然が効く。 |

### 1.1 メカニズム仮説: 新馬戦などで「実力差が大きく予測しやすい」

**仮説（ユーザー案）**: 前半には **新馬戦**などが置かれやすく、出走馬の **真の実力差（分散）が大きい** → 結果が **強い馬に寄りやすい** → **予測誤差が小さい／的中しやすい**（少なくとも「勝ち筋が単純」）のではないか。

**整理**:

- **「当たりやすい」には二系統ある**。(a) **モデル**の logloss が良い＝確率が当たりやすい、(b) **市場**で人気が決まりやすく **1 人気が勝ちやすい**（回収は別。低オッズで回収が伸びないこともある）。
- **カード位置は直接の因果ではなく交絡の可能性が高い**。JRA では **新馬・未勝利が 1〜3R 付近に寄ることが多い**一方、**必ずしも前半＝新馬ではない**（場・季節・別定で後半に新馬がある例、後半に重賞がある例もある）。
- したがって本検証では、**前半 vs 後半の差**と **「新馬・未勝利フラグ」やクラス別の差**を **同時に可視化**し、可能なら **クラス固定の下で race_number を見る**（下記 §3.0・フェーズ C）。

---

## 2. データ定義（正本）

### 2.1 `race_number`（レース番号）

- **DB / 契約**: `races.race_number`（整数）。`race_id` は `…JJRR` 形式で **末尾 2 桁がレース番号**に対応する（[`docs_jvstable/database/tables-races.md`](../../../docs_jvstable/database/tables-races.md)、アプリ側の抽出例: [`scripts/niche_market_analysis.py`](../../../scripts/niche_market_analysis.py) 143–144 行付近）。
- **本検証での「開催日内の順序」**: JRA 中央の通常開催では、**同一 `race_date` + `course_cd` の `race_number` がカード上の R 順**として用いる（地方・海外・特殊開催はスコープ外とするか、別節で除外ルールを明示する）。

### 2.2 ビン分割（既定案）

体感「1〜6R」を検証しつつ、後半を粗く見る。

| ビン ID | 範囲 | 備考 |
| --- | --- | --- |
| `R1_3` | `race_number` ∈ [1, 3] | 朝寄り |
| `R4_6` | [4, 6] | ユーザー仮説の前半コア |
| `R7_9` | [7, 9] | 中盤 |
| `R10_12` | [10, 12] | 終盤（開催によっては 11 まで等あり得る） |
| `OTHER` | 上記以外 | データ品質・海外 ID 等の退避用 |

**集計用の簡易二分**（既存スクリプトとの整合）: `race_number <= 6` を **前半**、`>= 7` を **後半**（[`scripts/niche_market_analysis.py`](../../../scripts/niche_market_analysis.py) 353–356 行の `race_half` と同型）。本計画の**一次比較**はこの二分、**二次比較**は上表の 4 ビン。

### 2.3 母集団の固定

- **期間**: 検証ごとに `[train_start, test_end]` を 1 行で固定し、Walk-Forward の折をまたぐ集計をする場合は **テスト区間のみ**に限定するか、折ラベルを列に残す。
- **券種・戦略**: 「運用に近い」なら **1 条件に固定**（例: 単勝・`ev_threshold` 固定・`max_bets_per_race=1`）。複数格子をまたぐと **多重検定**が増える。

---

## 3. 交絡因子（必ず記述する）

次は **前半・後半の差を装う**典型なので、可能なら **層別**または **回帰の共変量**として扱う。

### 3.0 「新馬＝予測しやすい」をどう検証するか（§1.1 の検算）

**目的**: 「前半が有利」が **クラス構成の差**で説明できるか、**race_number 固有の残差**が残るか。

| 手 | 内容 | 解釈 |
| --- | --- | --- |
| **C1: 交差表** | `race_half`（前半/後半）× `grade_label`（または `grade_cd` の粗いビン）の **セル件数**と、各セルの **M2（ROI）・M1（logloss）** | 前半優位が **新馬セルに閉じる**なら、主因はカード位置ではなく **クラス**に近い。 |
| **C2: クラス内比較** | 例: **`grade_label == "新馬"` のレースだけ**で `race_number` ビン（1–3 vs 4–6 など）を比較、または **新馬以外**でも同様 | クラスを固定しても **位置差**が残るなら、時刻・馬場変化・別の交絡を疑う。 |
| **C3: 「実力差」の代理指標** | レース内で利用可能なら: 出走馬の **能力系特徴**（例: 過去実績系が付く馬のみのレースでは標準偏差）、または **単勝オッズの逆数（支持率）のエントロピー／1 人気確率**のレース平均を `race_half` で比較 | **分散が大きい＝二極化**が前半に偏るなら §1.1 と整合。オッズは市場の読みなので **「真の実力差」とは別物**であることを注記する。 |
| **C4: モデル vs 市場** | M1 で **モデル logloss**、M0 で **1 人気的中率**を並記 | 市場だけが前半で尖り、**モデル改善がゼロ**なら「予測しやすい」の主語は **モデルではなく市場単純化**かもしれない。 |

1. **クラス構成**: 新馬・未勝利が朝に寄る場・季節がある → `grade` / `qualification` の分布をビン別に表で出す（**C1 はここを定量版として必須に近い扱い**とする）。
2. **頭数・距離・馬場・芝ダ**: 既存特徴と同じカテゴリをビン別集計（[`scripts/niche_market_analysis.py`](../../../scripts/niche_market_analysis.py) の `track_type_label` 等と同型）。
3. **重賞・別定**: 特定 R に G1 が集中すると後半だけ回収が跳ぶ等 → `grade_cd` または重賞フラグで **感度分析**（重賞除外ラン）。
4. **件数**: 前半に賭けが偏らない限り、**後半の方がベット母数が小さい**と CI が広い → **Wilson 区間**や **bootstrap** を併記。
5. **時刻**: 本計画では `race_number` を主軸とするが、**開催時刻**が利用可能なら補助共変量として将来拡張可能（スコープ外でもよい）。

---

## 4. 検証フェーズ（実施順）

### フェーズ 0: 記述統計とデータ健全性

1. **`race_date` × `course_cd` あたりの `race_number` 最大値**のヒストグラム（「12R ない日」の頻度）。
2. ビン別の **レース数・出走頭数・的中可能ベット数**（M2 で使う賭けルールを先に決めるなら、そのルールで「買った行」数）。

**成果物**: 表 1〜2 と、明らかな欠損・異常 `race_id` の有無。

### フェーズ M0: 市場ベースライン（モデルなし）

- 例: 各レースで **1 人気の単勝**を常に 100 円買ったと仮定した回収、または **全出走馬の勝率**（位置別に「勝ちやすいコースが前半に寄る」かの粗い見立て）。
- **目的**: 「モデルが前半で強い」のか「**前半がそもそも当たりやすい市場**」なのかを切り分ける。

**データソース**: DB の `race_entries` + オッズ／払戻（既存ローダ・`build_backtest_dataframe` 系と整合するパスを証跡に書く）。

### フェーズ M1: モデル品質（校正）の位置別

- 入力: 既存の **`predictions.csv`**（Walk-Forward テスト折）に `race_number` を付与（`race_id` 末尾 2 桁で可。列が無い場合はジョインまたは導出）。
- 指標: **ビン別 logloss / Brier**（二値 `target_win`）。必要なら **キャリブ後**列があれば併記。
- **目的**: 体感が **「買い目の幸運」**ではなく **校正品質や難易度の系統差」**に対応するかの切り分け。

### フェーズ M2: 運用ポリシー一致の ROI・的中率

- 入力: **`profitability_runner`** のシナリオ出力、または **`portfolio_simulator`** 経由のチケット行（いずれも **`race_id` または `race_date`+場**が残る経路を正本化）。
- 手順: フェーズ 0 と同一の **`race_number` 導出** → ビン別に **ROI、的中率、`n_bets`、1 日あたり損益の分散**。
- **目的**: ユーザーが最初に感じている **「運用での回収」**に最も近い。ここで初めて「前半だけ閾値を変えるべきか」等の議論に接続できる。

### フェーズ C: 条件付き（§1.1・§3.0）

- **C1 交差表**と **C2 クラス内比較**を、フェーズ 0 の記述統計の直後に置く（表が薄い場合は実施順を前倒ししてよい）。
- **C3** はオッズ列が揃う `predictions` / バックテスト DF で実施可能な範囲から。解釈は「市場の集中」と注記する。

### フェーズ S: 頑健性（必須に近い）

1. **層別再現**: `course_cd`（または広い地方グループ）、`track_type`（芝/ダ）、**四半期**で M2 を繰り返し、前半優位が **どの層で一貫するか**を見る。
2. **多重検定**: ビンを複数切る場合は **Benjamini–Hochberg FDR** 等（[`scripts/niche_market_analysis.py`](../../../scripts/niche_market_analysis.py) 冒頭コメントの方針と整合）。
3. **二項比較**: 的中率の差は **フィッシャー正確検定**または **score 検定**（`n_bets` が大きい場合は正規近似）で **効果量（差のポイント）+ p 値**を併記し、**p だけで判断しない**。

---

## 5. 既存コードとの接続（再利用）

| 資産 | 用途 |
| --- | --- |
| [`scripts/niche_market_analysis.py`](../../../scripts/niche_market_analysis.py) | `race_half`（1–6 vs 7–12）でのスライスと ROI 集計の**雛形**。Walk-Forward は本番主軸と異なる簡略モデルなので、**結論の正本は `profitability_runner` 系**と明記する。 |
| `build_backtest_dataframe` / `predictions.csv` | M1 の入力母集団。 |
| `profitability_runner` / `portfolio_simulator` | M2。`[strategy]` を固定し証跡に TOML パスを残す。 |

**推奨**: 本番主レーンの解釈に直結させるなら、**新規の薄い分析スクリプト**（例: `scripts/analyze_performance_by_race_number.py`）を 1 本足し、入力は **固定版 `predictions.csv` または週次の購入ログ相当**を引数に取る。実装は本計画の **実走フェーズ**で着手し、本書にコマンド例を追記する。

---

## 6. 採否・解釈のルール（あらかじめ書く）

1. **M0 で前半だけ明らかに有利**なら、モデル以前に **「その時間帯のレースを買う戦略」**の話になり得る（特徴・モデル改修とは別トラック）。
2. **M0 は無差・M2 だけ前半有利**なら、**閾値・校正・特徴の時間帯バイアス**（データリークではなく構成差）を疑う。
3. **M1 で前半の logloss だけ良い**なら、**難易度が違う**可能性が高い → M0 の層別と突き合わせる。
4. **いずれの層でも再現しない**なら、体感は **小サンプル・記憶バイアス**の可能性を正面から記録する（それも有用な結論）。

---

## 7. 成果物チェックリスト（証跡 1 枚に載せる内容）

本節の充足状況は [`race_number_intraday_verification_results_20260422.md`](race_number_intraday_verification_results_20260422.md) **§8** に集約する。

- [x] 使用した **期間・TOML / predictions パス・コミットハッシュ**（再現用）… §8.1
- [x] `race_number` 導出式と **除外ルール**（地方・データ区分など）… §8.1
- [x] 表: ビン ×（レース数、`n_bets`、的中率、ROI、logloss 任意）… 結果 MD §3–§6・成果物 CSV
- [x] **M0 / M1 / M2** のどこまで実施したか… §8.2（カード位置主仮説は M0/M1 まで本筋、M2 は `bets_detail` / `portfolio_bets` 経路）
- [x] 層別（場・芝ダ・四半期）の **要約 1 段落**… 結果 MD §5.5（1 番人気代理 χ²）および **§5.8**（級固定の M2 集計）
- [x] 統計: **未補正 p 値と FDR 後**（複数比較した場合）… §5.5（BH）・§5.7 併記、級の事前対比は **§8.3**・`grade_primary_contrasts.json`（Bonferroni）
- [x] **次アクション**を **採否ではなく**「追加実験が必要か」で書く… §8.4

---

## 8. スコープ外（本計画ではやらないこと）

- **因果**: 「前半に買えば儲かる」を因果と主張するには、**反実仮想**やより厳密なデザインが必要。本計画は **条件付きの記述・予測誤差・運用プロキシ**に留める。
- **リアルタイム運用ルールの即変更**: 数値が出ただけで **`best_portfolio_config.toml` や閾値を変えない**（合議・`methodology-and-metrics.md` の手順に従う）。

---

## 9. 改訂履歴

| 日付 | 内容 |
| --- | --- |
| 2026-04-22 | 初版（M0/M1/M2 分離、ビン、交絡、手順、既存スクリプト接続、成果物チェックリスト） |
| 2026-04-22 | §1.1・§3.0・フェーズ C 追加（新馬・実力差メカニズムとクラス内比較・代理指標） |
| 2026-04-22 | **初回オフライン結果**: [`race_number_intraday_verification_results_20260422.md`](race_number_intraday_verification_results_20260422.md)（`scripts/analyze_intraday_race_card_performance.py`・`artifacts/analysis/race_card_intraday/`） |
| 2026-04-22 | **C1/C2 追試**（`--with-grade-from-db`）: 同結果 MD §4・`artifacts/analysis/race_card_intraday/20260421-102151_grade/` |
| 2026-04-23 | **`race_name_netkeiba` による `grade_cd` 補完**: [`netkeiba_race_name_grade_cd_infer_20260423.md`](netkeiba_race_name_grade_cd_infer_20260423.md)・`src/vanguard/analysis/netkeiba_grade_infer.py`・分析スクリプト `--fill-grade-from-netkeiba-name`・成果物 `.../20260421-102151_nk_grade_fill/` |
| 2026-04-23 | **フェーズ S（層別 χ² + BH）**: スクリプトが `s1_favorite_chi2_stratified.csv` を出力。記録は [`race_number_intraday_verification_results_20260422.md`](race_number_intraday_verification_results_20260422.md) §5.5。 |
| 2026-04-23 | **M2（`bets_detail`）**: `--include-m2-from-run-dir` / `--m2-bets-detail`。記録は同結果 MD **§5.6**（`m2_*.csv` 等）。 |
| 2026-04-23 | **M2（`portfolio_bets`）**: 同一 `--m2-bets-detail` に `portfolio_bets.csv` を渡し **`--m2-bet-type-filter`** で券種を絞る。記録は同結果 MD **§5.7**。 |
| 2026-04-23 | **§0 級主軸**: 計画の主レンズを `grade_label` に移す。成果物 `grade_m1_*` / `grade_m0_*`（スクリプト・同結果 MD §2.1）。 |
| 2026-04-23 | **§7 チェックリスト充足**: 同結果 MD **§8**・`grade_primary_contrasts.json`（事前対比・Bonferroni）。 |
| 2026-04-23 | **結果 MD 節番号**: 検証クロージャを **§8**、改訂履歴を **§9** に整理（計画 §7 の参照先を §8 に統一）。 |
| 2026-04-23 | **§0 拡張クローズ**: 級固定下の M2×層（場・芝ダ・四半期）を `m2_by_grade_*.csv` で出力・結果 MD **§5.8** に集約。 |

## 10. 実施記録（索引）

- **初回集計（M1・M0 近似・オッズエントロピー）**: [`race_number_intraday_verification_results_20260422.md`](race_number_intraday_verification_results_20260422.md) および `artifacts/analysis/race_card_intraday/20260421-102151/`・`.../20260421-075047/`。
- **C1/C2（`races.grade_cd` 結合）**: 同結果 MD §4、`artifacts/analysis/race_card_intraday/20260421-102151_grade/`（`--with-grade-from-db`）。
- **C1 再検証（netkeiba 補完 grade）**: 同結果 MD **§5**、`artifacts/analysis/race_card_intraday/*_nk_grade_fill/`（`--fill-grade-from-netkeiba-name`）。
- **フェーズ S（場・四半期・芝/ダ/障害の層別）**: 同結果 MD **§5.5**、上記 `*_nk_grade_fill/` 内の **`s1_favorite_chi2_stratified.csv`**（`--with-grade-from-db` 時に自動出力）。
- **M2（`bets_detail`）**: 同結果 MD **§5.6**。**`--include-m2-from-run-dir`**（`predictions` と同じディレクトリの `bets_detail.csv`）または **`--m2-bets-detail`**。成果物 `m2_by_race_half.csv`、`m2_early_late_bet_hit_chi2.json`、（DB 結合時）`m2_by_race_half_and_grade.csv`、`m2_s1_bet_hit_chi2_stratified.csv`。
- **M2（`portfolio_bets`）**: 同結果 MD **§5.7**。**`--m2-bets-detail`** に `portfolio_out/portfolio_bets.csv` を指定し、必要なら **`--m2-bet-type-filter win`**（カンマ区切り可）。CSV の `grade_cd` から級ラベル（DB なし）、`race_date` から暦四半期層。場・馬場層は **`--with-grade-from-db`** 時。
- **級主軸（`race_half` 集約）**: 同結果 MD **§2.1**。**`grade_m1_logloss_by_grade_label.csv`** / **`grade_m0_favorite_proxy_by_grade_label.csv`** / **`grade_primary_contrasts.json`**（`--with-grade-from-db` 時・`predictions` あり）。
- **級固定の M2 内訳（§0 拡張）**: 同結果 MD **§5.8**。**`m2_by_grade_label.csv`** / **`m2_by_grade_and_surface.csv`** / **`m2_by_grade_and_quarter.csv`** / **`m2_by_grade_and_course_cd.csv`**（M2 行に DB 層が付くとき・`n_bets` 閾値あり）。
- **検証クロージャ（計画 §7）**: 同結果 MD **§8**。

