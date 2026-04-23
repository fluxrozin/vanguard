# b4（全科 Phase B 脚）実走: 事前ゲートと起動記録

本書は [`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) **§5.2** のチェックリストを満たしたうえで、[`diverse_b4_ridge_et_mlp_all_phase_b.toml`](../../configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml) を実行するための正本である。

---

## 1. 仮説（§5.2 項 1）

- **背景**: 単系脚（b3→b2→b1）および D2 対照では、**加重 logloss は横ばい**で inner OOF 脚間相関も高い（[`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md) §5、[`diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md) §3）。
- **本ランの目的**: **ridge, extra_trees, mlp, ft_transformer, node, tabnet** を同一スタックに載せたとき、Layer2 の線形メタが **脚の寄与を再配分**し、**加重 logloss または診断（メタ係数・脚別 logloss）に新しいパターン**が出るかを **記録優先**で確認する。採用ゲート PASS を前提としない。
- **補足**: 「相関の低い脚の組」が揃うという強い仮説は **現データでは支持されていない**。本走は **ユーザー要望による全班アブレーションの完走**に近い。

## 2. コスト見積り（§5.2 項 2）

| 項目 | 見積り                                                                                                                                                        |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対照 | D2（3 異種脚）実走は **約 25–40 分 / Run**（同一 DB・15 folds）。                                                                                             |
| b4   | **6 異種脚**（FT / NODE / TabNet に inner+outer エポック）のため、**1 Run あたり約 3–10 時間**（CPU・DB負荷・他ジョブ次第で変動）。GPU 有でも fold 内が直列。 |
| 許容 | 開発用バックテストとして **1 本完走までバックグラウンド実行**を許容する（本番資源とは切り離す）。                                                             |

## 3. 代替の実施状況（§5.2 項 3）

- **ワークストリーム B1〜B3**（D2 上の単脚切除・`meta_c`・`ridge_c`）は **2026-04-21 完了**。軽い格子は尽きている。
- よって **「B1〜B3 が未なら b4 を回さない」条件は満たす**。

## 4. 起動コマンド

```bash
cd /path/to/vanguard
uv run python -m vanguard.analysis.profitability_runner --config \
  configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml
```

成果物ルート: `artifacts/backtest/diverse_b4_ridge_et_mlp_all_phase_b/<timestamp>/`

## 5. 実走状況と結果

- **起動**: 2026-04-21 19:11:45（JST 相当・ログタイムスタンプ）— `profitability_runner` / `run_name=diverse_b4_ridge_et_mlp_all_phase_b`。
- **完了**: 2026-04-22 23:17:29（ログ）— **`exit_code: 0`**（バックテスト正常終了）。**実 CPU 経過**（ターミナル `elapsed_ms`）: **約 28.1 時間**（`101161283` ms）。
- **Walk-Forward ログ**: `mean_logloss_calibrated` **0.2141**（折平均）、脚別平均 raw logloss は `tabnet` **0.3680** が最大（メタが負係数で抑え込むパターンあり。詳細は `report.md` の脚別表）。

| 項目                      | 値                                                                                     |
| ------------------------- | -------------------------------------------------------------------------------------- |
| `run_dir`                 | `artifacts/backtest/diverse_b4_ridge_et_mlp_all_phase_b/20260421-191145/`              |
| 加重 `logloss_calibrated` | **0.21421**（`fold_summary.csv`・`n_test` 加重。D2 正本 **0.213736** 比 **+0.00047**） |
| 1×1 `best_roi` / `n_bets` | **0.825** / **57**（`report.md`）                                                      |
| `decision`                | **FAIL**（ROI・件数 150 未満）                                                         |
| メモ                      | 全科でも **logloss は D2 よりわずかに悪化**、受入には届かない。                        |

## 6. 考察（要約）

1. **logloss**: 全科でも **D2（3 脚）より加重 logloss は悪化**（+0.00047）。Phase B 単系脚で横ばいだった流れと一致し、「脚を足すほど良くなる」線は支持されない。
2. **TabNet 脚**: 平均 raw logloss **0.3680** と突出して悪く、メタの **平均係数は `tabnet` / `node` が負**（`report.md`「Diverse meta」節の表）。メタが「悪い脚を打ち消す」方向に働いているが、**学習・スタックのオーバーヘッドだけが残り**最終列の品質は上がらないパターン。
3. **ROI**: 1×1 は D2（0.581 / 84）より **ROI は高いが件数は減少**（0.825 / 57）。前進計画どおり **閾値・校正スケール・件数の噛み合わせ**で出た差分の可能性が高く、**ゲート未達のまま単独の採否材料にしない**のが妥当。
4. **コスト対効果**: 約 **28 時間**で得られた結論は、すでに D2・inner OOF 相関・B1–B3 で示唆されていた **「高相関脚の量産は主レーンに向かない」** を強めるに留まる。

## 7. 今後の進め方（索引）

- **主軸**: [`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) **§4 ワークストリーム A**（特徴・本番近似メタ・`feature-selection-protocol`）。Layer1 の追加実走を主タスクに戻さない。
- **P5-1 研究レーン**: **仮説＋小さな差分**のみ。全科 b4 の **再実行は、新特徴・新脚設計・仮説メモ**がない限り優先しない（§5.2・§5.3）。
- **運用**: 新週到達時の **P0-A**（`execution-backlog.md`）は従来どおり最優先。

## 8. 改訂履歴

| 日付       | 内容                                                 |
| ---------- | ---------------------------------------------------- |
| 2026-04-21 | 初版（ゲート記録・起動手順）                         |
| 2026-04-22 | §5 完走結果・`run_dir`・加重 logloss・所要時間を追記 |
| 2026-04-22 | §6–§7 考察と今後の進め方を追記                       |
