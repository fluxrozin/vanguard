# standard vs v3 採用判定 — 暫定メモ (draft · superseded)

Status: **superseded** → 正本: [`standard_v3_adoption_assessment_20260602.md`](./standard_v3_adoption_assessment_20260602.md)  
関連: [`standard_v3_longterm_comparison_20260602.md`](./standard_v3_longterm_comparison_20260602.md) · [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md)

> 本ファイルは正本化前の作業メモである。採用判定は正本を参照すること。

---

## 現時点の暫定判定

v3 は現行標準より **ROI・DD・購入点数帯・見送り品質** で優位である（OOF 長期 BT · 実験 greedy 経路）。

ただし、以下が **未分解** のため **本番標準化は No-Go** とする。

| 未分解要因 | 内容                                                   |
| ---------- | ------------------------------------------------------ |
| selector   | 標準=milp、v3=greedy（+ v3 のみ enforce_tactic_gates） |
| 券種構造   | 合算プラスは馬単寄与が大きく、ワイド等は赤字           |
| 窓別       | 2023_2024 は v3 が ROI/利益で負け、2024_2025 依存      |
| 本番経路   | v3 + MILP の性能未確認                                 |

---

## 本番標準化の解除条件

1. **券種アブレーション (A0–A6)** で馬単依存・ワイド赤字・低オッズ/EV 帯の扱いを確定する
2. **4 セル selector 分解** で `v3 + MILP` の性能を確認する（本番近似の核心）
3. **窓別** で 2023_2024 負けの扱いを合議で評価する
4. **指南書 §10.1** の設計監査（未来情報・オッズ時刻・除外返還）を通す

---

## 実行バックログ（Phase A / B）

### Phase A — 券種・帯別アブレーション

| ID  | 実験                             | 目的                             | 優先度 |
| --- | -------------------------------- | -------------------------------- | ------ |
| A0  | v3 全券種再現                    | 現行 v3 の再現性確認             | 必須   |
| A1  | 馬単のみ                         | 利益源が馬単単独で成立するか     | 必須   |
| A2  | 馬単 + 単勝                      | 単勝が DD 抑制・補助利益に効くか | 高     |
| A3  | 馬単 + ワイド                    | ワイドが DD 抑制に効くか         | 高     |
| A4  | ワイド除外                       | ROI 改善 vs DD 悪化              | 必須   |
| A5  | 低オッズ除外（〜3.0 / 3.0〜5.0） | 帯別赤字除去                     | 必須   |
| A6  | EV 1.10–1.25 除外                | 弱 EV 帯除去（A5 とは独立）      | 高     |

```bash
uv run task analysis:build-standard-v3-ablation-batch
```

正本 JSON: `artifacts/monitoring/standard_v3_ablation_batch_20260602.json`

### Phase B — 4 セル selector 分解

| セル              | 意味              | 判定上の重要性         |
| ----------------- | ----------------- | ---------------------- |
| standard + MILP   | 現行標準再現      | ベースライン           |
| standard + greedy | selector 差の抽出 | MILP 側問題の切り分け  |
| v3 + greedy       | 現行 v3 再現      | 現状の勝ち筋           |
| v3 + MILP         | 本番近似          | **本番採用可否の核心** |

```bash
uv run task analysis:build-standard-v3-selector-matrix
```

正本 JSON: `artifacts/monitoring/standard_v3_selector_matrix_20260602.json`

---

## v3.1 の方向性（暫定）

購入率拡大より先に、以下を優先する。

- 低オッズ帯の抑制（A5）
- ワイド採用条件の見直し（A3/A4）
- EV 1.10–1.25 帯の再評価（A6）
- 馬単依存の純度確認（A1）

購入率を上げるチューニングは、上記の構造修正後に実施する。

---

## Phase A/B 実行結果（2026-06-03 · 暫定）

正本 JSON:

- Phase A: `artifacts/monitoring/standard_v3_ablation_batch_20260602.json`
- Phase B: `artifacts/monitoring/standard_v3_selector_matrix_20260602.json`

### Phase A サマリ（合算・OOF 4198 レース）

| ID  |    ROI |  純利益 | 購入率 | 購入レース | 所見                              |
| --- | -----: | ------: | -----: | ---------: | --------------------------------- |
| A0  | 103.7% | +22,770 |   6.0% |        250 | 既存 v3 再現 OK                   |
| A1  | 104.5% | +45,440 |  10.1% |        422 | 馬単のみでも成立（gate 緩和付き） |
| A2  |  86.8% |  -3,180 |   0.2% |         10 | 単勝追加はサンプル不足            |
| A3  | 142.4% | +50,860 |   1.2% |         50 | 馬単+ワイドは高 ROI だが購入少    |
| A4  |  75.3% | -18,510 |   0.7% |         31 | ワイド除外は合算悪化              |
| A5  | 113.4% | +46,950 |   3.4% |        143 | 低オッズ除外は改善                |
| A6  | 106.6% | +32,150 |   4.7% |        197 | EV 1.10-1.25 除外は改善           |

A1 は **min_tickets_gate=1** に緩和しないと v3 ゲートで全見送りになる点に注意する。

### Phase B サマリ（4 セル）

| セル              |    ROI |   純利益 | 購入率 | 判定メモ                       |
| ----------------- | -----: | -------: | -----: | ------------------------------ |
| standard + MILP   |  89.0% | -198,110 |  23.2% | 現行標準                       |
| standard + greedy |  89.0% | -198,110 |  23.2% | **MILP と同一**（標準 preset） |
| v3 + greedy       | 103.7% |  +22,770 |   6.0% | 現行 v3                        |
| v3 + MILP         |  90.4% |  -61,220 |   6.2% | **本番近似で崩れる**           |

**暫定結論**: v3 の優位は **greedy + tactic_gates 前提**。`v3 + MILP` では ROI/利益が A0 比で大幅悪化するため、**本番標準化 No-Go は維持**する。

---

## Phase D — v3.1 統合プロファイル長期 BT（2026-06-03）

```bash
uv run task analysis:build-standard-v3-phase-d-batch
```

正本 JSON: `artifacts/monitoring/standard_v3_phase_d_batch_20260602.json`

### Phase D サマリ（greedy + tactic_gates · OOF 4198 レース）

| ID  | 内容                     |        ROI |       純利益 | 購入率 | 購入レース | 所見                                   |
| --- | ------------------------ | ---------: | -----------: | -----: | ---------: | -------------------------------------- |
| D0  | v3 現行再現              |     103.7% |      +22,770 |   6.0% |        250 | A0 再現 OK                             |
| D1  | 低オッズ除外             |     113.4% |      +46,950 |   3.4% |        143 | A5 再現                                |
| D2  | EV 1.10–1.25 除外        |     106.6% |      +32,150 |   4.7% |        197 | A6 再現                                |
| D3  | **A5+A6 統合**           | **146.8%** | **+115,650** |   2.4% |        101 | **厳選候補**（購入率 <3%）             |
| D4  | D3 + ワイド min ERI 1.25 |     146.8% |     +115,650 |   2.4% |        101 | D3 と同一（ワイド影響なし）            |
| D5  | D3 + ワイド除外          |     150.8% |       +3,660 |  0.07% |          3 | 購入率崩壊・非採用                     |
| D6  | D3 + gate 微緩和         |     109.3% |      +99,850 |  10.6% |        446 | **標準候補**（購入率・利益とも高水準） |

**Phase D 暫定結論**

- A5+A6 統合（D3）は **A5 単独を上回る**（ROI 146.8% / +115,650 vs 113.4% / +46,950）。統合効果は確認できた。
- D3 は購入率 2.4% のため **v3.1 厳選候補**。D6（gate 微緩和）は購入率 10.6% を維持しつつ A0/A5 を大きく上回る **v3.1 標準候補**。
- D4/D5 は現データでは D3 改善に寄与せず、優先度低。

---

## v3.1 selector 4 セル分解（2026-06-03）

```bash
uv run python scripts/build_standard_v31_selector_matrix.py --v31-profile-id D3 \
  --output-path artifacts/monitoring/standard_v31_selector_matrix_d3_20260602.json
uv run python scripts/build_standard_v31_selector_matrix.py --v31-profile-id D6 \
  --output-path artifacts/monitoring/standard_v31_selector_matrix_d6_20260602.json
```

### D3（厳選候補 · A5+A6 統合）

| セル              |        ROI |       純利益 | 購入率 |
| ----------------- | ---------: | -----------: | -----: |
| standard + MILP   |      89.0% |     -198,110 |  23.2% |
| standard + greedy |      89.0% |     -198,110 |  23.2% |
| **v3.1 + greedy** | **146.8%** | **+115,650** |   2.4% |
| **v3.1 + MILP**   | **136.0%** |  **+70,690** |   1.9% |

### D6（標準候補 · gate 微緩和）

| セル              |    ROI |   純利益 | 購入率 |
| ----------------- | -----: | -------: | -----: |
| standard + MILP   |  89.0% | -198,110 |  23.2% |
| standard + greedy |  89.0% | -198,110 |  23.2% |
| v3.1 + greedy     | 109.3% |  +99,850 |  10.6% |
| v3.1 + MILP       | 104.4% |  +43,130 |   9.7% |

**selector 暫定結論**

- 現行 v3（フィルタなし）の `v3 + MILP` は ROI 90.4% で崩れるが、**v3.1 フィルタ（A5+A6）適用後は MILP でも黒字化**する。
- D3 + MILP: ROI **136.0%**（本番標準候補の理想条件 105% 超を満たす）。ただし購入率 ~2% の厳選運用想定。
- D6 + MILP: ROI **104.4%**（黒字・購入率 ~10%）。本番標準候補として現実的なバランス。
- **v3 現行形の本番標準化 No-Go は維持**するが、**v3.1（D3/D6）については MILP 経路での再検証が通った**ため、次段階は **v3.1 プロファイル + MILP 写像の精緻化** と **窓別/設計監査** を経た **条件付き Go** 検討に移れる。

---

## Phase C — 正本化（完了）

- 正本: [`standard_v3_adoption_assessment_20260602.md`](./standard_v3_adoption_assessment_20260602.md)
- 次タスク: [`docs/history/plans/phase-remediation/v31_production_mapping_task.md`](../../history/plans/phase-remediation/v31_production_mapping_task.md)
