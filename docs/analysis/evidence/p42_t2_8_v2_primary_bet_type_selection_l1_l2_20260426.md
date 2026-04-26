# P4-2 T2-8v2: 主力券種選定（L1 / L2 分離・正本 2026-04-26）

## 0. 位置づけ

本書は `future-work-track.md` **§4.4** の T2-8 を、**L1（執行非依存）**と **L2（執行依存）**に分離して再実施するための手順正本である。

- **L1 では結論づけない（順位づけと健全性診断）** — 価値推定の相対比較を目的とする
- **L2 では採択性と資金制約下の性能を測る** — 本番近似の枠内での比較を目的とする

v1 証跡（執行出力中心）は [`p42_t2_8_primary_bet_type_selection_20260426.md`](p42_t2_8_primary_bet_type_selection_20260426.md) である。v1 の観測に混ざりうる要因（`allocation_zero` 等）を、本手順で分離する。

## 1. 層定義

### 1.1 L1: 価値推定（執行非依存）

- **対象**: レース別に構築される **候補集合**（`ev_adj` 等）を、券種別に集計する
- **目的**: 券種の「**期待値（EV/ERI 系）の母集団が健全か**」「**相対的にどの券種が上か**」を見る
- **禁止**: この段では **MILP 採択後の `portfolio_bets` の ROI だけ**で券種の優位を断定しない

### 1.2 L2: 執行（執行依存）

- **対象**: `run_p44_portfolio_from_predictions.py` 相当の流れで得られる `portfolio_bets.csv` / `race_decision.csv` / `portfolio_metrics.csv`
- **目的**: 予算制約・券種上限制約・MILP 選抜を通した **実現性能**を見る
- **注意**: `allocation_zero` は「候補はあるが配分段で0」であり、L1 とは別枠の診断である

### 1.3 L1 / L2 の入力を揃える（正本）

**同一**とみなす条件（T2-8v2 合議用）。

| 要素              | 内容                                                                                                           |
| ----------------- | -------------------------------------------------------------------------------------------------------------- |
| `predictions.csv` | 同一路径（例: `unified_opt_best_.../20260421-102151/predictions.csv`）                                         |
| `params TOML`     | `artifacts/portfolio_opt/best_portfolio_config.toml`（`use_linear_show_odds_when_floored` を含む）             |
| 券種キャリブ      | 同一 `artifacts/models`                                                                                        |
| 分割日            | 同一 `--split-date`（L1 は `run_t2_8_...`、L2 は `run_p44_...` の両方で指定）                                  |
| 枠番              | **既定**で `race_entries` から `bracket_number` を左結合（L1 / P44 双方。オフ: `--no-enrich-bracket-from-db`） |

> P44 は **2026-04-26** 以降、上記枠番付帯を既定 ON にした。旧成果物 `p44_proxy_split20250401/...` は**未付帯**の履歴比較用とする。

## 2. L1 指標（候補母集団）

各券種 `b` について、候補行を `i` として次を出す（最低限）。

- `n_candidates_b`
- `ev_adj` の **平均 / 中央値 / 分位点（P10, P50, P90）**
- `p_hit` の分位点（補助）
- `n_races_with_candidates_b`（1枚以上候補があるレース数）

**読み方の例**:

- L1 は上位でも L2 で欠損/ゼロが多い → 執行制約 or 採択性の問題
- L1 から劣るのに L2 だけ良い → 執行が有利に働いている（ただし再現性と母数要確認）

## 3. L2 指標（約定母集団）

L2 は v1 と同系統の指標を使うが、**必ず L2a/L2b/L2c の3プロファイル**で併記する（感度表）。

- `n_bets_b`, `hit_rate_b`, `roi_on_stake_b`, `max_drawdown_b`
- `early/late` 分割
- `race_decision.csv` 由来の `allocation_zero` / `min_confidence_gap` 等の分布

## 4. 執行プロファイル（L2 感度表の固定枠）

同一 `predictions.csv`、同一 `split-date`、同一 `models-dir` のもと、次の3枠を必ず出す。

| ID           | 説明                                                                                                          | params TOML                                                    |
| ------------ | ------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| L2a          | 本番近似（現行 `best`、**L1 と入力整合** 2026-04-26 以降 run）                                                | `best_portfolio_config.toml` ＋ P44 既定枠番付帯               |
| L2a'（履歴） | 旧 P44 プロキシ（`p44_proxy_split20250401`、枠番**未**付帯当時）                                              | 同上 TOML（比較用アーカイブ）                                  |
| L2b          | v1 暫定ウェイト pilot                                                                                         | `artifacts/portfolio_opt/t2_8_candidate_weights_20260426.toml` |
| L2c          | MILP の券種別最小可動枠（`[milp_min_spend_jpy_by_bet_type]` 等）と **円下限試行**（例: `show`/`wide` 200 円） | `best_portfolio_config.toml`（§7.1a・§8.4）                    |

> **合議手順上**は L2a（**§5.1.2**）/L2b まで必須とする。L2c は **実装済み**であり、**数値正本は引き続き §5.1.2 の L2a 表**とする。L2c は **感度・円下限の維持・調整**を **§7.1a** および `future-work-track.md` §4.4.4 項7で扱う。

## 5. 採用（合議）手順

> **合議の正本（2026-04-26 以降）**: 券種の採否・ゲート・主軸定義は **§5.1.2**（5k/18 万 L2a 単一）および **§5.1.1**（旧枠との**対照数値**）・**§5.2**・**§5.3** の **v2.1 / `future-work-track` §4.4 / 運用列**に従う。**§5.1 の v2.0 判定表**は監査・履歴照会用であり、**新規の合議判断には用いない**。

**推奨可決（2026-04-28）**: 本書（**§5.1.2**・**§5.3**）と `future-work-track.md` **§4.4** ・`strategy-and-roadmap.md`（二層運用 v2.1）・`execution-backlog` **T2-8v2** を横断突合し、**合議内容の食い違いは認められない**。**推奨案として可決**する。正本階層（数値＝本書 §5.1.2、手続＝ `future-work-track`、運用キュー＝ `execution-backlog` ）に従う（比較の要約は本書に**依拠**する）。

1. L1 で **除外候補**（一貫して弱い、候補母数が極小）を切り出す（**§8.2**）
2. L2a で **§5.1.2** の数値ゲート（`roi` / `roi_slip3` / $N_{\min}$・安定）と **§5.1.1** の規模感を確認する。L2b は感度の**比較軸**（§5.3）
3. 矛盾が大きい券種は **L2c（§7.1a）**へ送る

### 5.1 T2-8k 合議（v2.0・履歴アーカイブ）

**位置づけ**: 2026-04-26 合議で **v2.1 に正本を移した**。**本節の「採用／保留」列は参照しない**（監査・「なぜ旧予算では 3 券集中だったか」の説明にのみ用いる）。

**v1 との差分（一文）**: v1 は執行出力（L2 単層）に価値判断が混在しうるが、v2 は L1（候補母集団）と L2（約定）を分離し、券種予算・`allocation_zero` 由来の**見かけ上の欠落**と **EV 母集団の順位**を切り分けて判断材料とした。

**v2.0 判定表（履歴）**（L2a 列は**旧 800/21000 円仮定**の `p44_t2_8v2_l1l2_aligned_20260426`。予算 5k/18 万 正本走の**上書き**は **§5.1.1** 参照。L1 列は **§8.2**。**§1.3** 整合・§9.2 約定内訳。L2b は pilot のため**従**とする。）

- **L2a（旧枠 run）**の `portfolio_bets.csv` では、手数料後 ROI の主たる**約定**は `win` / `quinella` / `exacta` の3券種に集中する。`show` / `frame_quinella` / `wide` / `trio` / `trifecta` は、**当該仮定**では **0 行**（候補は L1 上は存在。§5.1.1 で予算拡大時の扱いを補足）。

### 5.1.1 予算正本 5k/18 万 再走後の L2a（2026-04-26 追補・合議の読み替え）

**合議の数値・ゲートの正本**は **§5.1.2** である。本節は、旧予算（800/2.1 万）と正本予算（5k/18 万）を**対照**するための集計である。

同一 `predictions`・`best` ウェイト・`split-date`、**入力**を `configs/portfolio/budget_profile_5000_180000.toml` マージ後（正本: `p44_t2_8v2_l1l2_aligned_20260426_budget5k`）にしただけで、L2a の**約定構造**は**旧枠**と**非連続**に近い。少なくとも「5 券種すべて 0 行」は**成り立たない**。**生 `w` 再配分前**（診断 **§9.4.2** 当時）の 5k/18 万 L2a では `trifecta` **のみ 0 行**であったが、**2026-04-28** 以降の正本は**8 券**すべてに**約定行**が**存在**する（§5.1.1・§5.1.2）。

| 指標 / 集計（`race_decision` / 全行）  | 旧: 800 円/レース ・ 2.1 万/日 | 予算 5k/18 万 正本（`*_budget5k`） |
| -------------------------------------- | -----------------------------: | ---------------------------------: |
| `decision=BET` 行数                    |                           5253 |                               9478 |
| `decision=NO_BET` 行数                 |                           4290 |                                 65 |
| 理由に `allocation_zero` を**含む** 行 |                        約 4225 |    **0** 近傍（実表は `run_meta`） |
| `portfolio_bets` 合計行                |                           6881 |                              37190 |

`portfolio_bets` 券種別**行数**（5k 正本・`bet_type` 合計。窓**別**の内訳は同 CSV 参照。再実走同定 **2026-04-28**）: `wide` 9531、`show` 9468、`trio` 7971、`exacta` 4455、`frame_quinella` 3888、`win` 2512、`quinella` 61、`trifecta` 1403。

**解釈（§5.1 履歴表との関係）**: 旧 v2.0 表（§5.1）の「L2a で 5 券種 0 行・保留」は、**`max_bet_per_race=800` のとき**の `int(max_bet * w[券種])` 等の**円**が小さすぎ、さらに MILP が 3 券種寄りのときの**一つの帰結**である。5k/18 万 では、同ウェイトでも**同券種に十分な** `type_cap` 相当の**円**が乗るため、**複数**券が採択**に乗る**。**生 `w_trifecta` 調整前**に `trifecta` **のみ** 0 だった**主因**は、MILP の**券種別** `type_cap` が 100 円**未満**（当時 **56 円**）で、**100 円単位**の定式上**1 点も執行不能**なことにあった（**§9.4.2**・**2026-04-28** に生 `w` 再配分で `type_cap=100` 円へ。再実走で**約定**>0 ）。相対的 `ev` は附論。合議上は「**保留＝**候補が**無い**／**円**だけ**が**要因**で固定**」と**一対一**には**結べず**、**本番**で想定する**予算帯**を併記して解釈する、とする。

**KPI 窓別**（`portfolio_out/portfolio_metrics.csv`）: 5k 正本は**賭け額**と`n_bets`が**桁違い**である（例: 旧 early では`n_bets` 5001 ・`total_bet` 50 万**円**台、5k early では約 2.4 万**行**・約 1.52 億**円**台）。**再実走同定**（ストレス列実装後）の窓別は、`roi_slippage_3pct` = `sum(payout_slip_3pct)/total_bet`（**名目** `total_return/total_bet` より低い）。5k 正本の例: early 名目 **1.4294** ・ストレス **1.3866**、late 名目 **1.5088** ・ストレス **1.4635**（§9.1 表の数値と一致）。賭け規模が異なる窓間比較は `total_bet`・`total_profit` と併記して解釈する。

8 券種の**行数対照**（以下）。**`v2.0 判定` 列は履歴ラベル**であり、§5.1.2 のゲートとは対応しない。

| bet_type         | L1（§8.2 再集計）            | L2a 旧 800/2.1 万            | L2a 5k/18 万 正本 | L2b（pilot）      | v2.0 判定（履歴のみ） | メモ                                                    |
| ---------------- | ---------------------------- | ---------------------------- | ----------------- | ----------------- | --------------------- | ------------------------------------------------------- |
| `win`            | 母数・中央値は中位           | 約定あり（2151+361）         | 2512 行           | exacta 偏在の副次 | 採用（主力）          | 5k/18 万: 採択**継続**                                  |
| `quinella`       | 母数は小さいが存在           | 約定あり（46+9）             | 61 行             | 同上              | 採用（主力）          | 5k/18 万: 採択**は**少**数**                            |
| `exacta`         | 母数大・`ev`良               | 主担当 2804+1510             | 4455 行           | 過集中            | 採用（主力）          | 5k/18 万: 中核**継続**                                  |
| `trio`           | 母数・`ev`中央値も大         | 約定 0 行                    | 7971 行           | 同上              | 保留                  | 5k/18 万: 0 行**から**転**じ**る                        |
| `wide`           | 母数最大・`ev`中央値高       | 約定 0 行                    | 9531 行           | 同上              | 保留                  | 5k/18 万: 0 行**から**転**じ**る                        |
| `trifecta`       | 母数中位付帯                 | 約定 0 行                    | 1403 行           | 同上              | 保留                  | 5k/18 万: **type_cap** 診断**後**に**約**定>0（§9.4.2） |
| `show`           | 候補約4万行、`ev`中央 約0.33 | 約定 0 行（L1 候補**あり**） | 9470 行           | 同上              | 保留                  | 5k/18 万: 約**定**が**乗**る                            |
| `frame_quinella` | 枠付帯で候補**可**（§8.2）   | 約定 0 行                    | 3888 行           | 同上              | 保留                  | 5k/18 万: 枠**連**が**乗**る                            |

**除外**: 数値だけで「券種の永久除外」は確定しない。

### 5.1.2 T2-8k 改: 予算正本 L2a ベースの再選定（v2.1 候補表・**合議正本**）

**本節が合議の唯一の数値正本**である。§5.1 の v2.0 表は対照用の履歴である。

**予算正本 5k/18 万 単一**の L2a 正本 `artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426_budget5k/portfolio_out/portfolio_bets.csv`（§7.1。`load_params_from_toml` ＋`configs/portfolio/budget_profile_5000_180000.toml` マージ後）に対し、`future-work-track.md` **§4.4.2.2** の L2 採用ゲートのうち**券種に落とせる範囲**で 8 券種別集計を固定する。

**下表の位置づけ**: **2026-04-26** に `portfolio_simulator` のストレス払戻列を実装した**直後**、正本パス `p44_t2_8v2_l1l2_aligned_20260426_budget5k` へ `run_p44_portfolio_from_predictions.py` を**再実走**し、続けて `aggregate_t2_8_l2a_bet_type_kpis.py` で同定したスナップショットを**出発点**とする（`split-date=2025-04-01`・`best_portfolio_config.toml`・予算正本マージは従来どおり）。**2026-04-28** に、三連単の MILP `type_cap` を 100 円台にする**生`w` 再配分**（§9.4.2 末尾）のうえ**同一**パスを**再**実走し、§5.1.2 表と `t2_8_l2a_kpi_budget5k_slipcols_20260426.md` を**更新**した。同一入力でも MILP/CBC や DB 付帯の帰結で行数が前回スナップショットと**数件ずれる**場合がある。**層比固定前**の生`w` 由来や **L2c 試行**の別表は **§7.1a** と `artifacts/analysis/t2_8_l2a_kpi_rerun_*_20260426.md` を**正**とする（§5.1.2 主表の**層`w` 0.7:0.3** 系の**感度**は、当該**アーカイブ**に**依拠**する）。

- **KPI 定義**（T2-8b 同定義）: 券種・`p44_early` / `p44_late` 別 行数 n および `roi_on_stake = 1 + sum(profit) / sum(bet_amount)`。
- **厳密スリッページ列**: `roi_slip3` = `1 + sum(profit_slip_3pct) / sum(bet_amount)`（的中時 `odds_adj` に対し**追加** 3% 悪化の払戻。`portfolio_metrics.roi_slippage_3pct` は窓全体の `sum(payout_slip_3pct)/total_bet` と同系統）。
- **ゲート（初版）**: 窓別 $N_{\min}=400$（`future-work-track` に同表記。合議で変更可）。各窓 `roi_on_stake \ge 1.0`。**安定**: `p44_early` および `p44_late` の両方で、\(`roi_on_stake-1.0`\)が同号。収益ゲートに `roi_slip3` を併用する場合は両窓 `roi_slip3 \ge 1.0` を見る。

**再集計 (スクリプト)**: `uv run python scripts/aggregate_t2_8_l2a_bet_type_kpis.py --portfolio-bets artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426_budget5k/portfolio_out/portfolio_bets.csv --format md --output artifacts/analysis/t2_8_l2a_kpi_budget5k_slipcols_20260426.md`（成果物は後者の Markdown 正本とする）。

`portfolio_bets.csv` 集計（**再実走同定**・上記 `--output` と同一数値）:

| `bet_type`       | `n` p44_e | `n` p44_l | `roi` e | `roi` l | `roi_slip3` e | `roi_slip3` l | 窓毎$N_{\min}$? | 両窓`roi`$\ge$1? | 両窓 slip3 $\ge$1? | 備考                                                    |
| ---------------- | --------: | --------: | ------: | ------: | ------------: | ------------: | --------------: | ---------------: | -----------------: | ------------------------------------------------------- |
| `exacta`         |      2912 |      1543 |  1.3975 |  1.4183 |        1.3556 |        1.3757 |            両 ○ |             両 ○ |               両 ○ | v2.1 主軸(核1〜3)                                       |
| `show`           |      5851 |      3617 |  1.4059 |  1.4049 |        1.3637 |        1.3627 |            両 ○ |             両 ○ |               両 ○ | 〃                                                      |
| `trio`           |      4829 |      3142 |  2.2434 |  2.3711 |        2.1761 |        2.2999 |            両 ○ |             両 ○ |               両 ○ | 〃                                                      |
| `wide`           |      5899 |      3632 |  0.6377 |  0.6125 |        0.6186 |        0.5942 |            両 ○ |               否 |                 否 | v2.1 主軸(第4)・**ゲート外**（`roi`&lt;1・**量**軸）    |
| `frame_quinella` |      2485 |      1403 |  0.8905 |  0.7483 |        0.8638 |        0.7259 |            両 ○ |               否 |                 否 | 枠連・`roi`&lt;1                                        |
| `win`            |      2151 |       361 |  0.8403 |  0.7260 |        0.8151 |        0.7042 | `late`361$<$400 |               否 |                 否 | 単勝・`roi`&lt;1                                        |
| `quinella`       |        52 |         9 |  0.1236 |  0.0000 |        0.1199 |        0.0000 |   両窓 n&lt;400 |               否 |                 否 | 連・`n`小・`roi`低                                      |
| `trifecta`       |       964 |       439 |  0.5142 |  0.4367 |        0.4988 |        0.4236 | `late`439$<$400 |               否 |                 否 | 三連単・MILP **可**・`roi`&lt;1（**収益**ゲート**外**） |

_表内 `roi`は `roi_on_stake` 。`roi_slip3` は券別厳密 `roi_slippage_3pct` の略記。_

**v2.1 主軸（4 券）**は `exacta` ・`show` ・`trio` ・`wide` とする。初版ゲート（両窓 `roi_on_stake` \ge 1.0 等）に乗る核は3券のみ（`exacta` / `show` / `trio` ）である。`wide` は両窓`roi_on_stake` < 1 のためゲート外（上表「両窓`roi` \ge 1?」= **否**）に留まるが、5k/18 万 正本では8券のうち`portfolio_bets` 行数が最大であること、ならびにL1（§8.2）の**母数・カバー**上の重みに鑑み、主軸**第4**（**量**、探索併用枠）とする。TOML 上の生`w` において、主軸4券和（`exacta`+`show`+`trio`+`wide` ）と非主軸4券和（`win`+`quinella`+`frame_quinella`+`trifecta` ）の比を 0.7:0.3（2026-04-26 合議）と置く。`_normalize_weights` 後は8券和が 1 であるため、0.7/0.3 は層和比の目安にとどまり厳密一致を要しない。各層4票内の内分および3 票核と`wide` を等分に揃えぬ扱いは、KPI・L1/L2 併照のうえ `future-work-track` §4.4.3 による。§5.1 履歴表に現れる v2.0 ラベル（`win` / `quinella` / `exacta` 等）は**旧枠 L2a 前提**の対照用であり、**本節の主軸 4 券定義と混同しない**。`best_portfolio_config.toml` 生`w` 各値は、本表の`roi` 列および4券定義と直ちに一致しなくてよい。

**v2.1.1 以降の課題**: 他券種の位置づけ。券別厳密 `roi_slippage_3pct` は §5.1.2 表および `artifacts/analysis/t2_8_l2a_kpi_budget5k_slipcols_20260426.md` に**同定済**。

### 5.1.3 券種スリッページ**代理** (`odds_adj / odds_raw` 賭け額加重平均)

厳密な券別 `roi_slippage_3pct` は §5.1.2 脚注の `profit_slip_3pct` 列から算出できる。`odds_adj` と `odds_raw` の賭け額加重平均は**モデル内**割引の**代理**であり、上記厳密 ROI とは別物である。

**再集計**: `uv run python scripts/aggregate_t2_8_l2a_slippage_proxy.py --portfolio-bets <portfolio_bets.csv> --output <任意.md>` 。定型再生成は `uv run task t2-8-l2a-slippage-proxy-a` / `uv run task t2-8-l2a-slippage-proxy-b`（`pyproject.toml` `[tool.taskipy.tasks]`）。

**成果物（2026-04-26）**: `artifacts/analysis/t2_8_l2a_slippage_proxy_w713pre_l2c0_20260426.md`（L2c 下限**無**）および `artifacts/analysis/t2_8_l2a_slippage_proxy_l2c_20260426.md`（`show`/`wide` 下限 200 円）。下表は**後者**の抜粋（**当時**の `trifecta` は 0 行）。

**追補（2026-04-28）**: 正本 L2a 5k/18 万（`p44_t2_8v2_l1l2_aligned_20260426_budget5k` 再実走**後**）の券種別代理は `artifacts/analysis/t2_8_l2a_slippage_proxy_budget5k_20260428.md` を**正**とする。`trifecta` の `wm(adj/raw)` は early/late とも **0.872175** 。

**L2c 試行走**（`..._l2c_show200_wide200_20260426` の `portfolio_bets` ）の結果（2026-04-26 同定）:

| `bet_type`       | `n` p44_e | `n` p44_l | `wm(adj/raw)` e | `wm(adj/raw)` l | 備考                    |
| ---------------- | --------: | --------: | --------------: | --------------: | ----------------------- |
| `exacta`         |      2913 |      1543 |        0.970000 |        0.970000 |                         |
| `show`           |      5851 |      3617 |        0.970000 |        0.970000 |                         |
| `trio`           |      4842 |      3146 |        0.936061 |        0.936061 | trio は別率スリッページ |
| `wide`           |      5903 |      3632 |        0.970000 |        0.970000 |                         |
| `frame_quinella` |      2485 |      1403 |        0.970000 |        0.970000 |                         |
| `win`            |      2151 |       361 |        0.970000 |        0.970000 |                         |
| `quinella`       |        52 |         9 |        0.970000 |        0.970000 |                         |
| `trifecta`       |         0 |         0 |               — |               — |                         |

### 5.2 T2-8l 仕様同期（v2.1 正本・TOML 追補時）

`best_portfolio_config.toml` には **2026-04-26** 時点で、層`w` 0.7:0.3 固定および **L2c 試行**（`show`/`wide` に下限 200 円）が**載っている**（§7.1a）。本節の「即差分を出さぬ」方針は、**合議確定後の一括反映**を指す。試行下限の**維持・撤回**は別途合議する。

- §5.1 の v2.0 列は**履歴のみ**とする。5k/18 万 L2a の v2.1 主軸（4 券）**ゲート議論**の**同定スナップショット**は**§5.1.2 表**（`t2_8_l2a_kpi_budget5k_slipcols_20260426.md` と整合）。**L2c 層比感度**の数値追従は **§7.1a** の `rerun_*` と `t2_8_l2a_kpi_rerun_*` を正とする。
- 本番 TOML 反映時は KPI ・L1 感度・L2b 感度・L2c 、および`strategy-and-roadmap` 系正本同期ルールを満たす手順とする。
- 生`w` 又は予算プロファイル**変更前**の MILP 券別**円上限**の目安は `operations-guide` **§5.4.3** および `uv run task t2-8-milp-type-caps`（§9.4.2 ・**任意**診断）。
- `trifecta` は**2026-04-28 正本**で**約**定>0（`roi` ・ slip は §5.1.2）。`frame_quinella` 他は §5.1.1 ・L1（§8.2 ）併照。

### 5.3 合議対照（正本=v2.1／v2.0=履歴・`future-work-track` / 運用）

**読み方**: **合議で参照するのは v2.1 列と運用列のみ**とする。v2.0 列は「旧予算・旧ラベル」の**固定履歴**である。`future-work-track` §4.4 はトラック正本である。

| 論点                     | v2.0 履歴（§5.1・**合議参照外**）                      | v2.1 正本（§5.1.1・§5.1.2）                                          | `future-work-track` §4.4                            | 運用・正本（2026-04-28 更新を含む）                                                              |
| ------------------------ | ------------------------------------------------------ | -------------------------------------------------------------------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| L2a 予算仮定             | 800 円/レース・2.1 万/日で約定が 3 券集中              | **5k/18 万**を単一正本（`budget_profile_5000_180000.toml` マージ）   | 証跡と併照                                          | `p44_t2_8v2_l1l2_aligned_20260426_budget5k` ・旧枠再現は `budget_profile_800_21000.toml`（§7.1） |
| 8 券の約定有無           | 他 5 券は L2a で **0 行**                              | **5k/18 万 正本**は **8 券**に約定（**2026-04-28** 再実走**同定**）  | —                                                   | §5.1.1 行数・§9.2                                                                                |
| **主軸 4 券**の呼び方    | 表は L1/L2b 列と併記の**歴史ラベル**                   | `exacta` / `show` / `trio` / `wide`（**核 3**＋`wide` を第 4・量軸） | §4.4.3 と同趣旨                                     | §5.1.2 表・本文                                                                                  |
| 層別生`w` の和比         | v1 仮置 **0.80〜0.90 / 0.10〜0.20** の置換方針（履歴） | 主軸 4 : 非主軸 4 = **0.7 : 0.3**（正規化後は目安）                  | **§4.4.3** に同文                                   | `best_portfolio_config.toml` ・`_normalize_weights` 後は 8 券和=1                                |
| L2 **母数**ゲート        | 表の「窓毎 $N_{\min}$?」列                             | 各窓 $n \ge 400$（変更は合議）                                       | §4.4.2.2 項 1（$N_{\min}$ 既定 400）                | `check_t2_8_l2a_revenue_gates.py` の `--min-n`                                                   |
| L2 **収益**ゲート        | 両窓 `roi_on_stake` $\ge 1$ を主                       | 上に加え **両窓 `roi_slip3` $\ge 1`**（併用は合議で明示）            | §4.4.2.2 項 2（`roi` **かつ** `roi_slippage_3pct`） | スクリプト既定 `--enforce-bet-types exacta,show,trio`（`wide` は**未**）                         |
| L2 **安定**ゲート        | 両窓で `roi-1` 同号（表列）                            | 同左                                                                 | §4.4.2.2 項 3（符号・DD）                           | `--skip-stability` で外し可                                                                      |
| L2c（券別円下限）        | v2.0 中心議論から外れる                                | **試行**: `show`/`wide` 200 円等・MILP 可動（§7.1a）                 | §4.4 項 7（円の**維持・調整**が残）                 | `rerun_w713_l2c_show200_wide200_*` ・§5.1.3 代理                                                 |
| 券別スリッページ**厳密** | 列なし（代理のみ）                                     | `profit_slip_3pct` ・§5.1.2 表                                       | §4.4.2.2 の `roi_slippage_3pct_b` と語彙一致        | `aggregate_t2_8_l2a_bet_type_kpis.py` ・`task t2-8-l2a-kpi-md-budget5k-slipcols`                 |
| L2b（pilot）             | 表で「従」・`exacta` 偏在                              | 感度・多様性の**比較軸**                                             | L2b 感度表必須                                      | `p44_t2_8v2_l2b_weightpilot_20260426_budget5k`                                                   |
| 本番 TOML 即反映         | —                                                      | **合議確定後の一括反映**（§5.2）                                     | 正本同期ルール（`strategy-and-roadmap` 等）         | §5.2 箇条書き                                                                                    |

**一行要約**: §5.1 の「採用／保留」列は**履歴**である。**合議の改訂・ゲート適用**は `future-work-track` §4.4 と **§5.1.2** のみを正とする。

## 6. 実装メモ（再現用）

- L1: `data_loader.merge_bracket_numbers_into_predictions_dataframe`（L1 スクリプト・P44 から利用）
- P44: `run_p44_portfolio_from_predictions.py` は **既定**で上記枠番付帯（`p44_portfolio_proxy_meta.json` の `enrich_bracket_from_db` 参照）
- MILP 側の券種別予算上限は、実装上 `int(max_bet_per_race * w)` により **極小重み券種を構造的に殺しうる**（該当参照は `milp_selector.py` ）
- **(項3)** 主目的を ev(又は ERI) 和から**変える**改修を行う場合、**必ず** L2a/券種KPI を再出し、本証跡または `future-work-track` に差分を残す
- **(項4)** CBC 時間`milp_cbc_time_limit_sec` 、貪欲フォールバック: `milp_selector` 冒頭・`optimization-design` §9.4.1

```190:199:src/vanguard/analysis/milp_selector.py
    prob += obj
    prob += pulp.lpSum(y[i] * 100 for i in idx) <= params.max_bet_per_race

    for i in idx:
        prob += y[i] >= x[i]
        prob += y[i] * 100 <= params.max_bet_per_race * x[i]

    tlim = _cbc_time_limit_sec(params)
    status = prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=tlim))
    if status != pulp.constants.LpStatusOptimal:
        logger.warning("MILP 最適解なし", status=pulp.LpStatus[status])
        return None
```

## 7. L1 抽出ツール（T2-8h）

- スクリプト: `scripts/run_t2_8_l1_candidate_summary.py`
- 役割: `portfolio_simulator` と同系統の候補構築（MILP 前）を行い、券種別に `ev_adj` 分位点と候補数を集計する

再現コマンド（L1）:

```bash
uv run python scripts/run_t2_8_l1_candidate_summary.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv \
  --params-toml artifacts/portfolio_opt/best_portfolio_config.toml \
  --output-dir artifacts/analysis/t2_8_l1/c02_best_20260426 \
  --split-date 2025-04-01
```

L2a（P44・L1 入力整合。§1.3）:

```bash
uv run python scripts/run_p44_portfolio_from_predictions.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv \
  --output-dir artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426 \
  --split-date 2025-04-01 \
  --params-toml artifacts/portfolio_opt/best_portfolio_config.toml
```

成果物:

- `artifacts/analysis/t2_8_l1/c02_best_20260426/l1_meta.json`（`l1_diagnostics` で `show` 帯・枠番列の有無を記録）
- `artifacts/analysis/t2_8_l1/c02_best_20260426/l1_summary_all.csv`
- `artifacts/analysis/t2_8_l1/c02_best_20260426/l1_summary_early.csv`
- `artifacts/analysis/t2_8_l1/c02_best_20260426/l1_summary_late.csv`

### 7.1 予算正本 5k/18 万 再実走（2026-04-26）

`configs/portfolio/budget_profile_5000_180000.toml` と `load_params_from_toml` の正本マージ**後**に、同一 `predictions.csv` ・ `split-date 2025-04-01` で L1 / L2a / L2b を再走した。L2a の `portfolio_out/run_meta.json` で `max_bet_per_race: 5000` ・ `max_bet_per_day: 180000` を確認済みである。

**L2a 正本の上書き再実走**（`portfolio_bets` に `payout_slip_3pct` 等を付けたいとき。§5.1.2 表の同定に使用）:

```bash
uv run python scripts/run_p44_portfolio_from_predictions.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv \
  --output-dir artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426_budget5k \
  --split-date 2025-04-01 \
  --params-toml artifacts/portfolio_opt/best_portfolio_config.toml
```

**T2-8f 四週目安・中間確認**（P44 再実走**なし**）: `uv run task t2-8-l2a-periodic-smoke`（`execution-backlog.md` T2-8v2「次回再評価」・`operations-guide.md` §5.4.3 ）。

**L2a 整合（旧 800/21000 円）の再実走**（予算だけ旧枠に差し替え）:

```bash
uv run python scripts/run_p44_portfolio_from_predictions.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv \
  --output-dir artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426 \
  --split-date 2025-04-01 \
  --params-toml artifacts/portfolio_opt/best_portfolio_config.toml \
  --budget-profile-toml configs/portfolio/budget_profile_800_21000.toml
```

| 層  | 正本 `portfolio_out` / L1 出力先                                                      |
| --- | ------------------------------------------------------------------------------------- |
| L1  | `artifacts/analysis/t2_8_l1/c02_best_20260426_budget5k/`                              |
| L2a | `artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426_budget5k/portfolio_out/`    |
| L2b | `artifacts/portfolio_opt/p44_t2_8v2_l2b_weightpilot_20260426_budget5k/portfolio_out/` |

L2a/L2b の**コマンド**は §7 の P44 例と同じ（`--output-dir` だけ上表のディレクトリに替える。L2b では `--params-toml` に `t2_8_candidate_weights_20260426.toml` ）。

**§5.1 履歴表**の L2a 欄（3 券種**のみ**の約定・5 券種 0 行）は**旧 800/21000 円**前提。予算 5k/18 万 走の**上書き**（BET/NO_BET 比・5 券種**4/5** 約定あり等）は **§5.1.1** である。**合議の数値**は **§5.1.2** を正とする。 **§8.2** L1 表は引き続き有効。L1 行数 160240 は想定**同**（`c02_best_20260426_budget5k` の `l1_meta.json` で突合可） 。

### 7.1a L2a 再実走（層`w` 0.7:0.3 および L2c 下限試行・2026-04-26）

**手順 1**: 本番 `best_portfolio_config.toml` の生`w` が主軸4:非主軸4 = 0.7:0.3 である状態で、`[milp_min_spend_jpy_by_bet_type]` が**全0**のときの P44 再出し。本番 TOML に `show`/`wide` の下限が載っていても、`run_p44_portfolio_from_predictions.py` の **`--clear-milp-min-spend`** で読み込み後に表を空にして L2c0 と等価にできる（一時的に TOML を編集しない）。

```bash
uv run python scripts/run_p44_portfolio_from_predictions.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv \
  --output-dir artifacts/portfolio_opt/p44_t2_8v2_l1l2_rerun_w713pre_l2c0_20260426 \
  --split-date 2025-04-01 \
  --params-toml artifacts/portfolio_opt/best_portfolio_config.toml \
  --clear-milp-min-spend
```

**手順 2**: TOML に `show=200` ・`wide=200` を載せたうえで**同一**入力の P44。

```bash
uv run python scripts/run_p44_portfolio_from_predictions.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv \
  --output-dir artifacts/portfolio_opt/p44_t2_8v2_l1l2_rerun_w713_l2c_show200_wide200_20260426 \
  --split-date 2025-04-01 \
  --params-toml artifacts/portfolio_opt/best_portfolio_config.toml
```

> **運用合議（2026-04-26）**: 手順2の **`show`/`wide` 下限 200 円** は、`future-work-track.md` §4.4.4 項7および `docs/guide/execution-backlog.md` T2-8v2 の**次回再評価（4 週目安）**まで**維持**とする。撤回・別額へ変えるときは、当該項・本節・`best_portfolio_config.toml` を**同時**に更新し、P44 再実走と CI 用 `tests/fixtures/t2_8_l2a/*.csv.gz` の差し替えを行う。
>
> **合議確定（2026-04-29）**: 上記方針どおり **`show`/`wide` 各 200 円**（`milp_min_spend_mode = hard`）を**当面維持**と**確定**する。`artifacts/portfolio_opt/best_portfolio_config.toml` の `[milp_min_spend_jpy_by_bet_type]` は**変更しない**。数値の見直しは **T2-8f の 4 週目安**の L2a 定期再評価の枠で行う。

**KPI 再集計 (md)**: `artifacts/analysis/t2_8_l2a_kpi_rerun_w713pre_l2c0_20260426.md` および `artifacts/analysis/t2_8_l2a_kpi_rerun_w713_l2c_show200_wide200_20260426.md` 。再生成は `uv run task t2-8-l2a-kpi-md-a` / `uv run task t2-8-l2a-kpi-md-b` 。正本 `*_budget5k` の券種表（`roi_slip3` 付き）は `uv run task t2-8-l2a-kpi-md-budget5k-slipcols` 。

**観測要約**（`t2_8_l2a_kpi_rerun_*` の md を正とする。**§5.1.2** の券種表は、ストレス列実装後の `*_budget5k` 再実走で更新済みである。以下は当時の `rerun_*` 作業からの差分メモである）:

- **`rerun_w713pre_l2c0`** とそれ以前に同定していた `*_budget5k` 比: `exacta` の n はほぼ同程度。**`trio`** の行数は増加（一例: early 4416→4834）。`roi` は券種により小数第3位前後で変動。
- **`rerun_w713_l2c_show200_wide200`** と `rerun_w713pre_l2c0` 比: `show`/`wide` の n がわずかに増加。**`trio`** の `roi` がわずか低下（一例: early 2.2511→2.2427）。下限が**他券の MILP 配分**に波及しうる。

### 7.1b 正本再現と L2c0 対照（2026-04-29・生 `w_trifecta` 引上げ**後**）

同一 `predictions.csv`（`20260421-102151`）・`split-date 2025-04-01`・`best_portfolio_config.toml`（予算 5k/18 万マージ）で P44 を**再**実行し、**正本** `p44_t2_8v2_l1l2_aligned_20260426_budget5k` との一致と **L2c0** 感度を確認した。

| プロファイル        | 出力ディレクトリ                                                                                   | `portfolio_bets.csv`（行数・ヘッダ含む） | 正本との関係                                                                                                      |
| ------------------- | -------------------------------------------------------------------------------------------------- | ---------------------------------------: | ----------------------------------------------------------------------------------------------------------------- |
| L2c200（現行 TOML） | `artifacts/portfolio_opt/p44_t2_8v2_l1l2_repro_budget5k_20260429`                                  |                                    39290 | 正本 `.../aligned_20260426_budget5k/.../portfolio_bets.csv` と **MD5 一致**（`90b3a999aeda1cff65b3c29496005f9b`） |
| L2c0                | `artifacts/portfolio_opt/p44_t2_8v2_l1l2_repro_l2c0_budget5k_20260429`（`--clear-milp-min-spend`） |                                    39235 | 正本より **55 行少ない**（下限撤去の帰結）                                                                        |

**L2c0** の券種別表: `artifacts/analysis/t2_8_l2a_kpi_repro_l2c0_budget5k_20260429.md` 。スリッページ代理: `artifacts/analysis/t2_8_l2a_slippage_proxy_repro_l2c0_budget5k_20260429.md` 。再生成は `uv run task t2-8-l2a-kpi-md-repro-l2c0-budget5k` ・`uv run task t2-8-l2a-slippage-proxy-repro-l2c0-budget5k` 。

L2c200 再現（正本 `portfolio_bets.csv` と **MD5 一致**することを 2026-04-29 に確認済）:

```bash
uv run python scripts/run_p44_portfolio_from_predictions.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv \
  --output-dir artifacts/portfolio_opt/p44_t2_8v2_l1l2_repro_budget5k_20260429 \
  --split-date 2025-04-01 \
  --params-toml artifacts/portfolio_opt/best_portfolio_config.toml
```

L2c0 対照（上記に **`--clear-milp-min-spend`** と **`--output-dir`** を `..._repro_l2c0_budget5k_20260429` に替えたもの）。

### 7.2 単体レース MILP（P2-7.1 型シャドウ・項4）

ポートフォリオ MILP（§8.4）とは**別系統**である。週次で `milp` を試す手順の**正本**は [`step5_shadow_milp_audit_20260416.md`](step5_shadow_milp_audit_20260416.md) および `docs/guide/execution-backlog.md`（P2-7.1）である。

**実施コマンド例**（週ラベルは運用に合わせて差し替える）:

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label 2026w15 \
  --single-race-selector-mode milp \
  --require-dynamic-blend-monitoring \
  --dynamic-monitoring-from-week 2026w06 \
  --expected-selector-mode milp
```

**事後**: `validate_single_race_shadow_guardrails` で JSON を残し、試行後に週次正本 JSON を greedy に戻すかは `step5_shadow_milp_audit` の記載に従う。

## 8. L1 実走（T2-8i・§8.3.2 対策後の再集計）

`best_portfolio_config.toml`（`use_linear_show_odds_when_floored = true`）および L1 スクリプトの枠番 DB 付帯**後**、同一 `predictions.csv`・`--split-date 2025-04-01` で再実行した（2026-04-26）。

### 8.1 メタ

- `n_races_input`: 9543
- `n_candidate_rows`: 160240
- `enrich_bracket_from_db` / `l1_diagnostics`: `artifacts/.../l1_meta.json` を正とする

### 8.2 券種別サマリ（all・8 券種）

| bet_type       | n_candidates | n_races_with_candidates | ev_p10 | ev_p50 | ev_p90 | p_hit_p50 |
| -------------- | -----------: | ----------------------: | -----: | -----: | -----: | --------: |
| exacta         |         8678 |                    4316 | 0.1575 | 0.3737 | 1.0605 |    0.0802 |
| frame_quinella |         5980 |                    3909 | 0.1171 | 0.2756 | 0.7735 |    0.1604 |
| quinella       |           68 |                      57 | 0.0840 | 0.0992 | 0.1551 |    0.1604 |
| show           |        42915 |                    9528 | 0.1047 | 0.3338 | 0.7607 |    0.4327 |
| trifecta       |        12294 |                    1407 | 0.0577 | 0.2242 | 0.5698 |    0.0278 |
| trio           |        15764 |                    7336 | 0.6918 | 2.8066 | 2.8995 |    0.1667 |
| wide           |        71200 |                    9509 | 0.1568 | 0.4024 | 0.8573 |    0.3744 |
| win            |         3341 |                    2526 | 0.0422 | 0.1050 | 0.3222 |    0.0989 |

`l1_summary_*.csv`（特に all）の浮動小数は上表の丸め前が正本である。

### 8.3 補足（修正前の欠損）— 原因の確定

**§8.3.2 対策前**の L1 サマリ（候補行 111345・6 券種のみ）では、次の要因で **`show` / `frame_quinella` が出ていない**扱いになっていた。候補が 0 行の券種は集計上「欠損」に見える。

| 券種             | 直接原因（実装・本 CSV）                                                                                                                                                                                                                                                                                                                                                               |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `frame_quinella` | 枠連候補は `bracket_number` 列に依存する。本 `predictions.csv` には **枠番列が無い**ため、`_build_frame_quinella_candidates` は**常に空**になる。`w_frame_quinella>0` や枠連オッズの有無は、列が無い限り無関係である。                                                                                                                                                                 |
| `show`           | 複勝は単勝オッズから `predict_show_odds` により推定オッズを出し、次に TOML の `min_odds_show` / `max_odds_show` の**帯フィルタ**を通る。本初回 TOML（`best`）の帯（最適化由来に近い 1.23〜6.25 付帯）に対し、**当該実行で推定 `odds_raw`（複勝）が 1 行も帯に入らない**（`l1_diagnostics` の `n_horse_rows_in_show_odds_band=0`）。**閾値 `ev_threshold_show` より前に全行が落ちる**。 |

`scripts/run_t2_8_l1_candidate_summary.py` の出力 `l1_meta.json` には、上表の帯行数の切り分け用に **`l1_diagnostics` オブジェクト**を同梱する（再実行で更新する）。

#### 8.3.1 本番 L2 との比較上の注意

- **L2 ポートフォリオ実行**の `show` や枠が出る/出ないは、**その経路の CSV／列・校正の版**に依存する。L1 初回と**列構成が違う `predictions.csv` を読んだ場合、券種有無の比較は不正**になりうる。
- `frame_quinella` を L1 表に載せるには、少なくとも **`bracket_number` の付帯**、または枠番を導出できるデータ契約の確定が必要。

#### 8.3.2 対策（実装済み・8 券種同水準比較用）

**複勝 (`show`)**

- `PortfolioParams.use_linear_show_odds_when_floored`（既定 `false`）を追加した。`true` のとき、推定複勝オッズが校正器の **1.1 フロア付近**に張り付く行について、単勝オッズに対する **一次式**（`show_odds_slope` / `show_odds_intercept`）へ差し替えてから帯フィルタに掛ける。実装は `portfolio_simulator._build_single_candidates`（`show` 分岐）。
- 本番 `artifacts/portfolio_opt/best_portfolio_config.toml` に `use_linear_show_odds_when_floored = true` を追記した（P44 / 本番近似の候補構築と L1 を揃える）。

**枠連 (`frame_quinella`)**

- `data_loader.load_bracket_numbers_for_race_ids` を追加し、`predictions.csv` に枠番が無い場合も **DB（`race_entries`・成績区分 7）**から `race_id`+`horse_number` で `bracket_number` を左結合できるようにした。
- `scripts/run_t2_8_l1_candidate_summary.py` は **既定で**上記付帯を行う。オフライン時は `--no-enrich-bracket-from-db` を付ける。

`l1_meta.json` の `l1_diagnostics` は、複勝は上記一次式を含めた帯判定、枠連は `n_rows_with_bracket_notna` 等を出す。

### 8.4 v2.1 / L2c（MILP 可動枠）の着手メモ

`milp_selector` は従来、券種別**上限**（`type_cap`）のみで、**下限**は無かった。**実装 (2026-04-26 以降)** では `PortfolioParams.milp_min_spend_jpy_by_bet_type`（円; 各値は 0 以上）を渡すと、**当該レースに候補行が存在**し、かつ `0 < floor <= type_cap` の券種**だけ**、合計購入額に**下限**制約を付す（**hard** は `>= floor` 、**soft** は `+slack` と `milp_min_spend_soft_penalty_per_yen`）。`milp_min_spend_mode` が hard で最適化**不可**のとき、`milp_on_hard_infeasible_try_soft` が真なら **1 度だけ** soft に切り替え再解する。`floor > type_cap` の券は制約**を付けない**（スキップ）。CBC 時間は `milp_cbc_time_limit_sec` 。MILP が**不可/非最適**なら**貪欲**へ。本番 TOML (`best_portfolio_config.toml` ) には、当キー表と **0 埋め**の `[milp_min_spend_jpy_by_bet_type]` を**正本**として**載せた**（合議で円>0 へ**段階的**導入）。MILP 定式**内**に **3% スリッページ**は**入れない** — L2 の窓別 `roi_slippage_3pct` は `portfolio_out/portfolio_metrics.csv`（§4.4.2.2）。**券別**厳密は `portfolio_bets` の `profit_slip_3pct` と `aggregate_t2_8_l2a_bet_type_kpis.py` で集計する（2026-04-26 実装）。`future-work-track` §4.4 項7 と併照する。

## 9. L2 現状（T2-8j: L2a / L2b）

### 9.0 正本 run（L1 入力と一致）

- **L2a（L1 整合・旧 800/21000 円 枠 2026-04-26）** — `artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426/portfolio_out/`。**履歴対照**と 3 券種**のみ**の約定分析の**再現用**（合議正本ではない）。
- **L2a（5k/18 万 正本）** — `.../p44_t2_8v2_l1l2_aligned_20260426_budget5k/portfolio_out/`。**本番**想定予算帯の**現行**L2a 比較に用いる。差分要約は **§5.1.1** 。
- **L2a'（比較用）** — 旧 `p44_proxy_split20250401/stage2_c02`（**枠番未付帯**当時物）。L1 厳密**以外**の履歴。

### 9.1 窓別 `portfolio_metrics.csv`（抜粋）

**注**: `roi_slippage_3pct` は **3% 悪化払戻ストレス**の窓 ROI（`sum(payout_slip_3pct)/total_bet`）。下表の **5k/18 万 正本** 2 行は **2026-04-28** の `p44_t2_8v2_l1l2_aligned_20260426_budget5k` 再実走**同定**（`portfolio_metrics.csv` ）。その他の行は **2026-04-26** 時点の**アーカイブ**（**名目** ROI は常に `total_return/total_bet` でストレスより大きい）。

| case | 出力ルート        | window    | roi_slippage_3pct | sharpe_ratio |  total_profit | skip_rate |
| ---- | ----------------- | --------- | ----------------: | -----------: | ------------: | --------: |
| L2a  | 整合 旧 800/21k   | p44_late  |            1.7250 |      22.4074 |       741_272 |    0.0052 |
| L2a  | 整合 旧 800/21k   | p44_early |            1.6178 |      18.6308 |     1_063_041 |    0.0078 |
| L2a  | **5k/18 万 正本** | p44_late  |            1.4563 |      16.7106 | **4_392_627** |    0.0052 |
| L2a  | **5k/18 万 正本** | p44_early |            1.3811 |      15.0068 | **6_498_396** |    0.0078 |
| L2a' | 旧 proxy `...`    | p44_late  |            1.4726 |      17.9235 |     4_275_334 |    0.0051 |
| L2a' | 旧 proxy          | p44_early |            1.4041 |      15.7056 |     6_707_433 |    0.0078 |
| L2b  | weightpilot       | p44_late  |            1.3662 |       5.6164 |     2_559_451 |    0.5531 |
| L2b  | weightpilot       | p44_early |            1.3575 |       5.5871 |     4_771_909 |    0.3856 |

浮動小数の正本は各 `portfolio_out/portfolio_metrics.csv` である。整合 L2a では、枠付き候補が増えることで**グローバル**な MILP 採択と損失が L2a' から**わずかに変化**する。

**再実走メモ（§9.1 表の揃え）**: L2a 整合 旧 800/21k は `--budget-profile-toml configs/portfolio/budget_profile_800_21000.toml` を付与。L2a' は枠番未付帯アーカイブに寄せるため `--no-enrich-bracket-from-db` を付与。L2b は `t2_8_candidate_weights_20260426.toml` を `--params-toml` に指定（いずれも `split-date=2025-04-01`・入力 `predictions.csv` は各 `p44_portfolio_proxy_meta.json` と同一）。

**L2a 収益ゲート（運用）**: `uv run python scripts/check_t2_8_l2a_revenue_gates.py --portfolio-bets <portfolio_bets.csv>`（`--enforce-bet-types` 既定 `exacta,show,trio`。`--skip-slip` / `--skip-stability` でゲートを外せる）。ローカル正本パス: `uv run task t2-8-l2a-gate-check-budget5k`。CI / 凍結スナップショット: `uv run task t2-8-l2a-gate-check-ci`（`tests/fixtures/t2_8_l2a/*.csv.gz`）。

### 9.2 約定内訳（L2a `portfolio_bets`）

- **旧 800/21000 円 枠**（`p44_t2_8v2_l1l2_aligned_20260426/...`、券種×窓）: `p44_early` は `exacta` 2804 件、`win` 2151 件、`quinella` 46 件。`p44_late` は `exacta` 1510 件、`win` 361 件、`quinella` 9 件。 **その他 5 券種**は **0 行** 。
- **5k/18 万 正本**（`..._20260426_budget5k/...`）: 券種別**合算**行数（窓**混合**。窓**別**は CSV。再実走同定 **2026-04-28**）— `wide` 9531、`show` 9468、`trio` 7971、`exacta` 4455、`frame_quinella` 3888、`win` 2512、`quinella` 61、`trifecta` 1403。 §5.1.1 の表と**整合** 。
- §8.2 の L1 では 8 券種**候補**がある。旧枠 L2a は 3 券種**のみ**に約定が乗るが、5k/18 万 では**生 `w_trifecta` 診断前**は 5 券種**うち 4 券種**（`trifecta` 除く）に**乗る**ケースを**一読**用に**残す**。**2026-04-28 正本**は **8 券**の**合算**行**すべて**&gt;0 。旧 run で「0 行」と書いた 5 券種の解釈は、**必ず** §9.4 と**予算仮定**（§5.1.1）**を併せて**読む。

- L2b（旧 pilot）は従来どおり `exacta` 偏在。重み**のみ**は多様性に不安定（§5.1）。

### 9.3 旧 `p44_proxy_.../stage2_c02` の位置づけ

枠番未付帯で得た**アーカイブ**として残す。L2a の**数値厳密比較**用の**正本**パスは**予算仮定**に**従う**。**現行**は**§7.1**の`*_20260426_budget5k`である。旧 800/21k 枠**は**比較**用**である。

### 9.4 5 券種が `portfolio_bets` に 0 行の原因（確定・**主に旧 800 円/レース**仮定）

**5k/18 万 正本**で 4/5 券種に約定が乗ることと、**旧 800/21000 円** 仮定とを**区別**する。下表の**二系統**は、**`max_bet_per_race=800`** 当時**の** `p44_t2_8v2_l1l2_aligned_20260426` に**限る**。**5k/18 万** 特有の**別**挙動は **§9.4.1** 。

**旧枠** について、次の**いずれも**「L1 に候補が**無い**から」**ではない**（§8.2 済）。5 券種**いずれも** L1 上は**母集団**がある**が**、当該 L2a では**採択**（**約定 0 行**）**に** 至ら**ない** 。

| 分岐（**旧 800/レース 整合 L2a** ） | 条件（`race_decision.csv` 等）                                                                                                 | 意味（実装）                                                                                   |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| **A. `allocation_zero` 多発**       | 全 9543 レース中、理由に `allocation_zero` を**含む**行は**約 4225**。`decision=NO_BET` は **4290** 行 。                      | 候補は**非空**だが MILP 後 `selected` **空** → `NO_BET` と `allocation_zero`（下記コード）。   |
| **B. `BET` でも 3 券種のみ**        | `decision=BET` **5253** 。`portfolio_bets` 券種は **exacta / win / quinella** **のみ**（合計 **6881** 行・5 券種 **0 行**） 。 | 最適解**に 5 券種のチケットが一度も乗らない**（MILP の帰結。§5.1.1 の**予算**話と**接続**） 。 |

`allocation_zero` という**文言**の定義: MILP 採択 `selected` が**空**のとき、**当該レースに候補があった券種**ごとに同ラベルが**束ねて**出る（表示上は `show:allocation_zero|wide:...` の形）。

```1203:1221:src/vanguard/analysis/portfolio_simulator.py
    if selected.empty:
        return _SimWindowRaceStepResult(
            decision_row={
                "window": window,
                "race_id": race_id,
                "race_date": race_date.date().isoformat(),
                "decision": "NO_BET",
                "no_bet_reason": _format_no_bet_reason(
                    reason_codes=["allocation_zero"],
                    bet_types=bet_types_for_reason,
                ),
                "grade_cd": grade_cd,
                "grade_special_target": is_grade_special_target,
                "grade_special_applied": grade_special_applied,
                "grade_special_reason": grade_special_reason,
            },
            tickets=None,
            day_used_entry=None,
            grade_day_entry=None,
        )
```

**B（BET でも 5 券種 0 行）の解釈（旧 800/レース）**: レース当たりの`max_bet_per_race`が小さく、`int(max_bet×w[券種])`が 100 円単位を**満たぬ**券種のレースが多いと`selected`が**空**になり`allocation_zero`が**付く**。**BET** になった 5253 レース**でも**3 券種にしか行が乗らない。 **5k/18 万** では`type_cap` 実効が**拡大**し、**生 `w` 再配分前**は 5 券種**うち 4 券種**に約定行が**立つ**記録があった（§5.1.1 履歴）が、**2026-04-28 正本**は **8 券**（§5.1.1） 。

旧枠では`min_confidence_gap` 等による`NO_BET` は件数上少数である。`NO_BET` の主要要因は **`allocation_zero` が多数** である。

**再突き合わせ**に使う正本: `portfolio_out/race_decision.csv`・`run_meta.json`・`portfolio_bets.csv`（L2a の**現行**予算帯は `p44_t2_8v2_l1l2_aligned_20260426_budget5k`。**層比0.7:0.3 以降**の感度は §7.1a の `..._rerun_w713pre_l2c0_...` および `..._l2c_show200_wide200_...`。旧 800 円仮定は**履歴**比較用。§7.1 ）。

### 9.4.1 予算拡大**後**の 5 券種（5k/18 万 正本）

**§9.4** 本文（A/B 二系統）の**典型**は、**`max_bet_per_race=800`** 仮定に**最も**合う。 **5k/18 万** 正本では次の**別パターン**が立つ。

- 理由列に `allocation_zero` を**含む**行は**実質 0 近傍**。 `NO_BET` は **65/9543** 程度。 **BET** レース**多数** 。
- `portfolio_bets` では 5 券種の**うち**、**生 `w_trifecta` 診断前**の記録では **4 券種**に**大量**行、**`trifecta` のみ 0 行**であった。**2026-04-28 正本**は **8 券**（§5.1.1）。相対的 `ev` ・`topk` 等の附論は §8.2 および **§9.4.2** を**参照**。

**§5.1.1** との**関係**: §5.1 履歴表の 5 券種「**保留**（L2a 約定 0 行）」は **旧枠 L2a** 前提である。**5k/18 万** では 8/8 券**約定**（**2026-04-28** 同定）。**合議**は **§5.1.2** のゲート表を正とし、§5.1 の採用/保留列は**参照しない**。

### 9.4.2 `trifecta` の L2a 0 行（深掘り）— **券種別 `type_cap` が 100 円未満** かつ MILP の 100 円単位

**診断の対象（歴史）**: 小節 (1)〜(6) は、**生 `w_trifecta` 調整前**（`_normalize_weights` 後 `w_trifecta` ≈ **0.0113** ・`type_cap` = **56** 円）の**再現**である。 **正本（2026-04-28 以降）**は §5.1.1 ・**末尾 (7)** 。

**結論**（5k/18 万 ・`best_portfolio_config.toml` ＋ 既定予算マージ・**上記診断時**の生`w`）: 三連単の **`portfolio_bets` 0 行**の主因は、相対的 `ev` の**順位**より**前**に、ポートフォリオ MILP（`_solve_milp_dataframe`）の**券種別上限制約**で三連単に割り当たる円 `type_cap = int(max_bet_per_race * w)`（$w$ は**正規化**重み）が **56 円**となり、目的変数・他券存在に**依らず**、**1 点あたりの購入が最低 100 円**の定式下では**正の採択が不可能**なためである。

1. **L1 では候補がある**（§8.2）: `trifecta` は `n_candidates=12294` ・`n_races_with_candidates=1407`。「候補ゼロ」**のみ**を理由に 0 行を説明することは**できない**。
2. **数値**（**診断時** `load_params_from_toml` 。`max_bet_per_race=5000`）: `_normalize_weights` 後 `w_trifecta` は約 **0.0113** 、`type_cap = int(5000 * w) = 56` 円。**56 円は 100 円未満**。他券（例: `frame_quinella` は `type_cap=191`）はいずれも **100 円以上**（再現は下記スニペット。**現**正本は `uv run task t2-8-milp-type-caps`）。
3. **定式**（抜粋）: 各候補行 $i$ に、購入円＝$100y_i$、$y_i$ は非負整数。三連単の添字集合を $T$ とすると
   $\sum_{i \in T} 100y_i \le \texttt{type\_cap}$ 。
   任意の 1 行を正に買うなら $y_i \ge 1$ より左辺 $\ge 100$。**`type_cap=56` のとき $100 > 56$ で不可** 。従って最適解では三連単の**全行**で $y_i=0$（MILP が**最適**に到達するレースでは三連単は乗らない。貪欲に落ちるケースの挙動は**別**だが、本正本走では**主に** MILP 経路である）。

```161:186:src/vanguard/analysis/milp_selector.py
    for bt in _MILP_BET_TYPE_ORDER:
        bt_indices = [i for i in idx if bet_types_col[i] == bt]
        if not bt_indices:
            continue
        w = weights.get(bt, 0.0)
        type_cap = int(params.max_bet_per_race * w)
        prob += pulp.lpSum(x[i] for i in bt_indices) <= params.max_tickets_per_race_per_type
        prob += pulp.lpSum(y[i] * 100 for i in bt_indices) <= type_cap
        floor_yen = int(min_spend.get(bt, 0))
        if floor_yen > 0 and type_cap > 0 and floor_yen <= type_cap:
            line = pulp.lpSum(y[i] * 100 for i in bt_indices)
            if use_soft and penalty > 0.0:
                sbt = pulp.LpVariable(f"smin_{bt}", lowBound=0, cat="Continuous")
                slacks.append(sbt)
                prob += line + sbt >= floor_yen
            else:
                prob += line >= floor_yen
    if use_soft and slacks and penalty > 0.0:
        obj += -penalty * pulp.lpSum(s for s in slacks)

    prob += obj
    prob += pulp.lpSum(y[i] * 100 for i in idx) <= params.max_bet_per_race

    for i in idx:
        prob += y[i] >= x[i]
        prob += y[i] * 100 <= params.max_bet_per_race * x[i]
```

- **(4) 旧枠**: `max_bet_per_race=800` では `type_cap = int(800 * w) = 9` 円であり、同じく 100 円未満。§5.1.1 ・§9.4 当時の三連単 0 行とも**一貫**。
- **(5) 附論**（`ev`）: 三連単の L1 中央値 `ev` は `trio` / `wide` より**低い**（§8.2）。`type_cap` を 100 円**以上**に引き上げた**仮定**のもとでは、MILP 目的（`ev_adj` 加重和）により他券の方が**選ばれやすい**余地は**残る**。いま観測の「**全行ゼロ**」を説明するには不十分であり、**必須**の説明は (1)〜(3) の**券種上限と 100 円単位**である。
- **(6) 改修の向き**（**合議外メモ**）: 生 `w_trifecta` を大きくし正規化後 $w$ で `int(max_bet_per_race * w) \ge 100` にする。または MILP 変数の購入単位・制約定式の見直し。`[milp_min_spend_jpy_by_bet_type]`（**下限**）だけでは「**上限**が 100 円未満で**1 点も買えない**」事態は**解消不能**（§8.4 参照）。
- **(7) 正本更新（2026-04-28）** : `artifacts/portfolio_opt/best_portfolio_config.toml` で**生** `w_trifecta = 0.02` ・`w_quinella` から**同額**減算（**8 券**生`w` 和**不**変。主軸4:非主軸4 = **0.7:0.3** 維持。`_PRIMARY_FOUR` 定義**では**`trio`は主軸。三連単は**非**主軸）。正規化後 `w_trifecta=0.02` ・`type_cap=100` 円。`run_p44_portfolio_from_predictions.py` を `p44_t2_8v2_l1l2_aligned_20260426_budget5k` に**再**実走し、§5.1.1・§5.1.2・§9.1 ・`artifacts/analysis/t2_8_l2a_kpi_budget5k_slipcols_20260426.md` ・`artifacts/analysis/t2_8_l2a_slippage_proxy_budget5k_20260428.md` を**更新**。`tests/fixtures/t2_8_l2a/p44_t2_8v2_l1l2_aligned_20260426_budget5k_portfolio_bets.csv.gz` を**差し替**え、`uv run task t2-8-l2a-gate-check-ci` **通過**。

**再現（券種別 `type_cap`）** :

```bash
cd /path/to/vanguard
uv run python -c "from pathlib import Path
from vanguard.analysis.portfolio_simulator import load_params_from_toml, _normalize_weights
p = load_params_from_toml(Path('artifacts/portfolio_opt/best_portfolio_config.toml'))
w, m = _normalize_weights(p), int(p.max_bet_per_race)
print('max_bet_per_race', m)
[print(bt, int(m * w[bt])) for bt in w]
"
```

**回帰**（MILP の 100 円単位と上限制約）: `uv run pytest tests/unit/test_phase_c.py::TestMilpSelectorDataFrame::test_milp_type_cap_below_100_yen_prevents_spend` 。手元の**券別 `type_cap` 表**（本番 TOML＋予算正本相当）: `uv run task t2-8-milp-type-caps`（`scripts/print_milp_bet_type_caps.py` ）。

## 10. 改訂履歴

| 日付       | 内容                                                                                                                                                                                                                                                    |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-29 | `tests/fixtures/t2_8_l2a/p44_t2_8v2_l1l2_aligned_20260426_budget5k_portfolio_bets.csv.gz` を `..._repro_budget5k_20260429` から再生成（deterministic gzip）し、`uv run task t2-8-l2a-gate-check-ci` の通過を再確認。                                    |
| 2026-04-29 | §7.1b: P44 budget5k **再現**（`..._repro_budget5k_20260429` と正本 **MD5 一致**）および **L2c0** 対照走・KPI/代理 md・`task t2-8-l2a-kpi-md-repro-l2c0-budget5k` 等を追加。                                                                             |
| 2026-04-29 | §7.1: T2-8f 四週目安の**中間確認** `task t2-8-l2a-periodic-smoke` を `pyproject.toml` に追加し、`execution-backlog` ・`operations-guide` に目安日と手順を追記。§7.1 本文にコマンド一行を追加した。                                                      |
| 2026-04-29 | §7.1a: **`show`/`wide` 各 200 円**（hard）の**当面維持**を**合議確定**（`future-work-track` §4.4.4 項7・`results-history` §6.16・`execution-backlog`・`strategy-and-roadmap` を同期）。TOML 差分**な**し。                                              |
| 2026-04-29 | §7.1a 手順1: 本番 TOML に L2c 下限が載っていても L2c0 感度を出せるよう `run_p44_portfolio_from_predictions.py` に **`--clear-milp-min-spend`** を追加し、コマンド例を更新した。                                                                         |
| 2026-04-28 | §5: `future-work-track` §4.4 ・`strategy-and-roadmap`（二層運用）・`execution-backlog` T2-8v2 との**横断突合**で合議内容の**食い違いなし**を確認し、**推奨可決**を記録。                                                                                |
| 2026-04-28 | §9.4.2: 券別 `type_cap` 診断 `print_milp_bet_type_caps.py` ・`task t2-8-milp-type-caps` を追加。`optimization-design` §9.4.1 へ p42 への接続を追記。                                                                                                    |
| 2026-04-28 | `results-history` §6.16 ・`methodology-and-metrics` §3.3: 可決・`type_cap` 診断の**節目要約**を反映。                                                                                                                                                   |
| 2026-04-28 | `operations-guide` §5.4.3: T2-8 変更前の `t2-8-milp-type-caps` 手順を追記。§5.2 に本文参照。                                                                                                                                                            |
| 2026-04-28 | 本番 `best_portfolio_config.toml` : 生 `w_trifecta=0.02` ・`w_quinella` 減算（0.7:0.3 維持）。P44 `budget5k` 再実走。§5.1.1 ・§5.1.2 ・§9.1 ・KPI/代理 md ・`tests/fixtures/.../portfolio_bets.csv.gz` 更新。§9.4.2 (7) 。`t2-8-l2a-gate-check-ci` 通過 |
| 2026-04-28 | §9.4.2: `type_cap` 100 円未満のとき MILP 採択が**空**になりうることの回帰 `test_milp_type_cap_below_100_yen_prevents_spend`（`test_phase_c.py`）を追加。                                                                                                |
| 2026-04-27 | §9.4.2: 5k/18 万 L2a における `trifecta` 0 行の**主因**を、MILP 券種別上限制約（`type_cap` 56 円・**100 円未満**）と 100 円単位制約の**構造的不可能**として確定。§5.1.1・§9.4.1 本文を §9.4.2 へ参照接続。                                              |
| 2026-04-26 | 初版（L1/L2 分離の手順正本。v1 証跡の位置づけを明記）                                                                                                                                                                                                   |
| 2026-04-26 | L1 抽出スクリプト追加・c02 初回実走・L2a/L2b を v2 証跡へ統合                                                                                                                                                                                           |
| 2026-04-26 | T2-8k: §5.1 に v2.0 判定表と v1 差分（一文）を追記                                                                                                                                                                                                      |
| 2026-04-26 | T2-8l: §5.2 に本番 TOML 反映なし（L2c・調査優先）を記録                                                                                                                                                                                                 |
| 2026-04-26 | §8.3/8.4: `show`／枠連の欠損原因を確定。L1 スクリプトに `l1_diagnostics` 追加                                                                                                                                                                           |
| 2026-04-26 | §8.3.2: 8 券種比較向けに複勝一次式差し替え・DB 枠番付帯を実装                                                                                                                                                                                           |
| 2026-04-26 | §8.1/§8.2: 対策後 L1 再集計（8 券種・`n_candidate_rows=160240`）を反映                                                                                                                                                                                  |
| 2026-04-26 | §1.3/§5.1/§6/§7/§9: P44 枠番付帯で L2a 正本を L1 と整合。合議表を更新                                                                                                                                                                                   |
| 2026-04-26 | §9.4: 5 券種が `portfolio_bets` 0 行の原因（NO_BET/ allocation_zero と BET 側の不採択）を追記                                                                                                                                                           |
| 2026-04-26 | §7.1: 予算正本 5k/18 万 反映後の L1/L2a/L2b 再実走（`*_20260426_budget5k` 出力量。§5.1 旧枠 L2 表はアーカイブ）                                                                                                                                         |
| 2026-04-26 | §5.1.1・§9.1〜§9.4.1: 5k/18 万 再走で L2a が 4/5 券種約定・BET/NO_BET/ `allocation_zero` 激変。旧枠前提の 5 券種 0 行は**予算仮定依存**と**確定**                                                                                                       |
| 2026-04-26 | §5.1.1: 8 券種合議表に旧 800/2.1 万 L2a と 5k/18 万 L2a（二窓合算）併記列を追加。§9.3 および §5.1.1 KPI 段落の文面を整理                                                                                                                                |
| 2026-04-26 | T2-8k 改: **§5.1.2** 予算正本 5k/18 万 L2a 一表。`future-work-track` 4.4.4 項5・`execution-backlog` T2-8v2 を同期。§5.2 に反映猶予を追記                                                                                                                |
| 2026-04-26 | §8.4: L2c 向け `milp_min_spend_jpy_by_bet_type` 試作（MILP 硬下限。`milp_selector` ・`future-work-track` 項7 追補）                                                                                                                                     |
| 2026-04-26 | §8.4: TOML 表 `[milp_min_spend_jpy_by_bet_type]` ・`load_params_from_toml` 取り込みを文書化（テスト: `test_load_params_from_toml_milp_min_spend_jpy_by_bet_type`）                                                                                      |
| 2026-04-26 | §5.1.2: v2.1 主軸を4券（核3: `exacta`/`show`/`trio` 、第4: `wide` ）に合議改定                                                                                                                                                                          |
| 2026-04-26 | §5.1.2: TOML 生`w` による層和比 主軸4:非主軸4 = 0.7:0.3（合議日付は本文）。`_normalize_weights` 後の解釈を追記                                                                                                                                          |
| 2026-04-26 | 本番 `best_portfolio_config.toml` の生`w` を上記 0.7:0.3 へ**固定**（層内比は従来最適化値から再スケール）。回帰: `test_best_portfolio_config_v21_layer`                                                                                                 |
| 2026-04-26 | 項2〜5: L2c ソフト/2 段/CBC 正本/スリッページ併走注記。§6/§8.4・`future-work-track` 項7・`optimization-design` §9.4.1・`execution-backlog` 。テスト: `TestMilpSelectorDataFrame::test_milp_hard_infeasible_then_soft_second_call` 等                    |
| 2026-04-26 | §7.1a: P44 再実走2本（w713+L2c0 / w713+show・wide下限200）。§5.1.3 スリッページ代理・`aggregate_t2_8_l2a_slippage_proxy.py` 。§7.2 単体レースMILP手順。§5.2 TOML掲載状況更新                                                                            |
| 2026-04-26 | §5.1.2/§5.1.3: 下表の**スナップショット**位置づけ・L2c0 スリッページ代理 md 追加。`pyproject.toml` taskipy `t2-8-l2a-*` 4 タスク。`future-work-track` 項7 残差更新                                                                                      |
| 2026-04-26 | **合議正本を v2.1 に一本化**: §5 冒頭宣言、§5.1 を履歴アーカイブ化、§5.1.2 を「唯一の数値正本」と明示、§5.2 題名、§5.3・§7.1・§9.4 の文言整合                                                                                                           |
| 2026-04-26 | L2a ゲート: CI 用 `task t2-8-l2a-gate-check-ci` と `tests/fixtures/t2_8_l2a/*.csv.gz` を追記（`methodology-and-metrics` §3.3・`future-work-track` §4.4 正本一文）                                                                                       |
| 2026-04-26 | §7.1a: L2c `show`/`wide` 下限 200 円の**当面維持**を運用合議として明記。`execution-backlog`・`strategy-and-roadmap` を §5.1.2 正本・次回再評価目安・CI に同期                                                                                           |
| 2026-04-26 | §4 表: L2c を実装済みに更新。`operations-guide` §5.4.3 に L2a CI ゲート・フィクスチャ差し替えの運用一行を追記                                                                                                                                           |
