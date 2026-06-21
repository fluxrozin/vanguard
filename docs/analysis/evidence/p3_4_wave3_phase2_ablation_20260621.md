# P3-4 第3波 — Phase 2 Layer1 ablation — 2026-06-21

## 要点

- **判定**: Phase 2 **完走** — **tier_s = 1**（W3-C5 マイニング予測列）
- **本番 TOML 変更**: **なし** — 主系昇格は **Phase 3 別合議**
- **正本 JSON**: `artifacts/monitoring/p3_4_wave3_layer1_ablation/p3_4_wave3_ablation_results.json`

Related: [`p3_4_wave3_entry_plan_20260620.md`](../plans/p3_4_wave3_entry_plan_20260620.md) · [`p3_4_wave3_candidate_mapping_20260620.md`](./p3_4_wave3_candidate_mapping_20260620.md)

---

## 1. 実行

```bash
uv run task analysis:p3-4-wave3-layer1-ablation-inventory
uv run python scripts/run_p3_4_wave3_layer1_ablation.py --skip-baseline
```

| 項目     | 値                                               |
| -------- | ------------------------------------------------ |
| baseline | `exp_ai_pr01_baseline/20260619-142714`（再利用） |
| 候補 BT  | **5 本**（W3-C1〜C5）                            |
| 所要     | 約 **6.5 時間**（候補 5 × WF 9 fold）            |

---

## 2. Stage A 結果

成功基準: logloss **≥1% 相対改善** · NDCG@3 悪化 **≤0.01**

| ID        | ablation           | logloss    | Δ rel      | NDCG@3     | Δ NDCG      | 判定     |
| --------- | ------------------ | ---------- | ---------- | ---------- | ----------- | -------- |
| baseline  | —                  | **0.2304** | —          | **0.4372** | —           | —        |
| W3-C1     | prev_k パイロット  | 0.2302     | +0.10%     | 0.4407     | +0.0035     | **FAIL** |
| W3-C2     | 種牡 PiT           | 0.2304     | +0.01%     | 0.4381     | +0.0009     | **FAIL** |
| W3-C3     | expanded           | 0.2308     | −0.17%     | 0.4358     | −0.0014     | **FAIL** |
| W3-C4     | cross              | 0.2309     | −0.20%     | 0.4351     | −0.0022     | **FAIL** |
| **W3-C5** | **マイニング予測** | **0.2251** | **+2.32%** | **0.4525** | **+0.0152** | **PASS** |

---

## 3. tier_s 候補（W3-C5）

| 項目             | 値                                                                                      |
| ---------------- | --------------------------------------------------------------------------------------- |
| TOML             | `artifacts/monitoring/p3_4_wave3_layer1_ablation/configs/w3-c5_mining_predictions.toml` |
| run_dir          | `artifacts/backtest/p3_4_wave3_w3-c5_mining_predictions/20260621-054926/`               |
| 差分             | `include_mining=true` · `include_mining_predictions=true`                               |
| logloss 相対改善 | **2.32%**（基準 1% 超）                                                                 |
| NDCG@3           | 悪化なし（改善 +0.015）                                                                 |

---

## 4. レーン判定

| 項目     | 状態                                                             |
| -------- | ---------------------------------------------------------------- |
| Phase 2  | **closed**                                                       |
| Phase 3  | **closed** — [minutes](./p3_4_wave3_council_minutes_20260621.md) |
| tier_s   | **1 件**（W3-C5 · shadow 採用）                                  |
| 主系昇格 | **延期** — 別合議                                                |
| 本番反映 | **禁止**                                                         |

---

## 5. 次アクション（Phase 3）

1. W3-C5 の **seed 感度** · **Stage B ROI 参考**（任意）
2. **採否合議** — 層 A Gate 非代替
3. shortlist 新列の **ローダ実装** が必要な候補は別レーン（今回 5 件は既存フラグのみ）

---

## 6. 更新履歴

| 日付       | 内容                               |
| ---------- | ---------------------------------- |
| 2026-06-21 | 初版 — Phase 2 完走 · W3-C5 tier_s |
