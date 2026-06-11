# Phase T U4 — サーキットブレーカー 実装前仕様パッチ

## 要点

- **status**: `design_adopted_monitor_only_auto_switch_deferred`
- **意味**: 設計は採用済み。monitor_only 実装は承認。自動プリセット切替は保留。
- **推奨実装モード**: `monitor_only`
- **auto_switch_enabled**: `False`

設計・v2シミュレーション監査は完了済み。
本パッチは monitor_only API/UI 実装前の最終仕様整合である。

## 1. 終端ステータス

- 設計は採用済み
- monitor_only 実装は承認可能
- 自動プリセット切替は保留

## 2. 復帰直後フラッピング防止

- `all_triggers_below_fire_threshold` を復帰承認の必須条件に追加
- `post_recovery_cooldown`（10買い目）で同一 ticket/race 再発火を抑制
- monitor_only flapping_count: 0

## 3. auto_halt_reference の位置づけ

v2シミュレーションでは、既存の auto_halt_reference が利益面で全ブレーカーポリシーを上回った。精緻な段階ブレーカーが既存の単純停止機構を上回ることをまだ示せていない。したがって初期実装は monitor_only とし、自動切替は有効化しない。

- auto_halt 利益: 15290 円
- 全ブレーカーポリシー超え: True

## 4. 将来の自動切替採用基準

no_breaker に勝つだけでは不十分。auto_halt_reference に対する総合優位が必要。

## 5. ポリシー比較と数字変動の注記

注: v2シミュレーション監査パッチから本パッチで一部ポリシー損益が大きく変動している。これは、ticket 154での復帰即再発火を禁止し、`all_triggers_below_fire_threshold` を復帰必須条件にした結果、ホールドアウト窓内で NORMAL 復帰が成立せず、DEEP/停止系ポリシーの滞在期間が window 末まで長期化したためである。これは復帰条件厳格化に伴う期待された挙動であり、旧版の復帰処理を正当化するものではない。

## 5.1 修正後ポリシー比較

| ポリシー               | 発動 |  純利益 |  Max DD | フラッピング |
| ---------------------- | ---: | ------: | ------: | -----------: |
| monitor_only           |    1 | -118910 | -1.1867 |            0 |
| no_breaker             |    1 | -118910 | -1.1867 |            0 |
| std_to_s2              |    1 |  -17620 | -0.4867 |            0 |
| std_to_c1              |    1 |    8800 | -0.2067 |            0 |
| std_to_focus_cap       |    1 |  -33090 | -0.4257 |            0 |
| std_to_s2_to_c1        |    1 |  -55480 |  -0.567 |            0 |
| std_to_focus_cap_to_c1 |    1 |  -34440 | -0.4307 |            0 |
| std_to_all_stop        |    1 |  -51480 | -0.5458 |            0 |
| auto_halt_reference    |    6 |   15290 | -0.3242 |            0 |

## 6. UI/API 仕様更新

- サンプル JSON を v2（`hit_z_drift_proxy`, `u4_cb_thresholds_v2`）へ統一
- `measured_on` / `post_recovery_cooldown` / `all_triggers_below_fire_threshold` を反映
- `auto_switch_enabled: false` を明示
- `daily_loss_jpy` スケール注意を追記

## 7. 次実装フェーズ

- /api/v2/dashboard/breaker-state の monitor_only 実装
- ダッシュボード最上部 breaker_state 常時表示
- WATCH 距離ゲージ
- 復帰チェックリスト（measured_on 表示）
- シャドウ比較表示
- 監査ログ
- 手動解除 UI
- auto_switch feature flag OFF 維持
- （monitor_only 理由）現行 v1 シミュレーション欠陥修正後も、ホールドアウト窓での循環論法リスクがある。
- （monitor_only 理由）実効発動数が少なく、発動ポリシー比較の標本が不足している。
- （monitor_only 理由）閾値 v2 は monitor_only 蓄積後に本番校正する。
- （monitor_only 理由）初期実装は状態表示・シャドウ比較・監査ログのみとする。

## 8. 再実行

```bash
uv run task analysis:run-phase-t-u4-circuit-breaker-pre-implementation-spec-patch
```
