# Phase T U4 — サーキットブレーカー設計

## 要点

- Vanguard のブレーカーは**アラートではなく常時表示の運用状態**（breaker_state）である。
- 推奨ポリシー: **no_breaker**
- 守る方向は自動、戻す方向は人間承認（RECOVERY_PENDING → preview → commit）。

## 1. 状態機械

| 状態             | 意味                         |
| ---------------- | ---------------------------- |
| NORMAL           | 通常運用                     |
| WATCH            | 警戒（距離ゲージ表示）       |
| DEFENSIVE        | 常用守備 def_s2 適用         |
| DEEP             | 深退避 c1 / focus+cap / 停止 |
| RECOVERY_PENDING | 復帰条件充足・人間承認待ち   |

## 2. 事前登録トリガー

| trigger_id            | metric             |     fire | recovery |
| --------------------- | ------------------ | -------: | -------: |
| rolling_50_hit_z      | hit_z              |     -2.0 |     -1.0 |
| rolling_50_roi        | rolling_roi        |     0.75 |     0.85 |
| rolling_100_dd        | rolling_dd         |    -0.08 |    -0.04 |
| daily_loss_jpy        | daily_loss_jpy     | -50000.0 | -20000.0 |
| consecutive_losses    | consecutive_losses |     18.0 |      6.0 |
| psi_proxy_hit_z_drift | psi_proxy          |      0.2 |      0.1 |

## 3. 部分集合フィルタ制約

- def_s2 / c1 は標準チケットストリームの部分集合フィルタである。
- 較正劣化時は focus + budget cap を比較必須とする。

## 4. トリガー期間（評価単位）

- 検出エピソード数: 23

## 5. ポリシー比較（production_pipeline · ホールドアウト）

| ポリシー               | 発動回数 |  純利益 |  Max DD | エピソード損益 | 回避損失 | 逸失利益 |
| ---------------------- | -------: | ------: | ------: | -------------: | -------: | -------: |
| no_breaker             |        0 | -118910 | -1.1867 |        -118910 |        0 |        0 |
| std_to_s2              |        1 |    8080 | -1.1867 |           8080 |  -126990 |   213900 |
| std_to_c1              |        1 |   42200 | -1.1867 |          42200 |  -161110 |   330900 |
| std_to_focus_cap       |        1 |  -15840 | -1.1867 |         -15840 |  -103070 |   230080 |
| std_to_s2_to_c1        |        1 |    8080 | -1.1867 |           8080 |  -126990 |   213900 |
| std_to_focus_cap_to_c1 |        1 |  -15840 | -1.1867 |         -15840 |  -103070 |   230080 |
| std_to_all_stop        |        1 |       0 | -1.1867 |              0 |  -118910 |   353900 |
| auto_halt_reference    |        0 |  -79670 | -1.1867 |         -79670 |   -39240 |   117600 |

## 6. auto_halt との分離

- サーキットブレーカー: 段階的退避（NORMAL→WATCH→DEFENSIVE→DEEP）
- auto_halt: 参考評価の無条件停止系（別ボタン・別監査ログ）

## 7. UI/API 仕様

正本: [`api-and-data-contract.md`](../../spec/api-and-data-contract.md) §4.16 · アーカイブ: [`history/design/phase_t_u4/phase_t_u4_circuit_breaker_ui_api_spec_20260611.md`](../../history/design/phase_t_u4/phase_t_u4_circuit_breaker_ui_api_spec_20260611.md)

## 8. 再実行

```bash
uv run task analysis:run-phase-t-u4-circuit-breaker-design
```
