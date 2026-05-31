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

- `runtime_profile_replay_tau_otp_d2_20260531.json`
- `runtime_profile_replay_tau_by_minute_20260531.json`
