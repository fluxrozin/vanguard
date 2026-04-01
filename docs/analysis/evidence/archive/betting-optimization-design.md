# 馬券購入最適化戦略 設計書（Web UI/API 運用向け）

> 移行中注記: 本書の統合先は `docs/spec/optimization-design.md` である。最新の正本は統合先を参照すること。本書は履歴参照専用とし、更新は統合先のみで実施すること。
> 旧参照読み替え: 本書内の `docs/analysis/*` および `docs/architecture/*` 参照は履歴表記である。現行正本は以下へ読み替えること。
>
> - `docs/analysis/next-actions.md` -> `docs/guide/execution-backlog.md`
> - `docs/analysis/operations-guide.md` -> `docs/guide/operations-guide.md`
> - `docs/analysis/roadmap.md` -> `docs/guide/strategy-and-roadmap.md`
> - `docs/analysis/model-and-text-protocol.md` / `docs/analysis/feature-dictionary.md` -> `docs/spec/methodology-and-metrics.md`
> - `docs/architecture/system-design.md` -> `docs/spec/system-design.md`
> - `docs/architecture/api-contract.md` / `docs/architecture/data-platform-design.md` -> `docs/spec/api-and-data-contract.md`
> - `docs/architecture/betting-optimization-design.md` -> `docs/spec/optimization-design.md`
> - `docs/architecture/webui-guide.md` -> `docs/spec/webui-guide.md`

## 1. 文書の目的

本書は、レース単位の購入候補を「券種別期待値」と「リスク制約」に基づいて最適化するための詳細設計を定義する正本である。  
対象は Web UI から実行される予測 API であり、単勝・複勝・ワイド・馬連・馬単・三連複・三連単の候補生成、選抜、推奨投資額配分を一貫して説明可能にすることを目的とする。

## 2. 背景と課題

現行の簡易ロジックは、上位馬へ券種ラベルを割り当てる実装が混在し、以下の課題を持つ。

1. 券種固有の当たり方（単勝/複勝/ワイド）を確率モデルで分離できていない。
2. ワイドが 2 頭ペアであるという構造を十分に扱えない実装経路が存在した。
3. 投資額が EV（期待値）強度とリスク上限から厳密に決定されていない。
4. 「なぜその券を買うか」の説明可能性が弱い。

本設計は上記 4 点を解消する。

## 3. スコープ

### 3.1 対象

- API レイヤ:
  - `POST /api/races/{race_id}/predict`
  - `GET /api/jobs/{job_id}`
  - `GET /api/races/{race_id}/prediction/latest`
- ドメインモデル:
  - `PredictionTicket`（組み合わせ券拡張を含む）
- Web UI 表示:
  - 購入候補馬券カード
  - 見送り時の参考候補表示

### 3.2 対象外

- 実払戻データを使うオンライン学習の本番運用
- 発注 API 連携（自動購入）

## 4. 設計原則

1. **券種分離原則**: 券種ごとに確率・オッズ・EV の計算を分離する。
2. **制約先行原則**: 予算、点数上限、最小投資単位など運用制約を先に固定する。
3. **説明可能原則**: すべての候補に計算根拠文字列を残す。
4. **後方互換原則**: 既存 API クライアントが破綻しない追加方式を採用する。
5. **段階導入原則**: 近似モデル -> 校正モデル -> 最適化ソルバの順に導入する。

## 5. 最適化問題の定義

### 5.1 入力集合

レース `r` に対して、候補券集合 `T_r` を生成する。候補券 `t` の属性は以下である。

- `bet_type(t)`: `win|show|wide|quinella|exacta|trio|trifecta`
- `p_t`: 券 `t` の的中確率
- `o_t`: 券 `t` の想定オッズ（払戻倍率）
- `eri_t = p_t * o_t`: 期待値指数
- `u_t`: 投資単位（100 円単位）
- `risk_t`: リスク寄与（券種係数 + 相関係数）

### 5.2 意思決定変数

- `x_t in {0,1}`: 券 `t` を採用するか
- `y_t in Z_{>=0}`: 券 `t` の購入単位数（100 円単位）

### 5.3 目的関数

基本形は次式である。

`maximize sum_t (y_t * (eri_t - 1.0)) - lambda_risk * sum_t (y_t * risk_t)`

補足:

- `(eri_t - 1.0)` は 1 円あたり超過期待利得を表す。
- `lambda_risk` はリスク回避度であり、環境変数または設定ファイルで管理する。

### 5.4 制約

1. 総予算制約:
   - `sum_t (y_t * unit_amount) <= budget_total`
2. 券種別点数制約:
   - `sum_{t in win} x_t <= max_win_tickets`
   - `sum_{t in show} x_t <= max_show_tickets`
   - `sum_{t in wide} x_t <= max_wide_tickets`
   - `sum_{t in quinella} x_t <= max_quinella_tickets`
   - `sum_{t in exacta} x_t <= max_exacta_tickets`
3. 券種別最小 EV 制約:
   - `eri_t >= threshold_{bet_type(t)}` を満たす候補のみ採用可能
4. 採用時購入制約:
   - `y_t >= min_units * x_t`
   - `y_t <= max_units_t * x_t`
5. ワイド重複制約（任意）:
   - 同一馬を含むワイド採用数の上限を設定可能とする。

## 5A. 発走30分前制約下のロバスト最適化仕様

本章は、`T-30` 購入制約に起因する「確定オッズ不確実性」と「直前情報欠落」を数理的に吸収する仕様を定義する。

### 5A.1 制約の定義

1. 購入時点は発走 `30` 分前に固定する。
2. `T-30` 以降の情報（直前馬体重、返し馬評価、締切直前異常投票）は取得不能であると仮定する。
3. 期待値計算で使用するオッズは `odds_t30` ではなく、`odds_final_pred`（確定オッズ予測値）を一次正本とする。

### 5A.2 確定オッズ予測モデル契約

確定オッズ推定器は以下を満たすこと。

1. 入力:
   - `odds_t30`
   - 券種、人気順位、レース種別、頭数、売上規模 proxy
2. 出力:
   - 点推定 `odds_final_pred`
   - 分布情報（少なくとも `q20`, `q50`, `q80`）
3. 学習:
   - 時系列 `Walk-Forward` を必須とし、未来リークを禁止する。
4. 品質:
   - 券種別に `MAPE` と分位点被覆率を監査ログへ保存する。

### 5A.3 ロバスト期待値（Robust EV）定義

候補券 `t` について、以下を定義する。

- `p_hat_t`: 的中確率の点推定
- `p_low_t`: 的中確率の下側信頼限界
- `o_low_t`: 確定オッズ予測の下側分位（標準は `q20`）
- `tau_t`: 取引コスト・滑り・安全余裕を含むマージン

ロバスト期待値指数を次式で定義する。

`eri_robust_t = p_low_t * o_low_t`

採用判定は次式を満たすことを必須とする。

`eri_robust_t >= 1.0 + tau_t`

補足:

- `tau_t` は券種別定数で管理し、`show/wide` より高分散券種を厳格化する。
- `eri_t`（点推定）単独での採用を禁止する。

### 5A.4 資金配分（分数Kelly + 上限制約）

賭け比率の基本式を以下とする。

`f_kelly_t = (p_shrunk_t * b_low_t - (1 - p_shrunk_t)) / b_low_t`

ここで `b_low_t = max(o_low_t - 1, eps)`、`p_shrunk_t` は市場確率へのシュリンク後確率である。

実行比率は分数Kellyで定義する。

`f_exec_t = clip(alpha_kelly * max(0, f_kelly_t), 0, f_cap_type)`

標準値:

- `alpha_kelly`: `0.125` または `0.25`
- `f_cap_type`: 券種別上限（高分散券種ほど小さく設定）

購入額は以下で決定する。

`bet_amount_t = round_down_100(bankroll * f_exec_t)`

### 5A.5 券種採用ポリシー（T-30 専用）

1. Core（本番）:
   - `show`, `wide`, `win` を優先順で運用する。
2. Satellite（限定）:
   - `quinella`, `exacta` は強い優位が確認された場合のみ採用する。
3. Research（分離運用）:
   - 三連系は研究枠でのみ評価し、本番資金へ混入しない。

補足:

- 券種選択は「流動性」だけでなく「推定誤差耐性（分散）」を同時に評価する。
- `T-30` 運用では高分散券種への過大配分を禁止する。

### 5A.6 ガードレール

1. レース単位:
   - `sum_t bet_amount_t <= max_bet_per_race`
2. 日次単位:
   - `sum_race sum_t bet_amount_t <= max_bet_per_day`
3. 停止条件:
   - 日次損失率が `daily_stop_loss_rate` を下回った場合は当日停止する。
4. 異常検知:
   - `odds_t30` と `odds_final_pred` の乖離が券種別閾値を超える候補は自動で `NO_BET` とする。

### 5A.7 監査ログ追記項目

既存監査項目に加え、以下を必須保存する。

1. `p_hat`, `p_low`, `p_shrunk`
2. `odds_t30`, `odds_final_pred`, `odds_q20`, `odds_q50`, `odds_q80`
3. `eri_point`, `eri_robust`, `tau`
4. `f_kelly`, `alpha_kelly`, `f_exec`
5. `no_bet_reason`（`ROBUST_EV_FAIL`, `ODDS_GAP_TOO_LARGE`, `DAILY_STOP` など）

## 6. 券種別確率・オッズモデル（portfolio_simulator 準拠）

API(`prediction_service.py`) とバックテスト(`portfolio_simulator.py`)で同一の推定式を使用する。

## 6.1 単勝（win）

- 確率: `p_win(i)`（モデル出力または正規化勝率）
- オッズ: `o_win(i)`（T-30 オッズを正本）
- 調整後オッズ: `o_adj(i) = o_win(i) * (1 - odds_slippage_rate)`
- EV: `ev_adj = p_win(i) * o_adj(i) - 1.0`
- ERI: `eri_win(i) = ev_adj + 1.0 = p_win(i) * o_adj(i)`
- 採用条件: `ev_adj >= ev_threshold_win` かつ `min_odds_win <= o_win(i) <= max_odds_win`

## 6.2 複勝（show）

- 確率: `p_show(i) = min(show_prob_cap, p_win(i) * show_prob_multiplier)`
- オッズ: `o_show(i) = max(1.1, o_win(i) * show_odds_slope + show_odds_intercept)`
- 調整後オッズ: `o_show_adj(i) = o_show(i) * (1 - odds_slippage_rate)`
- EV: `ev_adj = p_show(i) * o_show_adj(i) - 1.0`
- 採用条件: `ev_adj >= ev_threshold_show` かつ `min_odds_show <= o_show(i) <= max_odds_show`

校正パラメータ（`show_prob_multiplier`, `show_prob_cap`, `show_odds_slope`, `show_odds_intercept`）は
`PortfolioParams` に定義されており、Optuna で探索可能である。デフォルト値は Phase A 時点の近似式と同一である。

## 6.3 ワイド（wide）

- ペア生成: 上位 `wide_pair_topk` 頭から 2-combination を生成
- ペアオッズ: `o_wide(i,j) = max(min_odds_wide, min(o_win(i), o_win(j)) * wide_odds_multiplier)`
- ペア確率:

```text
p_show_i = min(show_prob_cap, p_win(i) * show_prob_multiplier)
p_show_j = min(show_prob_cap, p_win(j) * show_prob_multiplier)
corr = cooccurrence_factor(popularity_i, popularity_j)
p_wide(i,j) = min(0.999, p_show_i * p_show_j * corr)
```

- `cooccurrence_factor`: 人気順バケット（`cooccurrence_top3`, `cooccurrence_mid`, `cooccurrence_low`）
  - デフォルト: 上位 3 頭=1.10, 4-8 位=0.95, 9 位以下=0.80（Optuna で探索可能）
- 調整後オッズ: `o_wide_adj(i,j) = o_wide(i,j) * (1 - odds_slippage_rate)`
- EV: `ev_adj = p_wide(i,j) * o_wide_adj(i,j) - 1.0`
- 採用条件: `ev_adj >= ev_threshold_wide` かつ `o_wide(i,j) <= max_odds_wide`

## 6.4 馬連（quinella）

- ペア生成: 上位 `quinella_pair_topk` 頭から 2-combination を生成
- ペア確率近似:
  - `p_quinella(i,j) = min(0.999, p_win(i) * p_win(j) * quinella_prob_multiplier)`
- オッズ近似:
  - `o_quinella(i,j) = max(min_odds_quinella, min(o_win(i), o_win(j)) * quinella_odds_multiplier)`
- 調整後オッズ:
  - `o_quinella_adj(i,j) = o_quinella(i,j) * (1 - odds_slippage_rate)`
- EV:
  - `ev_adj = p_quinella(i,j) * o_quinella_adj(i,j) - 1.0`
- 採用条件:
  - `ev_adj >= ev_threshold_quinella`
  - `min_odds_quinella <= o_quinella(i,j) <= max_odds_quinella`

## 6.5 馬単（exacta）

- ペア生成: 上位 `quinella_pair_topk` 頭から順序付き 2-combination を生成
- 順序付き確率近似:
  - `p_exacta(i->j) = min(0.999, p_win(i) * p_win(j) * exacta_prob_multiplier)`
- オッズ近似:
  - `o_exacta(i->j) = max(min_odds_exacta, max(o_win(i), o_win(j)) * exacta_odds_multiplier)`
- 調整後オッズ:
  - `o_exacta_adj(i->j) = o_exacta(i->j) * (1 - odds_slippage_rate)`
- EV:
  - `ev_adj = p_exacta(i->j) * o_exacta_adj(i->j) - 1.0`
- 採用条件:
  - `ev_adj >= ev_threshold_exacta`
  - `min_odds_exacta <= o_exacta(i->j) <= max_odds_exacta`

## 7. 候補生成フロー

1. レース入力整形:
   - 欠損オッズ行を除外
   - 勝率の正規化
2. 単勝候補生成:
   - 上位 `N_win` 頭を評価
3. 複勝候補生成:
   - 上位 `N_show` 頭を評価
4. ワイド候補生成:
   - 上位 `N_wide` 頭の全ペア評価
5. 馬連/馬単候補生成:
   - 上位 `N_pair` 頭の 2-combination（馬単は順序付き）を評価
6. EV 閾値フィルタ:
   - 券種別 threshold 未満を参考候補へ移送
7. 最適化選抜:
   - 目的関数 + 制約で採用券と購入額を決定
8. API レスポンス構築:
   - `tickets`（採用）
   - `reference_tickets`（見送り）

## 8. 推奨購入額設計

### 8.1 基本方針

- 最小購入単位を 100 円とする(JRA 規定)。
- 購入額は `PortfolioParams.fixed_bet_amount` を基準とし、100 円単位に切り捨て丸めする。
- 高オッズ帯では減衰係数を適用してボラティリティを抑制する。

### 8.2 現行式（portfolio_simulator 準拠）

```text
base = fixed_bet_amount                           # 例: 230
if odds_adj >= high_odds_threshold:
    base = int(base * high_odds_decay)            # 例: int(230 * 0.648) = 149
amount = max(100, (base // 100) * 100)            # 100円単位丸め → 200 or 100
```

券種間の購入額配分は重み比率で予算を分配する:

```text
type_cap = max_bet_per_race * normalize(w_win, w_show, w_wide, w_quinella, w_exacta)[bet_type]
```

各券種の合計購入額が `type_cap` を超えない範囲で、EV 降順に候補を採用する。

### 8.3 分数ケリー配分（Phase B 導入済み）

`PortfolioParams.staking_mode = "fractional_kelly"` で有効化する。デフォルトは `"fixed"`（従来方式）である。

```text
b = odds_adj - 1.0
f_star = (p_hit * b - (1 - p_hit)) / b
f_exec = clip(kelly_fraction * max(0, f_star), 0, ∞)
bet_amount = round_down_100(kelly_bankroll * f_exec)
bet_amount = min(bet_amount, kelly_max_bet_per_ticket)
```

パラメータ:

- `kelly_fraction`: 分数 Kelly の縮小係数（デフォルト 0.25、§5A.4 の `alpha_kelly` に相当）
- `kelly_bankroll`: Kelly 計算用バンクロール（デフォルト 100,000 円）
- `kelly_max_bet_per_ticket`: 1 買い目の上限額（デフォルト 1,000 円）

Kelly モード時は `high_odds_decay` / `domain_decay` による減衰をスキップする
（Kelly 自体が EV に応じた自然な減衰を行うため）。
`type_cap` / `max_bet_per_race` / `max_bet_per_day` のガードレールは維持される。

## 9. API 契約設計

## 9.1 `PredictionTicket` 拡張

組み合わせ券対応のため、以下を追加する。

- `horse_number_2: int | null`
- `horse_name_2: str | null`

互換性:

- 単勝/複勝では `null` 固定とする。
- 既存 `horse_number`, `horse_name` は維持する。

## 9.2 表示ルール

- `wide` または `quinella` かつ `horse_number_2` が存在する場合:
  - `A番 馬名A - B番 馬名B`
- `exacta` かつ `horse_number_2` が存在する場合:
  - `A番 馬名A -> B番 馬名B`
- それ以外:
  - `A番 馬名A`

## 10. データ契約・設定

## 10.1 必須入力列

1. `race_id`
2. `horse_number`
3. `pred_proba`（または代替勝率）
4. `odds_t30`（正本）

## 10.2 推奨追加列（段階 2 以降）

1. `show_odds_t30`
2. `wide_odds_pair_estimate`
3. `popularity`
4. `field_size`
5. `pair_corr_feature_*`

## 10.3 主要パラメータ（PortfolioParams 正本）

パラメータは `portfolio_optimizer.py` が Optuna で最適化し、`best_portfolio_config.toml` に出力する。
API(`prediction_service.py`)はこのファイルを起動時にロードし、バックテストと同一の戦略を使用する。
ハードコード定数による分岐は廃止済みである。

| パラメータ                                | 役割                   | 最適化済み値(参考)        | 旧ハードコード値      |
| ----------------------------------------- | ---------------------- | ------------------------- | --------------------- |
| `ev_threshold_win`                        | 単勝 EV 閾値(ev_adj)   | `-0.019` (ERI=0.981)      | `1.05` (ERI)          |
| `ev_threshold_show`                       | 複勝 EV 閾値(ev_adj)   | `0.031` (ERI=1.031)       | `1.03` (ERI)          |
| `ev_threshold_wide`                       | ワイド EV 閾値(ev_adj) | `0.033` (ERI=1.033)       | `1.08` (ERI)          |
| `ev_threshold_quinella`                   | 馬連 EV 閾値(ev_adj)   | M3 探索で最適化           | なし                  |
| `ev_threshold_exacta`                     | 馬単 EV 閾値(ev_adj)   | M3 探索で最適化           | なし                  |
| `max_tickets_per_race_per_type`           | 券種別最大点数         | `4`                       | `win=1,show=1,wide=2` |
| `max_bet_per_race`                        | レース当たり総予算     | `2200`                    | `1000`                |
| `max_bet_per_day`                         | 日次総予算             | `49000`                   | なし                  |
| `fixed_bet_amount`                        | 基本購入額             | `230` (100円単位丸め→200) | ヒューリスティック    |
| `odds_slippage_rate`                      | オッズ滑り率           | `0.03` (3%)               | なし                  |
| `min_odds_win` / `max_odds_win`           | 単勝オッズ採用範囲     | `1.52` / `10.64`          | なし                  |
| `min_odds_show` / `max_odds_show`         | 複勝オッズ採用範囲     | `1.40` / `17.20`          | なし                  |
| `min_odds_wide` / `max_odds_wide`         | ワイドオッズ採用範囲   | `1.39` / `14.89`          | なし                  |
| `min_odds_quinella` / `max_odds_quinella` | 馬連オッズ採用範囲     | M3 探索で最適化           | なし                  |
| `min_odds_exacta` / `max_odds_exacta`     | 馬単オッズ採用範囲     | M3 探索で最適化           | なし                  |
| `high_odds_threshold`                     | 高オッズ減衰閾値       | `12.28`                   | なし                  |
| `high_odds_decay`                         | 高オッズ時購入額減衰率 | `0.648`                   | なし                  |
| `w_win` / `w_show` / `w_wide`             | 券種配分重み           | `0.456/0.509/0.430`       | なし                  |
| `w_quinella` / `w_exacta`                 | M3 券種配分重み        | 7 券種最適化で更新済み    | なし                  |
| `w_trio` / `w_trifecta`                   | 三連系券種配分重み     | 7 券種最適化で更新済み    | なし                  |
| `wide_pair_topk`                          | ワイドペア候補上位数   | `4`                       | `6` (ハードコード)    |
| `wide_odds_multiplier`                    | ワイドオッズ推定乗数   | `0.471`                   | 別計算式              |
| `quinella_pair_topk`                      | 馬連/馬単候補上位数    | M3 探索で最適化           | なし                  |
| `quinella_odds_multiplier`                | 馬連オッズ推定乗数     | M3 探索で最適化           | なし                  |
| `exacta_odds_multiplier`                  | 馬単オッズ推定乗数     | M3 探索で最適化           | なし                  |
| `quinella_prob_multiplier`                | 馬連確率近似係数       | M3 探索で最適化           | なし                  |
| `exacta_prob_multiplier`                  | 馬単確率近似係数       | M3 探索で最適化           | なし                  |

補足:

- `ev_adj` と `ERI` の関係: `ERI = ev_adj + 1.0` である。バックテストは `ev_adj` 基準、UI 表示は `ERI` 基準である。
- `fixed_bet_amount` は JRA 規定により 100 円単位に切り捨て丸めされる。
- 限定開放モード時は環境変数で追加の制約(予算上限、券種上限)が上書きされる。

## 11. 予測モデル整合仕様

本章は、券種最適化層と第1段予測モデル（`pred_proba`）の整合規約を定義する。

### 11.1 入出力契約

1. 入力確率は `pred_proba` を一次正本とし、同一レース内で総和正規化する。
2. 最適化層は `pred_proba` の再学習を行わず、変換・校正のみに責務を限定する。
3. 第2段に渡す候補テーブルは最低限以下を保持する。
   - `race_id`, `horse_number`, `bet_type`, `p_t`, `o_t`, `eri_t`, `risk_t`
4. ワイドは `horse_number` と `horse_number_2` の順序を正規化し、同一ペア重複を禁止する。

### 11.2 キャリブレーション整合

1. `none/platt/isotonic` の探索方針は `docs/analysis/model-and-text-protocol.md` に従う。
2. 券種最適化層は校正方式を固定値で埋め込まない。
3. 実行時は採用された校正方式を `strategy_summary` と監査ログへ必ず記録する。

### 11.3 時点整合

1. オッズ一次正本は `T-30`（`odds_t30`）とする。
2. `T-30` 欠損時は `NO_BET` または明示的 fallback を返し、推定補完での自動採用を禁止する。
3. 特徴量生成時点より未来の情報（確定オッズ・確定順位）を推論入力へ混入させない。

## 12. バックテスト方針

本章は、戦略評価を `roadmap` の採用ゲートと厳密に接続する。

### 12.1 評価セット構成

1. 学習・推論分割は時系列 `Walk-Forward` とする。
2. 評価単位は週次ローリングを基本とし、8週窓の頑健性を確認する。
3. 評価対象は券種別とポートフォリオ総合の両方を保持する。

### 12.2 採用判定指標

採用判定は以下の同時成立を必須とする。

1. `roi_proxy_corrected >= 1.00`
2. `max_drawdown >= -0.20`
3. `n_bets >= 150`

補足:

- 一時的な上振れ成立は採用と見なさない。
- 乱数差分と期間差分の双方で再現すること。

### 12.3 バックテスト実行プロトコル

1. 固定した設定ファイルを用いて `Walk-Forward` OOF を生成する。
2. OOF 出力から券種候補を生成し、同一制約で最適化を実行する。
3. 指標算出は `ROI/DD/bets` を最優先とし、補助指標として券種別 hit rate を記録する。
4. 実行ログ・成果物パス・設定ハッシュをセットで保存し、再実行検証可能な状態を保持する。

### 12.4 禁止事項

1. 検証期間に合わせた閾値の事後調整（リーク的最適化）
2. 不利窓の除外による恣意的な平均改善
3. 指標定義の途中変更（同一比較軸を壊す変更）

## 13. 正本文書との対応表

| 本設計の論点              | 参照正本                                   | 同期ルール                               |
| ------------------------- | ------------------------------------------ | ---------------------------------------- |
| 時点整合（T-30）          | `docs/analysis/model-and-text-protocol.md` | オッズ時点定義が変わる場合は同時更新する |
| 採用ゲート（ROI/DD/bets） | `docs/analysis/roadmap.md`                 | 閾値変更時は本書・roadmap を同時更新する |
| 券種導入順・運用制約      | 本書 `5A`, `16`                            | 券種追加時は本書内の制約章を同期する     |
| API 入出力契約            | `docs/spec/api-and-data-contract.md`       | モデル変更時にスキーマを同期する         |
| システム責務境界          | `docs/spec/system-design.md`               | 境界変更時は依存方向定義を同期する       |

## 14. ロギング・監査

各候補について以下をログに残す。

1. 券種
2. 対象馬（ワイドはペア）
3. `p_t`, `o_t`, `eri_t`
4. 採用可否と理由
5. 推奨購入額
6. 制約で落ちた場合の制約名
7. 校正方式、設定ハッシュ、評価期間

監査出力は将来的に `artifacts/monitoring/betting_decision_trace/*.csv` に保存する。

## 15. テスト設計

### 15.1 ユニットテスト

1. ワイド候補が必ず 2 頭情報を持つこと。
2. 券種別閾値で候補が正しく振り分けられること。
3. 予算上限超過時に採用が抑制されること。
4. 券種別点数上限が守られること。
5. 同一ペアの重複候補が生成されないこと。

### 15.2 API テスト

1. `tickets` の `wide` に `horse_number_2` が含まれること。
2. `reference_tickets` が同一スキーマを満たすこと。
3. 後方互換（単勝/複勝）で既存クライアントが破綻しないこと。
4. `NO_BET` 時に理由コードと次アクションが整合すること。

### 15.3 受入テスト（UI）

1. ワイド表示が `A - B` 形式になること。
2. 戦略名・点数・総投資が表示されること。
3. 見送り時に参考候補が表示されること。

## 16. 段階導入計画

### 16.1 Phase A（即時） — 完了

- 券種別 EV 計算
- ワイド 2 頭表現
- 券種別閾値 + 予算制約の導入

### 16.2 Phase B（短期） — 完了

- 複勝/ワイド確率のパラメトリック校正導入（`show_prob_multiplier`, `show_odds_slope` 等を `PortfolioParams` に統合、Optuna 探索可能）
- 相関特徴の追加（`cooccurrence_top3/mid/low` をパラメータ化）
- 分数ケリー配分へ拡張（`staking_mode = "fractional_kelly"` で切替可能）

### 16.2.1 Phase RT: リアルタイム ML 推論（2026-03-19） — 完了

Phase B 完了後に実施した。パイプライン CSV に依存しない、オンデマンド推論経路の導入である。

実装内容:

1. **モデル永続化**: `run_walk_forward()` 最終 fold の LightGBM モデル・キャリブレータ・
   Target Encoding マッピング・特徴量カラムリストを `artifacts/models/` に `joblib`/`json` で保存
2. **単一レース特徴量生成**: `realtime_features.py` を新規作成し、DB から 1 レース分の
   出馬・統計・前走・談話評価データを取得、`build_features()` で特徴量化
3. **推論エンジン**: `inference_engine.py` を新規作成し、モデルのキャッシュ付きロード・
   Target Encoding 適用・キャリブレーション適用・`predict_proba()` 実行を一貫処理
4. **3 段階戦略統合**: `prediction_service.py` を改修し、予測ソースの優先順位を
   パイプライン CSV → リアルタイム ML → オッズ近似の 3 段階に変更
5. **DB クエリ追加**: `race_repository.py` に 4 つの単一レース用 SQL クエリを追加
6. **テスト**: `tests/unit/test_realtime_inference.py` に 10 テストケースを追加（全 PASSED）

成果物:

- `artifacts/models/stage1_model.joblib`
- `artifacts/models/stage1_calibrator.joblib`
- `artifacts/models/stage1_te_maps.joblib`
- `artifacts/models/stage1_feature_columns.json`

### 16.3 Phase C: 校正モデル・MILP ソルバ・ロバスト最適化（2026-03-19） — 完了

Phase B の線形近似式 (`show_prob_multiplier` 等) を実績データベースの校正モデルに置き換え、
MILP ソルバとロバスト最適化を導入した。

実装内容:

1. **券種別校正モデル** (`bet_type_calibrator.py`):
   - 複勝確率校正: `IsotonicRegression(pred_proba -> target_show)` による単調マッピング
   - 複勝オッズ校正: 単勝オッズビン化 + 分位点推定 (q20/q50/q80)
   - ワイド共起係数: 校正済み複勝確率と実測ワイド的中率の比率から推定
   - 保存先: `artifacts/models/show_prob_calibrator.joblib`, `show_odds_calibrator.joblib`, `wide_cooccurrence.json`
2. **MILP ソルバ** (`milp_selector.py`):
   - PuLP + CBC による厳密最適化 (ERI 最大化 + 予算・券種別制約)
   - `portfolio_simulator` と `prediction_service` の貪欲選抜を置換
   - PuLP 未インストール / ソルバ失敗時は貪欲法にフォールバック
3. **ロバスト最適化**:
   - `PortfolioParams` に `tau_win`, `tau_show`, `tau_wide`, `use_robust_ev` を追加
   - 確率下限 (p_low = p_hit \* 0.85) + オッズ q20 でロバスト ERI を計算
   - 採用条件: `eri_robust >= 1.0 + tau`
4. **週次自動再校正**:
   - `run_weekly_pipeline.py` に `_retrain_bet_type_calibrators()` ステップを追加
   - 週次パイプライン実行時に OOF データで校正モデルを自動再学習
5. **Optuna 再最適化対応**:
   - 校正モデル存在時はフォールバックパラメータ探索をスキップ
   - ロバスト EV パラメータ (tau) の探索を追加
6. **ワイド払戻データ**: `data_loader.py` に `load_wide_payouts()` を追加
7. **テスト**: `tests/unit/test_phase_c.py` に 23 テストケースを追加（全 PASSED）

成果物:

- `artifacts/models/show_prob_calibrator.joblib`
- `artifacts/models/show_odds_calibrator.joblib`
- `artifacts/models/wide_cooccurrence.json`

### 16.4 Phase D: M3（馬連/馬単）実装と比較検証（2026-03-19） — 実装完了・採用未達

実装内容:

1. `prediction_service.py` / `portfolio_simulator.py` へ `quinella/exacta` 候補生成を追加した。
2. `milp_selector.py` の券種制約ループを 5 券種へ拡張した。
3. `portfolio_optimizer.py` の探索空間を M3 パラメータへ拡張した。
4. `api-contract.md` / `system-design.md` / `operations-guide.md` の券種定義を同期した。

比較検証:

1. 旧相当:
   - `artifacts/portfolio_opt/m3_compare/legacy_equiv/`
2. M3 条件:
   - `artifacts/portfolio_opt/m3_compare/m3_enabled/`
   - `artifacts/portfolio_opt/m3_compare/m3_opt_clean/`
3. 比較表:
   - `artifacts/portfolio_opt/m3_compare/comparison_legacy_vs_m3_opt_clean.csv`
   - `artifacts/portfolio_opt/m3_compare/comparison_by_bet_type_legacy_vs_m3_opt_clean.csv`
4. 判定:
   - 現時点では ROI/DD が `legacy` 比で劣後し、採用ゲート未達である。
   - 本番既定は `w_quinella=0`, `w_exacta=0` を維持する。

### 16.5 Phase D 追補: M3 校正+30trial 再検証（2026-03-20） — No-Go 継続（履歴）

実装内容:

1. M3 一括フローを追加した。
   - `scripts/run_m3_calibration_optimization.py`
   - `pyproject.toml` タスク: `analysis:run-m3-flow`
2. 馬連/馬単の校正器を追加した。
   - 確率校正: `quinella_prob`, `exacta_prob`
   - オッズ校正: `quinella_odds`, `exacta_odds`
3. `portfolio_simulator.py` / `prediction_service.py` を校正器優先推定へ同期した。

実行コマンド:

- `uv run task analysis:run-m3-flow -- --jobs 4 --trials 30`

比較成果物:

1. `artifacts/portfolio_opt/m3_flow/legacy_equiv/`
2. `artifacts/portfolio_opt/m3_flow/m3_opt_30/`
3. `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_comparison.csv`
4. `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_by_bet_type.json`

判定:

1. `legacy` 比の 2 窓平均で `ROI` は `-0.1934`、`max_drawdown` は `-0.0634`、`skip_rate` は `+0.3020` である。
2. 利益差分合計は `-2,073,097` である。
3. 採用ゲート未達のため、判定は `No-Go` 継続である。
4. 本番配分は `w_quinella=0`, `w_exacta=0` を維持する。

### 16.5.1 Phase E 追補: M3 Phase 3 + a4-compare（2026-03-30） — Go 判定候補

本節は、16.4/16.5 の `No-Go` 判定（履歴）に対する最新更新である。採否の現在地は本節を優先する。

実施内容:

1. 合成特徴量 5 個を追加し、重要度 0 の 4 特徴量を除外した。
2. 7 券種再最適化（100 trial）を完了し、`best_score=5.860` を確認した。
3. 旧モデル比較（2 窓）で ROI・MaxDD・利益の改善を確認した。
4. 5-seed 頑健性（`0,7,42,123,456`）で `stability_verdict=STABLE` を確認した。
5. `artifacts/portfolio_opt/best_portfolio_config.toml` を最新 7 券種設定へ昇格反映した。

主要成果物:

- `artifacts/portfolio_opt/m3_flow_7bt_synthetic/m3_opt_30/`
- `artifacts/portfolio_opt/m3_flow_7bt_synthetic/legacy_vs_m3_comparison.csv`
- `artifacts/portfolio_opt/m3_flow_7bt_synthetic/legacy_vs_m3_comparison.md`
- `artifacts/robustness/unified_opt_t67_fsd21_synthetic_20260330-201829/seed_summary.json`

同期参照:

- `docs/analysis/roadmap.md` §3.1 / §3.3 / §3.8
- `docs/analysis/operations-guide.md` O3（2026-03-30 夜）
- `docs/analysis/model-and-text-protocol.md` §16.7
- `docs/README.md` E-29 / E-30

### 16.6 緊急ローンチ短期プロファイル（Fast Launch v1）

開発時間不足時は、検証短縮ではなくリスク制限を強化した短期プロファイルで先行運用する。

- 設定ファイル:
  - `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden_fast_launch_v1.toml`
- 運用目的:
  - 資金防御を優先しつつ、`show/wide` 拡張前の単勝主軸で前倒し運用を開始すること

主要差分（通常運用比）:

| 項目                            | 通常運用         | Fast Launch v1 | 意図                                                                            |
| ------------------------------- | ---------------- | -------------- | ------------------------------------------------------------------------------- |
| `thresholds`                    | `[-0.754451...]` | `[-0.78]`      | 閾値をやや厳格化しつつ母数不足を回避する                                        |
| `min_odds/max_odds`             | `5.0 / 43.0`     | `5.0 / 43.0`   | 通常帯を維持し、過剰な母数低下を防ぐ                                            |
| `trigger_daily_top_ratio`       | `0.05`           | `0.05`         | 日次採用率を通常運用と同等に保つ                                                |
| `bet_size_scale`                | `1.0`            | `0.5`          | 実効ベットサイズを半減する                                                      |
| `daily_stop_loss_rate`          | `-1.01`          | `-0.03`        | 日次 -3% で停止する                                                             |
| `daily_stop_consecutive_losses` | `6`              | `6`            | 連敗停止は通常値を維持する                                                      |
| `phase2_unlock_window_weeks`    | `8`              | `4`            | 短期判定窓へ切替する（暫定）                                                    |
| `phase2_unlock_min_bets`        | `150`            | `120`          | 通常は最適化 `[acceptance] min_bets` と整合。Fast Launch はさらに短期向けに緩和 |

適用ルール:

1. 本プロファイルは暫定運用専用とし、恒久設定へ直接昇格しない。
2. 2週間連続で `roi_proxy_corrected < 1.00` または停止発火連続時は即ロールバックする。
3. 4週判定を通過した場合のみ、通常運用条件（8週/150件、`operations-guide.md` §7）で再判定する。

## 17. バックテスト・API 統合アーキテクチャ

本章は、バックテスト最適化パラメータと API 予測サービスの統合設計を定義する。
「バックテストで検証した戦略 = Web UI で表示される戦略」を保証する。

### 17.1 設計原則

1. **単一パラメータ源泉**: `PortfolioParams`(portfolio_simulator.py 定義)を全レイヤの正本とする。
2. **ハードコード禁止**: EV 閾値、予算、点数上限等をソースコードに埋め込まない。
3. **推定式統一**: 確率・オッズ近似式は portfolio_simulator と prediction_service で同一とする。
4. **100 円単位保証**: JRA 規定に従い、全購入額を 100 円単位に切り捨て丸めする。

### 17.2 パラメータ生成・配布フロー

```text
[Optuna最適化]                    [バックテスト]               [API予測]
portfolio_optimizer.py    -->   best_portfolio_config.toml   <--  prediction_service.py
  |                                    |                            |
  | suggest_float/int                  | 正本ファイル                | _load_portfolio_params()
  v                                    v                            v
PortfolioParams                  TOML key=value              PortfolioParams
(全パラメータ探索)              (最適パラメータ固定)          (同一モデルで読込)
```

1. `portfolio_optimizer.py` が Optuna で `PortfolioParams` の各フィールドを探索する。
2. 最適解を `artifacts/portfolio_opt/best_portfolio_config.toml` に出力する。
3. `prediction_service.py` は起動時に同ファイルを読み込み、`PortfolioParams` を構築する。
4. ファイルが存在しない場合は `PortfolioParams()` のデフォルト値にフォールバックする。

### 17.3 設定ファイル仕様

- パス: 環境変数 `VANGUARD_PORTFOLIO_CONFIG_PATH` で指定可能(未指定時はデフォルト)
- デフォルトパス: `artifacts/portfolio_opt/best_portfolio_config.toml`
- 形式: TOML(`key = value`)。ネストは JSON インライン形式も許容する。
- 生成元: `portfolio_optimizer.py` の `model_dump()` 出力

### 17.4 推定式の整合保証

以下の関数は `portfolio_simulator.py` と `prediction_service.py` で同一の計算式を使用する。

| 推定対象     | 関数名(simulator)                   | 関数名(service)                       |
| ------------ | ----------------------------------- | ------------------------------------- |
| 複勝確率     | `_build_single_candidates`          | `_estimate_show_probability`          |
| 複勝オッズ   | `_build_single_candidates`          | `_estimate_show_odds`                 |
| ワイド確率   | `_build_wide_candidates`            | `_estimate_wide_pair_probability`     |
| ワイドオッズ | `_build_wide_candidates`            | `_estimate_wide_odds`                 |
| 馬連確率     | `_build_quinella_exacta_candidates` | `_estimate_quinella_pair_probability` |
| 馬連オッズ   | `_build_quinella_exacta_candidates` | `_estimate_quinella_odds`             |
| 馬単確率     | `_build_quinella_exacta_candidates` | `_estimate_exacta_pair_probability`   |
| 馬単オッズ   | `_build_quinella_exacta_candidates` | `_estimate_exacta_odds`               |
| 共起係数     | `_cooccurrence_factor`              | `_cooccurrence_factor`                |
| 購入額       | `_select_tickets`                   | `_compute_bet_amount`                 |
| 重み正規化   | `_normalize_weights`                | `_normalize_weights`                  |

式を変更する場合は、両ファイルを同時に更新し、ユニットテストで値の一致を検証すること。

### 17.5 券種選抜ロジック(重み配分方式)

```text
weights = normalize(w_win, w_show, w_wide, w_quinella, w_exacta, w_trio, w_trifecta)
for bet_type in [win, show, wide, quinella, exacta, trio, trifecta]:
    type_cap = max_bet_per_race * weights[bet_type]
    candidates = filter(ev_adj >= threshold, odds in range)
    candidates = sort_by(ev_adj, desc)
    selected = take(candidates, max_tickets_per_race_per_type)
    apply high_odds_decay if odds_adj >= high_odds_threshold
    clip total spending <= type_cap
```

限定開放モード時は `max_tickets_per_race_per_type` と `max_bet_per_race` を環境変数で追加制約する。

### 17.6 戦略識別子

API レスポンスの `strategy_summary.strategy_name` は以下の値をとる。

| 値                       | 意味                                          |
| ------------------------ | --------------------------------------------- |
| `portfolio_opt_pipeline` | パイプライン予測(predictions_meta.csv)使用時  |
| `portfolio_opt_realtime` | リアルタイム ML 推論使用時（2026-03-19 追加） |
| `portfolio_opt_fallback` | 当日オッズからのフォールバック予測時          |
| `portfolio_opt_limited`  | 限定開放モードでのフォールバック予測時        |
| `portfolio_opt_nobet`    | 見送り(オッズ欠損、出馬なし等)時              |

`portfolio_opt_realtime` は、パイプライン CSV にレースが存在せず、かつ保存済み Stage 1
LightGBM モデルが利用可能な場合に選択される。DB から 1 レース分の特徴量を生成し、
モデルの `predict_proba()` を実行して予測確率を得る。
詳細は `docs/spec/system-design.md` §10.8.1 を参照すること。

### 17.7 廃止した旧定数

以下のハードコード定数は 2026-03-19 に廃止し、`PortfolioParams` に統合済みである。

| 旧定数名                     | 旧値                               | 代替パラメータ                       |
| ---------------------------- | ---------------------------------- | ------------------------------------ |
| `_MIN_EXPECTED_RETURN_INDEX` | `1.05`                             | `ev_threshold_win + 1.0`             |
| `_BET_TYPE_THRESHOLD`        | `{win:1.05, show:1.03, wide:1.08}` | `ev_threshold_{win,show,wide} + 1.0` |
| `_BET_TYPE_MAX_TICKETS`      | `{win:1, show:1, wide:2}`          | `max_tickets_per_race_per_type`      |
| `_TOTAL_BUDGET`              | `1000`                             | `max_bet_per_race`                   |
| `_MIN_BET_UNIT`              | `100`                              | `fixed_bet_amount` (100円丸め)       |
| `_recommended_bet_unit()`    | ヒューリスティック関数             | `_compute_bet_amount()` (params依存) |

## 18. リスクと対応

| リスク           | 説明                        | 対応                            |
| ---------------- | --------------------------- | ------------------------------- |
| 確率過信         | 近似式に依存し過剰投資する  | 分数ケリー + 上限拘束           |
| 相関見落とし     | ワイド同士の実質重複リスク  | 同一馬重複制約、相関ペナルティ  |
| データ欠損       | T-30 オッズ欠落時の品質低下 | NO_BET または fallback 方針明示 |
| 過学習           | 直近期間への過剰適合        | Walk-Forward と期間外監査       |
| 設定ファイル乖離 | TOML とコードの推定式不一致 | 推定式統一テストで検出する      |

## 19. 成功指標（KPI）

1. 収益性: `roi_proxy_corrected`
2. 下方耐性: `max_drawdown`
3. 安定性: 週次 ROI 分散、券種別 hit rate
4. 運用品質: NO_BET 率、理由分布、再現性

本設計の採用判定は `docs/analysis/roadmap.md` のゲート基準に従う。

## 20. 関連文書

1. `docs/spec/system-design.md`
2. `docs/spec/api-and-data-contract.md`
3. `docs/spec/webui-guide.md`
4. `docs/analysis/model-and-text-protocol.md`
5. `docs/analysis/roadmap.md`
