# 単体レース: 多点ストレスプロファイル（一時可視化）証跡

Status: **完了**（2026-06-02）  
計画: [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md)（Phase 0B）

正本 JSON: `artifacts/backtest/single_race_multi_ticket_stress_20260602.json`

**注意**: 本ランは本番設定ではない。多点の「差」を見るための **一時レバー束** である。

## 1. 目的

標準・積極いずれでも `max_tickets_total` を上げても平均点数が動かない問題に対し、**上限以外のレバー** で選抜点数と実現指標の感度を確認する。

## 2. 適用レバー（`--multi-ticket-stress`）

| レバー           | 値                                                    |
| ---------------- | ----------------------------------------------------- |
| 戦術             | なし（標準 TOML + 予算正本 5,000 円）                 |
| EV 閾値          | 全券種 **-0.05**                                      |
| 候補             | `pair_topk=10`（wide / 馬連 / 枠連 / 三連複）         |
| Kelly 1 点上限   | **350 円**                                            |
| 選抜             | **greedy** + `or_hit=600` + `ticket_count_weight=0.5` |
| ゲート追い込み   | `min_distinct_horses=3`, `min_tickets=2`              |
| 予算拡大         | `scale_stakes_to_budget=true`                         |
| 点数上限グリッド | 3, 6, 10, 15                                          |

再現:

```bash
uv run task analysis:single-race-multi-ticket-stress-sweep
```

## 3. 結果（フル 9,351 レース・決済あり）

| 点数上限 | **平均点数** | ゲート通過率 | 期待利益/レース | 実現利益/レース |  実現 ROI | 期間合計損益 | 平均投資/レース |
| -------: | -----------: | -----------: | --------------: | --------------: | --------: | -----------: | --------------: |
|        3 |     **1.94** |        44.1% |             282 |            -108 | **0.857** |     -446,260 |             756 |
|        6 |     **4.20** |        99.6% |             699 |            -211 |     0.832 |   -1,969,010 |           1,257 |
|       10 |     **5.75** |        99.6% |             918 |            -300 |     0.826 |   -2,798,710 |           1,722 |
|       15 |     **5.75** |        99.6% |             918 |            -300 |     0.826 |   -2,798,710 |           1,722 |

- **上限 3 vs 10 で平均点数 1.94 → 5.75（約 3 倍）** と、多点の差が **可視化できた**。
- **10 以降は頭打ち**（予算 5,000 円・Kelly 350・馬/券種 cap）。
- 点数を増やすと **実現 ROI は悪化**（0.857 → 0.826）。期待利益は増えるが決済ではマイナス拡大。

## 4. 標準グリッド（上限のみ）との対照

| 条件                                                                                              | cap=10 付近の平均点数 | 購入率(1枚以上) |
| ------------------------------------------------------------------------------------------------- | --------------------: | --------------: |
| 標準・greedy+3520（[`standard_20260602`](./single_race_ticket_count_sweep_standard_20260602.md)） |              **0.33** |             27% |
| **本ストレス**                                                                                    |              **5.75** |          100%\* |

\* `bet_rate` は gate 前の ticket_count>0。ゲート通過は cap=10 で 99.6%。

→ **多点差は上限ではなく「候補・EV・1点額・目的関数・ゲート」側にあった** ことが確認できる。

## 5. 解釈（一時検証として）

1. **レバーを緩めれば多点化は可能**（6〜10 点オーダーまで到達）。
2. **本番標準のまま上限だけ上げても動かない**のは、上記レバーが効いた状態と本番が別物だからである。
3. 多点化は **実現では不利**（本データ・本予測）。「点数を増やすほど儲かる」仮説は棄却方向。

## 6. カスタム例

ゲート追い込みなし・pair_topk だけ拡大:

```bash
uv run python scripts/run_single_race_opt_experiments.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21/20260405-102856/predictions.csv \
  --ev-threshold-shift -0.03 \
  --pair-topk 12 \
  --kelly-max-bet-per-ticket 400 \
  --selector-modes greedy \
  --objective-or-hit-weights 600 \
  --ticket-count-weight-grid 0.5 \
  --max-tickets-total-grid 3,10 \
  --with-settlement \
  --settlement-payouts-csv artifacts/backtest/settlement_payouts_supplement_t67_20260405.csv
```

## 7. 関連

- 手順: [`single_race_ticket_count_sweep_guide_20260602.md`](./single_race_ticket_count_sweep_guide_20260602.md) §8
- 標準上限のみ: [`single_race_ticket_count_sweep_standard_20260602.md`](./single_race_ticket_count_sweep_standard_20260602.md)
