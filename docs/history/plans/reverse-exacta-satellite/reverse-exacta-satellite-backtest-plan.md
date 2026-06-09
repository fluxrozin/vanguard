# 逆順馬単サテライト — バックテスト計画

Status: **Gate R 不採用 · Phase R クローズ**  
全体計画: [`reverse-exacta-satellite-plan.md`](../reverse-exacta-satellite/reverse-exacta-satellite-plan.md)  
実装設計: [`reverse-exacta-satellite-design.md`](../reverse-exacta-satellite/reverse-exacta-satellite-design.md)

---

## 1. 目的

**実装前に**「逆順馬単を買ったレース」の実績を OOF 窓で集計し、脚質・人気ゲートと EV 閾値の **Go/No-Go** を evidence で固定する。

### 1.1 成功の定義

| レベル      | 条件                                                                |
| ----------- | ------------------------------------------------------------------- |
| **R0 完了** | 逆順のみ（ゲート G2 のみ）で購入レース一覧 · ROI · 購入率が再現可能 |
| **R1 完了** | G3/G4 込みでセグメント表 · ベテラン知見との整合/反証が記録済み      |
| **R2 完了** | 5 プリセット本線 overlay で **本線 stake 不変** の Δ ROI が表形式   |

### 1.2 Non-goals

- D6_t6 / gate 閾値 / Layer1 再学習
- 本番 adoption · freeze · shadow run 本番反映
- 馬連・三連の逆構図

---

## 2. データ契約

### 2.1 OOF 窓

| 項目       | 値                                            |
| ---------- | --------------------------------------------- |
| **正本窓** | I5 D6 凍結（`prepare_ev_redesign_pool` 既定） |
| **比較窓** | 全 OOF 窓（任意 · R2 以降）                   |

### 2.2 オッズ列

| 用途      | 列                                            |
| --------- | --------------------------------------------- |
| EV ゲート | `pre_race_odds_t6` · `pre_race_popularity_t6` |
| 決済      | `settlement_odds` + **補助 CSV 馬単払戻**     |

購入判断経路で `race_entries.odds`（確定寄り）は **使用禁止**（Phase E 契約）。

### 2.3 脚質

- `race_entries.running_style_type`（1=逃げ … 4=追込）
- R0: JOIN **省略可**
- R1 以降: JOIN 率 ≥ 95% を evidence に記録。未満なら **欠損=FAIL** で続行

### 2.4 決済

```python
# 正本パターン（既存）
load_exacta_payouts(..., order_sensitive=True)
```

- キー: `(race_id, head, tail)` = **B→A**（逆順）
- 払戻 0 / 未発売 → そのレースは **loss 100 円**（100 円固定購入）

---

## 3. Phase R0 — 逆順 EV のみ

### 3.1 本線定義（簡易）

各レース:

1. `collect_j3_ticket_frame` / `prepare_ev_redesign_pool` から runner 取得
2. 順方向馬単候補を生成（既存 `_build_ticket_candidates` 相当）
3. **ERI 最大** の A→B を本線 1 点とする（stake は BT では **参考のみ** · 逆順 P&L には含めない）

### 3.2 購入ルール

| ゲート                         | R0                   |
| ------------------------------ | -------------------- |
| G1 本線存在                    | ✅                   |
| G2 \(E\_{\text{reverse}} > 1\) | ✅                   |
| G3 人気                        | ❌ OFF               |
| G4 脚質                        | ❌ OFF               |
| G5                             | stake **100 円固定** |

### 3.3 出力指標

| 指標                    | 説明                             |
| ----------------------- | -------------------------------- |
| `n_races_evaluated`     | 本線馬単が取れたレース数         |
| `n_races_purchased`     | 逆順購入レース数                 |
| `purchase_rate`         | purchased / evaluated            |
| `ticket_roi`            | 逆順のみの ROI                   |
| `race_mean_profit_rate` | レース平均利益率（100 円ベース） |
| `hit_rate`              | 的中率                           |
| `max_payout_dependency` | top-1 / top-5 除外後 ROI         |

### 3.4 セグメント（参考）

- 軸人気 decile（G3 OFF でも **事後集計**）
- 脚質（事後集計）
- コース / 距離帯（任意）

### 3.5 実装モジュール（新規）

```text
src/vanguard/analysis/reverse_exacta_satellite_backtest.py
scripts/analysis/run_reverse_exacta_satellite_r0.py
```

### 3.6 実行コマンド（予定）

```bash
uv run python scripts/analysis/run_reverse_exacta_satellite_r0.py \
  --output-dir artifacts/reverse_exacta_satellite/r0_20260604
```

### 3.7 Evidence

- パス: `docs/analysis/evidence/reverse_exacta_satellite_r0_<yyyymmdd>.md`
- JSON: `artifacts/reverse_exacta_satellite/r0_<yyyymmdd>/summary.json`
- 必須: `diagnostic_only: true` · adoption 禁止明記

---

## 4. Phase R1 — 脚質・人気ゲート

### 4.1 購入ルール

G1 + G2 + **G3 + G4** + G5（design §5 正本）

### 4.2 追加出力

| 表     | 内容                                |
| ------ | ----------------------------------- |
| **T1** | 軸人気別 · 購入数 · ROI             |
| **T2** | 脚質別 · 購入数 · ROI               |
| **T3** | G3/G4 通過前後の購入率・ROI 差      |
| **T4** | 逆順的中時の配当分布（p50/p90/max） |

### 4.3 仮説検証

| 仮説 | 期待                         | 判定                     |
| ---- | ---------------------------- | ------------------------ |
| H1   | 軸 1–3 人気は ROI 低         | G3 ON で購入 0           |
| H2   | 逃げ/先行軸のみプラス寄与    | T2 で style 1–2 > 3–4    |
| H3   | G3+G4 で購入率は **5% 未満** | 参考（超過時は要因分析） |

### 4.4 Evidence

`docs/analysis/evidence/reverse_exacta_satellite_r1_<yyyymmdd>.md`

---

## 5. Phase R2 — プリセット overlay

### 5.1 本線定義（本番近似）

| preset                                                   | 本線取得                                      |
| -------------------------------------------------------- | --------------------------------------------- |
| `standard`                                               | `long_horizon` 相当 · exacta 採用点           |
| `conservative` / `diversified` / `aggressive` / `gamble` | `TacticProfile` + MILP/greedy · exacta 採用点 |

既存資産:

- `performance_dashboard_preset_backtest_milp`
- `run_single_race_opt_experiments`（I5/N2/N3 counterfactual パターン）

### 5.2 Overlay ルール

```text
P&L_total = P&L_main(preset) + P&L_satellite(G1–G5)
```

- **本線 stake · 点数は preset BT を再実行せず流用**（GR-1）
- サテライトのみ差分計算

### 5.3 出力

| 列                        | 説明                        |
| ------------------------- | --------------------------- |
| `preset`                  | standard / conservative / … |
| `main_roi`                | 既存 BT                     |
| `satellite_roi`           | 逆順のみ                    |
| `overlay_roi`             | 合成                        |
| `delta_race_mean_profit`  | overlay − main              |
| `satellite_purchase_rate` | preset 別                   |

### 5.4 Evidence

`docs/analysis/evidence/reverse_exacta_satellite_r2_<yyyymmdd>.md`

---

## 6. 既存分析との関係

| 既存                                 | 関係                                                          |
| ------------------------------------ | ------------------------------------------------------------- |
| J3.3 `exacta_reverse_penalty`        | 順方向スコア。**逆順 P&L ではない** — 参考特徴量のみ          |
| J3.3 E4 reverse gap                  | 逆順 EV ギャップの **診断根拠**                               |
| I5 preset backtest                   | R2 本線の **入力正本**                                        |
| N2/N3 counterfactual                 | R2 の **実行パターン参考**                                    |
| `t6_native_ev_exacta_score_deepdive` | formation `long_to_fav` ROI 0% — **逆順サテライトとは別仮説** |

---

## 7. Evidence テンプレート

```markdown
# Reverse Exacta Satellite — R<n> Backtest

Status: **diagnostic_only · adoption 禁止**
Date: YYYY-MM-DD
Phase: R0 | R1 | R2
Window: I5 D6 (...)
Command: `uv run python scripts/...`

## Summary

| metric                | value |
| --------------------- | ----- |
| n_races_evaluated     |       |
| n_races_purchased     |       |
| purchase_rate         |       |
| ticket_roi            |       |
| race_mean_profit_rate |       |

## Gates (design §5)

...

## Segment tables

...

## Decision

- [ ] Gate R 仮判定: GO / NO-GO / 条件付き
- 備考:

## Artifacts

- `artifacts/reverse_exacta_satellite/r<n>_yyyymmdd/summary.json`
```

---

## 8. 実行順序

```text
1. R0 モジュール実装 + 実行 → evidence
2. 合議（R0 結果レビュー）→ R1 着手可否
3. R1 実行 → evidence
4. R2 overlay → evidence
5. Gate R 合議 → R3 実装着手
```

---

## 9. 改訂履歴

| 日付       | 内容                                             |
| ---------- | ------------------------------------------------ |
| 2026-06-04 | 初版 — R0/R1/R2 手順 · 指標 · evidence テンプレ  |
| 2026-06-04 | Gate R 合議 **不採用** — BT 目的（Go/No-Go）完結 |
