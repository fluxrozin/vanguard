# COMBO-87106 開発 Shadow — 継続観察記録 — 2026-06-12

- generated_at: `2026-06-12T17:30:20+00:00`
- observation_round: **3**（U1: 2026-06-09 · round 2: 2026-06-11）
- 親 evidence: [`combo87106_shadow_deepening_20260609.md`](./combo87106_shadow_deepening_20260609.md)
- 前回: [`combo87106_observation_20260611.md`](./combo87106_observation_20260611.md)

## 要点

- **目的**: v40 合議（V2 並行レーン）どおり、有望な買い方設定が偶然でないか **round 3** で再確認する。
- **結論**: **継続観察を維持** — 回収率は U1 / round 2 と同一再現。購入回数は依然として極端に少ない。
- **本番 TOML 変更**: **なし**

---

## 1. 実行内容

| 項目            | コマンド / 正本                                                                                |
| --------------- | ---------------------------------------------------------------------------------------------- |
| COMBO BT 再実行 | `phase_p1_unreflected_impl_closure._run_combo_bt` — COMBO-87106 のみ（eval 窓・L1 は U1 同一） |
| COMBO BT JSON   | `artifacts/monitoring/p1_unreflected_impl_closure_runs/combo87106_combo_bt.json`               |
| Shadow overlay  | `configs/portfolio/budget_profile_5000_180000_shadow_combo_firm_zone_race_kelly.toml`          |
| コード状態      | **post P2-7 / P2-8**（封印 tactic · PiT 監査 task 追加後）                                     |

---

## 2. COMBO-87106 再現（pro_quint 標準 preset）

| 指標                    | U1（2026-06-09） | round 2（2026-06-11） | 今回 round 3 |                                          差分 |
| ----------------------- | ---------------: | --------------------: | -----------: | --------------------------------------------: |
| 標準 preset 回収率(ROI) |       **222.6%** |            **222.6%** |   **222.6%** |                                        **≈0** |
| baseline 比             |     **+101.3pp** |          **+101.3pp** | **+101.3pp** |                                        **≈0** |
| baseline 標準 ROI       |           121.2% |              137.8%\* |       121.2% | \*round 2 は単体 AUD BT 更新差 — COMBO 非影響 |

**判定: PASS（再現）** — U1 参照 ±5pp 以内。`combo87106_combo_bt.json` generated_at **2026-06-12**（本 round 再実行）。

---

## 3. 観察所見

| 項目        | 状態                                                                        |
| ----------- | --------------------------------------------------------------------------- |
| 回収率      | **高水準を維持**（222.6%）                                                  |
| 購入母数    | **WARN 継続** — pro_quint 標準 **16 件**（採用ゲート 150 件を大きく下回る） |
| Kelly 寄与  | ¼ Kelly 込み — 購入数削減の副作用は変わらず                                 |
| P2 変更影響 | **影響なし** — COMBO は独立 Shadow TOML · portfolio 経路                    |

---

## 4. 総合判定

| 項目      | 判定                                               |
| --------- | -------------------------------------------------- |
| 再現性    | **PASS**                                           |
| 母数      | **WARN**                                           |
| **推奨**  | **CONTINUE_OBSERVATION**（開発 Shadow のみ）       |
| 本番 TOML | **変更なし**                                       |
| v40 V2    | **round 3 完走** — 次回は **定期観察**（月次目安） |

---

JSON 正本: `artifacts/monitoring/combo87106_observation_20260612.json`
