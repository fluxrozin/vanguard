# Doctrine Integration C#25 — 層 B FAIL 後・multiplier 改定合議パック — 2026-06-02

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                |
| ------ | ------------------------------------------------------------------------------------------------------------------- |
| 対象   | **C#25 v1 multiplier 表**の採用可否（層 B replay **FAIL** 後）                                                      |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                              |
| 正本   | [`optimization-design.md`](../../spec/optimization-design.md) §10.8.2–§10.8.3                                       |
| 層 B   | [layer B evidence](./doctrine_integration_bet_type_spec_layer_b_20260602.md) · `bet_type_spec_layer_b_summary.json` |
| 本書   | **合議前配布用**。決議は `doctrine_integration_s10_25_bet_type_spec_v1_1_council_minutes_<yyyymmdd>.md`             |

**スコープ外**

- staging / prod への `VANGUARD_BET_TYPE_SPEC=1` 投入（本合議で **案 A 可決**の場合は引き続き禁止）
- Optuna による multiplier 自動探索（Plan 上 **本期禁止**）

---

## 2. 層 B 結果サマリ（2026-06-02）

対象: **2026w10–w13** · prod TOML `budget_profile_5000_180000.toml` · ON vs OFF（`rerun-portfolio-audit-week`）

| 判定軸             | 結果                                           |
| ------------------ | ---------------------------------------------- |
| stake 変化         | **あり**（total_bet 約 2 倍・券種構成は不変）  |
| 週次 ROI ±5%       | **w11 FAIL**（-10.4%）· 他週は PASS または改善 |
| 週次 max_dd 非悪化 | **全週 FAIL**（ON の DD がより深い負値）       |
| pooled             | ROI +2.5% · DD **FAIL**                        |
| **layer_b_pass**   | **false**                                      |

**実装メモ**: 初回 replay は MILP 経路未配線で ON/OFF 一致。`milp_selector._apply_bet_type_spec_to_milp_result` 追加後に再計測（本サマリは修正後）。

---

## 3. 根因整理（観測ベース）

1. **券種ミックス**: w10–w13 の portfolio は **show / win 中心**（trio/trifecta ほぼ無し）。v1 の show×3.0 / win×2.5 が **全体 stake を押し上げ**、損失週の DD を増幅した。
2. **レース cap 内の比例**: MILP 後に multiplier を掛け、合計が `max_bet_per_race` を超えると **比例縮小**するが、**絶対 stake 水準**は OFF より高いまま残る。
3. **Kelly 上限**: `kelly_max_bet_per_ticket=5000` まで拡大するため、複勝・単勝の 1 点が太くなる。

---

## 4. 合議案

| 案    | 内容                                                                         | 層 B 再 replay | 推奨                                                                                               |
| ----- | ---------------------------------------------------------------------------- | -------------- | -------------------------------------------------------------------------------------------------- |
| **A** | **v1 本番 OFF 維持**（現状どおり）· 改定は次回合議まで保留                   | 不要           | 否決（合議 2026-06-02）                                                                            |
| **B** | **v1.1 緩和表**（下表）を正本化し w10–w13 で再 replay                        | **必須**       | **可決** — [minutes](./doctrine_integration_s10_25_bet_type_spec_v1_1_council_minutes_20260602.md) |
| **C** | v1.1 + **予算中立化**（レース合計を OFF 水準へ再スケール）                   | **PASS**       | **可決** — [minutes](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) |
| **D** | **四半期まで OFF**（§08 思想のみドキュメント）                               | 不要           | 否決候補                                                                                           |

### 4.1 案 B — v1.1 緩和 multiplier（ドラフト・合議用）

| bet_type       | v1  | v1.1（案） |
| -------------- | --- | ---------- |
| win            | 2.5 | 1.5        |
| show           | 3.0 | 1.75       |
| frame_quinella | 2.0 | 1.25       |
| quinella       | 2.0 | 1.25       |
| wide           | 3.0 | 1.75       |
| exacta         | 2.5 | 1.5        |
| trio           | 1.0 | 1.0        |
| trifecta       | 1.0 | 1.0        |

**意図**: show/wide の厚張り幅を抑え、DD 悪化と w11 ROI 落ちを緩和する。**数値は合議で確定**すること。

---

## 5. 可決後アクション（案別）

| 案可決 | アクション                                                                  |
| ------ | --------------------------------------------------------------------------- |
| **A**  | `VANGUARD_BET_TYPE_SPEC=0` 維持 · checklist §4.29 staging を **ブロック**   |
| **B**  | `STAKE_UNIT_MULTIPLIER_V1` 改定 · 層 B 再 replay · PASS 後のみ staging 検討 |
| **C**  | 設計タスク起票（予算中立化）· 層 B 再定義                                   |

---

## 6. 参照

- [C#25 初回議事録](./doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)
- [`operations-guide.md`](../../guide/operations-guide.md) §4.3.5
