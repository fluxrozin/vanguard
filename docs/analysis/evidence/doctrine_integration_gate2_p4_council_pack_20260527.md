# Doctrine Integration Gate 2 / P4 — 部分合議準備パック — 2026-05-27

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                  |
| ------ | --------------------------------------------------------------------------------------------------------------------- |
| 対象   | **Gate 2 部分合議** — P4 Firm Optuna best trial の **DOCTRINE_BOUNDS 違反**（`w_exacta`）と Gate #10 候補 TOML の扱い |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                |
| 正本   | Plan §5.4 / §10 #2、checklist §3.2.1、runbook §4                                                                      |
| 本書   | **合議前配布用**。決議は `doctrine_integration_gate2_p4_council_minutes_<yyyymmdd>.md` / ballot に記録する            |

**スコープ外（本合議では判定しない）**

- Gate 2 **正式通過判定**（P3 Cell 事後 / P12 週次 / 層 A n_bets 等）— forward 週到達後
- P4 Firm **Prod GO** — Gate 2 正式通過 + 本合議可決後

**既完了**: Firm Optuna 50 trials — [firm_optuna](./doctrine_integration_P4_firm_optuna_20260527.md)

---

## 2. 背景

| 項目                   | 値                                                                            |
| ---------------------- | ----------------------------------------------------------------------------- |
| Optuna 条件            | `doctrine_alpha=0.10` 固定、50 trials 完走                                    |
| Best trial             | #32、score=0.597                                                              |
| 層 B replay（w10–w13） | mean ROI 0.450→**0.510**、worst maxDD -40,462→**-25,705**、**gate10_pass ✅** |
| DOCTRINE_BOUNDS        | `w_exacta ≤ 0.30` に対し best **0.324** → **違反**                            |
| doctrine_penalty       | ≈ **5.67e-05**（超過由来で初めて penalty 発火）                               |

**問題**: Gate #10 層 B は PASS だが、best trial 生重みは **思想 bounds 外**。本番 `best_portfolio_config.toml` にそのまま載せると §10 #2 / `DOCTRINE_BOUNDS` と矛盾する。

**参照**: [Soft Optuna（α=0.0）](./doctrine_integration_P4_soft_20260525.md) — Soft 重みは bounds 内のため penalty≈0

---

## 3. 決議事項 — G2-P4-1: Firm best trial と DOCTRINE_BOUNDS

### 3.1 オプション一覧

| 案      | 内容                                                                     | 推奨   |
| ------- | ------------------------------------------------------------------------ | ------ |
| **A**   | **clip 採用**: raw best を研究証跡に保持；**clip 版 TOML + 層 B replay** | **✅** |
| **B**   | `w_exacta ≤ 0.30` **探索上限付き** Optuna 50 trials + 層 B replay        | **✅** |
| **A+B** | **上記両方必須**；Gate 2 候補は bounds 内 replay 勝者（同点なら B 優先） | **✅** |
| C       | `DOCTRINE_BOUNDS.w_exacta` 上限引上げ（Plan §10 #2 改訂合議）            | —      |
| D       | raw best（0.324）を Gate 2 候補として bounds 違反許容                    | —      |

### 3.2 推奨案 A+B 統合の根拠

| 項目      | 内容                                                                         |
| --------- | ---------------------------------------------------------------------------- |
| 層 B 成果 | raw best で gate10 PASS — penalty 発火と ROI/DD 改善の因果を evidence に保存 |
| 案 A      | clip は **sanity check** — bounds 遵守配分への単純投影                       |
| 案 B      | **bounds 内最適探索** — clip だけでは最適化にならない                        |
| 本番規律  | Prod 候補は **DOCTRINE_BOUNDS 内 replay 勝者**（Plan §10 #2）                |
| 案 C/D    | bounds 改訂・違反許容は不採用                                                |

### 3.3 follow-up（A+B 可決時の必須手順）

1. **案 A**: `scripts/clip_p4_firm_portfolio_config.py` → clip 版層 B replay
2. **案 B**: `--enforce-doctrine-bounds-sampling` + Firm Optuna 50 trials → bounded 版層 B replay
3. Gate 2 候補 TOML = 両 replay の **gate10 勝者**（同点なら bounded Optuna best）

### 3.4 合議用チェックリスト（案 A 可決時）

| #   | 条件                                        | 状態      |
| --- | ------------------------------------------- | --------- |
| 1   | Firm Optuna 50 trials 完走                  | ✅        |
| 2   | raw best 層 B gate10 PASS                   | ✅        |
| 3   | w_exacta 違反の扱い（clip / 再探索 / 改訂） | 📋 本合議 |
| 4   | clip 版 TOML + 層 B replay                  | 📋 可決後 |
| 5   | Gate 2 正式判定は層 A forward 待ち          | ⏳        |
| 6   | Prod GO                                     | ❌ 禁止   |

---

## 4. 条件・フォローアップ（案 A 可決時）

1. **raw best** は `artifacts/portfolio_opt/firm_20260527/` に **研究証跡**として残す（Prod 置換禁止）
2. **Gate 2 候補正本**は clip 版 TOML + clip replay JSON
3. clip 版で gate10 FAIL → **案 B** Optuna 再実行を 1 週以内に起票
4. **Gate 2 正式**: P4 Firm 行は clip 版 replay PASS を §3.2.1 に記録

---

## 5. 反映先

| 決議         | 更新先                                                                               |
| ------------ | ------------------------------------------------------------------------------------ |
| G2-P4-1 可決 | checklist §3.2.1 P4 Firm 行、§4.17c、runbook §4                                      |
| clip TOML    | `artifacts/portfolio_opt/firm_20260527/best_portfolio_config_clipped.toml`（可決後） |
| 議事録       | `doctrine_integration_gate2_p4_council_minutes_<yyyymmdd>.md`                        |
| Gate 2 準備  | [gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md)            |

---

## 6. 参加者・配布物

### 参加者

| 役割         | 確認事項                                           |
| ------------ | -------------------------------------------------- |
| 運用責任者   | clip 版 TOML の本番反映タイミング（Gate 2 正式後） |
| モデル責任者 | gate10 / ROI / DD 数値、clip 後 penalty の解釈     |
| 思想責任者   | DOCTRINE_BOUNDS 遵守 vs penalty 探索の Tenet 整合  |

### 事前配布資料

| #   | 資料                                                                                               |
| --- | -------------------------------------------------------------------------------------------------- |
| 1   | [P4 Firm Optuna](./doctrine_integration_P4_firm_optuna_20260527.md)                                |
| 2   | [P4 Firm shadow（Soft 比較）](./doctrine_integration_P4_firm_shadow_20260527.md)                   |
| 3   | [P4 policy council（Baseline α=0.0）](./doctrine_integration_P4_policy_council_20260525.md)        |
| 4   | JSON: `artifacts/portfolio_sim_shadow/p4_firm_optuna_20260527/p4_firm_shadow_20260527_optuna.json` |
| 5   | TOML: `artifacts/portfolio_opt/firm_20260527/best_portfolio_config.toml`                           |

---

## 7. 合議後アクション（推奨案 A 可決時）

- [ ] clip TOML 生成 + 層 B replay
- [ ] evidence `doctrine_integration_P4_firm_clipped_20260527.md` 起票
- [ ] checklist §3.2.1 P4 Firm に clip 版 PASS リンク
- [ ] Gate 2 正式 — 層 A forward 到達後
