# P4-2 T2-8 主力券種選定（初回定量化・2026-04-26）

> 注記: 本書は **T2-8v1**（`portfolio_bets` 等の**執行後**指標中心）の記録である。  
> L1/L2 分離の本番向け手順は [`p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md`](p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) を正本とする。

## 1. 目的

`future-work-track.md` §4.4 で定義した **T2-8（主力券種選定）** のうち、初回として **T2-8a（対象 run 固定）〜T2-8c（券種別 KPI・期間分割）** を実行し、主力候補の土台を定量で固定することを目的とする。

## 2. 固定した対象 run（T2-8a）

- 入力ルート: `artifacts/portfolio_opt/p44_proxy_split20250401/`
- 対象 5 条件:
  - `baseline`
  - `drop_equipment`
  - `stage2_c01`
  - `stage2_c02`
  - `stage2_c03`
- 入力ファイル: 各条件 `portfolio_out/portfolio_bets.csv`

## 3. 集計方法（T2-8b）

`portfolio_bets.csv` を `bet_type` で groupby し、次を算出した。

- `n_bets`
- `hit_rate`
- `roi_on_stake = 1 + sum(profit) / sum(bet_amount)`
- `profit`（合計損益）

補助として `window`（`p44_early` / `p44_late`）でも同指標を算出した。

## 4. 初回結果（T2-8b, T2-8c）

## 4.1 全期間（window 全体）

| run        | bet_type | n_bets | roi_on_stake | hit_rate |    profit |
| ---------- | -------- | -----: | -----------: | -------: | --------: |
| baseline   | exacta   |   3504 |       1.7276 |   0.1096 | 254964.93 |
| baseline   | quinella |   1075 |       0.9435 |   0.3433 |  -6069.79 |
| baseline   | win      |   2452 |       0.8827 |   0.0869 | -28773.60 |
| stage2_c02 | exacta   |   3502 |       1.7247 |   0.1108 | 253799.10 |
| stage2_c02 | quinella |   1067 |       0.9346 |   0.3402 |  -6974.91 |
| stage2_c02 | win      |   2500 |       0.8217 |   0.0784 | -44583.10 |

## 4.2 期間分割（抜粋: stage2_c02）

| window    | bet_type | n_bets | roi_on_stake | hit_rate |    profit |
| --------- | -------- | -----: | -----------: | -------: | --------: |
| p44_early | exacta   |   2378 |       1.7910 |   0.1030 | 188108.37 |
| p44_early | quinella |    650 |       0.8484 |   0.3077 |  -9855.73 |
| p44_early | win      |   2151 |       0.8403 |   0.0809 | -34359.90 |
| p44_late  | exacta   |   1124 |       1.5844 |   0.1272 |  65690.72 |
| p44_late  | quinella |    417 |       1.0691 |   0.3909 |   2880.82 |
| p44_late  | win      |    349 |       0.7071 |   0.0630 | -10223.20 |

## 5. 所見（初回）

1. 本集計対象では、実際に賭けが立っている券種は **3 券種（`win` / `quinella` / `exacta`）** である。残り 5 券種は当該 `portfolio_bets.csv` 群で `n_bets=0` である。
2. `exacta` は 5 条件すべてで ROI>1.0 かつ母数も大きく、初回の主力候補である。
3. `win` は 5 条件すべてで ROI<1.0 であり、主力採用は見送るのが妥当である。
4. `quinella` は全体では ROI<1.0 だが、`late` 側のみ 1.0 超の条件があり、探索層の継続監視候補である。
5. **3〜4 主力を 8 券種から選ぶには、現行設定のままでは観測券種が不足**している。次段では「候補生成はあるが最終約定されない券種」の切り分けが必要である。

## 6. T2-8d 暫定ウェイト案（初版）

現行の観測実績では `exacta` の優位が明確であり、主力 3〜4 券種の条件は未充足である。  
このため初版は **例外運用（主力 1 券種）** として次を提案する。

| bet_type       | 日本語 | 層   | 暫定 raw weight |
| -------------- | ------ | ---- | --------------: |
| exacta         | 馬単   | 主力 |            0.82 |
| quinella       | 馬連   | 探索 |            0.08 |
| win            | 単勝   | 探索 |            0.05 |
| show           | 複勝   | 探索 |            0.01 |
| wide           | ワイド | 探索 |            0.01 |
| frame_quinella | 枠連   | 探索 |            0.01 |
| trio           | 三連複 | 探索 |            0.01 |
| trifecta       | 三連単 | 探索 |            0.01 |

- 主力層合計: **0.82**
- 探索層合計: **0.18**
- 目的: 収益源の集中（`exacta`）と、未観測券種のトラフィック確保を両立すること

## 7. T2-8e 0件券種の要因切り分け（初回）

`p44_proxy_split20250401/*/portfolio_out/run_meta.json` の `skip_by_reason` を確認した。5 条件で共通して、次が支配的である。

1. **`wide:allocation_zero` が最大**（約 4,580〜4,640 件）
2. 次点で **`wide:allocation_zero|trifecta:allocation_zero`**（約 146〜169 件）
3. **`wide:allocation_zero|trio:allocation_zero`** も継続出現（約 20〜25 件）

補足:

- `show` / `frame_quinella` / `trio` / `trifecta` は `portfolio_bets.csv` で約定 0 件である
- 主因は EV 単独ではなく、**配分段で 0 に落ちるケース（allocation_zero）** が先に発生している点である
- 次段では「候補生成件数 → EV 通過件数 → 配分通過件数」の 3 段監査を追加し、0件原因を列ごとに固定する

## 8. T2-8f 昇降格ルール（初版固定）

- **再評価周期**: 4 週ごと
- **昇格条件**: 探索券種が連続 2 回の評価で、主力下位より `roi_on_stake` と `roi_slippage_3pct` の双方で上回る
- **降格条件**: 主力券種が連続 2 回で収益ゲート未達、または `early/late` 片側崩壊が継続
- **据え置き条件**: 優位差なし、または母数不足
- **初版の例外**: 観測券種不足時は主力 1〜2 券種運用を許容し、探索層比率（0.10〜0.20）を維持する

## 9. T2-8g 仕様同期確認（2026-04-26）

- `future-work-track.md` §4.4: 進捗同期済み
- `execution-backlog.md` T2-8: 進行同期済み
- `strategy-and-roadmap.md` 券種別ゲート: 判定順を同期済み
- `api-and-data-contract.md` / `optimization-design.md`: **今回は契約値・API 列挙・計算式の変更なし**。追記は不要と判断する

## 10. 次アクション

1. `allocation_zero` の内訳監査（候補→EV→配分）を追加し、0件券種の因果を固定する
2. 探索層の約定を維持するため、券種別最小配分または配分制約の感度実験を追加する
3. 4 週再評価テンプレを作成し、次回判定日を `execution-backlog.md` に記録する

## 11. T2-8d 追試（比較 run 1 本）

暫定ウェイト案の有効性を確認するため、`run_p44_portfolio_from_predictions.py` で比較 run を 1 本実行した。

- 入力 predictions: `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv`
- 基準設定: `artifacts/portfolio_opt/best_portfolio_config.toml`
- 比較設定: `artifacts/portfolio_opt/t2_8_candidate_weights_20260426.toml`
- 出力: `artifacts/portfolio_opt/p44_proxy_split20250401_weightpilot/stage2_c02/portfolio_out/`
- split: `2025-04-01`

### 11.1 券種別結果（旧 c02 vs 暫定ウェイト）

| case  | bet_type | n_bets | roi_on_stake | hit_rate |     profit |
| ----- | -------- | -----: | -----------: | -------: | ---------: |
| old   | exacta   |   3502 |       1.7247 |   0.1108 |  253799.10 |
| old   | quinella |   1067 |       0.9346 |   0.3402 |   -6974.91 |
| old   | win      |   2500 |       0.8217 |   0.0784 |  -44583.10 |
| pilot | exacta   |   4475 |       1.4085 |   0.0682 | 1057424.76 |

### 11.2 窓別ポートフォリオ指標

| case  | window    | roi_slippage_3pct | sharpe_ratio | total_profit | skip_rate |
| ----- | --------- | ----------------: | -----------: | -----------: | --------: |
| old   | p44_late  |            1.3087 |       5.0268 |        58348 |    0.6380 |
| old   | p44_early |            1.2778 |       6.0978 |       143892 |    0.4449 |
| pilot | p44_late  |            1.4191 |       5.6632 |       379711 |    0.5853 |
| pilot | p44_early |            1.4028 |       5.3791 |       677712 |    0.5249 |

### 11.3 所見（追試）

1. 暫定ウェイト案では **約定が `exacta` へ単一集中**し、`win` / `quinella` は 0 件になった。
2. `roi_slippage_3pct` は early/late とも旧 c02 を上回ったが、分散抑制の観点では券種分散が縮小した。
3. 二層運用の意図（探索層を維持して昇格機会を残す）に対して、現設定では探索層の約定が出ていない。  
   次段では探索層向けに `allocation_zero` 緩和または券種別最小配分の導入可否を検討する。

## 12. T2-8e 因果分解（NO_BET 理由の比較）

`race_decision.csv` を用いて、`NO_BET` の内訳と `allocation_zero` の券種別出現回数を比較した。

### 12.1 `NO_BET` の上位理由（old vs pilot）

- **old（c02 既存）**:
  - `wide:allocation_zero`: 4612
  - `wide:allocation_zero|trifecta:allocation_zero`: 154
  - `wide:allocation_zero|trio:allocation_zero`: 21
- **pilot（暫定ウェイト）**:
  - `wide:allocation_zero|trio:allocation_zero`: 2629
  - `wide:allocation_zero`: 1386
  - `win:allocation_zero|wide:allocation_zero|trio:allocation_zero`: 462
  - `win:allocation_zero|wide:allocation_zero`: 343

### 12.2 `allocation_zero` 券種別カウント

| case  | wide | trio | win | trifecta | quinella |
| ----- | ---: | ---: | --: | -------: | -------: |
| old   | 4787 |   21 |   0 |      154 |        0 |
| pilot | 5157 | 3417 | 921 |      308 |       29 |

### 12.3 解釈

1. old では `allocation_zero` がほぼ `wide` に集中していた。
2. pilot では `trio` / `win` / `trifecta` / `quinella` に `allocation_zero` が拡散し、探索層の配分落ちが増えた。
3. したがって現状の探索層 0 件は「候補が全く無い」だけでなく、**配分段（MILP）の選抜結果**として発生している。

## 13. 再現メモ

`uv run python` の単発集計で `p44_proxy_split20250401` 配下 5 条件の `portfolio_bets.csv` を読み、`bet_type` と `window` で集計した。実行ログはチャット実行履歴を正本とする。
