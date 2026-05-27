# Doctrine Integration Gate 4 / P14 — 部分合議準備パック — 2026-05-27

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                                               |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **Gate 4 部分合議** — P14 Plackett-Luce EV 改善未達 waiver（案 A）のみ                                                                                                             |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                                             |
| 正本   | Plan §5.14 / checklist §3.4.1 #6、runbook §14                                                                                                                                      |
| 本書   | **合議前配布用**。決議は [議事録](./doctrine_integration_gate4_p14_council_minutes_20260527.md) / [ballot](./doctrine_integration_gate4_p14_council_ballot_20260527.md) に記録する |

**スコープ外（本合議では判定しない）**

- Gate 4 **正式通過判定**（P5 Stage 3 / P17 Stage 5 / 層 A 連続4週等）— forward 週到達後
- P14 本番 `joint_distribution_mode="plackett_luce"` 切替 — **本合議では不採用**

---

## 2. 背景

P14 Plackett-Luce 実装は層 B で **時間制約 PASS**（0.91×）済み。しかし実週次 EV replay（w10–w13）では **independent より PL の trio/trifecta 平均 EV が一貫して低い** ことが確認された。

根拠: [weekly EV replay](./doctrine_integration_P14_pl_weekly_ev_replay_20260527.md)

| 指標              | 4 週平均 delta (PL − independent) |
| ----------------- | --------------------------------- |
| trio_mean_ev      | **−0.191**                        |
| trifecta_mean_ev  | **−1.009**                        |
| pl_ev_improvement | **false**                         |

合成ベンチ（[PL benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md)）と同方向であり、校正・閾値の問題ではなく **joint 分布の保守性** が主因と判断する。

---

## 3. 決議事項 — G4-P14-1: PL EV 改善未達 waiver

### 3.1 オプション一覧

| 案    | 内容                                                                                        | 推奨   |
| ----- | ------------------------------------------------------------------------------------------- | ------ |
| **A** | **waiver**: `joint_distribution_mode="independent"` **既定維持**；PL は Shadow 実装のみ保持 | **✅** |
| B     | PL 本番切替 — EV 改善なしのまま Gate 4 条件 #6 を PASS 扱いに改訂                           | —      |
| C     | 即時再校正 + 2 週以内に EV replay 再実行（Gate 4 正式までに間に合わない可能性）             | —      |
| D     | PL 実装を撤回（コード削除）— 時間制約 PASS の投資を無効化                                   | —      |

### 3.2 推奨案 A の根拠

| 項目    | 内容                                                                                                                           |
| ------- | ------------------------------------------------------------------------------------------------------------------------------ |
| EV 実測 | w10–w13 全週で trio/trifecta delta がマイナス — [weekly EV replay](./doctrine_integration_P14_pl_weekly_ev_replay_20260527.md) |
| 時間    | 0.91× PASS — 本番切替の性能リスクは低いが **EV 改善が主目的**                                                                  |
| 思想    | Vol.IV §07 — 保守的 joint は n_bets 抑制に寄与するが、**EV 劣化を本番で許容しない**                                            |
| 先例    | P9 Brier 参考値 waiver — 数値未達を記録しつつ本番ブロックを回避                                                                |
| 再評価  | 次クォーター — 校正改善・閾値再調整後に EV replay 再実行                                                                       |

### 3.3 合議用チェックリスト（案 A 可決時）

| #   | 条件                               | 状態                   |
| --- | ---------------------------------- | ---------------------- |
| 1   | P14 時間ベンチ ≤ 1.3×              | ✅ 0.91×               |
| 2   | P14 実週次 EV replay evidence 保存 | ✅                     |
| 3   | PL EV 改善（Gate 4 #6）            | ❌ — **waiver**        |
| 4   | 本番 `joint_distribution_mode`     | **independent 維持**   |
| 5   | PL コード・Shadow パス             | **保持**（撤回しない） |
| 6   | Gate 4 正式判定は層 A forward 待ち | ⏳                     |

---

## 4. 条件・フォローアップ（案 A 可決時）

1. **本番 PL 切替は不可** — `joint_distribution_mode="independent"` を TOML 正本に維持
2. **Shadow 実装は維持** — 次クォーター EV replay 再評価用
3. **再評価トリガ**: 校正パラメータ改訂または PL 閾値変更 PR マージ時
4. **Gate 4 正式**: waiver は §3.4.1 #6 の **1 行のみ** 充足。他条件は層 A forward 後に判定

---

## 5. 反映先

| 決議          | 更新先                                                                                    |
| ------------- | ----------------------------------------------------------------------------------------- |
| G4-P14-1 可決 | checklist §3.4.1 #6、§4 Gate 4 部分合議節、runbook §14、gate4 formal prep                 |
| 議事録        | [gate4_p14_council_minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md) |
| Gate 4 準備   | [gate4_formal_prep](./doctrine_integration_gate4_formal_prep_20260527.md)                 |

---

## 6. 参加者・配布物

| 役割         | 配布物              |
| ------------ | ------------------- |
| 運用責任者   | 本 pack + ballot    |
| モデル責任者 | 本 pack + EV JSON   |
| 思想責任者   | 本 pack + benchmark |

正本 JSON: `artifacts/portfolio_sim_shadow/P14_pl_weekly_ev_20260527/p14_pl_weekly_ev_replay.json`
