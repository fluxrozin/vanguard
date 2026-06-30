# PATB-3 別券種 PG-7 再監査 — 実行記録 — 2026-06-25

**親計画**: [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)  
**合議**: [stage1_preset_pattern_b_council_minutes_20260625.md](./stage1_preset_pattern_b_council_minutes_20260625.md)  
**本番 TOML 自動反映**: **禁止**（継続）

## 要点

- **結論**: PG-7 パイプライン（T17 ベースライン · ROI Optuna 80 · ゲート回復 80）を **完走**したが、Phase 2 Done（D1 ROI ≥100%）は **未達**
- **最良組み合わせ（現時点）**: MILP **trial #17** + 購入後ゲート **#77** → ROI **87.0%** · 購入率 **10.7%** · vs 標準 Jaccard **2.5%**
- **ブロッカー**: PG-7 ツールの G-CORR 基準は **FPA009 標準**（910 bets）— 計画の **堅実標準**（steady · 315 bets）と **不一致**（合議で次手を決める）

---

## 1. ベースライン — PG-7 trial #17 全窓

| 項目     | 値                                                                                                                                                                                               |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| コマンド | `uv run task analysis:stage1-deploy-defensive-decouple-full-window-eval -- --output-root artifacts/monitoring/stage1_patb3_defensive_pg7 --output-json-name patb3_baseline_t17_full_window.json` |
| JSON     | `artifacts/monitoring/stage1_patb3_defensive_pg7/patb3_baseline_t17_full_window.json`                                                                                                            |

| 指標            |        値 | Phase 2 閾値 |
| --------------- | --------: | ------------ |
| ROI 全体        | **76.7%** | ≥ 100% (D1)  |
| 購入率          | **12.5%** | 10〜14% (D2) |
| vs 標準 Jaccard |  **2.2%** | < 40% (D3)   |
| 収益相関 \|r\|  | **0.113** | < 0.4 (D5)   |
| G-CORR（PG-7）  |    **✅** | —            |
| Tier            |     **A** | —            |

**旧別券種（独立性監査）との対比**

| 経路                    |    ROI | 購入率 | vs 堅実 Jaccard |
| ----------------------- | -----: | -----: | --------------: |
| 旧 remediation+ゲート   | 304.1% |  1.61% |           25.4% |
| PG-7 T17 全窓（本実行） |  76.7% | 12.46% |          2.2%\* |

\* PG-7 側の「標準」は FPA009 スロット（910 bets · ROI 72.8%）— 堅実 steady ではない。

---

## 2. ROI 回復 Optuna（hard G-CORR reject）

| 項目       | 値                                                                                                                                                                                |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コマンド   | `uv run task analysis:stage1-deploy-pg7-defensive-roi-recovery-optuna -- --output-root artifacts/monitoring/stage1_patb3_defensive_pg7 --hard-gcorr-reject --trials 80 --seed 43` |
| warm-start | decouple trial **#17**                                                                                                                                                            |
| trials     | **80**                                                                                                                                                                            |
| JSON       | `artifacts/monitoring/stage1_patb3_defensive_pg7/pg7_defensive_roi_recovery_optuna_hard_gcorr.json`                                                                               |

| 指標                    | ref #17（全窓） | **best #59**（全窓） |
| ----------------------- | --------------: | -------------------: |
| ROI                     |           76.7% |            **64.1%** |
| 購入率                  |           12.5% |             **8.8%** |
| 探索窓 ROI（500 races） |           75.1% |            **96.1%** |
| G-CORR                  |              ✅ |                   ✅ |
| g_band（10〜14%）       |              ✅ |                   ❌ |

- **所見**: 探索窓では ROI 改善に見えたが、**全窓では baseline #17 を下回る** — 過学習的な窓依存

---

## 3. 購入後ゲート回復（T17 キャッシュ）

| 項目     | 値                                                                                                                                                                                                                                                                                                  |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コマンド | `uv run task analysis:stage1-deploy-pg7-defensive-gate-recovery -- --cache-root artifacts/monitoring/stage1_patb3_defensive_pg7/defensive_decouple_purchased_cache --output-root artifacts/monitoring/stage1_patb3_defensive_pg7 --output-json-name patb3_gate_recovery.json --trials 80 --seed 43` |
| JSON     | `artifacts/monitoring/stage1_patb3_defensive_pg7/patb3_gate_recovery.json`                                                                                                                                                                                                                          |

| 指標            | ゲートなし (#17) | **best gate #77** | Phase 2 |
| --------------- | ---------------: | ----------------: | ------- |
| ROI             |            76.7% |         **87.0%** | D1 ❌   |
| 購入率          |           12.46% |        **10.70%** | D2 ✅   |
| vs 標準 Jaccard |             2.2% |          **2.5%** | D3 ✅   |
| G-CORR          |          null/❌ |                ❌ | —       |
| Δ ROI           |                — |       **+10.3pp** | —       |

**ゲート #77 主要軸**

- `halt_month_08`: true · `stake_scale_month_08`: 0.0
- `exclude_odds_5_10`: true · `exclude_odds_20_plus`: true
- `apply_mode`: global

---

## 4. Phase 2 Done 判定

| #   | 条件                  | 結果   | 備考                               |
| --- | --------------------- | ------ | ---------------------------------- |
| D1  | 別券種 ROI ≥ 100%     | **❌** | 最良 87.0%（#17 + gate #77）       |
| D2  | 購入率 10〜14%        | **✅** | 10.7%                              |
| D3  | vs 標準 Jaccard < 40% | **✅** | 2.5%（FPA009 標準基準）            |
| D4  | vs 参戦 Jaccard < 40% | **—**  | 参戦 #79 hybrid との再計測は未実施 |
| D5  | \|収益相関\| < 0.4    | **✅** | baseline T17: \|r\|=0.113          |

**Tier 判定**: **—**（Done 未達）· Shadow manifest **不変**

---

## 5. 既知ギャップ · 次手

| #   | 課題                                                                | 提案                                                                     |
| --- | ------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| G1  | PG-7 G-CORR が **FPA009 標準**固定 — 堅実 steady と乖離             | `collect_baseline_standard_purchased` を steady 正本へ差し替え後に再実行 |
| G2  | ROI Optuna 全窓が baseline を下回る                                 | 探索窓拡大 · スコア関数見直し · または gate 主軸で ROI 追求継続          |
| G3  | 旧別券種（304% ROI · 1.6% PR）は **標準の部分集合** — 独立性監査 S1 | PG-7 decouple は **脱却済**（Jaccard 2%台）だが ROI が犠牲               |
| G4  | Phase 2 停止条件 S2（ROI vs G-CORR トレードオフ）                   | 現状 **Tier A 限定採用**の合議は **時期尚早**（D1 未達）                 |

**推奨次アクション（合議）**

1. **G1 修正**（堅実標準ベース PG-7）を PATB-3b として起票 · 再監査
2. 参戦 #79 固定のまま **別券種 vs 参戦** 独立性を P3 round で横断計測
3. ROI ≥100% が 80 trial 追加でも改善しない場合 → 計画 **S1/S2** へエスカレーション

---

## 6. 成果物一覧

| ファイル                                                                                            | 内容                  |
| --------------------------------------------------------------------------------------------------- | --------------------- |
| `artifacts/monitoring/stage1_patb3_defensive_pg7/patb3_baseline_t17_full_window.json`               | T17 全窓 · キャッシュ |
| `artifacts/monitoring/stage1_patb3_defensive_pg7/pg7_defensive_roi_recovery_optuna_hard_gcorr.json` | ROI Optuna 80 trials  |
| `artifacts/monitoring/stage1_patb3_defensive_pg7/patb3_gate_recovery.json`                          | ゲート回復 best #77   |
| `artifacts/monitoring/stage1_patb3_defensive_pg7/defensive_decouple_purchased_cache/*.csv`          | 購入 CSV キャッシュ   |
