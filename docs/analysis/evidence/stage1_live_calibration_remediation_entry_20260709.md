# Stage1 ライブ校正是正 — 起票 — 2026-07-09

**Lane ID**: **CAL-LIVE-1**  
**関連 AUD**: **AUD-26**（戦術 v3 観察 · NO_BET 率未集計）· **deploy shadow pilot**（`stage1_deploy_remediation_lane_closure_20260615.md`）  
**本番 TOML 自動反映**: **禁止**（合議可決後の手動のみ）  
**採用ゲート**: 閾値緩和・昇格は [`adoption-gate.mdc`](../../../.cursor/rules/adoption-gate.mdc) に従う

## 要点

- **問題**: 2026-07-04 · 2026-07-05 の自動予測で **36/36 レースが見送り**（`NO_BET`）。ML 推論は全レース成功。採用券 0 点。
- **主因（仮説）**: 単勝確率の **平坦化**（1位2位 `pred_proba` 差 ≈ 0）と、執行ゲート **`min_confidence_gap ≈ 0.10`** の組み合わせ。
- **本起票**: **校正レイヤ改善**と **ゲート感度**を分離して検証し、本番配線可否を evidence で決める。
- **非スコープ**: Phase Q 執行スタック再校正（AUD-27 **クローズ**）の再開 · 本番週次 TOML 自動差替。

---

## 1. 観測事実（ライブ · 2026-07-04 / 07-05）

| 項目             | 値                                                  |
| ---------------- | --------------------------------------------------- |
| レース数 / 日    | 36                                                  |
| 見送り率         | **100%**（36/36 `NO_BET`）                          |
| 予測ソース       | `source=auto`（標準戦術 · `standard_only`）         |
| ML 推論          | 全レース **推論OK**                                 |
| 週次ガードレール | `live_weekly_guardrail_enabled=false`（本番未適用） |

### 1.1 見送り理由内訳（2026-07-05 代表）

| 理由コード           | 件数目安 | 意味                         |
| -------------------- | -------: | ---------------------------- |
| `MIN_CONFIDENCE_GAP` |      ~24 | 1位2位勝率差 < 閾値（≈0.10） |
| `EV_BELOW_THRESHOLD` |       ~8 | レース最大期待値 < 閾値      |
| `RACE_TYPE_SKIP`     |       ~6 | 2歳新馬戦（仕様除外）        |

### 1.2 典型ゲート失敗

- `gap 0.000 / 閾値 0.100`（`min_confidence_gap`）
- 参考候補・◎印は存在するが **採用券 0**

### 1.3 デバッグレポート正本

- `vanguard-debug-day-20260704-20260709T015819.md`
- `vanguard-debug-day-20260705-20260709T015722.md`

---

## 2. 校正アーキテクチャ（現状）

| 経路        | 手法                                                       | 本番 API に効くか                |
| ----------- | ---------------------------------------------------------- | -------------------------------- |
| WF 学習時   | Platt / Isotonic → `stage1_calibrator.joblib`              | **Yes**（`inference_engine`）    |
| Deploy 研究 | `band_foldwise_platt`（v2d 昇格）· pre-2026 Isotonic（v3） | **No**（監査・OOF のみ）         |
| I3b c8      | race-wise + 人気帯 LOO                                     | **No**（研究正本）               |
| 券種別      | Isotonic + オッズビン                                      | **Yes**（`bet_type_calibrator`） |

**ギャップ**: 研究で ECE 改善した校正（v2d `band_foldwise_platt` 等）は **live 推論に未配線**。

参照 evidence:

- [`phase_t_t5_v2c_calibration_20260605.md`](./phase_t_t5_v2c_calibration_20260605.md)
- [`phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.md`](./phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.md)
- [`layer1_t6_i3b_calibration_20260603.md`](./layer1_t6_i3b_calibration_20260603.md)
- [`stage1_deploy_remediation_lane_closure_20260615.md`](./stage1_deploy_remediation_lane_closure_20260615.md) §3（枠別 isotonic は後回し固定）

---

## 3. 仮説と分離検証

| #   | 仮説                                   | 検証方法                                         | 合格の目安                           |
| --- | -------------------------------------- | ------------------------------------------------ | ------------------------------------ |
| H1  | WF Isotonic が live で平坦化を助長     | 生スコア vs 校正後の gap 分布比較                | 校正後 gap 中央値が改善              |
| H2  | `min_confidence_gap=0.10` が主因       | 閾値感度（0.10 / 0.07 / 0.05）再シミュレーション | 参加率と ROI のトレードオフ表        |
| H3  | v2d `band_foldwise_platt` が H1 を解消 | OOF + 07/04–05 窓で v2c/v2d/I3b 比較             | ECE 改善かつ gap P50 上昇            |
| H4  | 校正のみでは不十分                     | H3 適用後も gap < 0.10 が過半数                  | モデル再学習レーンへエスカレーション |

**禁止**: H2 だけで本番閾値を下げる（ゲート緩和 ≠ 校正）。

---

## 4. ワークパッケージ

| WP       | 内容                                           | コマンド / 成果物                                                          | 依存        |
| -------- | ---------------------------------------------- | -------------------------------------------------------------------------- | ----------- |
| **WP-0** | 起票 · 観測固定                                | 本文書                                                                     | —           |
| **WP-1** | Deploy 校正ドリフト診断                        | `uv run task analysis:stage1-deploy-calibration-diagnostics`               | WP-0        |
| **WP-2** | v2d ablation 再確認 · gap/ECE 表               | `uv run task analysis:run-phase-t-t5-v2d-calibration-drift-guard-ablation` | WP-0        |
| **WP-3** | 07/04–05 × 校正方式 × 閾値の再シミュレーション | 新規スクリプト or dev investigation 拡張 · JSON 正本                       | WP-1 · WP-2 |
| **WP-4** | live 配線設計（`inference_engine`）            | 設計節 + 単体テスト案                                                      | WP-3 完了   |
| **WP-5** | 合議 · shadow pilot 反映判断                   | council minutes · manifest 追記                                            | WP-3 完了   |

### WP-3 出力列（必須）

| 列                             | 説明                                                               |
| ------------------------------ | ------------------------------------------------------------------ |
| `race_date`                    | 2026-07-04 · 2026-07-05                                            |
| `calibration_variant`          | `wf_isotonic` · `band_foldwise_platt` · `c8_race_wise_pop` · `raw` |
| `gap_p50` / `gap_p90`          | レース内 1位2位差の分布                                            |
| `min_confidence_gap_fire_rate` | 見送り率（当該理由のみ）                                           |
| `adopted_ticket_rate`          | 採用券が出るレース割合                                             |
| `ece_proxy`                    | 可能なら確定結果との ECE                                           |

---

## 5. Done 条件

| 段階          | 条件                                                          |
| ------------- | ------------------------------------------------------------- |
| **分析 Done** | WP-1〜3 完了 · H1–H4 判定表あり                               |
| **設計 Done** | WP-4 案 · ロールバック手順（`operations-guide.md` §5.1.3）    |
| **反映 Go**   | 三者合議可決 · shadow pilot 1 週観察 · **本番 TOML 手動のみ** |
| **クローズ**  | AUD-26 NO_BET 率に本件結果を追記 · backlog 更新               |

---

## 6. リスクと禁止事項

| 項目                             | 扱い                                 |
| -------------------------------- | ------------------------------------ |
| 本番 TOML 自動反映               | **禁止**                             |
| 閾値のみ緩和して「校正した」扱い | **禁止**                             |
| Phase Q 再校正レーン再開         | **禁止**（AUD-27 クローズ）          |
| 長時間 `analysis:*` バッチ       | 運用者明示指示後（`ops-safety.mdc`） |
| v2c top2 overlap 49.6%           | 校正で順位が動く · ROI 再監査必須    |

---

## 7. 次アクション

1. **NAS 本番** — `docker compose restart api`（`.env` 反映後）
2. **1 週後** — round 2 観測 · 再合議（eval_lomo 本番採用の可否）
3. **AUD-26** 週次メモへ NO_BET 内訳リンク（済）

---

## 8. WP-1 結果 — Deploy 校正ドリフト診断（2026-07-09 実施）

**コマンド**: `uv run task analysis:stage1-deploy-calibration-diagnostics`  
**JSON 正本**: `artifacts/monitoring/stage1_deploy_calibration_diagnostics/stage1_deploy_l4_period_diagnostics.json`  
**サマリー**: `artifacts/monitoring/stage1_deploy_calibration_diagnostics/review_summary.md`

### 8.1 入力・窓

| 項目               | 値                                                                         |
| ------------------ | -------------------------------------------------------------------------- |
| 入力 CSV           | `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv` |
| 比較期間           | 2025-01-01 〜 **2026-06-07**                                               |
| 行数 / レース数    | 68,826 行 · 4,961 レース                                                   |
| 校正方式（診断内） | fold-wise LOO Isotonic（v2）                                               |

**注意**: ライブ観測日 **2026-07-04 / 07-05** は本診断窓の**外**。WP-3 で別途カバーする。

### 8.2 校正の効果（deploy 生 vs 校正後 · 全期間）

| スコア列                       |  ECE [pt] | win AUC |
| ------------------------------ | --------: | ------: |
| `pred_proba_deploy`（生）      | **0.866** |   0.751 |
| `pred_proba_deploy_calibrated` | **0.056** |   0.749 |

生スコアは予測と実績が大きくズレる。Isotonic 適用で ECE は約 **15 倍改善**。

### 8.3 年別 ECE（校正後 · baseline v2）

| 年                  |  ECE [pt] | 生スコア ECE [pt] |
| ------------------- | --------: | ----------------: |
| 2025 通年           |     0.162 |             0.976 |
| 2026 YTD（〜06-07） | **0.253** |             0.764 |

2026 の校正後 ECE は 2025 より **+0.09 pt** 悪化。公式フラグ `period_drift_detected` は **false**（閾値未達）だが、傾向として 2026 で校正品質は落ちている。

### 8.4 高確率ビン・EV 帯（参考）

| 指標                          |                  2025 |                  2026 YTD |
| ----------------------------- | --------------------: | ------------------------: |
| 高確率 bin gap [pt]           | +0.13（過大予測寄り） | **−0.46**（過小予測寄り） |
| EV 1.25+ フラット買い回収率 % |                  66.5 |                      70.3 |

いずれも回収率 100% 未満。校正改善だけでは執行 ROI は担保されない。

### 8.5 再学習窓カウンターファクト

| 評価年   | 最良シナリオ                   |             ECE [pt] |
| -------- | ------------------------------ | -------------------: |
| 2025     | `train_2025_only`              | ≈0（in-sample 最適） |
| 2026 YTD | `baseline_foldwise_v2`（現行） |                0.253 |

推奨次ステップ（診断正本）: **pre-2026 学習窓での再 fit + L4 再監査**。

### 8.6 仮説への示唆（H1〜H4）

| 仮説                          | WP-1 後の判定                                                                 |
| ----------------------------- | ----------------------------------------------------------------------------- |
| H1（WF Isotonic が平坦化）    | **保留** — 本診断は deploy 経路。live の gap 分布は WP-3 で確認               |
| H2（閾値 0.10 が主因）        | **支持しうる** — 校正後も EV 1.25+ 回収率は低い。ゲートと校正は分離検証が必要 |
| H3（v2d band_foldwise_platt） | **WP-2 で部分判定** — ECE 最良だが gap 悪化（§9.4）                           |
| H4（校正のみでは不十分）      | **支持** — deploy 校正で ECE は改善するが ROI は 100% 未満のまま              |

### 8.7 結論（WP-1）

1. deploy 生スコアは **校正なしでは使えない** 水準（ECE 0.86 pt）。
2. 現行 Isotonic は全期間では有効だが、**2026 YTD は 2025 より ECE 悪化**（0.25 pt 台）。
3. 本番 API は deploy 校正器を**未使用** — live の平坦化（gap≈0）は WP-3 で live スコアを直接見る必要がある。
4. **WP-3** が次の必須ステップ（WP-2 完了）。

---

## 9. WP-2 結果 — v2d 校正 ablation · gap/ECE（2026-07-09 実施）

**公式コマンド**: `uv run task analysis:run-phase-t-t5-v2d-calibration-drift-guard-ablation`  
**公式再実行結果**: **PREFLIGHT_NG** — `t5_ft_pure_ext_a_positive_residual_v2d_show_top3/oof_predictions_full.csv` 欠損  
**補完 JSON**: `artifacts/monitoring/cal_live_1_wp2_gap_ece_20260709.json`  
**アーカイブ正本（show_top3 · 2026-06-09）**: `artifacts/monitoring/phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.json`（git から復元済み）

### 9.1 公式 ablation（アーカイブ · show_top3 モデル）

| 方式                         |        ECE | 判定                               |
| ---------------------------- | ---------: | ---------------------------------- |
| `foldwise_platt`（v2c 基準） |     0.0140 | baseline                           |
| `eval_lomo_platt`            |     0.0136 | ECE 改善                           |
| **`band_foldwise_platt`**    | **0.0006** | **昇格**（`drift_guard_promoted`） |

### 9.2 本番 v2c snapshot OOF 補完分析（gap × 閾値 0.10）

入力: `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv`  
窓: eval 結合（4,198 レース）· 2026 YTD（〜06-07 · 1,506 レース）

| 方式                         |  ECE [pt] |   gap P50 | gap P90 | 見送り率（gap<0.10） |
| ---------------------------- | --------: | --------: | ------: | -------------------: |
| **raw** `pred_proba`         |     0.055 |     0.109 |   0.339 |            **46.7%** |
| v2c foldwise Platt（成果物） |     0.015 |     0.153 |   0.549 |            **38.5%** |
| foldwise_platt（再計算）     |     0.015 |     0.152 |   0.548 |                38.6% |
| eval_lomo_platt              |     0.014 | **0.157** |   0.561 |            **37.6%** |
| band_foldwise_platt          | **0.001** |     0.089 |   0.343 |            **53.5%** |

2026 YTD でも同傾向: `band_foldwise_platt` は ECE 最良（0.005 pt）だが見送り率 **56.6%** と最悪。

### 9.3 解釈

1. **ECE と gap はトレードオフ** — `band_foldwise_platt` は確率の正確さは上げるが、1位2位の差を縮めやすい。
2. **本番 v2c Platt は gap を改善** — 見送り率 46.7% → 38.5%。ライブで gap≈0 が多いのは **OOF と live 経路の差**（WP-1: deploy 校正未配線）の可能性が高い。
3. **H3 は本番 OOF 上で部分却下** — `band_foldwise_platt` をそのまま live に載せても見送り増の恐れ。
4. **次の候補** — `eval_lomo_platt`（gap P50 最大 · 見送り率最低）を WP-3 で live 窓と突合。

### 9.4 仮説更新（WP-2 後）

| 仮説 | 判定                                                         |
| ---- | ------------------------------------------------------------ |
| H1   | **WP-3 で支持** — live gap P50≈0.035 · gap=0 が 15%（§10.2） |
| H2   | **支持** — OOF でも閾値 0.10 下回りが 38〜57%                |
| H3   | **部分却下**（本番 OOF）· show_top3 では ECE 昇格のみ確認    |
| H4   | **支持** — 校正方式によって gap が悪化しうる                 |

### 9.5 結論（WP-2）

1. v2d 公式 ablation は **入力 OOF 欠損で再実行不可**（アーカイブ結果を正本として使用）。
2. 本番 v2c OOF では **foldwise / eval_lomo Platt が gap 改善方向**、`band_foldwise_platt` は逆。
3. **WP-3** で 07/04–05 の live スコアを直接比較する（OOF だけでは live 全見送りを説明しきれない）。

---

## 10. WP-3 結果 — ライブ再シミュレーション（2026-07-09 実施）

**コマンド**: `uv run task analysis:cal-live-1-wp3-live-resimulation`  
**JSON 正本**: `artifacts/monitoring/cal_live_1_wp3_live_resimulation_20260709.json`  
**方法**: 2026-07-04 · 07-05 の全 **72 レース**を dry-run 再予測（標準戦術 · 現行 TOML · `VANGUARD_MODELS_DIR=artifacts/models`）

### 10.1 採用判定サマリー

| 指標       | 値                                     |
| ---------- | -------------------------------------- |
| レース数   | 72（各日 36）                          |
| **BET**    | **1**（1.4%）— `202607050310` 白河特別 |
| **NO_BET** | 71（98.6%）                            |

**見送り理由内訳**

| 理由                       | 件数 |
| -------------------------- | ---: |
| `MIN_CONFIDENCE_GAP`       |   50 |
| `EV_BELOW_THRESHOLD`       |   13 |
| `RACE_TYPE_SKIP`（新馬戦） |    8 |

> **注記**: 保存済み auto スナップショットは 36/36 見送りだったが、**本再シミュ（現時点 dry-run）では 1 レース BET**。オッズ時点・再推論タイミングの差であり、発走前 auto との完全一致ではない。

### 10.2 gap 分布（ライブ · 閾値 0.10）

| スコア系列                  | gap P50 | gap P90 |  gap=0 率 | 見送り率（gap<0.10） |
| --------------------------- | ------: | ------: | --------: | -------------------: |
| 生スコア（正規化）          |   0.025 |   0.066 |        0% |            **93.1%** |
| 校正後（isotonic）          |   0.035 |   0.082 | **15.3%** |            **93.1%** |
| entry_metrics（ゲート実測） |   0.038 |   0.154 | **15.3%** |            **83.3%** |

**解釈**

1. **Isotonic 校正は gap をわずかに広げる**（P50: 0.025→0.035）が、閾値 0.10 に対しては不足。
2. **15% のレースで gap=0** — OOF（WP-2）では 0% だった。**live 固有の平坦化**（H1 支持）。
3. 校正方式を変えても、**閾値 0.10 下のレースは依然 83〜93%**。

### 10.3 閾値感度（校正後 · 72 レース）

| 閾値             | gap 通過率 | 通過レース数 |
| ---------------- | ---------: | -----------: |
| **0.10**（本番） |       6.9% |            5 |
| **0.07**         |      16.7% |           12 |
| **0.05**         |      29.2% |           21 |

entry_metrics 系列では 0.10 で **16.7%**（12 レース）が gap 通過。

### 10.4 閾値だけ下げた場合の限界

- `gap_only_blocker_count` = **0** — gap だけが唯一のブロッカーになるレースはない。
- 多くは **`min_race_ev` と複合**で落ちる。
- したがって **閾値緩和だけでは採用率は大きく上がらない**（H2 支持 · H4 支持）。

### 10.5 仮説最終判定（WP-1〜3 統合）

| 仮説                         | 判定                                |
| ---------------------------- | ----------------------------------- |
| H1（live 平坦化）            | **支持** — gap=0 が 15% · P50≈0.035 |
| H2（閾値 0.10 が主因の一つ） | **支持** — ただし EV ゲートと複合   |
| H3（band_foldwise_platt）    | **却下**（本番 OOF · WP-2）         |
| H4（校正だけでは不十分）     | **支持** — 閾値+EV の両方が必要     |

### 10.6 結論（WP-3）と推奨

1. 全見送りは **単一原因ではない** — 平坦化 + 厳しい gap/EV 閾値 + 新馬戦除外。
2. **校正改善だけ**では不十分。`eval_lomo_platt` 等で gap を広げても、**EV ゲートが残る**。
3. **WP-4 完了** — live 配線設計 (§11)。次は **WP-5** 合議 · shadow pilot。
4. コード追加: `predict_race_score_layers`（`inference_engine.py`）— 生/校正スコア監査用。

---

## 11. WP-4 結果 — live 配線設計（2026-07-09 実施）

**成果**: 設計節 + コード配線 + 単体テスト **PASS**（本番既定は変更なし）

### 11.1 設計方針

| 項目        | 内容                                                      |
| ----------- | --------------------------------------------------------- |
| 本番既定    | `wf_default` — 既存 `stage1_calibrator.joblib` (Isotonic) |
| 候補レイヤ  | `eval_lomo_platt` — 月別 Platt + default fallback         |
| shadow 観測 | `shadow_dual` — 本番出力は WF のまま、候補を並行記録      |
| 切替        | 環境変数 `VANGUARD_STAGE1_CALIBRATION_LAYER`              |
| 本番 TOML   | **自動反映禁止**（WP-5 合議後に手動のみ）                 |

### 11.2 成果物・コード

| 種別             | パス                                                                            |
| ---------------- | ------------------------------------------------------------------------------- |
| レイヤ実装       | `src/vanguard/services/stage1_calibration_layer.py`                             |
| 推論配線         | `src/vanguard/services/inference_engine.py`                                     |
| materialize      | `uv run task analysis:cal-live-1-wp4-materialize-eval-lomo-platt`               |
| eval_lomo 成果物 | `artifacts/models/stage1_calibrator_eval_lomo_platt.joblib`                     |
| 監査 JSON        | `artifacts/monitoring/cal_live_1_wp4_eval_lomo_platt_materialize_20260709.json` |

**materialize サマリー**: OOF 136,962 行 · eval 57,186 行 · **月別 Platt 16 モデル** (2023-07〜2025-02)

### 11.3 レイヤ切替手順（shadow pilot 用）

1. `artifacts/models/` に `stage1_calibrator_eval_lomo_platt.joblib` を配置（materialize 済み）
2. API `.env` に `VANGUARD_STAGE1_CALIBRATION_LAYER=shadow_dual` を設定（観測のみ）
3. `docker compose restart api` または `inference_engine.invalidate_cache()`
4. `predict_race_score_layers` で `alternate_calibrated_proba_by_horse` を監査
5. 本番採用時のみ `eval_lomo_platt` に切替（**合議可決後**）

### 11.4 ロールバック（`operations-guide.md` §5.1.3 準拠）

| 手順           | 操作                                                                      |
| -------------- | ------------------------------------------------------------------------- |
| 即時復帰       | `VANGUARD_STAGE1_CALIBRATION_LAYER=wf_default` または env 削除            |
| キャッシュ破棄 | `docker compose restart api`                                              |
| 成果物         | `stage1_calibrator_eval_lomo_platt.joblib` を削除しても WF 単独で稼働可能 |

### 11.5 制約と次ステップ

1. **WP-3 結論は維持** — 校正改善だけでは gap/EV ゲートは残る。レイヤ切替は shadow 観測が先。
2. **2026-07 ライブ**は eval 月モデルが無いため `eval_lomo_platt:default` にフォールバックする。
3. **WP-5** — 合議 · 1 週 shadow pilot · 閾値+EV セット再最適化の可否判断。

---

## 13. WP-5 結果 — 合議 · shadow pilot（2026-07-09 実施）

**合議議事録**: [`stage1_live_calibration_council_minutes_20260709.md`](./stage1_live_calibration_council_minutes_20260709.md)  
**採用提案**: [`stage1_live_calibration_adoption_proposal_20260709.md`](./stage1_live_calibration_adoption_proposal_20260709.md)  
**shadow JSON**: `artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260709.json`  
**manifest**: `artifacts/monitoring/cal_live_1/cal_live_1_shadow_pilot_manifest.json`

### 13.1 合議判定

| 票番         | 決定                       | 状態     |
| ------------ | -------------------------- | -------- |
| Q-CAL-LIVE-1 | `shadow_dual` 1 週 pilot   | **可決** |
| Q-CAL-LIVE-2 | `eval_lomo_platt` 本番採用 | **保留** |
| Q-CAL-LIVE-3 | 閾値のみ緩和               | **却下** |
| Q-CAL-LIVE-4 | `band_foldwise_platt`      | **却下** |
| Q-CAL-LIVE-5 | manifest 正本化            | **可決** |

### 13.2 round 1 shadow 観測（72 レース · `shadow_dual`）

| 指標             | WF 既定 | eval_lomo (shadow) |    差分 |
| ---------------- | ------: | -----------------: | ------: |
| gap P50          |   0.035 |          **0.065** |  +0.030 |
| gap=0 率         |   15.3% |             **0%** | −15.3pp |
| 閾値 0.10 通過率 |    6.9% |          **33.3%** | +26.4pp |
| 閾値 0.07 通過率 |   16.7% |          **45.8%** | +29.1pp |

- **67/72 レース** (93%) で eval_lomo の gap が WF より改善。
- gap 通過率は大きく改善するが、**EV ゲートは別途残る** — 採用券の大幅増は見込みにくい (WP-3 整合)。

### 13.3 推奨アクション

| 項目                 | 判定                                              |
| -------------------- | ------------------------------------------------- |
| `recommended_action` | **CONTINUE_SHADOW_OBSERVATION**                   |
| 本番 TOML 自動反映   | **禁止**                                          |
| 次ステップ           | NAS 本番で API 再起動 → 1 週観測 → round 2 再合議 |

### 13.4 本番 shadow_dual 有効化（2026-07-09）

| 順  | 作業                                                                     | 状態                           |
| --- | ------------------------------------------------------------------------ | ------------------------------ |
| 1   | `stage1_calibrator_eval_lomo_platt.joblib` を `artifacts/models/` に配置 | dev ホスト済                   |
| 2   | `.env` に `VANGUARD_STAGE1_CALIBRATION_LAYER=shadow_dual`                | dev ホスト済                   |
| 3   | `uv run task app:verify-cal-live-1-shadow-dual -- --require-shadow-dual` | PASS                           |
| 4   | `docker compose restart api`                                             | **NAS 本番で実施**             |
| 5   | 運用手順正本                                                             | `operations-guide.md` §5.1.3.1 |

### 13.5 レーン状態

- **分析 Done** · **設計 Done** · **反映 Go** は **未達**（1 週 shadow 観測待ち）
- **CAL-LIVE-1** は **shadow_observation_open** — クローズは round 2 合議後

---

## 14. 実施ログ

| 日付       | 実施者 | 内容                                 | 結果                      |
| ---------- | ------ | ------------------------------------ | ------------------------- |
| 2026-07-09 | —      | CAL-LIVE-1 起票                      | §1–7                      |
| 2026-07-09 | —      | **WP-1** deploy 校正ドリフト         | §8 PASS                   |
| 2026-07-09 | —      | **WP-2** v2d ablation + gap/ECE 補完 | §9 PASS（公式は PARTIAL） |
| 2026-07-09 | —      | **WP-3** ライブ再シミュ（72 レース） | §10 PASS                  |
| 2026-07-09 | —      | **WP-4** live 配線設計 + materialize | §11 PASS                  |
| 2026-07-09 | —      | **WP-5** 合議 + shadow round 1       | §13 PASS                  |
| 2026-07-09 | —      | shadow_dual 本番投入準備（dev .env） | §13.4                     |
