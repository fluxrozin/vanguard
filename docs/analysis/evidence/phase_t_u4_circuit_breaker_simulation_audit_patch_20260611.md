# Phase T U4 — サーキットブレーカー シミュレーション監査パッチ

## 要点

- **status**: `adopted_design_pending_simulation_fix`
- **推奨実装モード**: `monitor_only`（自動切替は有効化しない）
- **シミュレーションエンジン**: `u4_cb_sim_v2`

設計思想（状態機械・UI/API・閾値事前登録）は採用可能である。
一方、v1 シミュレーションには監査上の欠陥があり、本パッチで正本を修正した。

## 1. 採用可能な設計部分

- breaker_state 常時表示の運用状態モデル
- 5状態（NORMAL / WATCH / DEFENSIVE / DEEP / RECOVERY_PENDING）
- 守る方向自動・戻す方向は人間承認
- 原因別退避マップとシャドウ比較
- auto_halt / kill switch との分離

## 2. v1 シミュレーション欠陥

- `minimum_observation_count` 未遵守（第1エピソードが ticket_index=1 付近で発火）
- `cooldown` 未実装
- 退避前の標準区間損益が計上されていない
- 全ポリシーで max_drawdown が標準と同一（ポリシー別エクイティ未計算）
- `trigger_episodes`（23件）と `activation_count`（1回）の不整合
- `auto_halt_reference` の帳簿不整合
- `recommended_policy: no_breaker` が表の数値と自己矛盾

## 3. v2 修正仕様

- トリガー eligibility / cooldown を厳守
- 発火前=標準、発火後=退避先、復帰=RECOVERY_PENDING→（シミュでは自動承認）→NORMAL
- ポリシー別エクイティカーブで DD 再計算
- エピソード検出とポリシー実行を単一状態機械に統合
- 復帰条件は `shadow_standard` 系で測定（`measured_on` 明記）
- 派生指標に definition / sign_convention を付与
- `hit_z_drift_proxy` へ改名（旧 psi_proxy）

## 4. 修正後ポリシー比較（ホールドアウト）

| ポリシー               | 発動 |  純利益 |  Max DD |  標準DD | 回避損失 | 逸失利益 |
| ---------------------- | ---: | ------: | ------: | ------: | -------: | -------: |
| monitor_only           |    2 | -118910 | -1.1867 | -1.1867 |        0 |        0 |
| no_breaker             |    2 | -118910 | -1.1867 | -1.1867 |        0 |        0 |
| std_to_s2              |    2 |  -17620 | -0.4867 | -1.1867 |   101290 |    86910 |
| std_to_c1              |    2 |    8800 | -0.2067 | -1.1867 |   127710 |   169790 |
| std_to_focus_cap       |    2 |  -33090 | -0.4257 | -1.1867 |    85820 |   114460 |
| std_to_s2_to_c1        |    2 |  -17500 | -0.4867 | -1.1867 |   101410 |   169790 |
| std_to_focus_cap_to_c1 |    2 |   -8490 |  -0.341 | -1.1867 |   110420 |   167000 |
| std_to_all_stop        |    2 |  -18790 | -0.4867 | -1.1867 |   100120 |   191580 |
| auto_halt_reference    |    6 |   15290 | -0.3242 | -1.1867 |        0 |        0 |

## 5. monitor_only 推奨理由

- 現行 v1 シミュレーション欠陥修正後も、ホールドアウト窓での循環論法リスクがある。
- 実効発動数が少なく、発動ポリシー比較の標本が不足している。
- 閾値 v2 は monitor_only 蓄積後に本番校正する。
- 初期実装は状態表示・シャドウ比較・監査ログのみとする。

## 6. 復帰条件測定ストリーム

| id                    | measured_on            |
| --------------------- | ---------------------- |
| hit_z_recovery        | shadow_standard        |
| roi_recovery          | shadow_standard        |
| dd_recovery           | shadow_standard_equity |
| hit_z_drift_recovery  | shadow_standard        |
| defensive_observation | actual_fallback_stream |

## 7. 派生指標定義

正本 JSON の `metric_definitions` を参照。

## 8. 自動切替をまだ有効化しない理由

- ホールドアウト窓で守備候補を選び、同じ窓で退避先を評価する循環論法リスクがある。
- 実効発動数が少なく、発動ポリシー比較の標本が不足している可能性がある。
- 閾値 v2 は monitor_only 蓄積後に本番校正が必要である。
- v1 シミュレーション結果はポリシー採用根拠として使用しない。

## 9. 次実装フェーズ

- /api/v2/dashboard/breaker-state の monitor_only 実装
- ダッシュボード最上部 breaker_state 常時表示
- WATCH 距離ゲージ
- 復帰チェックリスト UI（measured_on 表示）
- シャドウ比較表示
- 監査ログ
- 手動解除 UI
- feature flag による自動切替 OFF 維持
- 運用データ蓄積後の自動切替ポリシー再評価

## 10. 再実行

```bash
uv run task analysis:run-phase-t-u4-circuit-breaker-simulation-audit-patch
```
