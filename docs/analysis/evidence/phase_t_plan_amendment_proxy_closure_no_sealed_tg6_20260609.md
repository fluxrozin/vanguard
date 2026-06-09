# Phase T 計画改定 — 能動レーン完走（正式 T-G6 不要）

- generated_at: `2026-06-09`
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- 前提: [`development-posture.md`](../../guide/development-posture.md)（本番運用なし）

## 0. Verdict

| 項目                    | 結果                                                                            |
| ----------------------- | ------------------------------------------------------------------------------- |
| **verdict**             | **active_lane_closed_without_sealed_tg6**                                       |
| **scope**               | Phase T **能動レーン**（P0 · show/top3 v2c 確定 · T6-proxy 再確認完走）**のみ** |
| **正式 T-G6**           | **本レーンの完了条件から除外** → **オプションバックログ**                       |
| **R5-final post-close** | **本レーンのブロッカーから除外** → **任意記録**（採用判断変更禁止は維持）       |
| **本番 TOML 自動反映**  | **なし**（変更なし）                                                            |

## 1. 改定理由（平易）

1. **開発モード**では週次本番運用を行っておらず、**Release C（一般向け正式採用）** は当面対象外である。
2. **代理検証窓（T-G6-proxy）** でパイプライン検証は完了しており、**2026 Q3 DB 待ちだけ**が能動レーンを止めていた。
3. **研究 L1 候補**（show/top3 v2c）は P0 能動 ablation で確定済みである。
4. ユーザー合意: **今回の一連に限り**、封印 holdout（sealed_2026Q3）到着を **進行の前提にしない**。

## 2. 完了根拠（能動レーン）

| ゲート / 成果            | 状態 | 正本                                                                                                             |
| ------------------------ | ---- | ---------------------------------------------------------------------------------------------------------------- |
| T0–T5 · P0 v2d ablation  | 完走 | [`phase_t_p0_research_l1_candidate_closure_20260609.md`](./phase_t_p0_research_l1_candidate_closure_20260609.md) |
| T6-proxy · pipeline PASS | 完走 | [`phase_t_t6_proxy_q_asset_reconnect_20260608.md`](./phase_t_t6_proxy_q_asset_reconnect_20260608.md)             |
| show/top3 proxy 再確認   | 完走 | [`phase_t_t6_proxy_show_top3_recheck_20260609.md`](./phase_t_t6_proxy_show_top3_recheck_20260609.md)             |
| T6-B · T-X2/T-X3         | PASS | [`phase_t_t6b_handoff_closure_20260608.md`](./phase_t_t6b_handoff_closure_20260608.md)                           |
| 研究 L1 候補             | 確定 | `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c` + `top2_per_race`                         |

## 3. 除外した完了条件（オプション化）

| 旧ブロッカー              | 改定後                                                     |
| ------------------------- | ---------------------------------------------------------- |
| sealed_2026Q3 封印        | **任意** — DB 到着時に実施可。能動レーン再開の条件ではない |
| 正式 T-G6 · Release C     | **任意** — 一般本番採用を再検討するときのみ                |
| R5-final post-close audit | **任意** — 6 月 OOF 到着時に記録。採用判断は変更しない     |
| AUD-29 `data_wait`        | **解消** → `active_lane_closed`                            |

## 4. 維持する禁止事項

- holdout 結果を見た**適応チューニング**
- **c8** の本番候補化
- **本番 TOML / flag** の自動反映
- validation ROI のみでの採用 GO
- sealed_2026Q2 を Phase T fit に使用

## 5. 次に進めてよいこと

1. **開発レーン** — 新機能 · UI · 未反映実装の **開発用 TOML** BT（Gate 不要）
2. **オンデマンド L1 研究** — 新仮説が立ったときの eval 窓 ablation
3. **品質サイクル** — コード変更ごと
4. **本番運用再開時** — sealed T-G6 · Release C · 週次 P0-A を **別途**再有効化（[`development-posture.md`](../../guide/development-posture.md) §4）

## 6. 同期先

- [`development-posture.md`](../../guide/development-posture.md) §5
- [`execution-backlog.md`](../../guide/execution-backlog.md) 冒頭
- [`strategy-and-roadmap.md`](../../guide/strategy-and-roadmap.md) 残タスク
- [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md) §0.6
- [`phase_t_strong_l1_rebuild_checklist.md`](../checklists/phase_t_strong_l1_rebuild_checklist.md)
- [`docs/overview/10-safety-limits-and-roadmap.md`](../../overview/10-safety-limits-and-roadmap.md) §5.1

JSON 正本: `artifacts/monitoring/phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.json`
