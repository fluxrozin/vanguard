# 単体レース最適化: 期待値・実損益ともに正の採択に向けた本番入替計画

## 1. 文書の目的

本番で利用する第1段推論＋`single_race_opt` 選抜系について、**オフライン**において**レース平均の期待損益（`mean_expected_profit_sum`）**と**レース平均の実損益（`mean_realized_profit_jpy`）**の**双方がプラス**となる候補を採択し、`artifacts/models` 等の正本に反映する手順を固定する。判断の枠組みの正本は本書とし、数値採択の詳細は別紙の実験 JSON および `predictions.csv` パスで証跡化する。

## 2. 位置づけ

- 既存採択（Stage1 受容・メタ・週次主系）は**主に `long_horizon` 系**を念頭に置いている。本計画は **`single_race_opt` 指標**を**追加の必須ゲート**とする。`long_horizon` 週次ゲートへの**副作用**を別系で潰し切ることとする（`docs/analysis/evidence/single-race-mode-integration-20260331.md` および `single-race-step5-rollout-prep-20260331.md` の方針と矛盾させないこと）。
- 本番推論の実体は `VANGUARD_MODELS_DIR` 配下の**契約通り**のアーティファクトである（`docs/spec/system-design.md` および `inference_engine` 実装）。

## 3. 用語と評価定義

| 用語       | 定義                                                                                                                                          |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 期待       | `scripts/run_single_race_opt_experiments.py` の `summary["mean_expected_profit_sum"]`（単体モード選抜後のモデル上の期待損益の**レース平均**） |
| 実損益     | 同 `summary["mean_realized_profit_jpy"]`（`--with-settlement`＋払戻補助 CSV による**レース平均**）                                            |
| カバー通過 | `--cover-pass`、および `single_race_cover_pass_enabled`（UI/実験上書き）の組合せ。本番相当に揃えた上で一括採択基準に含める。                  |

**オッズ・t6 前提**は `docs/spec/optimization-design.md` **§6.3–6.5** に従う。`race_entries.odds_anomaly` の t6 充足は DB 毎に異なり得る。評価窓は**その DB**で**欠損が無い**区間に揃え、`--race-date-gte` / `--race-date-lte` で**明示**する。

## 4. 採択の必須条件（ゲート A）

以下を**同じ** `summary` 上で満たす候補のみ、本番第1段の差し替え候補とする。

1. `mean_expected_profit_sum` **> 0**（厳格化する場合は分位や中央値の下限を別行で定める。初期は**平均のみ**可）。
2. `mean_realized_profit_jpy` **> 0**。
3. 決済コホート: `n_races_settlement_ok` が**評価レース数**と**実質等しい**（欠損払戻で歪んでいないこと。補助 CSV 再生成を `export-settlement` で揃えた上で確認する）。
4. 同一条件で**ホールドアウト**（`--race-date-gte` のみ後方にシフト、または学習窓と**非重複**の 1 窓）に対し、上記 1–2 の符号が**同じ**（**両方正**）であること。初期案は**少なくとも 1 本**のホールドアウト。崩れる場合は採択見送り。

## 5. 併用ゲート（ゲート B: 副作用）

- **`long_horizon` 週次系**（既存 `progress` / 採用 TOML の**受容**に相当する範囲）で、**採択方針で許容可能な**悪化（停止週急増、見送り率極端悪化等）に**当たらない**ことを別タスクで確認する。定義不能な場合は**採択凍結**をデフォルトとする。
- `single_race` のみ改善し、主系を壊す組合せは**本番同時反映しない**（入替は**第1段のみ**／portfolio のみ、のように**層**を分け、スコープを文書化する）。

## 6. 作業フロー（推奨順）

### 6.1 候補出し（オフライン）

1. 第1段: `vanguard.analysis.profitability_runner` で `--config` を**バリアント**（TOML）ごとに実行し、各 `predictions.csv` を取得する。`[period].test_start` / `test_end` は**比較可能性**のため、可能な限り**揃える**（延長は `unified_opt_*` 正本 TOML と**合議**の範囲内で行うこと）。
2. 払戻補助: 各 `predictions.csv` に対し `analysis:export-settlement-payouts-supplement` を**同一**入力で実行し、**レース件数**と**補助**の不整合を無くす。
3. 単体実験: 各 `predictions.csv` に対し、固定するものを**YAML/TOML メモ**に明記（`--portfolio-config-path`、`--single-race-cover-pass-enabled`（`true` / `false`）、`--lgbm-weights`、`--selector-modes` 等）し、`run_single_race_opt_experiments` を**ゲート A** 区間（`race_date` フィルタ可）で実行。出力 JSON パスを**証跡**とする。

### 6.2 採択

- ゲート A・B を満たす**1 本**（または**少数本**）を**採択**。複数本は**優先度**（実損益の大きさ、安定性、運用制約）を**表**で 1 枚化する。

### 6.3 本番反映

1. **バックアップ**: 差し替え前の `artifacts/models` 一式（および、変更する `best_portfolio_config.toml` があれば**別名保存**）を**退避**する。
2. 採択 Run が出力した**モデルディレクトリ**を、本番契約通り `artifacts/models`（または本番 `VANGUARD_MODELS_DIR` 参照先）へ**上書き**する。`stage1_feature_columns.json` と**リアルタイム特徴**の**列名整合**を確認する（`docs/spec/feature-selection-protocol.md` および `realtime_features` 実装に従う）。
3. ポートフォリオ: 単体用に `best_portfolio_config.toml` または**単体専用**上書きを**変える**場合、**採択当時**の TOML を**コミット可能な**パスに残し、**同一内容**を本番へ載せる。
4. コンテナ再起動・`GET` 等での**疎通**、および**1 レース**の**監査ログ**（`selector_mode` / `objective_score` 等）を確認する。

### 6.4 巻戻し

- 採択不調時は**6.3-1 バックアップ**に**即時戻し**、理由を 1 行**インシデント**として evidence に紐づける。

## 7. リスクと避け方

| リスク                              | 回避                                                                                                                   |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| 同一期間**過学習**                  | 必ずホールドアウト（6.1-3 ゲート A-4）                                                                                 |
| オフライと本番の**分前補正**差      | `optimization-design` §6.4 の**残差**を**監査**に明記。必要なら `analysis:runtime-profile-replay` を**別**証跡で実施。 |
| `odds_anomaly` **未整備**期間の混入 | 評価窓を t6 **有効**区間の**内側**に限定。DB **月次**集計を別途**証跡**化してよい。                                    |
| `long_horizon` **悪化**             | ゲート B を**必須**。単体専用 portfolio 分岐を**文書**し、**混在**を防ぐ。                                             |

## 8. 完了定義

- ゲート A（および合意範囲のゲート B）を満たす**採択**が決まり、**6.3** 反映手順の**完了ログ**（JSON パス、TOML パス、反映日、担当）が 1 箇所に揃うこと。
- `docs/history/results-history.md` への 1 行**要約**（プロジェクト方針に従い、当該**節点**のとき**のみ**）を**検討**する。詳細は本 evidence に**リンク**するに留める。

## 9. 正本と参照

- `docs/spec/optimization-design.md` **§6.3–6.5**
- `docs/guide/execution-backlog.md`（関連タスク P2-6 / P2-7）
- `docs/guide/strategy-and-roadmap.md`（採用ゲート**全般**）
- `src/vanguard/services/inference_engine.py`（`VANGUARD_MODELS_DIR`）

## 10. 改訂

- 採択定義（ゲート A の分位導入、ホールドアウト本数）の変更は**合議**のうえ本表を更新し、**日付**を**ファイル名**の後継 or 本節**追記**で明記する。

## 11. 実施ログ

### 11.1 初回スキャン（2026-04-25）

- **内容**: 既存 `predictions.csv` 4 本に対し、**§2 の評価定義**どおり `run_single_race_opt_experiments`（決済付き、ゲート A 期間 2025-03-01〜2026-04-12）を実行した。
- **結果**: いずれも `mean_realized_profit_jpy` **< 0** のため**ゲート A 未達**。**本番モデル入替は未実施**とする。

### 11.2 追試（同日内・p24 固定）

- **内容**: ポートフォリオ厳格化 TOML（`artifacts/portfolio_opt/single_race_gate_a_*.toml`）、**mild** 版、および `objective_or_hit_weight` の **Optuna**（`--or-hit-optuna-score realized_profit`、8 試行）。詳細は `docs/analysis/evidence/gate_a_offline_scan_20260425.md` **§5**。
- **結果**: **厳格 v1/v2**は券**空振り**で集計不適。**mild** も**実損益**は**負**。**Optuna 最良**でも**平均実損益**は**負**（約 −420 円/レース前後）で、**ゲート A 未達**のまま。本番**正本 TOML**は**未変更**。
- **次工程**: 同 evidence **§6**（**学習層**を主軸に戻す等）に従う。

### 11.3 証跡

- 表・JSON: `docs/analysis/evidence/gate_a_offline_scan_20260425.md`（**§3** 初回、**§5** 追試）を正本とする。

### 11.4 学習層（Platt）オフライン

- TOML: `configs/backtest/gate_a_lane/unified_opt_t67_fsd21_calib_platt.toml`。
- 手順（スモーク・**フル**`profitability`・`artifacts/models` **退避/復元**・ゲート A **同窓**`single_race`）: `docs/analysis/evidence/gate_a_training_lane_platt_20260425.md` を正本とする。フル**後**の**同窓**`mean_realized` は**依然**負（**約 −256 円/レース**、決済 3386）。**本番** `stage1` は**退避**`artifacts/backup/stage1_before_platt_full_20260425` 相当から**復元**済み**とする**（**§3.2**）。

### 11.5 学習層（isotonic）オフライン

- TOML: `configs/backtest/gate_a_lane/unified_opt_t67_fsd21_calib_isotonic.toml`。
- 手順: `docs/analysis/evidence/gate_a_training_lane_platt_20260425.md` **§3.3** を正本とする。同**窓**`mean_realized` は**約 −450 円/レース**（**§11.4** より**悪化**）。**本番** `stage1` は`artifacts/backup/stage1_before_isotonic_full_20260425` 相当**から**`artifacts/models` へ復元済みとする。

### 11.6 次レーン（ROI Proxy linear / sqrt）

- **正本**: `docs/analysis/evidence/gate_a_next_lanes_runbook_20260425.md`（TOML 一覧・コマンド・**§4** 実施ログ）。
- **優先度 1・linear フル**（2026-04-25）: 同**窓**`mean_realized` は**約 −594 円**/レース（決済 3894）。p24 同窓（**約 −432 円**）および **§11.4** Platt より悪化。**ゲート A 未達**。**本番** `stage1` は`artifacts/backup/stage1_before_gate_a_lane1_linear_20260425` 相当**から**`artifacts/models` へ復元済み。
- **優先度 1・sqrt フル**（2026-04-25）: 同**窓**`mean_realized` は**約 −515 円**/レース（決済 **3904**、空券スキップ 1）。linear より損の**絶対値**は小さいが**依然負**で**ゲート A 未達**。**本番** `stage1` は`artifacts/backup/stage1_before_gate_a_lane1_sqrt_20260425` 相当から`artifacts/models` へ復元済み。

### 11.7 次レーン（`ranking_aux` w0 / w10 / w15）

- **正本**: `docs/analysis/evidence/gate_a_next_lanes_runbook_20260425.md` **§4**（数値・JSON 名）。
- **内容**（2026-04-25）: `ranking_aux_mode` / `ranking_aux_weight` のみ差分の 3 本を、退避 → `profitability` → 補助 CSV → 同窓 `single_race` → 復元の手順で完走した。`w0.15` が同窓で `mean_realized` 約 −417 円/レース（決済 3905）と p24 参考（約 −432 円）に最も近いが、いずれも負で**ゲート A 未達**。**本番** `stage1` は`artifacts/backup/stage1_before_gate_a_lane2_20260425` 相当から`artifacts/models` へ復元済み。

### 11.8 次レーン（P44 第 2 段 `high_n_cell` c01 / c03）

- **正本**: `docs/analysis/evidence/gate_a_next_lanes_runbook_20260425.md` **§4**および`docs/analysis/evidence/gate_a_offline_scan_20260425.md` **§7**。
- **内容**（2026-04-25）: `configs/backtest/p44_stage2_high_n_cell/` の **c01**・**c03** TOML で `profitability_runner`（`--run-name-suffix` `_gate_a_lane3_c01_20260425` / `_gate_a_lane3_c03_20260425`）を回し、§2 条件の `single_race` を実行した。c03 は `profitability` が `PASS` だが同窓 `mean_realized` は**約 −421 円**/レース（決済 **3833**）で**ゲート A 未達**。c01 は**約 −466 円**/レース（同 **3833**）。**本番** `stage1` は`artifacts/backup/stage1_before_gate_a_lane3_p44_20260425` 相当から`artifacts/models` へ復元済み。

### 11.9 同窓母数合わせ再評価（`race_date` 2025-03-01〜2026-04-05）

- **正本**: `docs/analysis/evidence/gate_a_next_lanes_runbook_20260425.md` **§4.1**。
- **目的**: `n_races` 不一致（3905 / 3833）による比較歪みを避け、`single_race` 指標を同一窓で横比較すること。
- **結果**（2026-04-25）:
  - P44 c03: **約 −420.94**（決済 3833）
  - `ranking_aux` w0.15: **約 −421.67**（決済 3833）
  - P44 c02: **約 −441.35**（決済 3833）
  - ROI Proxy `sqrt`: **約 −529.47**（決済 3832、空券 1）
- **解釈**: 母数合わせ後の最良は P44 c03 であるが、`w0.15` とほぼ同等であり、いずれも負でゲート A 未達である。

### 11.10 上位 2 候補の単体重み再最適化（`objective_or_hit_weight`）

- **正本**: `docs/analysis/evidence/gate_a_next_lanes_runbook_20260425.md` **§4.2**。
- **設定**（2026-04-25）: P44 c03 / `w0.15` の 2 本に限定し、同窓（上限 2026-04-05）で `--or-hit-optuna-score realized_profit`、20 trial、探索範囲 0〜15000。
- **結果**:
  - P44 c03: 最良重み **約 871.25**、`mean_realized` **約 −404.06**
  - `w0.15`: 最良重み **約 9016.73**、`mean_realized` **約 −416.52**
- **追補**: `w0.15` は 3905 窓（上限 2026-04-12）でも `objective_or_hit_weight=9016.725176148133` で **約 −414.44** まで改善した（既定 3520 の約 −416.77 より改善）。
- **解釈**: 改善は確認できるが、実損益の符号は依然負であり、ゲート A 未達である。現時点の最良は P44 c03（同窓 3833）である。

### 11.11 P44 c03・`ranking_aux` ブレンド（lane6a / lane6b）

- **正本**: `docs/analysis/evidence/gate_a_next_lanes_runbook_20260425.md` **§4.3**および`docs/analysis/evidence/gate_a_offline_scan_20260425.md` **§11**。
- **内容**（2026-04-26）: P44 c03 系 TOML で `ranking_aux_weight` だけ 0.05 / 0.10 に差し替えた 2 本（lane6a / lane6b）を退避 → `profitability` → 補助払戻 → 同窓 `single_race`（`objective_or_hit_weight≈871.25` 固定、§11.10 と**同一**窓 3833）→ `artifacts/models` 復元の手順で完走した。
- **結果**: lane6a（0.05）: `mean_realized` **約 −414.84**（§11.10 の P44 c03 最良**約 −404.06**より悪化）。lane6b（0.10）: **約 −401.47**（同ベストラインを**僅差で上回る**）。
- **解釈**: 0.10 は**同窓・同重み帯**での**相対**改善にとどまり、**実損益は依然負**である。ゲート A 到達の判断には**ならない**。
