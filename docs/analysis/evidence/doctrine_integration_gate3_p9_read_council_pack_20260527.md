# Doctrine Integration Gate 3 / P9 — 部分合議準備パック（READ 01/02 閾値）— 2026-05-27

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                            |
| ------ | --------------------------------------------------------------------------------------------------------------- |
| 対象   | **Gate 3 部分合議** — DECISION READ 01/02 の **Shadow 発火 0 件**と Plan §5.9.3 閾値の扱い                      |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                          |
| 正本   | Plan §5.9.3、checklist §3.3.1 / §3.4.1、runbook §9、`decision_race_meta_wiring.py`                              |
| 本書   | **合議前配布用**。決議は `doctrine_integration_gate3_p9_read_council_minutes_<yyyymmdd>.md` / ballot に記録する |

**スコープ外（本合議では判定しない）**

- Gate 3 **正式通過判定**（P8 / P5 v0.2 / P11 全条件）— 層 A forward 後
- pace_scenario **Brier 参考値** — [2026-05-27 部分合議 案 A 可決済](./doctrine_integration_gate3_p9_council_minutes_20260527.md)

**既完了**: 脚質列同梱 + READ Shadow 再評価 — [read_shadow 20260527b](./doctrine_integration_P9_read_shadow_20260527b.md)

---

## 2. 背景

| 項目         | 値                                                                                      |
| ------------ | --------------------------------------------------------------------------------------- |
| 層 B 週      | w10–w13、合計 **3,703 rows**                                                            |
| READ 01 発火 | **0**（rate 0.0）                                                                       |
| READ 02 発火 | **0**（rate 0.0）                                                                       |
| 脚質列       | ✅ 同梱済（`style_pred` 差し 264+ / 週）                                                |
| 主因         | `pace_scenario_prob_HIGH` **max ≈ 0.32** < 閾値 **0.50**（race-meta 出力 conservative） |

**現行閾値**（`decision_race_meta_wiring.py` / Plan §5.9.3）

| READ | 条件                | 閾値                                            | delta |
| ---- | ------------------- | ----------------------------------------------- | ----- |
| 01   | 差し × ハイペース   | HIGH prob **> 0.50**                            | +0.04 |
| 02   | 逃げ独走 × 超スロー | controller **> 0.80** AND SUPER_SLOW **> 0.30** | -0.05 |

**Gate 3 checklist**: 「P9 race-meta の DECISION READ 01/02 が Decision スコア寄与に貢献」— 発火 0 では **寄与 0** と読める。

---

## 3. 決議事項 — G3-P9-2: READ 01/02 閾値と Shadow 発火 0 の扱い

### 3.1 オプション一覧

| 案    | 内容                                                                                                                     | 推奨   |
| ----- | ------------------------------------------------------------------------------------------------------------------------ | ------ |
| **A** | **Plan §5.9.3 閾値を維持**；Shadow 発火 0 は **配線確認済み** とみなし、**寄与評価は Gate 4 / P5 Stage 2 Shadow** に移管 | **✅** |
| B     | READ 01 HIGH 閾値を **0.35** に緩和（`DECISION_READ_01_PACE_THRESHOLD` 改訂 + Vol.V 同期）                               | —      |
| C     | READ 01 を **0.30**、READ 02 SUPER_SLOW を **0.25** に緩和（ablation 後 Shadow 再評価必須）                              | —      |
| D     | READ 01/02 を **Gate 3 条件から除外**（race-meta は Brier 同様「参考のみ」）                                             | —      |

### 3.2 閾値感度（参考 — 未実行 ablation の予測）

| 閾値案       | READ 01 発火見込（w10 max HIGH≈0.32）          |
| ------------ | ---------------------------------------------- |
| 0.50（現行） | **0**                                          |
| 0.35         | **0**（max 0.32 未満）                         |
| 0.30         | **一部発火の可能性**（要 ablation スクリプト） |

### 3.3 推奨案 A の根拠

| 項目                  | 内容                                                                        |
| --------------------- | --------------------------------------------------------------------------- |
| 配線                  | 脚質列・race-meta 列・delta 関数は **実装・単体テスト PASS**                |
| 発火 0 の原因         | 閾値厳格さ + モデル conservative 性 — **実装欠陥ではない**                  |
| P9 Brier 合議との整合 | 案 A（5 値・閾値維持、参考値許容）と同型                                    |
| 評価移行              | P5 Stage 2 Shadow で **Decision スコア全体**への寄与を評価（Gate 4 §3.4.1） |
| 案 B/C                | 0.35 では依然 0 の見込み — **ablation なしの改訂は効果不明**                |
| 案 D                  | Gate 3 から READ を外すと Plan §5.9 Phase 2 の意味が薄れる                  |

### 3.4 合議用チェックリスト（案 A 可決時）

| #   | 条件                                 | 状態      |
| --- | ------------------------------------ | --------- |
| 1   | 脚質列週次 export                    | ✅        |
| 2   | READ Shadow replay（w10–w13）        | ✅        |
| 3   | 発火 0 の原因分析（HIGH max < 0.50） | ✅        |
| 4   | 閾値維持 + 寄与評価 Gate 4 移管      | 📋 本合議 |
| 5   | P5 Stage 2 Shadow 時 delta 合成配線  | 📋 可決後 |
| 6   | Gate 3 正式判定は層 A forward 待ち   | ⏳        |

---

## 4. 条件・フォローアップ（案 A 可決時）

1. **`DECISION_READ_*` 定数は変更しない**（本合議時点）
2. **Gate 3 部分合議**では「READ 配線確認済み・発火数ハードゲート外」と evidence に明記
3. **Gate 4 前**: P5 Stage 2 Shadow で READ delta 合成後の `false_negative_rate` / ROI を評価
4. **任意 ablation**（合議後・別 PR）: `evaluate_p9_read_shadow.py --pace-threshold 0.30` 等 — 結果は次クォーター合議材料
5. 閾値改訂（案 B/C）を採る場合は **Vol.V / Plan §5.9.3 / webui-guide** を同一 PR セットで改訂

---

## 5. 反映先

| 決議         | 更新先                                                             |
| ------------ | ------------------------------------------------------------------ |
| G3-P9-2 可決 | checklist §3.3.1 P9 READ 行、§4.17d、runbook §9                    |
| 議事録       | `doctrine_integration_gate3_p9_read_council_minutes_<yyyymmdd>.md` |
| 実装         | 案 A 時は **変更なし**；案 B/C 時は `decision_race_meta_wiring.py` |
| Gate 4       | §3.4.1「P9 READ 01/02 寄与」評価基準を議事録に事前合意             |

---

## 6. 参加者・配布物

### 参加者

| 役割         | 確認事項                                      |
| ------------ | --------------------------------------------- |
| 運用責任者   | Gate 4 まで READ 発火 0 の運用上の許容        |
| モデル責任者 | HIGH prob 分布、閾値 ablation の要否          |
| 思想責任者   | DECISION READ 01/02 の Tenet 整合、緩和の是非 |

### 事前配布資料

| #   | 資料                                                                              |
| --- | --------------------------------------------------------------------------------- |
| 1   | [READ Shadow 20260527b](./doctrine_integration_P9_read_shadow_20260527b.md)       |
| 2   | [P9 Phase 2](./doctrine_integration_P9_phase2_20260527.md)                        |
| 3   | [P9 Brier 部分合議](./doctrine_integration_gate3_p9_council_minutes_20260527.md)  |
| 4   | JSON: `artifacts/decision_shadow/p9_read_20260527b/p9_read_shadow_20260527b.json` |
| 5   | 実装: `src/vanguard/analysis/decision_race_meta_wiring.py`                        |

---

## 7. 合議後アクション（推奨案 A 可決時）

- [ ] checklist §3.3.1 に「READ 閾値維持・発火数 waiver」追記
- [ ] P5 Stage 2 Shadow 計画に READ delta 合成を明記
- [ ] （任意）閾値 ablation スクリプト拡張 + evidence
- [ ] Gate 3 正式 — 層 A forward 到達後
