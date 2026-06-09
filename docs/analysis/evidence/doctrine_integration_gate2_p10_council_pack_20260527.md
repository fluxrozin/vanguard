# Doctrine Integration Gate 2 / P10 — 部分合議準備パック — 2026-05-27

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                                               |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **Gate 2 部分合議** — checklist §3.2.1 **#8 P10: 敗因 6 値の SHAP 方向が思想と整合**                                                                                               |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                                             |
| 正本   | Plan §5.10 / §5.8.3、checklist §3.2.1 #8、runbook §10.6                                                                                                                            |
| 本書   | **合議前配布用**。決議は [議事録](./doctrine_integration_gate2_p10_council_minutes_20260527.md) / [ballot](./doctrine_integration_gate2_p10_council_ballot_20260527.md) に記録する |

**スコープ外（本合議では判定しない）**

- Gate 2 **正式通過判定**（P3 事後 / P6 n_bets / P12 週次 / 層 A forward 等）— 週到達後
- P10 **DECISION READ 4 件**の本番配線（Plan §5.10.4）— 別 PR・Gate 3 連動
- Layer1 **ROI/DD 採否** — 各 ablation は `decision=FAIL`（研究スモーク想定内）

**既完了の関連作業**

- 骨格 Merge GO — [P10 merge_go](./doctrine_integration_P10_merge_go_20260525.md)
- 7 本 Layer1 ablation スモーク — [batch](./doctrine_integration_P10_prev_loss_ablation_batch_20260527.md)（ログ: `artifacts/backtest/p10_prev_loss_smoke_batch_20260527.log`）

---

## 2. 背景 — 何が「未達」か

### 2.1 Gate 2 #8 の期待（runbook §10.6）

- 例: `prev_loss_pace=1`（前走が展開不利 `PACE_UNFAVOR`）のとき、Layer1 勝率見込みは **低下** → SHAP 平均寄与は **マイナス** であること
- Plan §5.8.3: 意図と **逆方向** の SHAP はデータ汚染または思想の誤りのサイン → §9 ロールバック候補

### 2.2 実測（層 B スモーク・2026-05-27）

| 区分    | 列                          | 符号付き SHAP      | 解釈                               |
| ------- | --------------------------- | ------------------ | ---------------------------------- |
| one-hot | `prev_loss_pace`            | **+2.57e-05**      | 期待（マイナス）と不一致・寄与極小 |
| one-hot | `prev_loss_trouble` 他 5 列 | **+2e-04〜+6e-04** | すべてプラス                       |
| counts  | `loss_pace_count_3runs`     | **-0.0151**        | 累積展開不利↑ → 評価↓ と整合しうる |
| counts  | `loss_position_count_3runs` | **-0.0043**        | 同上                               |
| counts  | `loss_trouble_count_3runs`  | **+1.93e-04**      | わずかにプラス                     |

**補助事実**

| 項目                      | 値                                                                   |
| ------------------------- | -------------------------------------------------------------------- |
| 発火率（2024-01〜02）     | `pace` **2.85%**、`track_bias` **0.90%**、`normal` **42.55%**        |
| logloss（calibrated）     | counts run **0.2359** が one-hot 単列（0.2361–0.2364）より僅かに良い |
| `track_bias` vs `trouble` | SHAP abs/符号付きが **同一値** — 低密度列の識別弱・監査要確認        |

### 2.3 仮説（合議で採否しないが配布用）

1. **one-hot のスパース性** — 特に `pace` / `track_bias` で SHAP 符号が不安定
2. **`prev_loss_normal` 過多** — 「敗因ラベル付き」こと自体が Layer1 でプラス代理になりうる
3. **counts の方が思想に近い** — 直近 3 走の累積は連続量に近く、符号が解釈しやすい
4. **判定ロジック** — `loss_reason_taxonomy` の `pace_scenario` 代理（`HIGH`/`FAST` + 着順）が Vol.II 表とずれている可能性（再設計は案 E）

---

## 3. 決議事項 — G2-P10-1: Gate 2 #8（P10 SHAP 思想整合）の扱い

### 3.1 オプション一覧

| 案    | 内容                                                                                                                                                                     | 推奨     |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------- |
| A     | **不通過** — P10 の Layer1 導入を全体撤回（one-hot + counts）                                                                                                            | —        |
| **B** | **counts 3 列のみ Layer1 採用** — #8 は counts の符号（pace/position **マイナス**）で **部分充足**；one-hot 6 列は **Layer1 から除外**（Decision READ 用にコードは温存） | **✅**   |
| C     | **waiver** — 7 本 ablation・単体テスト完了を配線 PASS とみなし、符号検証は **次四半期**（P6 案 D と同型）                                                                | —        |
| D     | **実質ゼロ許容** — one-hot 6 列を Layer1 に残すが、符号付き SHAP の絶対値が 1e-3 未満かつ rank ≥ 20 の列は符号検査対象外                                                 | —        |
| E     | **再設計延期** — `loss_reason_taxonomy` + 前走特徴量の見直し PR 後、1 列ずつ再 ablation；Gate 2 #8 は **保留**                                                           | フォロー |
| B+E   | 案 B を即可決し、案 E を **6 ヶ月以内** のフォローアップとして必須化                                                                                                     | 代替     |

### 3.2 推奨案 B の根拠

| 項目       | 内容                                                                                               |
| ---------- | -------------------------------------------------------------------------------------------------- |
| 層 B 証跡  | 7 本スモーク完走・`importance_audit` 有効・禁止列 JSON 整合済み                                    |
| 思想整合   | Vol.II §05 の「累積敗因」は counts で符号が読める；one-hot は **解釈方向がモデル内で反転**している |
| 層分離     | Plan §5.10.4 の 4 DECISION READ は **Decision 層** — one-hot を Layer1 に載せなくても思想は残せる  |
| リスク緩和 | 母艦 TOML は `include_prev_loss_*` one-hot を **既定 false**・counts のみ true に変更（別 PR）     |
| 本番規律   | Gate 2 **正式**は依然 **層 A forward 待ち**；本合議は **#8 の 1 行のみ** 部分判定                  |

### 3.3 案 B 可決時の必須フォローアップ（実装 PR）

| #   | 作業                                                                                                   | 所有者目安 |
| --- | ------------------------------------------------------------------------------------------------------ | ---------- |
| 1   | 参照 TOML / 母艦 `layer1_pure` 既定: one-hot 6 列 off、`include_prev_loss_counts=true`                 | モデル     |
| 2   | `get_feature_columns` デフォルトと runbook §10.3 の「Layer1 採用列」記述を B に合わせる                | モデル     |
| 3   | checklist §3.2.1 #8 行を「counts SHAP 充足・one-hot Layer1 除外」に更新                                | 思想       |
| 4   | `loss_trouble_count_3runs` 符号プラス — 再 ablation または DECISION のみに寄せるか **Gate 3 で再判定** | モデル     |
| 5   | DECISION READ 4 件 — 別 evidence / Gate 3（本合議スコープ外）                                          | モデル     |

### 3.4 合議用チェックリスト（案 B 可決時）

| #   | 条件                                     | 状態                               |
| --- | ---------------------------------------- | ---------------------------------- |
| 1   | `loss_reason_taxonomy` + 単体テスト PASS | ✅                                 |
| 2   | 7 本 Layer1 ablation 完走                | ✅                                 |
| 3   | one-hot 6 値 SHAP 符号が思想と一致       | ❌ → **Layer1 除外で waiver 不要** |
| 4   | counts 3 値のうち 2 値がマイナス SHAP    | ✅（pace/position）                |
| 5   | `loss_trouble_count_3runs` 符号          | ⚠️ プラス — フォロー #4            |
| 6   | Gate 2 正式判定                          | ⏳ 層 A forward 待ち               |
| 7   | 本番 prod Layer1 反映                    | ❌ Gate 2 正式後                   |

---

## 4. 否決案の整理

| 案    | 不採用理由（推奨案 B 前提）                        |
| ----- | -------------------------------------------------- |
| A     | counts は有用信号；実装コストを無駄にする          |
| C     | 符号問題が解消されず、次四半期に同じ論点が再発する |
| D     | 符号不一致を見逃し、§5.8.3 の監視原則と矛盾        |
| E単独 | 再設計だけでは #8 が宙吊り；B とセットなら可       |

---

## 5. 条件・フォローアップ（案 B 可決時）

1. **Gate 2 #8** は checklist 上 **「部分充足（counts・Layer1）」** と記録する（正式 PASS ではない）
2. **one-hot 6 列**を Layer1 学習に戻す場合は **再 ablation + SHAP マイナス確認** を Gate 3 または再合議の条件とする
3. **週次** `probe-doctrine-forward-weeks` は継続（層 A ブロッカーは変わらない）
4. **思想ロールバック** — 案 B 後も四半期で counts 列の SHAP 方向を再監視（Plan §5.8.3）

---

## 6. 反映先

| 決議          | 更新先                                                                                                                |
| ------------- | --------------------------------------------------------------------------------------------------------------------- |
| G2-P10-1 可決 | checklist §3.2.1 #8、§4.17e、runbook §10.6、[gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md) |
| 議事録        | [gate2_p10_council_minutes](./doctrine_integration_gate2_p10_council_minutes_20260527.md)                             |
| 実装 PR       | 母艦 TOML・`features.py` デフォルト（可決後）                                                                         |

---

## 7. 参加者・配布物

### 7.1 三者合議

| 役割         | 事前確認事項                                             |
| ------------ | -------------------------------------------------------- |
| 運用責任者   | Layer1 列変更が再学習・週次 P0 スケジュールへの影響      |
| モデル責任者 | batch 証跡・counts vs one-hot の logloss/SHAP 表の妥当性 |
| 思想責任者   | Vol.II §05 の「敗因」を counts で代表できるか            |

### 7.2 添付資料

| #   | 資料             | パス                                                                                                            |
| --- | ---------------- | --------------------------------------------------------------------------------------------------------------- |
| 1   | 本パック         | 本ファイル                                                                                                      |
| 2   | ablation 一括    | [P10 batch](./doctrine_integration_P10_prev_loss_ablation_batch_20260527.md)                                    |
| 3   | pace 単独        | [P10 pace](./doctrine_integration_P10_prev_loss_pace_ablation_20260527.md)                                      |
| 4   | merge_go         | [P10 merge_go](./doctrine_integration_P10_merge_go_20260525.md)                                                 |
| 5   | Gate 2 準備      | [gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md)                                       |
| 6   | Gate 2 rehearsal | [gate2_rehearsal](./doctrine_integration_gate2_rehearsal_20260527.md)                                           |
| 7   | checklist §3.2.1 | [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) |
| 8   | runbook §10      | [doctrine-integration-runbook.md](../../history/plans/doctrine-integration/doctrine-integration-runbook.md) §10 |

---

## 8. 関連コマンド（再現）

```bash
# 単体
uv run pytest tests/unit/analysis/test_loss_reason.py tests/unit/analysis/test_prev_loss_features.py -v

# 1 列スモーク（例: counts）
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:p10-prev-loss-counts-smoke

# 正本 run の SHAP
# artifacts/backtest/layer1_pure_P10_prev_loss_counts_only_smoke_*/20260527-183520/feature_importance_shap*.csv
```
