# Phase T U2 — 分散プリセット採用候補レビュー

## 要点

- **この文書の目的**: 第一候補 compound 案を正式レビューし、分散 v1 として採用可能か判断する。
- **結論**: 第一候補は **adopt_with_warning**。封印解除は別タスク。
- **Doctrine**: 「券種分散」から「中オッズ以上の候補分散」へ再定義が必要。
- generated_at: **2026-06-09T17:51:47.306733+00:00**
- experiment_id: `phase_t_u2_diversified_preset_adoption_review`
- evaluation_set: `full_202501_202602` · race_count: **4013**

## 1. 第一候補 compound 深掘り

- ROI: **105.22%** · 購入率 **9.74%**
- 純利益: **+15,190 円**
- 現行分散比: **-14,180 円** → **+15,190 円**（改善 **+29,370 円**）
- S04: 購入 **105.22172567892747%** > 見送り **97.5800193986421%** (pass)
- 10〜20倍帯: **137.30848861283644%** (baseline 103.76%) · pass
- bootstrap 95% CI: **0.8659778346121055 〜 1.2432866581415174** · fail

### 月別 ROI

| 月      |     ROI | 購入数 | 収支(円) |
| ------- | ------: | -----: | -------: |
| 2025-01 |  95.00% |     40 |     -600 |
| 2025-02 | 101.54% |     98 |      430 |
| 2025-03 | 120.64% |     98 |    5,450 |
| 2025-04 |  81.29% |     86 |   -4,510 |
| 2025-05 |  49.66% |     70 |  -10,220 |
| 2025-06 | 100.99% |     69 |      190 |
| 2025-07 | 108.64% |     83 |    2,030 |
| 2025-08 | 168.94% |     93 |   17,510 |
| 2025-09 | 124.43% |     63 |    4,250 |
| 2025-10 | 154.56% |     79 |   12,440 |
| 2025-11 |  41.52% |     44 |   -7,310 |
| 2025-12 |  73.48% |     69 |   -5,490 |
| 2026-01 | 124.59% |     66 |    4,500 |
| 2026-02 |  82.86% |     82 |   -3,480 |

- 月次プラス率: **57.1%**
- 利益集中度警告: **False**

## 2. 標準プリセットとの重複

- レース収益相関 (baseline 分散): **0.13177030791564293**
- レース収益相関 (第一候補): **0.017036793825416337** (現行推定 0.169)
- 判定: **pass**

## 3. 感度 (v2c / v2e)

| モデル       |     ROI | 購入率 | S04     |
| ------------ | ------: | -----: | ------- |
| L1-1         | 105.22% |  9.74% | pass    |
| v2c_baseline | 100.28% |  9.54% | caution |
| v2e_baseline | 107.64% |  9.29% | pass    |

## 4. Doctrine 更新案

- 低オッズ過剰購入を避け、中オッズ以上の複数候補へ分散する選択型プリセット。券種分散ではなく、オッズ帯・候補分散を主目的とする。

## 5. 品質ゲート

- race_count_4013: **PASS**
- race_id_alignment: **PASS**
- evidence_md_generated: **PASS**
- detail_json_generated: **PASS**
- no_layer1_change: **PASS**
- no_live_unseal: **PASS**
- tests_pass_status_resolved: **PASS**

## 6. 最終判断

```yaml
decision:
  next_phase: "diversified_preset_unseal_review"
  primary_candidate:
    {
      "name": "compound_mow_2_5_ev_0_10",
      "decision": "adopt_with_warning",
      "reasons":
        [
          "純利益 +15,190 円 — 現行分散 -14,180 円から黒字化",
          "ROI 105%超・S04 OK・最大DD改善",
          "10〜20倍帯 ROI 137.3% — baseline 103.8% を上回る",
        ],
      "cautions":
        [
          "購入率 9.7% — 高参戦型から選択型へ性格変更",
          "bootstrap CI が 1.0 未満または不安定",
        ],
    }
  fallback_candidate:
    {
      "name": "e_favorite_penalty_0_95",
      "decision": "keep_as_backup",
      "reasons": ["ROI 100.62%", "購入率 26.7%"],
    }
  standard_overlap:
    {
      "correlation_current_estimate": 0.169,
      "correlation_candidate": 0.017036793825416337,
      "correlation_baseline_diversified": 0.13177030791564293,
      "overlap_judgement": "pass",
      "notes": ["None"],
    }
  ten_to_twenty_band:
    {
      "baseline_roi_pct": 103.76,
      "candidate_roi_pct": 137.30848861283644,
      "judgement": "pass",
      "notes": ["n_bets=175", "profit=18020"],
    }
  s04:
    {
      "purchased_roi_pct": 105.22172567892747,
      "skipped_virtual_roi_pct": 97.5800193986421,
      "judgement": "pass",
    }
  bootstrap:
    {
      "ci_lower": 0.8659778346121055,
      "ci_upper": 1.2432866581415174,
      "probability_mean_race_roi_above_1_0": 0.668,
      "judgement": "fail",
    }
  doctrine_update:
    {
      "required": true,
      "recommended_definition": "低オッズ過剰購入を避け、中オッズ以上の複数候補へ分散する選択型プリセット。券種分散ではなく、オッズ帯・候補分散を主目的とする。",
    }
  q4_unseal_review:
    { "should_start": true, "reason": ["第一候補が adopt 系かつ S04 OK"] }
  production_apply: { "allowed_in_this_task": false }
  sensitivity_models:
    [
      {
        "model_key": "L1-1",
        "roi": 1.0522172567892747,
        "roi_pct": 105.22172567892747,
        "purchase_rate": 0.09743334163967107,
        "max_drawdown": -0.23041432130663467,
        "monthly_positive_rate": 0.5714285714285714,
        "s04_judgement": "pass",
      },
      {
        "model_key": "v2c_baseline",
        "roi": 1.0028311779098218,
        "roi_pct": 100.28311779098217,
        "purchase_rate": 0.0954398205831049,
        "max_drawdown": -0.28340118430792005,
        "monthly_positive_rate": 0.5714285714285714,
        "s04_judgement": "caution",
      },
      {
        "model_key": "v2e_baseline",
        "roi": 1.0763813651137595,
        "roi_pct": 107.63813651137595,
        "purchase_rate": 0.0929479192623972,
        "max_drawdown": -0.2634398316433901,
        "monthly_positive_rate": 0.42857142857142855,
        "s04_judgement": "pass",
      },
    ]
```
