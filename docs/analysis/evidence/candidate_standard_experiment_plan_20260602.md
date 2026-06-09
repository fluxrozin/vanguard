# 標準プリセット置換候補 — 実験計画（正本）

Status: **進行中**（2026-06-02）  
レイヤ: **evidence（計画正本）** — 長文ログは各証跡 MD・JSON に分離する。

## 1. 目的と成功条件

### 1.1 目的

現行 **標準**（週次 `PortfolioParams` + UI プリセット `standard`）は、単体レース選抜が **少数・高集中** に寄る設計である。本計画は、**標準の置換候補** を定義し、既存 **4 戦術**（保守・標準・分散・積極）と同一条件で OOF 決済 BT 比較したうえで、採用可否を判断する。

### 1.2 候補の設計目標（製品）

| 項目       | 目標                                  | 備考                                          |
| ---------- | ------------------------------------- | --------------------------------------------- |
| レース予算 | **3,000 円**（正本）                  | 5,000 円標準より実運用（PLAY/PRO 中間）に近い |
| 点数       | **6〜10 点/レース**（BET レース平均） | 実務感覚に合わせる                            |
| 予算消化   | **~85%**                              | 満額に近い使用                                |
| 券種       | **週次 TOML 8 券種のまま**            | 分散戦術（wide 専用）のコピーではない         |
| 予算連動   | **点数上限は `B // slot` でスライド** | 戦術 v2 と同型（実務上「当然」）              |

### 1.3 採用ゲート（置換の Go/No-Go）

**構造**（候補が「多点買い」になっているか）と **実現**（儲かるか）を分けて判定する。

| 区分 | 必須（例）                                                                      | 参考                  |
| ---- | ------------------------------------------------------------------------------- | --------------------- |
| 構造 | 平均点数 ∈ [6, 10]、平均消化 ≥ 0.80、`pct_races_in_target_tickets` を改善       | 現状 v2 は **未達**   |
| 実現 | ROI ≥ 現行標準 OOF、Max DD が採用ゲート内（`methodology-and-metrics`）          | v2 は ROI/DD **有望** |
| 運用 | `experimental_preset_candidate.py` → 本番 `standard` 経路への写像設計が合意済み | 未実施                |

**即本番 `standard` 差し替えは非推奨**（2026-06-02 時点）。v3 はチューニング・4 戦術再 BT 済み（`v3_defaults` = トラック B 仮反映）。本番写像は未着手。

---

## 2. ドキュメント地図（一式）

| 種別                       | ファイル                                                                                                       | 役割                                       |
| -------------------------- | -------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| **計画（本書）**           | [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md)           | 目的・フェーズ・判定・結論スナップショット |
| **実行**                   | [`candidate_standard_experiment_runbook_20260602.md`](./candidate_standard_experiment_runbook_20260602.md)     | コマンド・taskipy・JSON の読み方           |
| **フェーズ 0: 上限感度**   | [`single_race_ticket_count_sweep_guide_20260602.md`](./single_race_ticket_count_sweep_guide_20260602.md)       | 標準 TOML で `max_tickets` だけ振る        |
|                            | [`single_race_ticket_count_sweep_standard_20260602.md`](./single_race_ticket_count_sweep_standard_20260602.md) | 標準・フルラン証跡                         |
|                            | [`single_race_ticket_count_sweep_20260602.md`](./single_race_ticket_count_sweep_20260602.md)                   | 付録: 積極 + 1,500 円                      |
| **フェーズ 0: 可視化**     | [`single_race_multi_ticket_stress_20260602.md`](./single_race_multi_ticket_stress_20260602.md)                 | 本番外レバーで多点差を確認                 |
| **フェーズ 1: 4 戦術比較** | [`preset_experiment_comparison_20260602.md`](./preset_experiment_comparison_20260602.md)                       | 候補 v1 初回                               |
|                            | [`preset_experiment_comparison_v2_20260602.md`](./preset_experiment_comparison_v2_20260602.md)                 | 候補 v2・予算スライド                      |
| **旧手順（リダイレクト）** | [`preset_experiment_pipeline_guide_20260602.md`](./preset_experiment_pipeline_guide_20260602.md)               | → runbook へ                               |

---

## 3. フェーズ構成

```mermaid
flowchart LR
  P0A[Phase0A 上限グリッド\n標準TOML]
  P0B[Phase0B ストレス\n多点可視化]
  P1[Phase1 4戦術+候補\npreset_experiment]
  P2[Phase2 採用判定\nv3チューニング]
  P0A --> P1
  P0B --> P1
  P1 --> P2
```

### Phase 0A — 点数上限だけを振る（前提実験）

- **問い**: `max_tickets_total` を上げれば多点・改善するか？
- **答え（標準）**: **いいえ**。cap 10〜15 でも平均 ~0.3 点。ボトルネックは上限以外。
- **手順**: `single_race_ticket_count_sweep_guide` §3

### Phase 0B — 多点を一時的に可視化（本番外）

- **問い**: 上限以外のレバーで多点差は出るか？
- **答え**: **出る**（平均 5.75 @ cap10）が **EV 緩和あり**・実現 ROI 悪化。
- **手順**: `single_race_ticket_count_sweep_guide` §8

### Phase 1 — 4 戦術 + 候補標準（本流）

- **問い**: 本番整合の候補は 4 戦術と比べてどうか？
- **実装**: `preset_experiment_pipeline` + `experimental_preset_candidate.py`
- **候補版**:
  - **v1**: 固定予算 3,000・固定 cap 10
  - **v2（正本）**: `slot=400`・`max_tickets=floor(B/400)`・正本予算 3,000

### Phase 2 — v3 チューニングと本番写像（チューニング完了・写像未着手）

- チューニング・3 トラック格子・`v3_defaults` 仮反映(B): [`candidate_v3_tune_20260602.md`](./candidate_v3_tune_20260602.md)
- 4 戦術 + v3 @3k: `preset_experiment_comparison_v3_20260602.json`（購入 250・ROI 1.037・DD -0.72）
- 標準経路への組み込み案（`TacticProfile` なし・`build_single_race_option_presets` 拡張等）
- UI・`preset_backtest_milp.json` への反映は **Go 後**

---

## 4. コード・成果物の正本

| 種別           | パス                                                                  |
| -------------- | --------------------------------------------------------------------- |
| 候補定義       | `src/vanguard/analysis/experimental_preset_candidate.py`              |
| 比較 BT        | `src/vanguard/analysis/preset_experiment_pipeline.py`                 |
| CLI            | `scripts/build_preset_experiment_comparison.py`                       |
| 単体グリッド   | `scripts/run_single_race_opt_experiments.py`                          |
| 既存 4 戦術 BT | `src/vanguard/analysis/performance_dashboard_preset_backtest_milp.py` |

### 4.1 推奨 artifact（監視用）

| 用途                           | パス                                                                            |
| ------------------------------ | ------------------------------------------------------------------------------- |
| Phase1 比較（v1+v2・正本予算） | `artifacts/monitoring/preset_experiment_comparison_v2_20260602.json`            |
| 全 3,000 円揃え                | `artifacts/monitoring/preset_experiment_comparison_v2_budget3000_20260602.json` |
| 予算スライド確認（5,000 円）   | `artifacts/monitoring/preset_experiment_comparison_v2_budget5000_20260602.json` |
| 上限グリッド（標準）           | `artifacts/backtest/single_race_ticket_count_sweep_standard_20260602.json`      |

### 4.2 taskipy

| タスク                                                   | 内容                         |
| -------------------------------------------------------- | ---------------------------- |
| `analysis:build-preset-experiment-comparison`            | 4 戦術 + v1 + v2（正本予算） |
| `analysis:build-preset-experiment-comparison-budget3000` | 全 3,000 円・v2              |
| `analysis:build-preset-experiment-comparison-budget5000` | 全 5,000 円・v2（スライド）  |
| `analysis:single-race-ticket-count-sweep`                | Phase 0A 標準                |
| `analysis:single-race-multi-ticket-stress-sweep`         | Phase 0B                     |

---

## 5. 候補プリセット仕様（版ごと）

### 5.1 共通（v1 / v2）

- EV 閾値・券種重み: **週次 TOML 正本**（ストレスの一括 EV 緩和は使わない）
- 選抜: **greedy** + `or_hit` + `ticket_count_weight` + 集中度ペナルティ
- パイプライン: `enforce_tactic_gates` + `scale_stakes_to_budget`
- `pair_topk=9`（TOML 8 よりやや広い）

### 5.2 v1（参考・固定 cap）

| 項目       | 値           |
| ---------- | ------------ |
| 予算       | 3,000 円固定 |
| 点数上限   | **10 固定**  |
| Kelly 上限 | 300 円       |

### 5.3 v2（正本・予算スライド）

| 項目              | 値                                                         |
| ----------------- | ---------------------------------------------------------- |
| `ticket_slot_jpy` | **400**                                                    |
| `max_tickets`     | `clamp(floor(B/400), 2, 15)`                               |
| Kelly 上限        | 400 円                                                     |
| 正本予算          | 3,000 円（normalize 後に `sync_candidate_v2_from_budget`） |

理論 cap: **3,000→7**、**5,000→12**。

---

## 6. 結論スナップショット（2026-06-02）

### 6.1 なぜ現行標準は少数か

| 要因     | 内容                                                                |
| -------- | ------------------------------------------------------------------- |
| 上限固定 | `single_race_max_tickets_total` が TOML 既定（~6）で **予算と独立** |
| 目的     | 期待利益・高 `or_hit` → エッジの太い少数券                          |
| 賭け金   | Kelly 後の固定額が大きく **予算が先に埋まる**                       |
| ゲート   | 期待利益合計等で **購入レースが絞られる**                           |

→ **「点数は予算にスライドすべき」** は妥当。v2 で上限スライドは実装済み。

### 6.2 Phase1 主要数値（OOF 決済）

**候補 v2 @ 3,000 円**（4 戦術比較・正本予算）:

| 指標       |   候補 v2 |  標準 |      積極 |
| ---------- | --------: | ----: | --------: |
| 平均点数   |  **2.93** |  1.22 |      1.20 |
| 予算消化   |      0.39 |  0.63 |      0.43 |
| 6〜10 点率 |      1.6% |    0% |        0% |
| ROI        | **0.894** | 0.836 | **0.920** |
| Max DD     | **-1.61** | -3.00 |     -2.74 |

**予算スライド（候補 v2 のみ）**:

| 予算  | 平均点数 | 6〜10 点率 |
| ----- | -------: | ---------: |
| 3,000 |     2.93 |       1.6% |
| 5,000 | **3.63** |  **10.2%** |

詳細: [`preset_experiment_comparison_v2_20260602.md`](./preset_experiment_comparison_v2_20260602.md)。

### 6.3 暫定判定

| 項目              | 判定                                                      |
| ----------------- | --------------------------------------------------------- |
| 標準置換の実現面  | **継続検討**（v2 は標準より ROI↑ DD↓、積極 ROI には未達） |
| 構造目標 6〜10 点 | **未達** → v3 必須                                        |
| 予算スライド設計  | **採用**（v2 をベースにチューニング）                     |

---

## 7. 候補 v3 — チューニング設計

v3 は **v2 の予算スライド（`B // slot`）を維持**し、理論 cap と実平均点数のギャップ（3,000 円で cap 7 だが平均 ~2.9 点）を埋める。

### 7.1 設計上の注意

| 論点                     | 内容                                                                                                                                |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------- |
| `scale_stakes_to_budget` | 選抜**後**の比例拡大のみ。**枚数は増やさない**。消化不足は「選抜前の単価・目的・ゲート」で解く                                      |
| 貪欲の予算制約           | `_can_add_single_race_ticket` は `total_spend + recommended_bet_unit > budget` を見る。単価は **Kelly（TOML）× `kelly_max`** が効く |
| EV・券種                 | 週次 TOML 8 券種・券種別 `ev_threshold_*` は **v3 本流では固定**（緩和は Tier C の感度分析のみ）                                    |
| 選抜                     | `greedy` 固定（MILP は少数最適に戻る）                                                                                              |

正本コード: `experimental_preset_candidate._candidate_v2_shared_update` · `preset_experiment_pipeline`（`enforce_tactic_gates` + `scale_stakes`）

### 7.2 Tier A — 第一優先（v3 Optuna 本流）

構造 KPI（6〜10 点・消化 ~0.85）に直結。v2 で上書き済みのものも **組み合わせ**で再探索する。

| パラメータ                                                | v2 参考値             | 探索の狙い                                                                           |
| --------------------------------------------------------- | --------------------- | ------------------------------------------------------------------------------------ |
| `ticket_slot_jpy`                                         | 400                   | **320〜380**。3,000 円で cap 8〜9                                                    |
| `min_tickets_gate`（`single_race_gate_min_ticket_count`） | 2                     | **3〜5**。ゲート追い込みで枚数下限                                                   |
| `single_race_objective_ticket_count_weight`               | 0.42                  | 多点寄り                                                                             |
| `single_race_objective_or_hit_weight`                     | 500                   | 少数寄りを緩める                                                                     |
| `single_race_objective_profit_sum_weight`                 | 0.40                  | 期待利益合計の比重                                                                   |
| `single_race_objective_concentration_penalty_weight`      | 0.32                  | 下げると分散しやすい                                                                 |
| `kelly_max_bet_per_ticket`                                | slot 同額             | **`floor(B / target_tickets)` 連動**（slot だけ下げても 1 点が太いと枚数は伸びない） |
| `kelly_fraction` / `kelly_bankroll`                       | TOML 継承             | v2 未上書き。**候補 v3 で明示上書き**を検討                                          |
| `single_race_max_tickets_per_bet_type`                    | `min(5, max_tickets)` | 5 固定をやめ、券種偏りの頭打ちを緩和                                                 |
| `single_race_max_share_per_bet_type`                      | 0.38                  | 券種別予算上限（貪欲・`scale_stakes` 双方）                                          |
| `single_race_max_share_per_horse`                         | 0.42                  | 馬集中の抑制                                                                         |

### 7.3 Tier B — 中優先（第 2 段または狭レンジ）

| パラメータ                                   | 備考                                                                                                           |
| -------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `single_race_min_distinct_horses`            | v2=3。`enforce_tactic_gates` と連動                                                                            |
| `single_race_max_distinct_horses`            | v2=7。上限が低いと追い込みと矛盾しうる                                                                         |
| `single_race_gate_max_concentration_share`   | v2=0.55。通過判定の集中度                                                                                      |
| `wide_pair_topk` 等 / `trifecta_topk`        | v2=9/7。候補プールの広さ                                                                                       |
| `single_race_objective_profit_p10_weight`    | v2=0.05。上げると保守・少数寄りになりうる                                                                      |
| `single_race_objective_profit_median_weight` | TOML 既定（多くは 0）                                                                                          |
| `single_race_gate_min_profit_p10_jpy`        | 厳しいとレース全体ノーベット → **購入率**が変わる                                                              |
| `single_race_min_total_expected_profit_jpy`  | v2=0。緩和/厳格化は ROI とトレードオフ                                                                         |
| `tactic_gate_marginal_bonus` 倍率            | `single_race_optimizer._tactic_gate_marginal_bonus` の 1000/500/800。**v3 でパラメータ化してから** Optuna 対象 |
| `single_race_cover_pass_enabled`             | v2=OFF。ON は多点・消化に効くが本番経路との整合が別途必要                                                      |
| `single_race_stake_scaling_mode`             | 実験パイプラインは選抜後 `scale_single_race_selected_stakes` のみ。本番寄せ評価時は経路差を確認                |

### 7.4 Tier C — 感度分析のみ（v3 本流に入れない）

Phase 0B で多点は確認済みだが、**本番整合候補の Optuna には入れない**。

| パラメータ                        | 参照                                                                                                           |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `ev_threshold_*` 一括オフセット   | [`single_race_multi_ticket_stress_20260602.md`](./single_race_multi_ticket_stress_20260602.md)（全券種 -0.05） |
| `or_hit` 極端引上げ + EV 緩和の束 | 同上（ストレスプロファイル）                                                                                   |

### 7.5 最適化対象外

| 項目                             | 理由                                  |
| -------------------------------- | ------------------------------------- |
| `single_race_selector_mode=milp` | 少数最適に戻る                        |
| 週次 EV・券種セットの全面変更    | 標準置換候補のスコープ外              |
| `scale_stakes` ON/OFF            | ON 固定（OFF は消化目標から遠ざかる） |
| OOF 窓・predictions パス         | 実験設計（パラメータではない）        |
| 100 円単位（`_BET_UNIT_JPY`）    | 仕様固定                              |

### 7.6 Optuna スキーマ（案）

**固定**: 同一 OOF 2 窓・`--normalize-budget-jpy 3000`・`greedy`・TOML EV・`enforce_tactic_gates` + `scale_stakes` ON。

**探索次元（第 1 study）**:

```text
ticket_slot_jpy
min_tickets_gate
single_race_max_share_per_bet_type, single_race_max_share_per_horse
single_race_max_tickets_per_bet_type
kelly_max または kelly_fraction（B/target_tickets 連動式でも可）
objective_or_hit, ticket_count, concentration, profit_sum
```

**第 2 study（任意）**: `profit_median` / `profit_p10`、ゲート（`gate_min_profit_p10` 等）を狭レンジ、実装後は `tactic_gate_bonus_scale`。

**目的関数（複合スコア例）**:

| 項   | 内容                                                                                                                     |
| ---- | ------------------------------------------------------------------------------------------------------------------------ |
| 構造 | `mean_tickets_per_bet_race`（6〜10 に近いほど良）、`mean_budget_utilization`（0.85 付近）、`pct_races_in_target_tickets` |
| 実現 | ROI、Max DD（`methodology-and-metrics` の採用ゲート内）                                                                  |
| 補助 | **購入レース率**（ゲート・EV で分母が変わるため、点数だけ見ない）                                                        |

ハード制約の例: ROI ≥ 標準 OOF、Max DD ≤ 採用上限。構造未達の trial は prune。

### 7.7 実行順序

1. **手動/grid**: Tier A の `slot × min_tickets_gate × kelly 連動` の狭格子 → 構造が動くか確認
2. **Optuna**: §7.6 の第 1 study（固定 OOF 上）
3. **`apply_candidate_standard_v3`**（または v2 パラメータ化 + JSON 正本）を実装
4. **Phase 1 再 BT**: 4 戦術 + v3 · `--normalize-budget-jpy 3000` → §1.3 再判定
5. **Go 時**: `standard` 写像（`get_single_race_option_presets` / API / ダッシュボード artifact）

手順のコマンド: [`candidate_standard_experiment_runbook_20260602.md`](./candidate_standard_experiment_runbook_20260602.md)

### 7.8 チューニング結果（2026-06-02 実施）

証跡: [`candidate_v3_tune_20260602.md`](./candidate_v3_tune_20260602.md)

- **2 段階 Optuna**（util 0.85 スコア）→ 中間正本 or_hit=360 等（§9）
- **3 トラック格子**（or_hit / gate4+利益 / EV shift）→ 購入最大化は **B: gate4 + profit≥800 + or480**
- **`v3_defaults` 仮反映（B）** — 合議前
- **4 戦術比較 @3k（B 反映後）**: 平均 **5.44 点**、消化 **0.82**、ROI **1.037**、DD **-0.72**、購入 **250**
- **標準 vs v3 長期 BT**（2 窓・4198 レース）: 証跡 [`standard_v3_longterm_comparison_20260602.md`](./standard_v3_longterm_comparison_20260602.md) — v3 は合算 ROI/DD/Sharpe 優位、購入率 6%
- **注意**: Max DD は比率定義で -1 未満もありうる（equity マイナス）。採用ゲート (-0.20/-0.30) とは別スケール
- **未着手**: 本番 `standard` 写像

---

## 8. 関連（プロジェクト正本）

- 戦術 v2 設計: `docs/history/plans/tactic-preset/tactic-preset-redesign-plan.md`
- 4 戦術 OOF BT: `docs/analysis/evidence/tactic_preset_redesign_oof_20260530.md`
- 採用ゲート: `docs/spec/methodology-and-metrics.md`
- ダッシュボード比較: `docs/spec/performance-dashboard-design.md` § PRO 4 戦術
- 単体最適化: `docs/spec/optimization-design.md` §6.6
