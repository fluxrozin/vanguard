# DL-C1 Gate 合議パック — 週次 BT の Stage1 正本を deploy へ

## 要点

- **論点**: 週次バックテスト（`mvp_weekly`）は OOF 列 `pred_proba` のみを使う。**画面の Stage1 とは構造が違う**。
- **提案**: deploy 列 `pred_proba_deploy` を **週次シミュレーション入力** に昇格する（Meta 学習は OOF 維持）。
- **前提**: PR-DLC-3 スパイク PASS（deploy vs realtime L1 **0.016** · 本命 **98%**）。

| 項目         | 値                                                                                                                     |
| ------------ | ---------------------------------------------------------------------------------------------------------------------- |
| generated_at | 2026-06-13                                                                                                             |
| status       | **`approved`** — 即時切替可決（shadow 省略）                                                                           |
| 親起票       | [`pipeline_stage1_deploy_rescore_entry_20260613.md`](./pipeline_stage1_deploy_rescore_entry_20260613.md)               |
| 議事録       | [`pipeline_stage1_deploy_gate_council_minutes_20260613.md`](./pipeline_stage1_deploy_gate_council_minutes_20260613.md) |

---

## 1. 背景（チャット起票）

| 経路              | Stage1 入力         | 週次 BT に近いか                           |
| ----------------- | ------------------- | ------------------------------------------ |
| PRO 画面（主）    | `predict_race`      | **近い**（同一推論エンジン）               |
| 週次 `mvp_weekly` | OOF `pred_proba`    | **遠い**（walk-forward · 版ずれ L1≈0.6）   |
| DL-C1 deploy 列   | `pred_proba_deploy` | **画面 Stage1 に近い**（スパイク L1≈0.02） |

DL-C1 Phase 0 凍結 **Q-C3** は「Gate 入力 OOF 維持」だった。インフラ完走後、**週次正本の切替** を合議し **即時可決** した（shadow 不要 · ユーザー指示）。

---

## 2. 変更しないもの（合議でも維持）

| 項目                          | 理由                                            |
| ----------------------------- | ----------------------------------------------- |
| Meta R3 walk-forward **学習** | fold 整合 · `pred_proba`（OOF）正本             |
| τ vs t6 二系統                | 合議済み · EV/BET 完全一致は非目標              |
| Meta live を週次 CSV に配線   | 本起票スコープ外                                |
| `progress.json` 過去行の改変  | 監査連続性 — cutover 日以降のみ deploy 系ラベル |

**注意**: deploy 正本化後も **「画面 BT 完全一致」にはならない**（Meta live · τ 差は残る）。改善対象は **Stage1 層** に限定する。

---

## 3. 影響見込み

| 領域                     | OOF → deploy 切替後                                                                          |
| ------------------------ | -------------------------------------------------------------------------------------------- |
| `mvp_weekly/<week>.json` | **n_bets · ROI · no_bet 内訳が変わりうる**                                                   |
| `progress.json`          | cutover 以降の週のみ deploy 系。過去週との直接比較に注意                                     |
| 採用ゲート閾値           | 再較正は **不要**（スパイク PASS 根拠 · shadow 省略）                                        |
| P0 手順                  | R4 内 deploy 再スコア **必須** + Step 6.5 乖離監査（deploy 欠損 race は OOF フォールバック） |

---

## 4. 投票結果（確定）

### Q-G1 — 週次シミュレーションの Stage1 正本

**A 可決** — deploy 優先 + OOF フォールバック（Q-C2 継承）を **週次 sim 正本** とする。

### Q-G2 — Meta 学習入力

**A 可決** — **`pred_proba`（OOF）維持** — 変更なし。

### Q-G3 — 切替手順

**B 可決** — **即時切替**（スパイク PASS のみ根拠 · shadow 1 週は **省略**）。

### Q-G4 — 環境変数

**A 可決** — 週次専用 `VANGUARD_WEEKLY_USE_DEPLOY_PROBA`（既定 **1** · `0` で OOF に戻す）。

API パイプライン候補（`VANGUARD_PIPELINE_USE_DEPLOY_PROBA`）と週次 sim のロールバックを **分離** する。

### Q-G5 — Q-C3 の扱い

**A 可決** — Q-C3 を **即時 supersede** — Q-G1=A · Q-G3=B。

---

## 5. 実装スコープ（PR-DLC-5） ✅ 2026-06-13 完走

| #   | 変更先                                                    | 内容                                                     |
| --- | --------------------------------------------------------- | -------------------------------------------------------- |
| 5.1 | `filter_predictions_by_week.py`                           | effective Stage1 列（deploy 優先）を `pred_proba` に反映 |
| 5.2 | `prediction_service._pipeline_win_probabilities_by_horse` | 週次フラグ連動（live gate 用 pred）                      |
| 5.3 | `pipeline_deploy_rescore.py`                              | 共有ヘルパ · `VANGUARD_WEEKLY_USE_DEPLOY_PROBA`          |
| 5.4 | spec · operations-guide §5.0 · `.env.example`             | 文書                                                     |
| 5.5 | unit                                                      | weekly deploy 適用テスト                                 |

**実行しない**: Meta runner 入力列変更 · τ/t6 統合 · shadow variant · `progress.json` 過去改変。

---

## 6. 参照証跡

- deploy スパイク: [`pipeline_stage1_deploy_rescore_spike_100_20260613.md`](./pipeline_stage1_deploy_rescore_spike_100_20260613.md)
- ops 配線: [`pipeline_stage1_deploy_rescore_ops_wiring_20260613.md`](./pipeline_stage1_deploy_rescore_ops_wiring_20260613.md)
- 二系統正本: [`operations-guide.md`](../../guide/operations-guide.md) §5.0.0.4
