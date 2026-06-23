# trial_presets 開発 Shadow — 観測記録 round 10 — 2026-06-23

- generated_at: `2026-06-23T14:20:13.967687+00:00`
- observation_round: **10**
- 前回: `artifacts/monitoring/stage1_preset_p3_lane/stage1_preset_trial_observation_20260621_round9.json`
- 親 manifest: [`stage1_preset_trial_manifest.json`](../../artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json)
- 合議根拠: [`stage1_preset_p2_lane_closure_20260620.md`](./stage1_preset_p2_lane_closure_20260620.md)

## 要点

- **この文書の目的**: 試験用プリセット（堅実 · 参戦 L4）が P1/P2 登録時と同じ数値で再現できるか確認する。
- **結論**: **CONTINUE_OBSERVATION** — 再現 PASS · 参考帯 PASS。
- **本番 TOML 変更**: **なし**
- **初回実行（同日 14:00 UTC）**: **REVIEW_REQUIRED** — 原因は BT の `--psych-profile v1` 意味変更（下記 §0）。**是正後に再実行済み**。

---

## 0. 初回ずれの原因と是正（2026-06-23）

| 項目     | 内容                                                                                                                                           |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 初回堅実 | ROI **241.8%** · 購入率 **5.64%** · n_bets **282** — manifest 比 **FAIL**                                                                      |
| 根因     | 2026-06-21 コミット `4d28a42` で BT CLI の `v1` が **U0 積極正本**へ再定義。P1 manifest の `psych_profile: v1` は **legacy 保守 psych** を指す |
| 是正     | 観測 CLI は manifest の `bt_psych_profile: off`（凍結再現）を使うよう修正 · manifest に追記                                                    |
| 再実行   | `--psych-profile off` · 堅実 **±0.0pp** · 判定 **CONTINUE_OBSERVATION**                                                                        |

---

## 1. 実行内容

| 項目            | コマンド / 正本                                                                                    |
| --------------- | -------------------------------------------------------------------------------------------------- |
| 堅実 trial 再現 | `uv run task analysis:stage1-preset-p3-trial-observation`                                          |
| 参戦 L4 再現    | `uv run task analysis:stage1-l4-fpa016-combo-audit -- --refresh`（ラウンド内）                     |
| 正本 JSON       | `artifacts/monitoring/stage1_preset_p3_lane/stage1_preset_trial_observation_20260623_round10.json` |
| 許容差          | ±0.5pp（ROI · 購入率）                                                                             |

---

## 2. 堅実（trial_presets.steady）

| 指標        | manifest 基準 |   round 10 |        差分 |
| ----------- | ------------: | ---------: | ----------: |
| 回収率(ROI) |    **234.8%** | **234.8%** |  **+0.0pp** |
| 購入率      |     **6.31%** |  **6.31%** | **+0.00pp** |
| n_bets      |       **315** |    **315** |      **+0** |

**参考帯**: [6.0, 8.0] — **in_band** · 再現 **PASS**

---

## 3. 参戦 L4（trial_presets.l4_participation）

| 指標        | manifest 基準 |   round 10 |        差分 |
| ----------- | ------------: | ---------: | ----------: |
| 回収率(ROI) |     **92.3%** |  **92.3%** |  **+0.0pp** |
| 購入率      |    **11.71%** | **11.71%** | **+0.00pp** |
| n_bets      |       **597** |    **597** |      **+0** |

**参考帯**: [10.0, 14.0] — **in_band** · 参戦 10% **達成** · 再現 **PASS**

---

## 4. 独立性（Jaccard）

| 指標    | 値                       |
| ------- | ------------------------ |
| Jaccard | **0.004405286343612335** |
| overlap | **4** 点                 |

---

## 5. 総合判定

| 項目      | 判定                     |
| --------- | ------------------------ |
| 再現性    | **PASS**                 |
| 参考帯    | **PASS**                 |
| 独立性    | **PASS**                 |
| **推奨**  | **CONTINUE_OBSERVATION** |
| 本番 TOML | **変更なし**             |
| 次回      | **月次目安** round 11    |

---

JSON 正本: `artifacts/monitoring/stage1_preset_p3_lane/stage1_preset_trial_observation_20260623_round10.json`
