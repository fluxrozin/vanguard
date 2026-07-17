# CAL-LIVE-1 合議議事録 — shadow pilot — 2026-07-09

## 要点

- **日付**: 2026-07-09
- **判定**: **部分可決** — `shadow_dual` 1 週 pilot **可決** · 本番採用 · 閾値緩和は **保留/却下**
- **本番 TOML 自動反映**: **禁止**（維持）

| 票番         | 決定                              | 状態    |
| ------------ | --------------------------------- | ------- |
| Q-CAL-LIVE-1 | `shadow_dual` 1 週 pilot          | ✅ 可決 |
| Q-CAL-LIVE-2 | `eval_lomo_platt` 本番採用        | ⏸ 保留  |
| Q-CAL-LIVE-3 | `min_confidence_gap` 閾値のみ緩和 | ❌ 却下 |
| Q-CAL-LIVE-4 | `band_foldwise_platt` live 配線   | ❌ 却下 |
| Q-CAL-LIVE-5 | shadow manifest 正本化            | ✅ 可決 |

---

## 1. 可決理由（shadow_dual）

1. WP-1〜4 が完了し、H1〜H4 判定表が evidence に固定されている。
2. `eval_lomo_platt` は OOF で gap 改善方向 (WP-2) だが、live 全見送りは **単一原因ではない** (WP-3)。
3. `shadow_dual` は本番出力を変えず候補スコアのみ記録 — **ロールバック容易** (WP-4 §11.4)。
4. 採用ゲート: 校正改善とゲート緩和を分離する方針に合致する。

---

## 2. 保留・却下理由

### Q-CAL-LIVE-2 保留（eval_lomo 本番）

- 72 レース再シミュで BET 率 **1.4%** — 校正切替だけでは執行価値が低い。
- `gap_only_blocker_count = 0` — EV ゲートとの複合が主因。
- 2026-07 は eval 月モデル対象外 — default Platt のみ。

### Q-CAL-LIVE-3 却下（閾値のみ緩和）

- 閾値緩和 ≠ 校正 — 起票 §3 禁止事項に抵触。
- WP-3 閾値感度: 0.10→0.07 でも gap 通過 17% · EV が残る。

### Q-CAL-LIVE-4 却下（band_foldwise_platt）

- WP-2: ECE 最良だが見送り率 **増** (53.5%)。

---

## 2. round 1 観測サマリー（2026-07-09 · 72 レース）

| 指標           | WF 既定 | eval_lomo shadow |    差分 |
| -------------- | ------: | ---------------: | ------: |
| gap P50        |   0.035 |            0.065 |  +0.030 |
| gap=0 率       |   15.3% |               0% | −15.3pp |
| 閾値 0.10 通過 |    6.9% |            33.3% | +26.4pp |

- **67/72** レースで eval_lomo gap 改善 — 本番採用は **保留**（EV ゲート残存）。

---

## 3. shadow 条件

| 条件         | 内容                                                                                   |
| ------------ | -------------------------------------------------------------------------------------- |
| 正本         | `artifacts/monitoring/cal_live_1/cal_live_1_shadow_pilot_manifest.json`                |
| 環境変数     | `VANGUARD_STAGE1_CALIBRATION_LAYER=shadow_dual`                                        |
| 観測期間     | **7 日**（次開催週から）                                                               |
| 初回観測     | `artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260709.json` (round 1) |
| 本番 TOML    | **触らない**                                                                           |
| ロールバック | env `wf_default` + API 再起動 — `operations-guide.md` §5.1.3                           |

---

## 4. 次アクション

| 順  | タスク                                                  | 担当   | 期限目安                                                                                        |
| --- | ------------------------------------------------------- | ------ | ----------------------------------------------------------------------------------------------- |
| 1   | API `.env` に `shadow_dual` 設定（本番ホストは手動）    | 運用者 | ✅ 開発ホスト完了 · NAS は手動残                                                                |
| 2   | round 1 観測 JSON 確認                                  | 開発   | ✅ 完了                                                                                         |
| 3   | 1 週後 round 2 観測 · 再合議                            | 開発   | ✅ 2026-07-17 — [round2](./stage1_live_calibration_shadow_round2_20260717.md) · CONTINUE_SHADOW |
| 4   | AUD-26 週次メモへ NO_BET 内訳リンク                     | 開発   | ✅ [20260717](./tactic_preset_v3_operator_observation_20260717_weekly.md)                       |
| 5   | 閾値+EV セット再最適化レーンは **別起票**（本レーン外） | —      | 要判断                                                                                          |

---

## 5. 参照

- 採用提案: [`stage1_live_calibration_adoption_proposal_20260709.md`](./stage1_live_calibration_adoption_proposal_20260709.md)
- 起票正本: [`stage1_live_calibration_remediation_entry_20260709.md`](./stage1_live_calibration_remediation_entry_20260709.md)
