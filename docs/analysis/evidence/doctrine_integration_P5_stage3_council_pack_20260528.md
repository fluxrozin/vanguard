# Doctrine Integration P5 — Phase 5.D（Stage 3 本番起動）合議準備パック — 2026-05-28

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                               |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 対象   | **P5 Phase 5.D** — 本番 `decision_score_threshold = 0 → > 0` への切替（Plan §5.5.4）                                                                               |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                             |
| 正本   | Plan §5.5.4 / §7.5 A10、checklist §3.4、runbook §5.3 Phase 5.D                                                                                                     |
| 本書   | **合議前配布用**。決議は `doctrine_integration_P5_stage3_council_minutes_<yyyymmdd>.md` / `doctrine_integration_P5_stage3_council_ballot_<yyyymmdd>.md` に記録する |
| 前提   | [HAND-P5-1 可決](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)（2026-05-28）— 層 B Phase 5.A–5.C 完了                                     |

**スコープ外（本合議では判定しない）**

- Gate 4 **正式通過判定**（P4 Hard / P17 Stage 5 / 層 A 連続4週の全条件）— forward 週到達後
- P8 / P11 の追加本番配線 — 着手判定済・Gate 3/4 連動
- Decision モデル再学習（全 OOF 再 batch）— 本 pack 時点では不要

**加速トラック規律**: P5 Stage 3 の層 A **連続4週**は短縮不可（Plan §4.7.6）。本 pack の Prod GO 可決後も、**本番反映後 4 週 FNR < 5%** は Gate 4 正式条件である。

---

## 2. 背景 — 現在地

| 項目            | 内容                                                                                                                                                            |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 本番 TOML       | `configs/portfolio/budget_profile_5000_180000.toml` — **`decision_score_threshold` キーなし**（`PortfolioParams` 既定 **0.0**）                                 |
| 層 B Stage 2    | 16/16 replay OK — [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)                                                                     |
| FNR             | thr ≤ 0.10 で全週 **0%** — [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) / [FNR v0_2](./doctrine_integration_P5_fnr_v0_2_20260527.md) |
| OOF Brier       | v0_2 / v0_2_race_meta が v0_1 より改善 — [全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md)                                                   |
| 採用ゲート mid4 | **gate 未達**（ROI 0.75・DD −1.19）— [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)                                                |
| disagreement    | 層 B テンプレ完了 — [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md)（ROI 付き再解析は層 A 待ち）                                      |
| 層 A forward    | w23–w26 **DB 0 行**（2026-05-27 プローブ）— `forward_week_probe_latest.json`                                                                                    |

**合議の位置づけ**: Plan §5.5.4 の **4 条件すべて**を満たす場合のみ本番 threshold>0 を可決する。層 B 時点では **条件 1 は充足**、**条件 2–4 は層 A 4 週待ち**である。本 pack 配布後の第一セッションは **Prod GO 延期（案 B）** を推奨し、w23 到達後に **G4-P5-D1 再開**とする。

---

## 3. Plan §5.5.4 — 四条件チェックリスト

| #     | 条件（Plan 原文）                                     | 層  | 層 B 状態                                                                                           | forward 待ち                       |
| ----- | ----------------------------------------------------- | --- | --------------------------------------------------------------------------------------------------- | ---------------------------------- |
| **1** | Shadow 評価完了。Brier・ECE 劣化なし                  | B   | **PASS** — v0_2 Brier −0.00010 vs v0_1；FNR 0% @0.05/0.10                                           | ECE 週次は forward 任意            |
| **2** | thr 0.05・0.10・0.20 で WF し三採用ゲート PASS        | B+A | **FAIL（mid4）** — thr≤0.10 は prod と同一 ROI/DD；thr 0.50 のみ ROI 1.068 だが **n_bets 73 < 150** | **層 A 4 週必須**                  |
| **3** | ROI↑ / n_bets↓ トレードオフが合議で受容可能           | B+A | **未判定** — 層 B では thr 0.05/0.10 で n_bets 変化なし                                             | forward 週次 + 合議                |
| **4** | 不一致レース事後解析完了。Decision 判定が思想的に妥当 | B+A | **部分** — パイプライン完了；160/264 が Portfolio BET / Decision NO_BET                             | **ROI 付き再解析**（w23–w26 4 週） |

### 3.1 条件 #1 詳細

| 指標        | v0_1    | v0_2      | v0_2_race_meta | 判定 |
| ----------- | ------- | --------- | -------------- | ---- |
| brier_score | 0.05805 | 0.05795   | 0.05789        | 改善 |
| log_loss    | 0.2049  | 0.2045    | 0.2042         | 改善 |
| FNR @0.05   | —       | 0%（4週） | 0%（4週）      | PASS |

正本: [全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md) / [FNR v0_2](./doctrine_integration_P5_fnr_v0_2_20260527.md)

### 3.2 条件 #2 詳細（4 週合算 w10–w13）

| threshold | n_bets | roi_proxy | max_dd | gate PASS | Δn vs prod |
| --------- | ------ | --------- | ------ | --------- | ---------- |
| prod (0)  | 277    | 0.750     | −1.194 | ❌        | —          |
| 0.05      | 277    | 0.750     | −1.194 | ❌        | 0          |
| 0.10      | 277    | 0.750     | −1.194 | ❌        | 0          |
| 0.20      | 267    | 0.756     | −1.111 | ❌        | −10        |
| 0.50      | 73     | 1.068     | −0.236 | ❌        | −204       |

正本: [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)

**解釈**: mid4 窓では prod ベースライン自体が gate 未達。thr 0.05/0.10 は **ticket 選定に実質影響なし**（FNR 0% と整合）。**Gate 4 Prod GO の採用ゲート判定は層 A forward 4 週を正本とする**。

### 3.3 条件 #4 詳細（disagreement）

| 指標                   | 値    |
| ---------------------- | ----- |
| total_races            | 264   |
| agreement_rate         | 38.6% |
| Portfolio BET / Dec NO | 160   |
| Portfolio NO / Dec BET | 2     |

主不一致は Decision が **より保守的**（思想整合方向）。逆不一致 2 件のみ。

正本: [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md)

**層 A 再実行コマンド**:

```bash
uv run task analysis:p5-disagreement-shadow-report
uv run task analysis:p5-stage2-adoption-gate-report
```

---

## 4. 決議事項一覧

| ID             | 論点                                                    | 推奨（本 pack 時点） | 備考                                     |
| -------------- | ------------------------------------------------------- | -------------------- | ---------------------------------------- |
| **G4-P5-D0**   | Phase 5.D 合議パック配布・準備完了                      | **可決**             | 本書                                     |
| **G4-P5-D1**   | 本番 `decision_score_threshold > 0` 反映（**Prod GO**） | **延期**             | 四条件 #2–4 が層 A 待ち                  |
| **G4-P5-D2**   | 採用閾値 **0.05** を Stage 3 候補として合議予定値に固定 | **可決（予定）**     | runbook §5.3 既定；0.10 はフォールバック |
| **G4-P5-D3**   | 本番モデル **`v0_2`** を Prod 候補として合議予定        | **可決（予定）**     | race_meta 版は次クォーター ablation 可   |
| **G4-P5-FULL** | Gate 4 正式通過判定                                     | **延期**             | 層 A 連続4週 + P17 Stage 5               |

### 4.1 G4-P5-D1 オプション（層 A 4 週 PASS 後に再開）

| 案    | 内容                                                                                          | 推奨         |
| ----- | --------------------------------------------------------------------------------------------- | ------------ |
| **A** | **Prod GO** — overlay を `budget_profile_5000_180000.toml` に反映。thr=**0.05** + v0_2 モデル | **✅**       |
| B     | **Prod GO** — thr=**0.10**（より保守的。FNR 余裕は同じだが不一致増の可能性）                  | 代替         |
| C     | **延期継続** — 層 A で gate 未達なら threshold=0 維持                                         | 安全網       |
| D     | **否決** — Stage 2 に留保。v0.1 モデルへ後退                                                  | ロールバック |

### 4.2 G4-P5-D1 否決・延期の根拠（層 B 時点）

| 項目      | 内容                                                                                    |
| --------- | --------------------------------------------------------------------------------------- |
| 不変条件  | Decision 段階主義 — Shadow + 採用ゲート + 合議の **3 ゲート** を省略しない              |
| 層 B 限界 | mid4 窓で prod も shadow も gate 未達 — **forward 週のレジーム外挿**が未検証            |
| 先例      | P3 Prod GO は層 B 4w PASS 後に前倒し可決 — P5 は **Gate 4 クリティカルパス**で 4 週必須 |

---

## 5. 本番反映仕様（G4-P5-D1 案 A 可決時）

### 5.1 変更対象

| ファイル                                            | 変更内容                                                         |
| --------------------------------------------------- | ---------------------------------------------------------------- |
| `configs/portfolio/budget_profile_5000_180000.toml` | ルートに `decision_score_threshold` / `decision_model_path` 追加 |
| 参照 overlay（diff / rollback）                     | `configs/portfolio/portfolio_prod_decision_overlay.toml`         |

```toml
# P5 Stage 3 Prod GO（合議 YYYY-MM-DD）
decision_score_threshold = 0.05
decision_model_path = "artifacts/decision_dataset/p5_fnr_shadow_v0_2_20260527/decision_lgbm_v0_2.pkl"
```

**Shadow 正本（thr=0.05）**: `configs/portfolio/budget_profile_5000_180000_shadow_decision_thr_005.toml`（モデルパスは Prod 可決時 **v0_2 に更新**）

**マージ規律**: `budget_profile` は予算正本。`best_portfolio_config.toml`（kl 等）と独立。`load_params_from_toml` のマージ順を runbook §5 と整合させる。

### 5.2 Prod GO 証跡

| 項目         | パス                                                                          |
| ------------ | ----------------------------------------------------------------------------- |
| 命名         | `doctrine_integration_P5_stage3_prod_go_<yyyymmdd>.md`                        |
| 監視         | 本番反映後 **4 週** — FNR < 5% / n_bets 急減 / roi_proxy 2 週連続 < 1.00      |
| ロールバック | runbook §5.6 — 2 週 FNR ≥ 5% → 閾値 0.5 段階下げ；4 週未達 → threshold=0 復帰 |

### 5.3 デプロイチェック

1. `uv run pytest tests/unit/analysis/test_decision_scorer.py -v`
2. API / portfolio キャッシュ無効化（`invalidate_portfolio_params_cache()`）
3. 初週 `run_doctrine_layer_a_weekly.sh` で prod + decision thr 週次を記録

---

## 6. 合議前タスク（層 A 到達前に実施可能）

| #   | タスク                                     | 状態 | 証跡 / コマンド                                                                  |
| --- | ------------------------------------------ | ---- | -------------------------------------------------------------------------------- |
| 1   | 合議パック配布                             | ✅   | 本書                                                                             |
| 2   | overlay TOML 起票                          | ✅   | `configs/portfolio/portfolio_prod_decision_overlay.toml`                         |
| 3   | HAND-P5-1 着手判定                         | ✅   | [minutes](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md) |
| 4   | 日次 forward プローブ                      | ⏳   | `uv run task analysis:probe-doctrine-forward-weeks`                              |
| 5   | 層 A 4 週到達後: adoption gate 再集計      | ⏳   | `uv run task analysis:p5-stage2-adoption-gate-report`                            |
| 6   | 層 A 4 週到達後: disagreement ROI 再解析   | ⏳   | `uv run task analysis:p5-disagreement-shadow-report`                             |
| 7   | G4-P5-D1 合議セッション（Prod GO 可否）    | ⏳   | minutes / ballot 起票                                                            |
| 8   | Prod GO 可決時: budget_profile 反映 + 証跡 | ⏳   | `doctrine_integration_P5_stage3_prod_go_*.md`                                    |

---

## 7. 層 A 到達後の合議フロー（推奨）

```text
w23 DB 到達
  → run_doctrine_layer_a_weekly.sh（連続4週）
  → p5-stage2-adoption-gate-report（forward 週ラベル指定）
  → p5-disagreement-shadow-report（ROI 付き）
  → G4-P5-D1-R1 合議（四条件再確認）
  → 可決時: budget_profile 反映 + Prod GO evidence
  → Gate 4 正式判定（他 Phase 条件と併読）
```

---

## 8. 反映先

| 決議          | 更新先                                                                                      |
| ------------- | ------------------------------------------------------------------------------------------- |
| G4-P5-D0 可決 | checklist §4.17i、runbook §5.4 Phase 5.D（第一合議）                                        |
| G4-P5-D1 延期 | [minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md) / gate4 formal prep |
| G4-P5-D2/D3   | overlay TOML — thr 0.05 / v0_2 **予定固定**（本番未反映）                                   |
| G4-P5-D1-R1   | `budget_profile_5000_180000.toml` + Prod GO evidence — **層 A 4 週 PASS 後**                |

---

## 9. 参加者・配布物

| 役割         | 配布物                                                                                         |
| ------------ | ---------------------------------------------------------------------------------------------- |
| 運用責任者   | 本 pack + adoption gate JSON + ロールバック手順（runbook §5.6）                                |
| モデル責任者 | 本 pack + [全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md) + FNR summaries |
| 思想責任者   | 本 pack + [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md)            |

正本 JSON:

- `artifacts/decision_dataset/p5_stage2_adoption_gate_20260527/p5_stage2_adoption_gate_report.json`
- `artifacts/decision_dataset/p5_disagreement_shadow_20260527/p5_disagreement_shadow_report.json`

---

## 参照

- [HAND-P5-1 minutes](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)
- [stage3 minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md)（2026-05-28 第一合議）
- [gate4 formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)
- [checklist §3.4](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
- runbook §5.3 Phase 5.D / §5.6 ロールバック
