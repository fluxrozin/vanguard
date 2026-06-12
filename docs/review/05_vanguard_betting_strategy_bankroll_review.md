# Betting Strategy and Bankroll Review

対象: `8557b64`（profile=code）。読解した主実装: `milp_selector.py`（全文）、`portfolio_simulator.py`（候補生成・選抜・決済・予算）、`tactic_stake_policy.py`（全文）、`tactic_race_selector.py`、`bet_type_spec.py`（全文）、`bet_type_budget_caps.py`、`bankroll_update.py`、`ruin_probability.py`、`live_portfolio_gates.py`、`guardrail_multiplier.py`、`auto_halt.py`、`doctrine_gate1_forward.py`、`doctrine_layer_a_config.py`、`single_race_backtest_settlement.py`、`settlement_refund.py`、`services/prediction_evaluation_service.py`（実払戻突合）、`services/prediction_service.py`（Kelly/予算/finalize 経路）、`portfolio_toml.py`、関連テスト。**`_scale_down_to_budget` の予算超過はローカル実行で再現済み**。モード=read-only、バックテスト・最適化の実行なし。

## A. 総合判定

**FAIL**（Blocker 0 件・Major 4 件だが、うち 2 件は資金管理の不変条件「ガードレールは乗数」「予算縮小は合計 ≤ 予算」を実装が満たしておらず、再現可能。資金毀損への直接経路は live 側の最終予算ガードで遮断されているため Blocker とはしない）

EV 式・的中判定・実払戻計算・採用ゲート定数・auto_halt の監視専用化は仕様どおりで質が高い。一方、(1) `_scale_down_to_budget` が縮小時に 100 円**下駄**で予算超過のまま返る（再現済み）、(2) シミュレータ MILP レーンが `guardrail_multiplier`・`staking_mode=halt`・`kelly_max_bet_per_ticket` のいずれも適用しない、(3) live の shrink が `guardrail_multiplier` フィールド経由では一切効かない（予算キー上書きが実質経路）、という資金管理の配線欠落が確認された。

## B. Blocker / Major / Minor / Nit

### BS-M1（Major・再現済み）`_scale_down_to_budget` が予算超過のまま返る固定点を持つ

- **該当**: `src/vanguard/analysis/tactic_stake_policy.py` 行 25–27（`_round_down_bet_unit` = `max(100, floor_100(x))` — **縮小処理の中で増額に作用**）、行 44–81（縮小ループ。各券を `int(unit*scale)`→`_round_down_bet_unit` するため、scale 後 100 円未満の券が 100 円に**引き上げ**られ、前回と同一になった時点でループを抜ける）
- **再現**（本環境で実行済み）: `b_disp=300`、1000 円 ×5 券 → 戻り値 **5 券 ×100 円 = 合計 500 円 > 300 円**。`stake_scaling_applied=True` なのに予算超過。
- **なぜ問題か**: 関数契約（docstring「合計が B_disp を超えるときのみ縮小する」）に反する。EV 順位とは無関係に「全券 100 円へ均し」となるため、縮小が配分形状も壊す。live 経路では後段の `_apply_daily_budget_limit` → `_finalize_selected_tickets_budget`（prediction_service 行 1765–1318、こちらは 100 円未満を**ドロップ**する正しい方向）が最終防壁となり実購入の予算超過は防がれるが、(a) `apply_tactic_stake_policy` を単体で使う分析・stake accounting レーン（`phase_t_u4_stake_accounting_unification` 系）で賭け金合計が過大計上されうる、(b) 防壁が二重化されておらず finalize の cap 引数（`_resolve_finalize_budget_per_race`）と b_disp の不一致時に超過が残る余地がある。
- **推奨修正**: `_round_down_bet_unit` を縮小文脈では「100 円未満は 0（ドロップ）」とする（`_scale_prediction_tickets_to_cap` と同方針）。ループ脱出条件に `total <= b_disp` の最終 assert を追加し、満たせない場合は EV 昇順（または bet 額昇順）で券をドロップ。
- **最小確認テスト**: 上記再現ケース（b_disp=300・1000×5）で合計 ≤ b_disp を assert。既存 `test_none_mode_scales_down_when_over_budget` は 4 券 2000 円という「floor が効く」ケースしか見ていない。

### BS-M2（Major）シミュレータ MILP レーンが guardrail 乗数・halt・per-ticket Kelly 上限を適用しない

- **該当**: `src/vanguard/analysis/portfolio_simulator.py` 行 1451（`_sim_window_race_step` は常に `select_tickets_milp` を呼ぶ）、行 1268（`staking_mode=="halt"` の空返しは greedy `_select_tickets` 内のみ）、行 1307–1308（`guardrail_multiplier` の乗算も greedy 内のみ）、`milp_selector.py` 行 144–226（`_solve_milp_dataframe` の y の上限は `type_cap = int(max_bet_per_race × w)` のみ。`kelly_max_bet_per_ticket` は制約に**ない**。`staking_mode`・`guardrail_multiplier` への参照なし）、行 54–61（kelly cap は `apply_bet_type_spec_race_stake_profile` 経由のみ = **BetTypeSpec OFF（コード既定）では no-op**）
- **内容**: 3 つの欠落が重なる。① **halt**: `apply_combined_guardrail_multiplier` が multiplier≤0 で `staking_mode="halt"` を立てても、MILP レーンはそれを見ずに選抜する（greedy フォールバック時のみ停止）。② **shrink 乗数**: system-design §3.1.1「ガードレールは ②③ 賭け金・券種配分の結果に乗数のみ」に対し、MILP の ② 出力に乗数が掛かる箇所がない。③ **per-ticket 上限**: MILP は ev_adj 線形最大化ゆえ角解になり、券種内の最高 EV 1 点へ type_cap 全額を集中できる（`max_tickets_per_race_per_type` は点数のみ制約）。モジュール docstring 自身が「`kelly_max_bet_per_ticket` 等のハードキャップと 2 段階で実運用リスクを抑える」と主張するが、spec OFF 時にそのキャップは存在しない。`test_milp_per_ticket_cap.py` は type_cap のみを検証しており、この欠落を覆っていない。
- **なぜ問題か**: 「高 EV だが低確率・高分散の買い目に過大投資しないか」への答えが MILP レーンでは No になりうる。また shrink / halt の replay・preset OOF バックテスト（層 O・UI-19 連敗指標・FPA001 比較の milp モード）はガードレール無視の損益を測っており、ガードレール込み運用との乖離が監査不能。
- **影響範囲**: simulator の MILP モード全般（preset 比較・phase_t_u 系監査）。live API の MILP（`_solve_milp_tickets`）は選抜のみで、賭け金は上流 `_compute_bet_amount`（kelly cap 込み）で決まるため**この問題の対象外**。
- **推奨修正**: `_solve_milp_dataframe` に (a) `params.staking_mode=="halt"` で空返し、(b) `y[i]*100 <= min(type_cap, kelly_max_bet_per_ticket)` の per-ticket 制約、(c) 解後の `bet_amount *= guardrail_multiplier`（100 円 floor・0 ドロップ）を追加。
- **最小確認テスト**: halt パラメータで MILP 選抜が空になること。kelly_max=500・type_cap=2000 で単票が 500 以下になること。multiplier=0.5 で合計が半減すること。

### BS-M3（Major）live の shrink が `guardrail_multiplier` フィールド経由では作用しない（配線の実態が spec と乖離）

- **該当**: `src/vanguard/services/prediction_service.py` 行 477–485（`apply_combined_guardrail_multiplier` を **operation_recommendation・auto_halt_status を渡さず** runtime_effective のみで呼ぶ）、フィールド消費箇所の全数調査（`grep .guardrail_multiplier`）: 乗算による消費は simulator greedy（1307–1308）の **1 箇所のみ**。live の `_compute_bet_amount`・`tactic_stake_policy`・`_select_tickets_with_risk_control`・MILP API はフィールドを読まない
- **内容**: live で shrink が効く実経路は「週次 recommendation を運用者が runtime override TOML（`temporary_bet_size_scale` による予算キー上書き — `portfolio_toml.py` 行 124–129・`overlay_effective_budget_on_params` 185–210）へ反映 → `kelly_bankroll`/`max_bet_per_*` が縮む → Kelly 額と各キャップが縮む」という**予算キー縮小**であり、multiplier≤0 → halt の経路を除き、`guardrail_multiplier` フィールド自体は live では装飾である。spec（system-design §3.4 ④「shrink 乗数 … `guardrail_multiplier.py`」）の読み手は「乗数が ② 出力に掛かる」と理解するが、実装の作用機序は別物。
- **なぜ問題か**: (a) 機序の取り違えによる運用事故リスク（override を書かずに「shrink したつもり」になる）。(b) auto_halt_status 由来の shrink（`resolve_guardrail_multiplier_from_auto_halt_status`・`shrink_on_auto_halt_warn=True` 既定）が live 呼び出しでは引数未指定のため**決して発動しない**。(c) backtest 側（greedy）とは作用点が異なり、replay 同値性が崩れる。
- **推奨修正**: 設計を一本化する。multiplier 方式を正とするなら `_compute_bet_amount` 出力に `params.guardrail_multiplier` を乗じて 100 円 floor（halt は現状どおり）。予算キー方式を正とするなら spec §3.4 の記述を「runtime override による予算縮小」へ改め、`guardrail_multiplier` フィールドを simulator 専用と明記する。
- **最小確認テスト**: live 経路の単体テストで `guardrail_multiplier=0.5` の params が推奨額に反映される（または仕様改定後、反映されないことが明文どおりである）ことを固定。

### BS-M4（Major）greedy 選抜の縮小演算が 100 円単位を破る（バックテスト忠実度）

- **該当**: `portfolio_simulator.py` 行 1307–1309（guardrail 乗算: `int(amount*0.5)` — 300→150）、行 1316–1319（type_cap 比例縮小: `np.floor(amount*scale)` — 単位丸めなし）。比較: 同ファイルの `_scale_bet_amounts_to_cap`（1053–1054）は floor 後に 100 円 floor を行う正しい実装
- **内容**: greedy レーン（MILP フォールバック時・selector_mode=greedy の preset）で 150 円・437 円のような JRA で発売不能な賭け金が生成され、そのまま決済・ROI 集計される。spec の固定順序「→100 円丸め→予算縮小」（optimization-design §10.8）に対し、縮小後の再丸めが欠ける。API live は `_BET_UNIT_JPY` 系で丸めるため対象外。
- **なぜ問題か**: バックテスト ROI・n_bets・予算消化が実発売粒度と微差を持ち、ゲート判定（150 件・ROI 1.00 近傍）で境界事例の判定が揺れうる。
- **推奨修正**: 1308 行・1318 行の直後に `(x // 100) * 100` を追加し 0 をドロップ。
- **最小確認テスト**: guardrail=0.5・bet 300 円で結果が 100 円（または 0）になること。

### BS-m1（Minor）シミュレータの決済が全券種で近似オッズ（設計上の proxy。実払戻は別レーン）

`_settle_tickets`（1330–1340）は `payout = odds_adj × bet_amount` で決済する。win は t6 オッズ ×(1−slip)、show/連系はキャリブレータ近似（`predict_show_odds`・`min(o_i,o_j)×multiplier` 等）。`oof_odds_contract` が定義する `settlement_odds`（確定）は **simulator では未消費**。これは roi_proxy 設計（補正係数 = t30/確定比の保守値 × 確定 ROI、`correction_factor_estimator.py`）と 3% ストレス（`payout_slip_3pct`）・q20 ロバスト EV で補う既知の構造であり矛盾ではないが、(a) 連系の近似誤差の券種別検証は evidence（ZIP 外・未確認）依存、(b) 10 円単位払戻の切り捨ては近似オッズでは表現されない、という限界を持つ。実払戻による決済は `single_race_backtest_settlement` + `prediction_evaluation_service`（§F のとおり正確）に分離されている。spec への「simulator=近似決済 / 実払戻=別レーン」の 1 節明記を推奨。

### BS-m2（Minor）`_select_tickets_with_risk_control` の貪欲詰めが「スキップして次へ」方式

prediction_service 行 1523–1532: type_cap を超える候補を**スキップして低 EV の次候補を採用**する。ナップサック的には妥当だが、最高 EV 券が cap 超で外れ低 EV 2 券が入る、という EV 順位の逆転が起きる（fallback 時のみ）。許容設計だがコメント明記を推奨。

### BS-m3（Minor）API MILP の目的関数は「金額固定の選抜」で、サイジングをしない

`_solve_milp_tickets`（milp_selector 256–263）: `Σ x_i · unit_i · (ERI_i − 1)` — recommended_bet_unit は所与（Kelly 済み）。simulator MILP（サイジング込み）と最適化問題が異なることは docstring に明記済みで妥当。ERI−1=EV の単位整合も正しい。指摘は「2 つの MILP の差を spec（optimization-design §9.4）に表で固定すべき」のみ。

### BS-n1（Nit）pulp のピン `>=3.3.0,<3.3.2` の根拠コメントなし

pyproject 行 22。`add_variable` API は 3.3 系で存在することを本環境で確認済み（誤フォールバックの常態化はない）。上限ピンの理由をコメント化推奨。

### BS-n2（Nit）`test_settlement_refund.py` の assert が 3 件と薄い

返還分離の主要分岐（race_cancelled / full_refund / horse_scratched）に対し検証密度が低い。

## C. EV式レビュー

| 項目                                   | 仕様                                                                                     | 実装                                                                                                                                                                  | 判定                            | 懸念                                                                                                                                                         |
| -------------------------------------- | ---------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 執行系 EV 式                           | `ev = p × o_adj − 1`、`o_adj = o × (1−odds_slippage_rate)`（optimization-design §9.3.1） | `ev_adj = p_hit × odds_adj − 1`、`odds_adj = odds_raw × (1−slippage)`（portfolio_simulator 402–403・484・724・781・893・952。API 側 ERI = p×odds_adj は EV+1 で同値） | **一致**                        | —                                                                                                                                                            |
| 分析系 EV 式（ユーザー提示の不変条件） | `EV = pred_proba × (capped_odds × alpha) − 1`                                            | `ev_strategy.compute_ev`（行 78・93–95、alpha=0.85/0.90、`_cap_odds_for_analysis`）                                                                                   | 実装あり・**spec 正本に未記載** | 02 レビュー SP-M2 のとおり二系統。執行・ゲート経路への流入は確認されず（スクリーニング専用）— 用途分離は保たれている                                         |
| alpha / slippage の券種別              | 券種別 slippage（trio/trifecta は個別）                                                  | `odds_slippage_rate` 共通 + `odds_slippage_rate_trio` / `_trifecta`（891・950）。show/wide/quinella/exacta は共通 rate                                                | 概ね一致                        | 分析系 alpha（0.85）は券種非依存 — 分析レーン限定なので可。執行系で枠連は実オッズ（`quinella_bracket` DB 取得・617–631）と近似の二経路あり、優先順は実オッズ |
| capped_odds                            | 分析レーンのみ                                                                           | `_cap_odds_for_analysis`（ev_strategy）                                                                                                                               | 一致                            | 執行系は cap でなく `min_odds/max_odds` 採用条件（§9.3 どおり）                                                                                              |
| 100 円単位                             | Kelly 出力後 100 円丸め・縮小後も維持（§10.8）                                           | Kelly: `int(raw//100)*100`（1261）。**greedy 縮小・guardrail 乗算後の再丸め欠落**（BS-M4）。MILP は y×100 で構造保証。API は `_BET_UNIT_JPY` 丸め                     | **部分不一致**                  | BS-M4                                                                                                                                                        |
| 10 円単位払戻切り捨て                  | JRA 形式（100 円あたり払戻）                                                             | 実払戻決済 `(stake × payout_per_100) // 100`（prediction_evaluation_service 146–149）— stake が 100 円倍数のため厳密                                                  | **一致**（実払戻レーン）        | simulator 近似決済では非表現（BS-m1）                                                                                                                        |
| 単位・意味の混同                       | p∈[0,1]・odds=倍率・EV=無次元・ERI=EV+1                                                  | 一貫。ERI と EV の換算も `expected_return_index − 1.0`（milp_selector 261）で正しい                                                                                   | 一致                            | 04 レビュー PL-M1（Meta スコアが p に化ける件）は上流の問題として継続                                                                                        |

## D. MILPレビュー

- **目的関数**: simulator 版は `max Σ y_i·ev_adj_i`（y=100 円単位の整数）= **期待利益最大化・リスク中立**。docstring が明示しており「何を最適化しているか」は明確（リスクは 2 段階目のキャップで抑える設計宣言 — ただし BS-M2 のとおり spec OFF では未実装）。API 版は金額固定の選抜（`Σ x_i·unit_i·EV_i`）。
- **制約**: 総予算（Σy·100 ≤ max_bet_per_race）、券種予算（type_cap = budget×w）、券種点数（max_tickets_per_race_per_type）、L2c 券別最小購入 floor（hard/soft、`0 < floor ≤ type_cap` のときのみ — 不能 floor を最初から掛けない防御は良い）。`y ≥ x`・`y·100 ≤ type_cap·x` の結合も正しい。`type_cap = int(max_bet_per_race × w)` の **0 < type_cap < 100 ⇒ 採択不能**は spec（methodology §3.3・p42 §9.4.2）に明文化された既知挙動で、テスト（`test_milp_per_ticket_cap`）も固定済み。
- **infeasible 時**: hard floor 不能 → `milp_on_hard_infeasible_try_soft` で soft 1 回 → なお不能/例外/タイムアウト非最適 → **greedy フォールバック**（floor 制約は落ちる = 安全側。買い目を膨らませる方向の暴走はない）。CBC time limit 1–30 秒に clamp。非最適 status は warning ログ付きで None 返し — 危険な部分解を採用しない設計は正しい。
- **論理破綻**: 制約体系そのものに矛盾なし。問題は最適化の外側 — guardrail/halt/per-ticket cap の不適用（BS-M2）。
- **soft 制約**: slack 連続変数 + `penalty_per_yen` 減算 — penalty=0 だと soft 指定でも実質 hard floor なし（`use_soft and penalty>0` 条件で floor 制約自体が消える…正確には soft かつ penalty≤0 のとき hard 側 else 分岐に落ちる: 行 190–196 の分岐は `if use_soft and penalty > 0` → else は **hard 制約**になる。soft 指定 + penalty=0 で意図せず hard になる点は仕様確認推奨 — Nit 相当）。

## E. Kelly / staking / budgetレビュー

- **Kelly 式**: `f* = (p·b − (1−p))/b`、`b = odds_adj − 1`、`f_exec = max(0,f*)×kelly_fraction`、`amount = floor_100(bankroll×f_exec)`、`min(amount, kelly_max_bet_per_ticket)`（portfolio_simulator 1253–1262）— 数式・負値クリップ・丸め・上限の順序とも正しい。API `_compute_bet_amount` は同一実装を共有し、BetTypeSpec multiplier（ON 時のみ・kelly cap を max_cap で再 clamp・100 円 floor）→ 100 円未満 None — spec §10.8.2「Kelly 出力 × multiplier → 100 円丸め」「Kelly が絶対額の正本」と一致。
- **順序**: live は「オッズ確認（runtime 補正込み）→ min/max オッズ＋EV ゲート → Kelly（+spec 形状）→ 選抜（greedy/MILP/tactic）→ 重賞特例 → 日次上限 → finalize レース予算」— spec の固定順序と整合。
- **`_scale_down_to_budget`**: **BS-M1（予算超過の固定点・再現済み）**。なお per-ticket cap 適用（`_apply_per_ticket_caps`）も `max(per_ticket_cap, 100)` の下駄で同型の 100 円床を持つが、こちらは増額方向に最大 100 円で実害軽微。
- **高 EV・高分散への過大投資**: greedy は Kelly が自然抑制（低 p → 小 f\*）+ per-ticket cap。simulator MILP は **抑制なし**（BS-M2）。robust EV（q20 オッズ × p×0.85 ≥ 1+τ）が高分散券の入口を絞る点は良い設計。
- **連敗時縮小・日次/週次/月次**: 日次 = `max_bet_per_day`（sim はレース単位で全 or 無の保守判定・1532–1556。live は `_apply_daily_budget_limit` + per-user `user_daily_spend`）。週次 = operation_recommendation（stop=0 / shrink=scale、guardrail_multiplier.py 21–35）— ただし live への配線は BS-M3。月次 = `compute_kelly_bankroll_update`（増加は 50% 反映・floor = 初期の 1/2・floor 到達で `fixed_halt` 推奨、bankroll_update 41–60+）— 下方硬直の設計は健全。破産確率 = モンテカルロ（warn 5% / halt 10% は**監視ラベル**、自動停止に接続しないと docstring 明記 — auto_halt 同様の監視専用化で一貫）。

## F. 的中判定・払戻レビュー

実払戻レーン（`prediction_evaluation_service._PayoutIndex` + `_stake_return_jpy`、live 評価・単レース BT 共用）:

| 券種                | 順序条件     | 的中判定                                               | 払戻処理                                            | 判定     | 懸念 |
| ------------------- | ------------ | ------------------------------------------------------ | --------------------------------------------------- | -------- | ---- |
| 単勝 win            | —            | 馬番一致（払戻行キー）                                 | `(stake × per100) // 100`・同着は別馬別行で自然対応 | **PASS** | —    |
| 複勝 show/place     | —            | 馬番一致                                               | 同上・同一キー重複は `+=` 合算（防御的）            | **PASS** | —    |
| 枠連 frame_quinella | 順不同       | `(min,max)` 枠ペア一致（quinella_bracket）             | 同上                                                | **PASS** | —    |
| 馬連 quinella       | 順不同       | `(min,max)` 正規化一致                                 | 同上                                                | **PASS** | —    |
| ワイド wide         | 順不同       | `(min,max)` 正規化一致（3 通り払戻行それぞれ独立キー） | 同上                                                | **PASS** | —    |
| 馬単 exacta         | **順序あり** | `(1着,2着)` タプル一致                                 | 同上                                                | **PASS** | —    |
| 三連複 trio         | 順不同       | sorted 3 整数一致                                      | 同上                                                | **PASS** | —    |
| 三連単 trifecta     | **順序あり** | `(1,2,3着)` タプル一致                                 | 同上                                                | **PASS** | —    |

- **重複・取りこぼし**: 券種ごとに独立インデックスで二重計上なし。連系券に必要な payout_type 欠如時は `_coverage_error_for_tickets` で**決済をスキップ**（誤ゼロ計上しない — single_race_backtest_settlement 132–157・233–236）。良い設計。
- **同着**: 実払戻行（JRA が同着按分済みの金額）をそのまま使うため按分計算は不要で正しい。simulator の payout 結合（03 レビュー DL-n2 の win keep="first" / place 合算非対称）は前フェーズ指摘どおり。
- **返還・取消**: `settlement_refund.py` が stake 返還・profit=0 を miss と分離記録（race_cancelled / full_refund / horse_scratched の 3 分類）。`partition_tickets_by_refund` → 通常分のみ実払戻決済の合成（evaluate_tickets_with_refund_handling 164–188、欠落 index は RuntimeError で fail-close）— **PASS**。
- **simulator 近似決済**: 全券種 `odds_adj × bet_amount`（BS-m1）。trio/trifecta は専用 slippage。is_hit 自体は正確（win=1 着、show=3 着内、wide=両者 3 着内、quinella=両者 2 着内、exacta=モデル順位どおりの (1,2) — 順列を 1 方向しか買わない近似はコメント明記済み、trio=3 頭 3 着内、trifecta=(1,2,3) 完全一致、frame_quinella=実 1-2 着枠ペア一致）。`_safe_pos` の NaN→99 で取消馬は必ず不的中側 — 返還を miss 扱いにする保守バイアス（single-race レーンの返還分離とは非対称。proxy 設計内の既知差として spec 明記推奨）。

## G. 資金管理・破産リスクレビュー

- **auto_halt = 乗数としてのみ / 監視のみ**: **PASS**。`auto_halt.py` docstring「監視専用・staking_mode 上書きは行わない」、上書き関数はレガシー明記でテストのみ参照（02 レビュー SP-m1 から変化なし）。auto_halt → 乗数への写像（`resolve_guardrail_multiplier_from_auto_halt_status`・warn=0.5 shrink）は存在するが、**live 呼び出しでは引数が渡されず不発**（BS-M3 (b)）。staking_mode / tactic の直接書き換え経路は本番コードに**ない**ことを grep 全数で確認。
- **shrink 乗数の実効性**: simulator greedy のみ実装。simulator MILP（BS-M2）と live（BS-M3）で欠落 / 別機序。「②③の結果に乗数のみ・回復時 1.0」という不変条件は、現状 **greedy バックテストでしか成立しない**。
- **adoption gate**: 閾値はコード正本 `doctrine_layer_a_config.py` 行 24–28（ROI≥1.00 / DD≥−0.20 / 複合 −0.30 / n_bets≥150 / p20 週次 ≥2.0）= system-design §9.8 と**完全一致**。`doctrine_gate1_forward.py` が summary を突合し、shadow 差分（ROI±5%・bets±10%）も定数化。**gate 未達を本番候補化する経路はこの 2 ファイルには無い**。phase_t_u 昇格系（`phase_t_u_production_promotion.py` 等）が同定数を参照するかは本フェーズ未読 — §J へ。
- **破産確率**: per-bet ROI シャッフル MC・既定 1 万試行・破産線 = bankroll×0.25。閾値は監視ラベルで自動停止非接続（設計どおり）。`per_bet_roi_from_stakes` の `max(0,…)` は「不的中でも stake 以上は失わない」表現で妥当。
- **日次/レース予算の最終防壁**: live は finalize（超過分ドロップ方向）+ per-user daily spend で多層。simulator は日次超過レースを丸ごと NO_BET（保守側）。**予算系の fail-close 方向は一貫して正しい** — 例外が BS-M1 の関数内部のみ。

## H. 不足テスト

1. **BS-M1 再現ケース**（多数券 × 小 b_disp で合計 ≤ b_disp）— 現行テストは floor が効かない大口ケースのみ。
2. **MILP × ガードレール**: halt で空、multiplier 反映、`kelly_max_bet_per_ticket` 反映（修正とセット。現行 `test_milp_per_ticket_cap` は type_cap のみ）。
3. **live shrink の end-to-end**: operation_recommendation=shrink → 推奨額半減（または override 経由仕様の固定）。`dev_lane_followup_verification` は multiplier 解決値の検証のみで、**賭け金への到達**を見ていない。
4. **greedy 縮小後の 100 円単位プロパティテスト**（BS-M4）。
5. **同着の実払戻決済テスト**: `_PayoutIndex` に同着 2 行（win 2 頭・place 4 頭）を与えた突合（03 レビューから継続課題）。
6. **MILP soft + penalty=0 の挙動固定**（hard に化ける現挙動が仕様か）。
7. **`_scale_bet_amounts_to_exact_cap` の余剰配分ループ**: max_per_ticket 飽和時の終了・cap 一致性の境界テスト。
8. モック過多・skip/xfail: unit テストに **skip/xfail は 0 件**（grep 確認）でこの懸念はない。弱 assertion は `test_settlement_refund.py`（assert 3 件）と、`test_milp_per_ticket_cap` の `if not result.empty:` ガード（空でも PASS する逃げ）が該当 — 空でないことの assert を追加すべき。

## I. 反証コマンド

1. **BS-M1 再現（即時・DB 不要・本レビューで実行済み）**:

```bash
PYTHONPATH=src python3 - <<'EOF'
from vanguard.analysis.tactic_stake_policy import _scale_down_to_budget
from vanguard.models.prediction import PredictionTicket
def t(hn, bet):
    return PredictionTicket(race_id="r1", bet_type="win", horse_number=hn, horse_name="x",
        horse_numbers=[hn], horse_names=["x"], recommended_bet_unit=bet,
        expected_return_index=1.2, confidence=0.5, reason="r")
out, _ = _scale_down_to_budget([t(i,1000) for i in range(1,6)], b_disp=300, per_ticket_cap=1000, kelly_max=1000)
total = sum(x.recommended_bet_unit for x in out)
print(f"total={total} (b_disp=300) -> {'BUG' if total>300 else 'OK'}")  # 実測: total=500 BUG
EOF

```

1. **BS-M2 静的確認（即時）**:

```bash
rg -n "guardrail_multiplier|staking_mode|kelly_max_bet_per_ticket" src/vanguard/analysis/milp_selector.py
# 乗算・halt 分岐・per-ticket 制約が存在しないことを確認 (kelly_max は bet_type_spec 引数渡しのみ)

```

1. **BS-M3 全数確認（即時）**:

```bash
rg -n "\.guardrail_multiplier" src/vanguard --type py | rg -v "tests|apply_combined|updates\["
rg -n "apply_combined_guardrail_multiplier\(" src/vanguard/services/prediction_service.py -A 4

```

1. **EV 式・順序の突合（即時）**:

```bash
rg -n "ev_adj = |odds_adj = " src/vanguard/analysis/portfolio_simulator.py
rg -n "f_star|kelly_fraction|// 100" src/vanguard/analysis/portfolio_simulator.py

```

1. **的中判定・払戻の既存回帰（即時・DB 不要）**:

```bash
uv run pytest tests/unit/test_single_race_backtest_settlement.py tests/unit/analysis/test_settlement_refund.py \
  tests/unit/test_portfolio_settlement_slip.py tests/unit/analysis/test_milp_per_ticket_cap.py \
  tests/unit/analysis/test_tactic_stake_policy.py tests/unit/analysis/test_bankroll_update.py \
  tests/unit/analysis/test_ruin_probability.py tests/unit/analysis/test_auto_halt.py -q

```

1. **ゲート定数の一致（即時）**:

```bash
rg -n "ADOPTION_GATE_(ROI|MAX_DRAWDOWN|N_BETS|P20)" src/vanguard/analysis/doctrine_layer_a_config.py
rg -n "1\.00|-0\.20|-0\.30|150" docs/spec/system-design.md | rg "9.8|採用"

```

1. **L2a ゲート回帰（任意・凍結 fixture 使用・中時間）**: `uv run task t2-8-l2a-gate-check-ci`

## J. 次フェーズで重点確認すべき点

1. **phase_t_u 昇格系のゲート参照**: `phase_t_u_production_promotion.py`・`five_presets_performance_audit.py`・`v31_production_pipeline.py` が `doctrine_layer_a_config` の定数を参照しているか、独自閾値を持つか（採用判定無効化の最終確認。FPA001 の 5→3 統合判定が BS-M1/M2 の影響を受けた stake 集計に依存していないか）。
2. **運用安全性フェーズ**: `circuit_breaker_runtime.py`（47KB）と guardrail/auto_halt の優先関係、`portfolio_mutation_service`（runtime override 書き込み = live shrink の実レバー）の権限・監査ログ、release_b live_micro の予算ガード。
3. **`single_race_optimizer`（1806 行・本フェーズは予算解決関数のみ参照）**: 目的関数（profit gate / p10 gate / concentration gate）と tactic_race_selector の整合。
4. **BS-M2/M3 修正後の preset OOF 再生成要否**: 層 O `preset_backtest_milp.json`（UI-19 連敗指標の正本）はガードレール無視の MILP で生成された可能性があり、修正後に再生成と差分 evidence が必要。
5. **API 契約フェーズ**: `total_recommended_bet` と finalize 後合計の一致、NO_BET reason の券種別マップと本フェーズで見たゲート理由の網羅。

---

**未確認事項の明示**: 週次運用の実 override 反映手順（operations-guide — ZIP 外）、preset OOF artifacts、phase_t_u 昇格系の内部、`single_race_optimizer` 深部は未読。BS-M3 の「live で shrink が予算キー経由で実際に運用されているか」は運用文書・実 override ファイルに依存し未確認である。
