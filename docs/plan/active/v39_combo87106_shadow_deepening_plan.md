# v39 U1 — COMBO-87106 開発 Shadow 深掘り BT 計画

Status: **complete**（U1 2026-06-09 完走 · evidence [`combo87106_shadow_deepening_20260609.md`](../../../docs/analysis/evidence/combo87106_shadow_deepening_20260609.md)）  
親計画: [`v39_quarterly_development_plan_2026q3.md`](./v39_quarterly_development_plan_2026q3.md)  
初回 BT: [`phase_p1_unreflected_impl_closure_20260609.md`](../../../docs/analysis/evidence/phase_p1_unreflected_impl_closure_20260609.md)

---

## 0. 文書の目的

**COMBO-87106**（firm_bounded + zone_filter + race_type_filter + ¼ Kelly）について、2026-06-09 の **単発 eval BT（+101.3pp）** を起点に、**感度・安定性・執行母数** を追加検証する。

**本番 TOML への反映は行わない。** 成果は開発 Shadow 正本と evidence のみとする。

---

## 1. 対象スタック

| 項目               | 値                                                                                    |
| ------------------ | ------------------------------------------------------------------------------------- |
| **ID**             | `COMBO-87106`                                                                         |
| **AUD**            | AUD-8 · AUD-7 · AUD-10 · AUD-6                                                        |
| **overlay TOML**   | `configs/portfolio/budget_profile_5000_180000_shadow_combo_firm_zone_race_kelly.toml` |
| **portfolio 正本** | `artifacts/portfolio_opt/firm_bounded_20260527/best_portfolio_config.toml`（併用）    |
| **eval L1**        | Phase T promoted L1（show/top3 v2c）· 初回 BT と **同一窓** を維持                    |
| **baseline**       | 本番相当 121.2% 標準 ROI（初回 closure 正本）                                         |

---

## 2. 本書が答える問い

1. **+101.3pp は再現するか** — 同一窓・同一 L1 で再実行
2. **early/late で符号が崩れないか** — T2-8 系安定ゲートの簡易適用
3. **単体 AUD との整合は取れるか** — COMBO が単体の和以上である理由の記録
4. **本番再開時に Gate 候補に載せる価値があるか** — **U3 四半期合議** の入力

---

## 3. タスク分解（U1-0 〜 U1-5）

| ID   | 内容                                      | 完了条件                                       |
| ---- | ----------------------------------------- | ---------------------------------------------- |
| U1-0 | 初回 closure JSON / TOML のパス固定       | 本書 §1 と evidence 突合                       |
| U1-1 | **再現 BT** — COMBO-87106 単体再実行      | 標準 ROI が初回 ±5pp 以内、または差分を説明    |
| U1-2 | **early/late** 分割 — 同一 predictions    | 両方 ROI ≥ 100% または NG 理由を evidence 化   |
| U1-3 | **券種別 KPI** — L2a 簡易（8 BetType）    | `n_bets` · `roi_on_stake` · slippage 代理列    |
| U1-4 | **対照** — COMBO-8710（Kelly なし）との差 | ¼ Kelly の寄与を定量（pp）                     |
| U1-5 | **合議パック** — U3 向け 1 枚 evidence    | GO/NO-GO/継続観察の **推奨案**（本番反映は別） |

---

## 4. 実行手順（正本コマンド）

### 4.1 再現 · 単体 variant（U1-1）

初回と同じ入口を使う（実装正本: `phase_p1_unreflected_impl_bt` / `closure`）。

```bash
uv run task analysis:run-phase-p1-unreflected-impl-bt
uv run task analysis:run-phase-p1-unreflected-impl-closure
```

出力:

- JSON: `artifacts/monitoring/phase_p1_unreflected_impl_closure_20260609.json`（日付 suffix は実行日で上書きまたは別 Run ID を evidence に明記）
- MD: `docs/analysis/evidence/phase_p1_unreflected_impl_closure_YYYYMMDD.md`

**COMBO-87106 行**の `standard_roi_pct` · `delta_vs_baseline_std_roi_pp` を U1-1 表に転記する。

### 4.2 early/late · 券種 KPI（U1-2 · U1-3）

COMBO 用 `portfolio_bets.csv` が生成されている場合:

```bash
uv run task analysis:p44-portfolio-from-predictions -- \
  --predictions <predictions.csv> \
  --output-dir artifacts/portfolio_opt/combo87106_deepening_<YYYYMMDD>/portfolio_out \
  --split-date <eval_split_date>
```

```bash
uv run python scripts/aggregate_t2_8_l2a_bet_type_kpis.py \
  --portfolio-bets artifacts/portfolio_opt/combo87106_deepening_<YYYYMMDD>/portfolio_out/portfolio_bets.csv \
  --output artifacts/analysis/combo87106_l2a_kpi_<YYYYMMDD>.md
```

split-date と predictions パスは **初回 P1 BT と同一** を evidence に明記する。

### 4.3 品質ゲート

```bash
uv run task quality:backend
```

---

## 5. 採否（開発 Shadow · 本計画内）

| 判定            | 条件（すべて開発 Shadow）                                       |
| --------------- | --------------------------------------------------------------- |
| **U1 PASS**     | U1-1 再現 OK · U1-2 early/late 符号一致 · U1-3 母数ゲート未違反 |
| **U1 継続観察** | 再現 ±5pp 超だが原因特定済み（L1 差替・TOML 差分等）            |
| **U1 NO-GO**    | early/late どちらか ROI < 100% · または n_bets 枯渇             |

**U1 PASS でも本番 TOML 変更禁止。** Gate / 層 A は [`development-posture.md`](../../../docs/guide/development-posture.md) §2.2。

---

## 6. 禁止事項

- eval 窓を **結果を見て** 切り替える
- sealed_2026Q2 / Q3 を COMBO チューニングに使う
- AUD-9（Decision threshold>0）を COMBO に混ぜる（初回 **REJECT** 固定）
- 本番 `best_portfolio_config.toml` · prod Kelly の **無断上書き**

---

## 7. evidence 命名

| 用途      | パス例                                                           |
| --------- | ---------------------------------------------------------------- |
| U1 完走   | `docs/analysis/evidence/combo87106_shadow_deepening_YYYYMMDD.md` |
| JSON 正本 | `artifacts/monitoring/combo87106_shadow_deepening_YYYYMMDD.json` |
| 券種 KPI  | `artifacts/analysis/combo87106_l2a_kpi_YYYYMMDD.md`              |

---

## 8. 改訂履歴

| 日付       | 内容     |
| ---------- | -------- |
| 2026-06-09 | 初版起票 |
