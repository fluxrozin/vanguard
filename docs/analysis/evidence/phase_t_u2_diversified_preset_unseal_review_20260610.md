# Phase T U2 — 分散プリセット Q4 封印解除レビュー

## 要点（executive summary）

- **結論**: `unseal_with_monitoring` — 第一候補 `compound_mow_2_5_ev_0_10` を監視付きで封印解除可能と判断する。
- **本タスクの範囲**: レビューと evidence 記録のみ。本番 TOML 反映・コード封印解除は別タスク。
- **Doctrine**: 「券種分散」から「中オッズ以上の候補分散」へ更新が必須。

- generated_at: **2026-06-09T18:56:52.665896+00:00**
- experiment_id: `phase_t_u2_diversified_preset_unseal_review`
- evaluation_set: `full_202501_202602` · race_count: **4013**

## 1. 現在の Q4 封印状態

- 対象: **diversify**（分散プリセット）
- コード: `Q4_SEALED_TACTICS` に含まれる（`tactic_profile.py`）
- 歴史的理由: Phase Q — **見送り仮想回収 > 購入回収**（S04 逆転）
- コード上 sealed 確認: **False**

## 2. 候補サマリー

- 候補: **compound_mow_2_5_ev_0_10**
- パラメータ: `min_odds_wide=2.5`, `wide_ev_threshold_add=0.10`
- 採用レビュー判断: **adopt_with_warning**
- ROI: **105.22%** · 純利益 **15,190 円**
- 参戦率: **9.74%** · 購入レース **391**

## 3. 採用レビュー evidence（参照）

- 正本 JSON: `artifacts/monitoring/phase_t_u2_diversified_preset_adoption_review_20260610.json`
- 正本 MD: `docs/analysis/evidence/phase_t_u2_diversified_preset_adoption_review_20260610.md`

## 4. 封印解除に向けた肯定材料

### 4.1 ROI・純利益

- 現行分散: ROI **98.32%** · 純利益 **-14,180 円**
- 第一候補: ROI **105.22%** · 純利益 **15,190 円**

### 4.2 S04 回復

- 購入 ROI: **105.22%**
- 見送り仮想 ROI: **97.58%**
- 差: **7.64 pt** · 判定 **pass**

A単独では低オッズ除外で購入品質は上がるが、見送り群に「3倍超で EV をわずかに通らなかった良質候補」が残り S04 が崩れる。compound では `wide_ev_threshold_add=0.10` により薄い EV 帯が除外され、見送り群の質が下がって分離が回復する。

### 4.3 10〜20倍帯

- baseline: **103.76%** · A単独(2.5): **97.29%** · compound: **137.31%**
- compound は中オッズ帯で質の高い候補を選別している設計メカニズムの肯定材料。

### 4.4 標準プリセットとの独立性

- レース収益相関: **0.017**（現行推定 0.169 · 現行分散↔標準 0.132）
- Jaccard: **0.070** · チケット完全一致: **0 件**

### 4.5 ポートフォリオ効果

- 標準+第一候補 ROI: **138.68%** · 月次プラス率 **64.3%**

### 4.6 リスク改善

- 最大DD: **-0.3583** → **-0.2304**
- 月次プラス率: **50.0%** → **57.1%**

## 5. 警告材料

### 5.1 Bootstrap 不確実性

- 95% CI: **0.866 〜 1.243**
- P(平均レース ROI > 100%): **0.668** · 判定 **fail**
- バックテスト黒字でも真の ROI > 100% と断定できる統計的確信は不足。accumulate 監視が必要。

### 5.2 参戦率の性格変更

- **28.63%** → **9.74%**
- 高参戦・多点数型から、中オッズ以上の選択型へ変更。低ボラティリティ保証ではない。

### 5.3 月次ボラティリティ

- 月次プラス率: **57.1%**（現行より改善だが毎月黒字ではない）

### 5.4 v2c baseline S04 caution

- v2c ROI: **100.28%** · S04: **caution**
- L1 を v2c 系へ切替える場合は分散 v1 の S04 再判定を必須とする。

## 6. Doctrine 更新（必須）

- 旧: 的中頻度最大化・券種分散
- 新: **低オッズ過剰購入を避け、中オッズ以上の複数候補へ分散する選択型プリセット。券種分散ではなく、オッズ帯・候補分散を主目的とする。**
- 券種リバランス(C) は構造的に馬連・三連複を回復できなかった。

## 7. 監視計画

- 必須: **True**
- accumulate チェックポイント: **[100, 200, 300, 500]** 購入レース
- 最終確認目標: **1000** 購入レース

### 必須監視指標

- live_or_shadow_roi
- cumulative_profit_jpy
- purchase_count
- purchase_rate
- avg_tickets_per_purchase_race
- rolling_max_drawdown
- monthly_positive_rate
- worst_month_roi
- max_losing_streak
- purchased_roi
- skipped_virtual_roi
- s04_margin
- 10_to_20_band_roi
- low_odds_wide_share
- standard_profit_correlation
- exact_ticket_overlap_with_standard
- v2c_s04_margin_if_available
- L1_model_key

### 推奨アラート

- cumulative_purchase_races >= 100 and live_roi < 90%
- cumulative_purchase_races >= 200 and live_roi < 95%
- cumulative_purchase_races >= 300 and live_roi < 100%
- s04_margin <= 0
- rolling_max_drawdown_worse_than_baseline_candidate (-0.2304)
- standard_profit_correlation > 0.30
- 10_to_20_band_roi < 95%
- L1_model_changed_without_re_review

## 8. fallback 候補方針

- 候補: **e_favorite_penalty_0_95** · status: **keep_as_backup**
- 第一候補の live 監視で ROI/S04/相関/参戦率に問題が出た場合に切替または再レビュー。

## 9. 最終判断

```yaml
decision:
  {
    "phase": "phase_t_u2_diversified_preset_unseal_review",
    "candidate":
      {
        "name": "compound_mow_2_5_ev_0_10",
        "params": { "min_odds_wide": 2.5, "wide_ev_threshold_add": 0.1 },
        "adoption_review_decision": "adopt_with_warning",
      },
    "q4_seal":
      {
        "decision": "unseal_with_monitoring",
        "remove_from_Q4_SEALED_TACTICS": true,
        "code_change_in_this_task": false,
        "reason":
          [
            "ROI 105.22%・純利益 +15,190 円 — 現行分散の元本割れから黒字化",
            "S04 pass — 購入 105.22% > 見送り 97.58% (Phase Q 封印理由の解消方向)",
            "10〜20倍帯 ROI 137.31% — 設計メカニズムの肯定材料",
            "標準との収益相関 0.017 — 役割重複なし",
          ],
        "warnings":
          [
            "bootstrap CI 下限 0.866 < 1.0 — P(ROI>100%)=0.668 で統計的不確実性が残る",
            "v2c_baseline で S04 caution — L1 変更時は再レビュー必須",
            "購入率 9.7% — 高参戦型から選択型へ性格変更",
            "bootstrap CI が 1.0 未満または不安定",
          ],
        "current_sealed_in_code": false,
        "Q4_SEALED_TACTICS_snapshot": [],
      },
    "production_apply":
      {
        "allowed_in_this_task": false,
        "next_task_required": true,
        "notes":
          [
            "本番 TOML 反映・実運用有効化は別タスク",
            "Q4_SEALED_TACTICS からの除去は 2026-06-10 コード反映済み",
          ],
      },
    "monitoring":
      {
        "required": true,
        "metrics":
          [
            "live_or_shadow_roi",
            "cumulative_profit_jpy",
            "purchase_count",
            "purchase_rate",
            "avg_tickets_per_purchase_race",
            "rolling_max_drawdown",
            "monthly_positive_rate",
            "worst_month_roi",
            "max_losing_streak",
            "purchased_roi",
            "skipped_virtual_roi",
            "s04_margin",
            "10_to_20_band_roi",
            "low_odds_wide_share",
            "standard_profit_correlation",
            "exact_ticket_overlap_with_standard",
            "v2c_s04_margin_if_available",
            "L1_model_key",
          ],
        "alert_conditions":
          [
            "cumulative_purchase_races >= 100 and live_roi < 90%",
            "cumulative_purchase_races >= 200 and live_roi < 95%",
            "cumulative_purchase_races >= 300 and live_roi < 100%",
            "s04_margin <= 0",
            "rolling_max_drawdown_worse_than_baseline_candidate (-0.2304)",
            "standard_profit_correlation > 0.30",
            "10_to_20_band_roi < 95%",
            "L1_model_changed_without_re_review",
          ],
        "accumulate_checkpoints": [100, 200, 300, 500],
        "final_confirmation_target": 1000,
      },
    "doctrine_update":
      {
        "required": true,
        "old_definition": "的中頻度最大化・ワイド/馬連/三連複を使った券種分散プリセット",
        "recommended_definition": "低オッズ過剰購入を避け、中オッズ以上の複数候補へ分散する選択型プリセット。券種分散ではなく、オッズ帯・候補分散を主目的とする。",
        "future_revisit_conditions":
          [
            "pair_probability_model_added",
            "trio_probability_model_added",
            "combo_ev_calibration_added",
            "GNN_or_pairwise_interaction_model_added",
          ],
      },
    "fallback_candidate":
      {
        "name": "e_favorite_penalty_0_95",
        "status": "keep_as_backup",
        "reason":
          [
            "ROI 100.62%",
            "購入率 26.7%",
            "第一候補の live 監視で問題が出た場合の切替候補",
          ],
        "fallback_triggers":
          [
            "primary_candidate_live_roi_underperforms",
            "primary_candidate_s04_margin_turns_negative",
            "primary_candidate_standard_correlation_increases_too_much",
            "primary_candidate_purchase_rate_too_low_for_operational_need",
          ],
      },
    "l1_model_change_policy":
      {
        "re_review_required_if_l1_changes": true,
        "specific_watch":
          ["v2c_s04_margin", "v2c_skipped_virtual_roi", "v2c_purchased_roi"],
      },
    "cautions":
      [
        "bootstrap CI 下限 0.866 < 1.0 — P(ROI>100%)=0.668 で統計的不確実性が残る",
        "v2c_baseline で S04 caution — L1 変更時は再レビュー必須",
        "購入率 9.7% — 高参戦型から選択型へ性格変更",
        "bootstrap CI が 1.0 未満または不安定",
      ],
  }
```

## 10. 品質ゲート

- adoption_review_evidence_loaded: **PASS**
- race_count_4013: **PASS**
- no_layer1_change: **PASS**
- no_production_toml_apply: **PASS**
- no_live_betting_enablement: **PASS**
- q4_seal_decision_is_review_only_or_code_diff_separated: **PASS**
- doctrine_update_required_flag_recorded: **PASS**
- monitoring_plan_recorded: **PASS**
- evidence_md_generated: **PASS**
- detail_json_generated: **PASS**
- tests_pass_status_resolved: **PASS**
