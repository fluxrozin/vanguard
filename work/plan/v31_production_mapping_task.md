# Task: v3.1 D6/D3 の本番パイプライン写像

Status: **parity 通過 · legacy §10.1 NG · t6-native §10.1 PASS · D6 ROI 未達 (Phase N NG クローズ)**  
Related: [`standard_v3_adoption_assessment_20260602.md`](../../docs/analysis/evidence/standard_v3_adoption_assessment_20260602.md) · [`layer1_t6_n4_gate_decision_20260603.md`](../../docs/analysis/evidence/layer1_t6_n4_gate_decision_20260603.md)

---

## 目的

実験パイプラインで有効だった v3.1 フィルタを、本番 MILP 経路へ写像する。

---

## 対象プロファイル

| 実験 ID | 推奨名称                | 位置づけ                                              |
| ------- | ----------------------- | ----------------------------------------------------- |
| D6      | `standard_v31_balanced` | 次期標準候補（**Primary · parity 最初の合格ライン**） |
| D3      | `standard_v31_strict`   | 厳選候補（Secondary）                                 |

実装: `src/vanguard/analysis/v31_production_preset.py`

---

## フィルタ適用順（固定）

```
候補生成 → EV 閾値 → 低オッズ除外 → EV 1.10–1.25 除外 → bet_type_min_eri → gate/selector → MILP → stake → 決済
```

フィルタは **MILP 前** に適用する (`standard_v3_ablation.simulate_v3_ablation_on_dataframe` 経路)。

---

## D6 gate 微緩和（standard_v31_balanced 中核仕様）

| パラメータ                    | 値  |
| ----------------------------- | --- |
| min_tickets_gate              | 3   |
| min_total_expected_profit_jpy | 400 |
| objective_or_hit_weight       | 450 |

D3 (`standard_v31_strict`) は v3_defaults gate を維持し、D6 と混ぜない。

---

## 実装タスク

| Task | 内容                                                                | 状態                                  |
| ---- | ------------------------------------------------------------------- | ------------------------------------- |
| 1    | 本番プリセット `standard_v31_balanced` / `standard_v31_strict` 追加 | ✅                                    |
| 2    | D6/D3 フィルタを本番候補生成経路に写す                              | ✅ (ablation collect 経由)            |
| 3    | フィルタ後候補を MILP spec に渡す                                   | ✅                                    |
| 4    | selector_mode・候補数・見送り理由ログ                               | ✅ (parity artifact)                  |
| 5    | experiment ↔ production parity レポート                             | ✅ CLI 追加                           |
| 6    | D6 parity 確認                                                      | ✅ `parity_passed=true`               |
| 7    | D3 parity 確認                                                      | ✅ `parity_passed=true`               |
| 8    | parity 通過後 §10.1 監査                                            | ✅ 実施 — **NG (確定寄り odds 依存)** |

---

## parity 実行

```bash
# Primary: D6
uv run task analysis:build-v31-production-parity-d6

# Secondary: D3 (D6 合格後)
uv run task analysis:build-v31-production-parity-d3
```

正本 JSON:

- `artifacts/monitoring/v31_production_parity_d6_20260602.json`
- `artifacts/monitoring/v31_production_parity_d3_20260602.json`

---

## 完了条件

実験 BT と本番近似 BT で、以下が **許容誤差内で一致** すること。

| 項目           | 許容     |
| -------------- | -------- |
| 購入レース数   | 完全一致 |
| 購入率         | ±0.1pt   |
| 総購入額       | 完全一致 |
| ROI            | ±0.3pt   |
| 純利益         | ±100円   |
| 券種別購入数   | 完全一致 |
| 見送り理由ログ | 完全一致 |

---

## 実装確認項目

- 低オッズ除外条件
- EV 1.10–1.25 除外条件
- `bet_type_min_eri`
- gate 微緩和条件（D6 のみ）
- MILP spec への反映
- `collect` / `_select_filtered_tickets` 経路の整合
- 100円単位制約
- 1レース予算 3,000円
- 見送り理由ログ
- selector_mode 差分ログ

---

## 参照実装

- `src/vanguard/analysis/v31_production_preset.py` — プリセット定義
- `src/vanguard/analysis/v31_production_pipeline.py` — parity 検証
- `src/vanguard/analysis/standard_v3_phase_d.py` — D3/D6 プロファイル正本
- `src/vanguard/analysis/standard_v3_ablation.py` — フィルタ / selector 経路
- `scripts/build_v31_production_parity_report.py`

---

## 前提

本タスクは **v3.1 条件付き Go** の下で実施する。  
設計監査（§10.1）および窓別ロバスト性確認が完了するまで、**即時本番標準化は行わない**。

---

## まだやらないこと

- D7/D8 等の追加チューニング
- gate 再探索
- ワイド条件再調整
- 購入率拡大調整
- UI 表示確定

**D6/D3 parity が通るまで** 上記に進まない。

---

## §10.1 設計監査

### legacy 窓（2026-06-02 · 履歴正本）

- [`standard_v31_design_audit_20260602.md`](../../docs/analysis/evidence/standard_v31_design_audit_20260602.md)
- `artifacts/monitoring/standard_v31_design_audit_20260602.json`

**判定: NG (オッズ時刻)** — OOF `odds` 列が確定寄りオッズ由来。  
**次工程**: Phase E → F → G（t6-native 経路）— **完了済み**。

### t6-native 窓（2026-06-03 · 現行正本）

- [`standard_v31_design_audit_t6_native_g2_20260603.md`](../../docs/analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md)
- `artifacts/monitoring/standard_v31_design_audit_t6_native_g2_20260603.json`（生成元: G2 batch）

**判定: PASS** — E1b-full 済み · pre_race_odds_t6 契約。  
**D6 ROI ゲート未達（87.86%）** — freeze / 本番採用 **禁止** · Phase N **`phase_n_closed_ng`** 確定（[`layer1_t6_n4_gate_decision_20260603.md`](../../docs/analysis/evidence/layer1_t6_n4_gate_decision_20260603.md)）。

再生成（legacy 窓のみ）:

```bash
uv run task analysis:build-standard-v31-design-audit
```
