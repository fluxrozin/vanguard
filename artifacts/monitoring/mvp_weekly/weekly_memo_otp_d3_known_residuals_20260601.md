# 週次メモ: OTP-D3 既知の残差（§7.1）

**日付**: 2026-06-01  
**対象週の例**: 2026w19–w21（replay ゲート）  
**正本**: [`docs/analysis/evidence/otp_d3_tau_phase_d_20260601.md`](../../../docs/analysis/evidence/otp_d3_tau_phase_d_20260601.md)

## 実施サマリー

- 段階 3: τ 列入りメタ再学習 Run `20260601-015515`（`n_features=65`）
- 開発ホスト `artifacts/models/meta_*` 更新済
- 別ホスト本番は `operations-guide.md` §5.1.3 で同期・API 再起動が必要

## 既知の残差（記録のみ・即停止条件ではない）

| ID | 内容 |
| --- | --- |
| R-τ-1 | 週次・学習は **t6**、本番 UI は **実行 τ** — 同一 BET の再現不可 |
| R-τ-2 | 週次 CSV の τ は **27–33 分**のみ — **t60** replay 未検証 |
| R-τ-3 | オフライン学習で τ 列はほぼ定数 — live で τ が動く前提 |
| R-τ-4 | replay **emr** は τ 分位で符号が分かれる（小サンプル） |
| R-τ-5 | **P0 週次**は引き続き t6 前提 |

## 参照 KPI

- `runtime_profile_replay_tau_otp_d2_20260531.json`（D2 ゲート）
- `runtime_profile_replay_tau_by_minute_20260531.json`
- `runtime_profile_replay_tau_w19_w21_post_d3_20260601.json`（Post-D3 再掲）
- `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（`p0_ready` / `w1_ready`）

## 運用締め（2026-06-01）

- 開発ホスト: `meta_*` 配置済・API `restart` 済・Meta live ロード smoke OK
- **2026w22 P0**: DB 0 行のため保留（`forward_week_probe_latest.json`・証跡: [`otp_ops_recommended_sequence_20260601.md`](../../../docs/analysis/evidence/otp_ops_recommended_sequence_20260601.md)）
- 別ホスト本番 `artifacts/models` 同期は未実施（要手動）
- ドキュメント正本: [`execution-backlog.md`](../../../docs/guide/execution-backlog.md) OTP 節 · [`odds-time-pipeline-design.md`](../../../docs/spec/odds-time-pipeline-design.md) §7
