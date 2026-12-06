# COMBO-87106 開発 Shadow — 継続観察記録 — round 11

- generated_at: `2026-09-25T00:29:23.994100+00:00`
- observation_round: **11**
- 前回: [`combo87106_observation_20260717_round10.md`](./combo87106_observation_20260717_round10.md)

## 要点

- **目的**: COMBO stack の健全性を **firm_bounded + 積極 preset** 軸で再確認する。
- **結論**: **CONTINUE_OBSERVATION** — 積極 preset firm_bounded 比 ±5pp: **True**
- **標準 0 件**: **構造的非適合** (expected=False) — 単独 REVIEW 理由にしない
- **本番 TOML 変更**: **なし**

---

## 1. 比較表

| 指標     | default baseline | firm_bounded baseline |          COMBO-87106 |
| -------- | ---------------: | --------------------: | -------------------: |
| 標準 ROI |       **116.1%** |            **112.8%** |  **107.8%** (n=2761) |
| 積極 ROI |                — |            **102.5%** | **102.4%** (n=30219) |

**主判定**: 積極 preset 差分 **-0.1pp**

U1 歴史 **222.6%** (参考 -114.8pp)

参照モード: `firm_bounded_dual_track`

---

## 2. 総合判定

| 項目             | 判定                     |
| ---------------- | ------------------------ |
| 積極 preset 再現 | **PASS**                 |
| 標準 0 件 (構造) | **False**                |
| 母数             | **OK**                   |
| **推奨**         | **CONTINUE_OBSERVATION** |

JSON 正本: `artifacts/monitoring/combo87106_observation_20260925_round11.json`
