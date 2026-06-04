# Phase Q Q3 — L3-L4 執行層 (券種候補拡張)

- generated_at: `2026-06-04T15:43:01.324230+00:00`
- Q2 baseline BT: `artifacts/monitoring/phase_q_q2_pro_quint_bt_c8_race_wise_popularity_band_20260604.json`
- Q3 BT JSON: `artifacts/monitoring/phase_q_q3_pro_quint_bt_c8_race_wise_popularity_band_20260604.json`

## 1. スコープ

| 項目           | 内容                                                                                     |
| -------------- | ---------------------------------------------------------------------------------------- |
| 券種候補       | prediction_service.\_build_ticket_candidates に trio/trifecta/frame_quinella 追加 (案 A) |
| OOF 入力       | c8 LOO 校正 (c8_race_wise_popularity_band)                                               |
| portfolio TOML | artifacts/portfolio_opt/best_portfolio_config.toml (変更なし)                            |
| zone_filter    | AUD-7 · 本番 OFF 維持 · Q3 ではオフライン BT のみ                                        |

## 2. 効果分離 (標準 preset · eval 窓合算)

| 指標           | Q2 (L1 のみ) | Q3 (L1+L3) |       Δ |
| -------------- | -----------: | ---------: | ------: |
| 合算 ROI       |      108.55% |    100.99% | -7.55pt |
| ERI 1.25+ 回収 |       97.07% |     97.08% | +0.01pt |

## 3. 注意

- 効果分離: L1=c8 固定 · L3 差分=券種候補 8 種化
- frame_quinella は OOF に bracket_number 列が無いため BT では候補 0 · 本番 RaceDetail 経由で有効
- eval 窓 ROI は採用根拠にしない (Q6 holdout 待ち)

## 4. 再現

```bash
uv run task analysis:run-phase-q3-execution-batch
```

## 5. Doctrine P14 三連 EV（任意 · パターン A 参照クローズ）

Phase Q Q3 では **Plackett-Luce（PL）本番切替は実施しない**。三連複 · 三連単 EV は
`_estimate_trio_*` / `_estimate_trifecta_*` の **独立近似 + bet_type calibrator 流用** とする。

| 項目              | 内容                                                                                                  |
| ----------------- | ----------------------------------------------------------------------------------------------------- |
| Q3 採用           | `independent` + calibrator（`prediction_service._build_ticket_candidates`）                           |
| P14 評価          | 2026-05-27 層 B 完了 — [weekly EV replay](./doctrine_integration_P14_pl_weekly_ev_replay_20260527.md) |
| PL vs independent | trio Δ **−0.191** · trifecta Δ **−1.009**（PL 側が保守的 = EV 低下）                                  |
| 合議              | [Gate 4 P14 minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md) — **案 A 可決**    |
| 本番 joint        | `joint_distribution_mode = "independent"` **維持** · PL 本番切替 **不可**                             |
| Shadow            | `portfolio_simulator` PL パスは次クォーター再評価用に保持                                             |

**判定**: Q3 任意項目は **参照完了** — c8 校正後の PL 再 replay は Phase Q 必須スコープ外。
Q6 採用判断は independent 経路の holdout BT を正とする。
