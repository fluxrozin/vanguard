# Doctrine Integration §10 #24 — 層 C（T_preset）議事録 — 2026-05-28

**準備資料**: [S10-24 council pack](./doctrine_integration_s10_24_preset_layer_c_council_pack_20260528.md)  
**決議票**: [S10-24 ballot](./doctrine_integration_s10_24_preset_layer_c_council_ballot_20260528.md)  
**改定案**: [Plan amendment 4.8](../../../work/plan/doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md)

---

## 開催情報

| 項目       | 内容                                                                 |
| ---------- | -------------------------------------------------------------------- |
| 合議日時   | 2026-05-28                                                           |
| セッション | **§10 #24 — プリセット係数キャリブの基準点 `T_preset`（層 C）**      |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**可決**）         |
| 正本       | Plan §4.7.1b / §8.2 / §10 #24、[T_preset](./doctrine_integration_preset_T_preset_20260528.md) |

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議サマリ

| ID         | 結論     | 採用案                                                                 |
| ---------- | -------- | ---------------------------------------------------------------------- |
| **S10-24** | **可決** | **案 A** — **層 C** 採用、`T_preset=2026-05-28`、Gate 層 A 代替 **禁止** |

---

## S10-24 決議詳細（案 A）

### 1. 制度（可決）

| 項目 | 内容 |
| ---- | ---- |
| **層 C** | `T_preset` 以降の本番 `portfolio_bets`（PLAY 除外）を §4.27 係数クローズの**正本**とする |
| **`T_preset`** | **2026-05-28**（P17 Stage 4 + TacticalPolicy 反映後）— [evidence](./doctrine_integration_preset_T_preset_20260528.md) |
| **層 O** | OOF `preset_backtest_milp.json` は UI 比較・連敗暫定のみ。係数決定に**使わない** |
| **層 A** | Gate・Stage 5・新統計採用ゲートは**変更なし**（#22 維持） |
| **Optuna** | 戦術プリセットを探索次元に**入れない**（#19 維持） |

### 2. 数値 v1 凍結（延期 — 二段階クローズ）

| 条件 | 判定 |
| ---- | ---- |
| C-1 層 O 更新済 | **PASS** — [preset BT rerun](./doctrine_integration_tactical_policy_preset_bt_20260528.md) |
| C-2 全体 n_bets ≥ 50（T 以降） | **未達** — `T_preset` 当日以降の本番週が未蓄積 |
| C-3 戦術別各 ≥ 10 | **未達** — 集計経路整備前（`portfolio_bets` に戦術列なし。予測メタまたは層 A 週次から JOIN 要） |

**結論**: §4.27 の **係数 v1 凍結合議は延期**する。現行 `tactical_policy.py` 係数は **暫定正本**のまま運用し、C-2/C-3 充足後に **別セッションで凍結**する。

### 3. 否決案

| 案 | 結果 |
| --- | ---- |
| B（現状維持・層 A のみ） | 否決 |
| C（層 C を Gate 代用） | 否決 |

---

## 論点メモ（合議で確認したこと）

1. **「forward は基準点で決まる」** — 統計上はその通り。本可決は **基準点を過去本番に置く層 C** を §4.27 用に**正式化**するものであり、層 A のカレンダー規律と**両立**する。
2. **OOF 保守 ROI 1.18 等** — 層 O の参考値。係数変更の根拠に**しない**（C-5）。
3. **#23 リスクダイヤル可決後の ③ 接続** — 実装済。§8.2 の「③ 否決」文言は本可決で **層 C + 合議 bounded 調整**に更新済（Plan 反映）。

---

## 可決後アクション

| 優先 | タスク |
| ---- | ------ |
| P1 | 層 C 集計（`race_date >= 2026-05-28`、戦術別 n_bets）— ダッシュボードまたは週次 JSON 拡張 |
| P2 | w23+ 本番週蓄積後、C-2/C-3 再判定 → **v1 凍結合議** |
| P3 | 四半期（2026-09）— 層 A forward と併せてマトリクス改訂要否 |

---

## 関連

- [S10-22 層 B+](./doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md)
- [S10-23 リスクダイヤル](./doctrine_integration_s10_23_tactic_risk_dial_council_minutes_20260528.md)
- [TacticalPolicy impl](./doctrine_integration_tactical_policy_impl_20260528.md)
