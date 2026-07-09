# CAL-LIVE-1 採用提案 — shadow pilot — 2026-07-09

**Lane ID**: **CAL-LIVE-1**  
**本番 TOML 自動反映**: **禁止**

## 要点

- **提案**: `eval_lomo_platt` を **shadow_dual** で 1 週観測する。本番出力は WF 既定のまま。
- **本番採用は見送り**: 校正だけでは gap/EV ゲートを通過できない (WP-3)。
- **閾値緩和は別レーン**: ゲート緩和 ≠ 校正 — 本提案のスコープ外。

---

## 1. 背景（WP-1〜4 要約）

| WP   | 結論                                                           |
| ---- | -------------------------------------------------------------- |
| WP-1 | deploy 生スコア ECE 0.86pt — 校正なしは不可                    |
| WP-2 | `eval_lomo_platt` は gap 改善方向 · `band_foldwise_platt` 却下 |
| WP-3 | 72 レース中 BET 1 · gap=0 が 15% · EV と複合で見送り           |
| WP-4 | `shadow_dual` 配線完了 · eval_lomo 成果物 materialize 済み     |

---

## 2. 合議に求める決定

| 票番         | 内容                              | 推奨     |
| ------------ | --------------------------------- | -------- |
| Q-CAL-LIVE-1 | `shadow_dual` 1 週 pilot 可決     | **可決** |
| Q-CAL-LIVE-2 | `eval_lomo_platt` 本番採用        | **保留** |
| Q-CAL-LIVE-3 | `min_confidence_gap` 閾値のみ緩和 | **却下** |
| Q-CAL-LIVE-4 | `band_foldwise_platt` live 配線   | **却下** |
| Q-CAL-LIVE-5 | shadow manifest 正本化            | **可決** |

---

## 3. shadow pilot 条件

| 項目     | 内容                                                               |
| -------- | ------------------------------------------------------------------ |
| 環境変数 | `VANGUARD_STAGE1_CALIBRATION_LAYER=shadow_dual`                    |
| 本番出力 | `wf_default` (Isotonic) — **変更なし**                             |
| 観測対象 | `alternate_calibrated_proba_by_horse` · gap · ゲート通過率         |
| 期間     | **7 日**（次の開催週から）                                         |
| 解除     | 1 週後に再合議 · 即時ロールバックは env を `wf_default` に戻すだけ |

---

## 4. 本番採用を保留する理由

1. WP-3: 閾値 0.07 でも gap 通過は 17% 程度 — **EV ゲートが残る**。
2. `gap_only_blocker_count = 0` — 閾値緩和だけでは採用率は上がらない。
3. 2026-07 ライブは eval 月モデル無し — `eval_lomo_platt:default` フォールバック。
4. v2c top2 overlap 49.6% — 校正で順位が動く場合は ROI 再監査が必要。

---

## 5. 参照

- 起票: [`stage1_live_calibration_remediation_entry_20260709.md`](./stage1_live_calibration_remediation_entry_20260709.md)
- WP-3 正本: `artifacts/monitoring/cal_live_1_wp3_live_resimulation_20260709.json`
- WP-5 正本: `artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260709.json`
