# standard / v3 / v3.1 採用判定

Status: **正本**  
Generated: 2026-06-03  
関連: [`standard_v3_longterm_comparison_20260602.md`](./standard_v3_longterm_comparison_20260602.md) · [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md) · draft 由来: [`standard_v3_adoption_assessment_20260602_draft.md`](./standard_v3_adoption_assessment_20260602_draft.md)

---

## Decision（採用判定）

| 対象          | 判定                           | 推奨名称                | 理由                                                                              |
| ------------- | ------------------------------ | ----------------------- | --------------------------------------------------------------------------------- |
| 現行 standard | **退役候補**                   | —                       | OOF 長期 BT で ROI 89.0%、純利益 -198,110 円。実用不可                            |
| 現行 v3       | **本番標準化 No-Go**           | —                       | greedy では ROI 103.7% / +22,770 円だが、MILP では ROI 90.4% / -61,220 円に崩れる |
| v3.1 D3       | **厳選候補 · 条件付き Go**     | `standard_v31_strict`   | MILP でも ROI 136.0% / +70,690 円。ただし購入率 2.4% で標準運用には狭い           |
| v3.1 D6       | **次期標準候補 · 条件付き Go** | `standard_v31_balanced` | MILP でも ROI 104.4% / +43,130 円。購入率 10.6% で標準運用に近い                  |

**総合判定: v3.1 条件付き Go（即時本番標準化 Go ではない）**

本ドキュメントは **v3.1 プロファイルの採用検討に値する** ことを示す。  
**本番環境への即時切替（本番標準化 Go）とはしない。** 残る No-Go 条件（設計監査・本番写像・窓別再確認）を満たした後に、初めて本番標準化を可決する。

---

## Remaining No-Go Conditions（本番標準化の解除条件）

以下が未完了の間、**即時本番標準化は行わない**。

- 未来情報監査（指南書 §10.1）
- オッズ取得時刻監査
- 除外・取消・返還処理監査
- 本番パイプライン写像確認（実験 BT ↔ 本番近似 BT の一致）
- 窓別ロバスト性の再確認（2023_2024 窓での劣化の扱い）

---

## 結論（正本）

現行 standard は、OOF 長期バックテストにおいて ROI 89.0%、純利益 -198,110 円であり、**実用不可・退役候補**と判定する。

現行 v3 は greedy 経路では ROI 103.7%、純利益 +22,770 円となったが、MILP 経路では ROI 90.4%、純利益 -61,220 円に崩れたため、**本番標準化は No-Go**とする。  
**誤:** 「v3 は本番候補として採用可能」  
**正:** 現行 v3 は本番 No-Go。A5+A6 フィルタを統合した **v3.1** が条件付き Go の対象である。

一方、v3.1 相当の A5+A6 統合フィルタは、greedy 経路および MILP 経路の双方で黒字を維持した。

**D3**（`standard_v31_strict`）は ROI 146.8%、純利益 +115,650 円、MILP 経路でも ROI 136.0%、純利益 +70,690 円であり、**厳選候補として条件付き Go**とする。ただし購入率が 2.4% と低いため、標準プリセットではなく **厳選プリセット候補**と位置づける。

**D6**（`standard_v31_balanced`）は ROI 109.3%、純利益 +99,850 円、MILP 経路でも ROI 104.4%、純利益 +43,130 円であり、購入率も 10.6% を確保しているため、**次期標準候補として最有力**とする。判定は **条件付き Go** とする。

ただし、未来情報、オッズ取得時刻、除外・取消・返還処理、本番パイプライン写像の監査が未完了であるため、現時点では **「v3.1 条件付き Go」** とし、**即時本番標準化は行わない**。

---

## v3.1 の仕様（A5+A6 統合の意味）

v3.1 は、現行 v3 の購入候補から、**低オッズ帯**（〜3.0 / 3.0〜5.0）および **EV 1.10–1.25 の弱期待値帯**を抑制することで、greedy 経路だけでなく **MILP 経路でも黒字を維持**することを目的とした改訂プロファイルである。

Phase A で確認した改善方向は「購入率拡大」より **低オッズ・弱 EV 帯の抑制**である。v3 + MILP が赤字化する主因は、この帯域が MILP 選抜後も残ることにある。v3.1 はその帯域をフィルタ段階で除去し、selector 分解で MILP 黒字化を確認した。

### プロファイル対応

| 実験 ID | 位置づけ     | 推奨名称                | フィルタ / チューニング                                   |
| ------- | ------------ | ----------------------- | --------------------------------------------------------- |
| D3      | 厳選候補     | `standard_v31_strict`   | A5（低オッズ除外）+ A6（EV 1.10–1.25 除外）               |
| D6      | 次期標準候補 | `standard_v31_balanced` | D3 + gate 微緩和（min_tickets=3, profit=400, or_hit=450） |

D4（ワイド min ERI 強化）・D5（ワイド除外）は現データでは D3 改善に寄与せず、優先度低とする。

---

## エビデンス正本

| Phase       | 内容                           | 正本 JSON                                                            |
| ----------- | ------------------------------ | -------------------------------------------------------------------- |
| 長期比較    | standard vs v3 合算            | `artifacts/monitoring/standard_v3_longterm_comparison_20260602.json` |
| A           | 券種・帯別アブレーション A0–A6 | `artifacts/monitoring/standard_v3_ablation_batch_20260602.json`      |
| B           | 現行 v3 4 セル selector 分解   | `artifacts/monitoring/standard_v3_selector_matrix_20260602.json`     |
| D           | v3.1 統合プロファイル D0–D6    | `artifacts/monitoring/standard_v3_phase_d_batch_20260602.json`       |
| D3 selector | v3.1 strict 4 セル             | `artifacts/monitoring/standard_v31_selector_matrix_d3_20260602.json` |
| D6 selector | v3.1 balanced 4 セル           | `artifacts/monitoring/standard_v31_selector_matrix_d6_20260602.json` |

再生成:

```bash
uv run task analysis:build-standard-v3-ablation-batch
uv run task analysis:build-standard-v3-selector-matrix
uv run task analysis:build-standard-v3-phase-d-batch
uv run python scripts/build_standard_v31_selector_matrix.py --v31-profile-id D3 \
  --output-path artifacts/monitoring/standard_v31_selector_matrix_d3_20260602.json
uv run python scripts/build_standard_v31_selector_matrix.py --v31-profile-id D6 \
  --output-path artifacts/monitoring/standard_v31_selector_matrix_d6_20260602.json
```

---

## Phase A 結果サマリ（OOF 4198 レース · greedy + gates）

| ID  |    ROI |  純利益 | 購入率 | 購入レース | 所見                          |
| --- | -----: | ------: | -----: | ---------: | ----------------------------- |
| A0  | 103.7% | +22,770 |   6.0% |        250 | v3 再現 OK                    |
| A1  | 104.5% | +45,440 |  10.1% |        422 | 馬単のみ成立（gate 緩和付き） |
| A2  |  86.8% |  -3,180 |   0.2% |         10 | サンプル不足                  |
| A3  | 142.4% | +50,860 |   1.2% |         50 | 高 ROI・購入少                |
| A4  |  75.3% | -18,510 |   0.7% |         31 | ワイド除外は合算悪化          |
| A5  | 113.4% | +46,950 |   3.4% |        143 | 低オッズ除外は改善            |
| A6  | 106.6% | +32,150 |   4.7% |        197 | 弱 EV 帯除外は改善            |

---

## Phase B 結果サマリ（現行 v3 · 4 セル）

| セル              |    ROI |   純利益 | 購入率 | 判定                         |
| ----------------- | -----: | -------: | -----: | ---------------------------- |
| standard + MILP   |  89.0% | -198,110 |  23.2% | 現行標準                     |
| standard + greedy |  89.0% | -198,110 |  23.2% | MILP と同一                  |
| v3 + greedy       | 103.7% |  +22,770 |   6.0% | 現行 v3（実験経路）          |
| v3 + MILP         |  90.4% |  -61,220 |   6.2% | **本番近似で崩れる → No-Go** |

---

## Phase D 結果サマリ（v3.1 · greedy + gates）

| ID  | 内容                |        ROI |       純利益 | 購入率 | 購入レース |
| --- | ------------------- | ---------: | -----------: | -----: | ---------: |
| D0  | v3 現行再現         |     103.7% |      +22,770 |   6.0% |        250 |
| D1  | 低オッズ除外        |     113.4% |      +46,950 |   3.4% |        143 |
| D2  | EV 1.10–1.25 除外   |     106.6% |      +32,150 |   4.7% |        197 |
| D3  | A5+A6 統合          | **146.8%** | **+115,650** |   2.4% |        101 |
| D4  | D3 + ワイド min ERI |     146.8% |     +115,650 |   2.4% |        101 |
| D5  | D3 + ワイド除外     |     150.8% |       +3,660 |  0.07% |          3 |
| D6  | D3 + gate 微緩和    |     109.3% |      +99,850 |  10.6% |        446 |

D3 は A5 単独（ROI 113.4% / +46,950）を上回り、統合効果を確認した。

---

## v3.1 selector 4 セル分解

### D3 — `standard_v31_strict`（厳選候補）

| セル              |        ROI |      純利益 | 購入率 |
| ----------------- | ---------: | ----------: | -----: |
| standard + MILP   |      89.0% |    -198,110 |  23.2% |
| standard + greedy |      89.0% |    -198,110 |  23.2% |
| v3.1 + greedy     |     146.8% |    +115,650 |   2.4% |
| **v3.1 + MILP**   | **136.0%** | **+70,690** |   1.9% |

### D6 — `standard_v31_balanced`（次期標準候補）

| セル              |        ROI |      純利益 | 購入率 |
| ----------------- | ---------: | ----------: | -----: |
| standard + MILP   |      89.0% |    -198,110 |  23.2% |
| standard + greedy |      89.0% |    -198,110 |  23.2% |
| v3.1 + greedy     |     109.3% |     +99,850 |  10.6% |
| **v3.1 + MILP**   | **104.4%** | **+43,130** |   9.7% |

現行 v3 + MILP（ROI 90.4%）と対比し、**v3.1 + MILP は D3/D6 とも黒字**である。採用判断の対象は v3 現行形ではなく **v3.1** である。

---

## 次アクション

正本化後の作業順:

1. **v3.1 D6 / D3 の本番パイプライン写像** — 詳細は [`docs/history/plans/phase-remediation/v31_production_mapping_task.md`](../../history/plans/phase-remediation/v31_production_mapping_task.md)
2. **§10.1 設計監査** — Remaining No-Go Conditions の解除
3. **運用設計の分離** — 実運用候補 D6（`standard_v31_balanced`）、厳選派生 D3（`standard_v31_strict`）

D6 本番写像の完了条件（許容誤差内一致）:

- 購入レース数、購入率、総購入額、総払戻額、ROI、純利益
- 平均購入点数、平均予算消化率
- 券種別購入数、券種別 ROI
- 見送り理由ログ、selector_mode 差分ログ
