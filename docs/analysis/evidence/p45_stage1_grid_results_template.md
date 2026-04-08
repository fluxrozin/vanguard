# P4-5 Stage1 格子・前走パイロット ablation 結果（記入用テンプレ）

`profitability_runner` 実行後に指標を転記する。第一級指標は `docs/spec/methodology-and-metrics.md` §3.1 および `docs/spec/feature-selection-protocol.md` §3.1。

| 項目          | 記入例               |
| ------------- | -------------------- |
| 実行日        |                      |
| Git コミット  | `git rev-parse HEAD` |
| DB / 環境メモ |                      |

## 1. オッズ × expanded（4 セル）

| セル | `include_odds` | `include_expanded` | `[run].name` | 成果物ディレクトリ（`artifacts/backtest/...`） | `roi_proxy_corrected`（代表） | `max_drawdown` | `n_bets` | 備考 |
| ---- | -------------- | ------------------ | ------------ | ---------------------------------------------- | ----------------------------- | -------------- | -------- | ---- |
| A    | true           | true               |              |                                                |                               |                |          |      |
| B    | true           | false              |              |                                                |                               |                |          |      |
| C    | false          | true               |              |                                                |                               |                |          |      |
| D    | false          | false              |              |                                                |                               |                |          |      |

## 2. 前走順位パイロット（各セルでベースライン対 `include_prev_k_pilot=true`）

| セル | ベースライン `predictions` パス | prev_k オン `predictions` パス | 差分メモ（§3.1） |
| ---- | ------------------------------- | ------------------------------ | ---------------- |
| A    |                                 |                                |                  |
| B    |                                 |                                |                  |
| C    |                                 |                                |                  |
| D    |                                 |                                |                  |

## 3. 解釈（任意）

- 高相関・グループ相互作用: `feature-selection-protocol.md` §8.3
