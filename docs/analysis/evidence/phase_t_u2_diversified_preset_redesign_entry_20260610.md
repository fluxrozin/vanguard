# Phase T U2 — 分散プリセット再設計への移行記録

## 要点

- **この文書の目的**: 分散プリセット見直しの背景・現状問題・次フェーズ方針を証跡として固定する。
- **読者が取る判断**: Layer1（予測モデル）追加実験は止めたまま、分散プリセットの再設計（L3-L4）に進む。
- **いま関係あること**: 評価正本は U0 三モデル比較の `full_202501_202602`（4013 レース）。次は ablation 候補の実施である。

---

## 1. エグゼクティブサマリー

Phase T U0 の三モデル比較では、分散プリセットの回収率(ROI)は **96%〜100% 前後** で、保守のような全モデル共通の大崩れではない。

ただし **L1-1（現行モデル）と v2e baseline は 100% 未満** で、現行モデルでは **−14,180 円** の純損失である。

三モデルで購入率・平均点数はほぼ同型（約 28%・2.7 点）であり、不調の主因は Layer1 差ではなく **L3-L4 の分散プリセット設計** と判断する。

Phase Q では「見送り逆転」で分散を **本番参戦封印** したが、U0 正本窓では L1-1 で **見送り 94.28% < 購入 98.32%** と S04 は合格方向である。再設計の主眼は **ROI 100% 未満** と **ワイド偏重** である。

保守 U1（`min_odds_wide=3.0` 採用）は **2026-06-10 完了** である。分散は別レーンとして `diversified_preset_redesign` を起票する。

---

## 2. 背景（時系列）

### 2.1 Phase Q — 封印の経緯

Phase Q Q4（2026-06-04）で、分散は **見送り仮想回収 > 購入回収（S04 逆転）** を理由に **本番参戦封印** とされた。

| 項目           | 内容                                                                               |
| -------------- | ---------------------------------------------------------------------------------- |
| 正本 evidence  | [`phase_q_q4_preset_selector_20260604.md`](phase_q_q4_preset_selector_20260604.md) |
| 当時の S04     | 見送り **84.29%** / 購入 **80.72%**                                                |
| コード上の封印 | `tactic_profile.py` の `Q4_SEALED_TACTICS` に `diversify`                          |
| 方針           | BT 参照用プロファイルは維持 · **本番参戦は停止**                                   |

### 2.2 Phase T U0 — 三モデル比較

U0 ではモデル指標と 5 プリセット ROI を **同一 race_id 集合** で再計算した。

| 項目           | 値                                                     |
| -------------- | ------------------------------------------------------ |
| experiment_id  | `phase_t_u0_three_model_full_comparison_202501_202602` |
| evaluation_set | `full_202501_202602`                                   |
| 期間           | 2025-01-01 〜 2026-02-28                               |
| race_count     | 4013                                                   |

Layer1 は三モデル横並びのため、**モデル追加実験は停止**（U1 entry と同判断）。参照: [`l1_model_improvement_lane_summary_20260609.md`](l1_model_improvement_lane_summary_20260609.md)

### 2.3 保守 U1 完了との関係

保守 U1 では `min_odds_wide=3.0` を **保守戦術のみ** 採用した（注意付き）。

分散は **同型の低オッズワイド問題** を抱えるが、券種構成・点数・目的関数が異なるため、**保守 U1 の結果をそのまま転用しない**。

分散専用 ablation が必要である。

### 2.4 長期 BT（参考のみ · 採否正本ではない）

4198 レース（`2023_2024` + `2024_2025`）の adjusted レビューでは分散 ROI **109.31%** と出る。

| 項目     | 正本                                                                                                                                          |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| レビュー | [`pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md`](../../review/pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md) |
| JSON     | `artifacts/monitoring/pro_preset_quint_longterm_phase_t_adjusted_20260609.json`                                                               |

**OOF 系列・期間が U0 正本と異なる**ため、本起票の採否判断には使わない。長期安定性の参考とする。

---

## 3. 三モデル比較の正本情報

| 項目                       | 値                                                     |
| -------------------------- | ------------------------------------------------------ |
| experiment_id              | `phase_t_u0_three_model_full_comparison_202501_202602` |
| evaluation_set             | `full_202501_202602`                                   |
| period                     | 2025-01-01 〜 2026-02-28                               |
| race_count                 | 4013                                                   |
| horse_count                | 55446                                                  |
| race_id_alignment_verified | true                                                   |

`overlap_legacy_eval`（528 レース）は参考値のみである。

### 参照成果物

| 種別                 | パス                                                                                                                                                                |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 比較 evidence        | [`phase_t_u0_three_model_full_comparison_202501_202602.md`](phase_t_u0_three_model_full_comparison_202501_202602.md)                                                |
| 比較 JSON            | `artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json`                                                                                    |
| PRO 五束超長レビュー | [`pro_preset_quint_backtest_review_phase_t_u0_three_model_202501_202602.md`](../../review/pro_preset_quint_backtest_review_phase_t_u0_three_model_202501_202602.md) |
| 保守 U1 起票         | [`phase_t_u1_conservative_preset_redesign_entry_20260609.md`](phase_t_u1_conservative_preset_redesign_entry_20260609.md)                                            |
| 設計正本（数値）     | `src/vanguard/services/tactic_profile.py`（`_DIVERSIFY`）                                                                                                           |
| 設計意図             | [`tactic-preset-v3-design.md`](../../history/plans/tactic-preset/tactic-preset-v3-design.md) §2                                                                     |

---

## 4. 比較対象モデル

| ラベル       | candidate_id                                                                                | 備考                                      |
| ------------ | ------------------------------------------------------------------------------------------- | ----------------------------------------- |
| L1-1         | `t5_ft_pure_core_u0_snapshot_extended_top2_calibrated_v2c`                                  | 現行モデル · **分散 ablation の主評価軸** |
| v2c baseline | `t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c`                           | 確率品質基準 · U0 分散 ROI 最良           |
| v2e baseline | `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_u0_snapshot_extended_top2_calibrated_v2c` | 標準型研究候補 · 分散では最弱             |

---

## 5. 分散プリセット性能（正本 full_202501_202602）

100% 未満は元本を下回る。

### 5.1 三モデル ROI マトリクス（分散列）

| モデル       |   分散 ROI |    標準 |   保守 |    積極 |    勝負 |
| ------------ | ---------: | ------: | -----: | ------: | ------: |
| L1-1         | **98.32%** | 156.30% | 92.31% | 102.54% | 134.26% |
| v2c baseline | **99.83%** | 149.99% | 92.12% | 102.05% | 138.89% |
| v2e baseline | **96.26%** | 172.16% | 91.98% | 104.44% | 141.89% |

### 5.2 分散サマリー（L1-1 · 現行モデル）

| 指標                |         値 |
| ------------------- | ---------: |
| ROI                 |     98.32% |
| 純利益              | −14,180 円 |
| 購入レース          |       1149 |
| 購入率              |     28.63% |
| 平均点数/購入レース |       2.73 |
| 月次プラス率        |     50.00% |
| 最大DD              |      −0.36 |
| 最大連敗（レース）  |         11 |

### 5.3 三モデル分散サマリー

| モデル       | 分散 ROI | 購入率 | 平均点数 | 月次+率 | 最大DD | 最大連敗 |
| ------------ | -------: | -----: | -------: | ------: | -----: | -------: |
| L1-1         |   98.32% | 28.63% |     2.73 |  50.00% |  −0.36 |       11 |
| v2c baseline |   99.83% | 28.76% |     2.72 |  42.86% |  −0.35 |       11 |
| v2e baseline |   96.26% | 28.03% |     2.72 |  28.57% |  −0.51 |       10 |

### 5.4 解釈

- 分散 ROI は **96%〜100% の狭い帯** に収まり、三モデルで購入行動が同型である → **Layer1 差より L3-L4 設計依存**。
- v2c のみ **99.83%** とわずかに 100% 超だが、**+5pp 未満・実質元本割れ** とみなす。
- v2e は分散で **96.26%** と最弱。標準型 L1 候補を分散本線にしない判断は U0 と整合する。
- 保守 U1 完了後も、**分散は独立して 100% 以上を目指す**。

---

## 6. 分散不調の構造仮説

### 6.1 設計意図と実績のズレ

設計上、分散は **的中頻度最大化** · 主力券種 **ワイド・馬連・三連複** · 軸馬 **3〜4 頭** である（v3 design §2 · doctrine §07）。

L1-1 正本窓の券種別実績（PRO 五束レビュー）は次のとおりである。

| 券種   |     ROI | 購入数 |     純利益 |
| ------ | ------: | -----: | ---------: |
| ワイド |  98.20% |   3132 | −15,140 円 |
| 三連複 | 206.67% |      3 |    +960 円 |

**馬連・三連複がほぼ参戦しておらず、実質ワイド多点数プリセット** になっている。

「分散」の名称どおり **券種分散** が機能していない可能性が高い。

### 6.2 低オッズワイド集中（保守と同型の損失源）

L1-1 分散 · オッズ帯別 ROI（購入群）:

| オッズ帯 |        ROI | 購入数 |     純利益 |
| -------- | ---------: | -----: | ---------: |
| 〜3.0    | **91.47%** |   1984 | −46,650 円 |
| 3.0〜5.0 |    116.10% |    464 | +19,100 円 |
| 10〜20   |    103.76% |    676 |  +6,630 円 |
| 5.0〜10  |    549.33% |     11 |  +6,740 円 |

購入の **約 63%** が ≤3.0 倍ワイドに集中し、この帯だけで **−46,650 円** を失っている。

3.0 倍超ではプラス寄与がある → **低オッズワイド除外・EV 補正** は第一候補である（保守 U1 と同系統だが **分散専用で再検証**）。

### 6.3 EV 帯別（L1-1 · 購入群）

| EV帯      |        ROI | 購入数 |     純利益 |
| --------- | ---------: | -----: | ---------: |
| 1.00-1.10 |    251.38% |     20 |  +8,780 円 |
| 1.10-1.25 | **94.82%** |   1063 | −14,760 円 |
| 1.25以上  | **98.51%** |   2052 |  −8,200 円 |

EV 1.10 以上の主力帯が **いずれも 100% 未満** である。閾値を単純に上げるだけでは、低オッズワイドが残る可能性がある（保守 U1 entry §7 と同型）。

### 6.4 見送り品質（S04 · L1-1）

| 群               | 回収率 |
| ---------------- | -----: |
| 購入群           | 98.32% |
| 見送り群（仮想） | 94.28% |

U0 正本窓では **見送り < 購入** で S04 合格方向である。Phase Q 封印理由（S04 逆転）は **評価窓・モデル世代が異なる** ため、再設計完了後に **封印解除可否を別合議** する。

### 6.5 月次ブレ（L1-1）

| 月      |    ROI |  純利益 |
| ------- | -----: | ------: |
| 2025-04 | 77.53% | −13,730 |
| 2025-11 | 70.79% | −15,950 |
| 2025-12 | 61.62% | −20,880 |
| 2026-02 | 73.03% | −15,670 |

月次プラス率 50% だが、**下半期に赤字月が集中** している。ROI だけでなく月次安定性を ablation 評価に含める。

---

## 7. 現行プロファイル正本（変更前）

実装正本: `tactic_profile.py` · `_DIVERSIFY`（`pro_race_tactic=diversify`）

| 項目                      | 値                                                |
| ------------------------- | ------------------------------------------------- |
| objective_mode            | `max_hit_frequency`                               |
| selector_mode             | `greedy_marginal`                                 |
| budget_ratio              | 1.00                                              |
| ticket_slot_jpy           | 100                                               |
| max_tickets_ceiling       | 38                                                |
| min_distinct_horses / max | 3 / 7                                             |
| cover_pass_enabled        | **false**                                         |
| bet_type_weights（主）    | wide 0.39 · quinella 0.22 · trio 0.22 · show 0.09 |
| EV 加算（wide）           | primary（+0）                                     |

封印: `Q4_SEALED_TACTICS` に含まれる（本番参戦停止 · BT 参照可）。

---

## 8. Layer1 改善レーンの扱い

U0 · U1 と同様、**Layer1 追加実験は停止** する。

分散 ablation は **L1-1 OOF 固定** を原則とし、v2c / v2e は **感度確認** のみ行う。

---

## 9. 次フェーズ：diversified_preset_redesign

```text
next_phase: diversified_preset_redesign
```

### 9.1 再設計の目的

1. **ROI 100% 以上**（L1-1 · full_202501_202602）
2. **設計意図どおり券種分散**（馬連・三連複の参戦がゼロに近い状態の解消）
3. **低オッズワイド依存の低減**（≤3.0 倍集中の緩和）
4. 月次安定性・最大DD の非悪化
5. 再設計後の **Q4 封印解除可否** を evidence で判断可能にする

### 9.2 評価モデル

- **主評価**: L1-1 · `full_202501_202602`
- **副評価**: v2c baseline（同窓）· v2e baseline（副作用確認）

---

## 10. 次に実施すべき ablation 候補

優先順 A → F。各 ablation で **標準・保守（U1 v1 反映後）・積極・勝負への副作用** を必ず記録する。

### A. diversified_min_odds_wide_ablation

目的: 低オッズワイド集中（§6.2）の検証。保守 U1 と同パラメータだが **分散戦術のみ** に適用。

```text
min_odds_wide = 2.5 / 3.0 / 3.5 / 4.0
wide_min_odds_exclude_enabled = true
```

### B. diversified_wide_ev_threshold_ablation

目的: ワイド primary の EV 加算を厳格化し、薄利ワイド参戦を抑える。

```text
wide ev_threshold_add = +0.08 / +0.10 / +0.12 / +0.14
（現行 +0.00 比）
```

### C. diversified_bet_type_rebalance_ablation

目的: 券種分散の実効化。馬連・三連複の参戦を増やしワイド単独依存を下げる。

```text
bet_type_weights スイープ（wide ↓ · quinella/trio ↑）
min_tickets_gate / max_tickets_ceiling の組合せ
```

### D. diversified_ticket_cap_ablation

目的: 多点数 × 小額（100 円スロット）によるノイズ購入の抑制。

```text
ticket_slot_jpy = 100 / 150 / 200
max_tickets_ceiling = 28 / 32 / 38
```

### E. diversified_favorite_wide_ev_penalty_ablation

目的: 1 番人気含みワイドの EV 過大評価を抑える（保守 U1 B 案の分散版）。

```text
favorite_included_wide_ev_penalty = 0.95 / 0.90 / 0.85 / 0.80
```

### F. diversified_compound_ablation（第2優先）

目的: A の単独確認後、B または E を compound する。

```text
例: min_odds_wide=3.0 + wide ev_threshold_add=+0.10
```

### 共通評価指標

```text
分散 ROI · 購入率 · 購入レース数 · 平均点数
月次プラス率 · 最大DD · 最大連敗
券種別 ROI · オッズ帯別 ROI · EV帯別 ROI
見送り仮想回収（S04）· スキップ候補 ROI
他プリセットへの副作用
```

---

## 11. 採用判定基準

### 11.1 最低条件

```text
L1-1 分散 ROI が 100% 以上
または、現行比 +3pp 以上改善（98.32% → 101.32%+）
購入率が 5% 未満に崩れない（サンプル枯渇防止）
最大DD が現行（−0.36）より悪化しない
月次プラス率が 50% 以上を維持、または非悪化
S04: 見送り仮想回収 < 購入回収 を維持
標準・保守（U1 v1）・積極・勝負への副作用が許容範囲
```

### 11.2 理想条件

```text
L1-1 分散 ROI 105% 以上
購入率 15〜35%（現行 28.63% 付近を維持しつつ質改善）
月次プラス率 55% 以上
≤3.0 倍ワイド購入比率の明確な低下
馬連または三連複の購入数が現行（≈0）から有意に増加
低オッズ帯 net 損失の解消または縮小
```

### 11.3 封印解除（別判断）

```text
ablation 採用と Q4 封印解除は同一判断にしない。
ROI · S04 · 月次 · 副作用 evidence が揃った時点で封印解除合議を起票する。
本番 TOML 反映は development-posture の本番運用なし方針に従う。
```

### 11.4 注意

```text
ROI だけで採用しない。
4198 レース adjusted レビューの 109% で早期 GO しない（窓不一致）。
保守 U1 で不採用だった low_odds_wide_ev_penalty（C 案）は、分散でも第1優先にしない。
```

---

## 12. 最終判断

```yaml
decision:
  l1_model_lane: pause_additional_model_experiments
  l1_primary_evaluation: L1-1_on_full_202501_202602
  l1_sensitivity: v2c_baseline_same_window
  diversified_issue_owner: L3_L4_preset_design
  q4_sealed_status: remains_sealed_until_redesign_review
  conservative_u1_status: adopted_min_odds_wide_3_0_with_warning
  next_phase: diversified_preset_redesign
```

---

## 13. 品質ゲート

| 項目                      | 状態                                                                     |
| ------------------------- | ------------------------------------------------------------------------ |
| 数値と U0 正本の一致      | 本書 §5 は `phase_t_u0_three_model_full_comparison_202501_202602` と一致 |
| L1-1 深掘り（券種・帯別） | PRO 五束 U0 レビュー L1-1 付録と一致                                     |
| 保守 U1 との境界          | 保守 v1 は分散 ablation に自動適用しない                                 |
| Phase Q 封印              | 維持 · 解除は別合議                                                      |
| 長期 BT 4198              | 参考のみ · 採否正本ではない                                              |

---

## 14. 再現・更新

```bash
# U0 比較の再生成（数値正本の突合）
uv run task analysis:run-phase-t-u0-three-model-full-comparison -- --mode report
```

- 本記録 JSON: `artifacts/monitoring/phase_t_u2_diversified_preset_redesign_entry_20260610.json`
- 生成日: 2026-06-10
