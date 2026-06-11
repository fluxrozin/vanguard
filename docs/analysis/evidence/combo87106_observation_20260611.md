# COMBO-87106 開発 Shadow — 継続観察記録 — 2026-06-11

- generated_at: `2026-06-11T15:43:00+09:00`
- observation_round: **2**（初回 U1: 2026-06-09）
- 親 evidence: [`combo87106_shadow_deepening_20260609.md`](./combo87106_shadow_deepening_20260609.md)

## 要点

- **目的**: 有望な買い方設定が偶然でないか、定期的に再確認する。
- **結論**: **継続観察を維持** — 回収率は再現したが、購入回数は依然として極端に少ない。
- **本番 TOML 変更**: **なし**

---

## 1. 実行内容

| 項目           | コマンド / 正本                                                                       |
| -------------- | ------------------------------------------------------------------------------------- |
| AUD 単体 BT    | `uv run task analysis:run-phase-p1-unreflected-impl-bt`                               |
| クローズ再集計 | `uv run task analysis:run-phase-p1-unreflected-impl-closure --from-runs`              |
| COMBO BT JSON  | `artifacts/monitoring/p1_unreflected_impl_closure_runs/combo87106_combo_bt.json`      |
| Shadow overlay | `configs/portfolio/budget_profile_5000_180000_shadow_combo_firm_zone_race_kelly.toml` |

---

## 2. COMBO-87106 再現（pro_quint 標準 preset）

| 指標                    | 初回（2026-06-09） | 今回（2026-06-11） |                                      差分 |
| ----------------------- | -----------------: | -----------------: | ----------------------------------------: |
| 標準 preset 回収率(ROI) |         **222.6%** |         **222.6%** |                                    **≈0** |
| baseline 比             |       **+101.3pp** |       **+101.3pp** |                                    **≈0** |
| baseline 標準 ROI       |             121.2% |             137.8% | +16.6pp（baseline 定義差 — 単体 BT 正本） |

**判定: PASS（再現）** — 初回 U1-1 と同一 COMBO 経路で ±5pp 以内。数値は `combo87106_combo_bt.json` · `combo87106_shadow_deepening_20260609.json` と一致。

---

## 3. 観察所見

| 項目        | 状態                                                                        |
| ----------- | --------------------------------------------------------------------------- |
| 回収率      | **高水準を維持**（222.6%）                                                  |
| 購入母数    | **WARN 継続** — pro_quint 標準 **16 件**（採用ゲート 150 件を大きく下回る） |
| Kelly 寄与  | ¼ Kelly 込み — 購入数を大幅に削る副作用は変わらず                           |
| U4 開発反映 | **影響なし** — COMBO は独立 Shadow TOML                                     |

---

## 4. 総合判定

| 項目      | 判定                                         |
| --------- | -------------------------------------------- |
| 再現性    | **PASS**                                     |
| 母数      | **WARN**                                     |
| **推奨**  | **CONTINUE_OBSERVATION**（開発 Shadow のみ） |
| 本番 TOML | **変更なし**                                 |

---

JSON 正本: `artifacts/monitoring/combo87106_observation_20260611.json`
