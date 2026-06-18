# Phase T U4 — サーキットブレーカー monitor_only 完了クローズ

## 要点

- **結論**: Phase T U4 サーキットブレーカーは **monitor_only として完了** である。運用判定は **operationally_accepted**。
- **範囲**: 自動切替込みの完成ではない。自動切替は **未採用・OFF 維持**。

## 1. クローズ理由

最後に残っていた **主センサーとシャドウ行動検証** が閉じたため、monitor_only としてクローズ可能である。

| 検証  | 結果                                                                                                            |
| ----- | --------------------------------------------------------------------------------------------------------------- |
| hit-z | 固定基準率 7.9% + `actual_hit`。`uses_predicted_probability=false`。実窓 eligible=true、value=+1.07、観測数 393 |
| s2    | 実窓 344→138、低 EV 除外 206、券種欠損 0。合成テストで wide / 低 EV 除外を固定。コピー疑惑は閉じた              |
| c1    | 実窓 stake 237,800→225,400、`budget_cap_applied=true`。合成テストで stake 削減を固定。コピー疑惑は閉じた        |

## 2. 完了判定一覧

| 項目                         | 判定                   |
| ---------------------------- | ---------------------- |
| 設計                         | 完了                   |
| シミュレーション監査         | 完了                   |
| 実装前仕様整合               | 完了                   |
| monitor_only API/UI          | 完了                   |
| ランタイム監査               | 完了                   |
| 証拠品質パッチ v2            | 完了                   |
| Sensor & Shadow Verification | 完了                   |
| monitor_only 運用判定        | operationally_accepted |
| 自動切替                     | OFF のまま、別フェーズ |

## 3. 最終ステータス

Phase T U4 Circuit Breaker は monitor_only として完了。  
運用判定は operationally_accepted。  
自動切替は未採用・OFF 維持。  
残課題は monitor_only 運用期間バックログとして管理し、自動切替判断は別フェーズで扱う。

## 4. 残課題の扱い

以下は **monitor_only 完了のブロッカーではない**。運用期間バックログとして管理する。

| 課題                            | 備考                           |
| ------------------------------- | ------------------------------ |
| focus シャドウストリーム        | 高優先バックログ               |
| heartbeat                       | 中優先                         |
| emitter 共有化                  | マルチワーカー前               |
| production ticket ledger 再集計 | **自動切替フェーズの入口条件** |
| dd_recovery v3                  | 継続検討                       |
| daily_loss 校正                 | monitor_only 蓄積後            |

### shadow 会計の注意

`shadow_accounting_basis.mode=scaled_fractional` のままである。  
将来、自動切替の採用判断に使う場合は、production_pipeline の 100 円単位チケット会計で再集計が必要である。  
これは **自動切替フェーズの入口条件** であり、monitor_only 完了条件ではない。

## 5. 証拠チェーン

| 段階                 | 正本                                                                                                                                                                                                                                                                      |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 設計                 | `docs/analysis/evidence/phase_t_u4_circuit_breaker_design_20260611.md`                                                                                                                                                                                                    |
| シミュレーション監査 | `docs/analysis/evidence/phase_t_u4_circuit_breaker_simulation_audit_patch_20260611.md`                                                                                                                                                                                    |
| 実装前仕様           | `docs/analysis/evidence/phase_t_u4_circuit_breaker_pre_implementation_spec_patch_20260611.md`                                                                                                                                                                             |
| ランタイム監査       | `docs/analysis/evidence/phase_t_u4_circuit_breaker_monitor_only_runtime_audit_patch_20260611.md`                                                                                                                                                                          |
| 証拠品質 v2          | `docs/analysis/evidence/phase_t_u4_circuit_breaker_monitor_only_evidence_quality_patch_v2_20260611.md`                                                                                                                                                                    |
| センサー・シャドウ   | `docs/analysis/evidence/phase_t_u4_circuit_breaker_sensor_shadow_verification_20260611.md`                                                                                                                                                                                |
| 運用バックログ       | [`history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md`](../../history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md) · 契約正本 [`api-and-data-contract.md`](../../spec/api-and-data-contract.md) §4.16 |

JSON 正本: `artifacts/monitoring/phase_t_u4_circuit_breaker_monitor_only_close_20260611.json`

## 6. 次段階

サーキットブレーカーそのものの作業はここで終わる。  
次は **Phase T U4 全体の総合クローズ記録** を作る段階である（守備・ステーク会計・プリセットラインアップ等を横断する）。
