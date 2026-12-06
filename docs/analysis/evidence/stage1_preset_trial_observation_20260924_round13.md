# trial_presets 開発 Shadow — 観測記録 round 13 — 2026-09-24

- generated_at: `2026-09-24T22:57:31.639838+00:00`
- observation_round: **13**
- 前回: `artifacts/monitoring/stage1_preset_p3_lane/stage1_preset_trial_observation_20260716_round12.json`
- 親 manifest: [`stage1_preset_trial_manifest.json`](../../artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json)
- 合議根拠: [`stage1_preset_p2_lane_closure_20260620.md`](./stage1_preset_p2_lane_closure_20260620.md)

## 要点

- **この文書の目的**: 試験用プリセット（堅実 · 参戦 L4）が P1/P2 登録時と同じ数値で再現できるか確認する。
- **結論**: **REVIEW_REQUIRED** — 再現 FAIL · 参考帯 FAIL。
- **本番 TOML 変更**: **なし**

---

## 1. 実行内容

| 項目            | コマンド / 正本                                                                                    |
| --------------- | -------------------------------------------------------------------------------------------------- |
| 堅実 trial 再現 | `uv run task analysis:stage1-preset-p3-trial-observation`                                          |
| 参戦 L4 再現    | `uv run task analysis:stage1-l4-fpa016-combo-audit -- --refresh`（ラウンド内）                     |
| 正本 JSON       | `artifacts/monitoring/stage1_preset_p3_lane/stage1_preset_trial_observation_20260924_round13.json` |
| 許容差          | ±0.5pp（ROI · 購入率）                                                                             |

---

## 2. 堅実（trial_presets.steady）

| 指標        | manifest 基準 |   round 13 |         差分 |
| ----------- | ------------: | ---------: | -----------: |
| 回収率(ROI) |    **234.8%** | **114.9%** | **-119.9pp** |
| 購入率      |     **6.31%** | **56.84%** | **+50.53pp** |
| n_bets      |       **315** |   **3769** |    **+3454** |

**参考帯**: [6.0, 8.0] — **above_band** · 再現 **FAIL**

---

## 3. 参戦 L4（trial_presets.l4_participation）

| 指標        | manifest 基準 |   round 13 |        差分 |
| ----------- | ------------: | ---------: | ----------: |
| 回収率(ROI) |    **101.4%** | **101.4%** |  **+0.0pp** |
| 購入率      |    **11.27%** | **11.27%** | **+0.00pp** |
| n_bets      |       **575** |    **575** |      **+0** |

**参考帯**: [10.0, 14.0] — **in_band** · 参戦 10% **達成** · 再現 **PASS**

---

## 4. 独立性（Jaccard）

| 指標    | 値                       |
| ------- | ------------------------ |
| Jaccard | **0.006720741599073001** |
| overlap | **29** 点                |

---

## 5. 総合判定

| 項目      | 判定                  |
| --------- | --------------------- |
| 再現性    | **FAIL**              |
| 参考帯    | **FAIL**              |
| 独立性    | **PASS**              |
| **推奨**  | **REVIEW_REQUIRED**   |
| 本番 TOML | **変更なし**          |
| 次回      | **月次目安** round 14 |

---

JSON 正本: `artifacts/monitoring/stage1_preset_p3_lane/stage1_preset_trial_observation_20260924_round13.json`
