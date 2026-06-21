# COMBO-87106 開発 Shadow — 継続観察記録 — round 7

- generated_at: `2026-06-21T00:46:58.926544+00:00`
- observation_round: **7**
- 前回: [`combo87106_observation_20260620_round6.md`](./combo87106_observation_20260620_round6.md)

## 要点

- **目的**: COMBO stack の健全性を **firm_bounded + 積極 preset** 軸で再確認する。
- **結論**: **CONTINUE_OBSERVATION** — 積極 preset firm_bounded 比 ±5pp: **True**
- **標準 0 件**: **構造的非適合** (expected=True) — 単独 REVIEW 理由にしない
- **本番 TOML 変更**: **なし**

---

## 1. 比較表

| 指標     | default baseline | firm_bounded baseline |         COMBO-87106 |
| -------- | ---------------: | --------------------: | ------------------: |
| 標準 ROI |       **229.5%** |              **0.0%** |       **n/a** (n=0) |
| 積極 ROI |                — |            **118.5%** | **118.5%** (n=2077) |

**主判定**: 積極 preset 差分 **+0.0pp**

U1 歴史 **222.6%** (参考 n/a)

参照モード: `firm_bounded_dual_track`

---

## 2. 総合判定

| 項目             | 判定                     |
| ---------------- | ------------------------ |
| 積極 preset 再現 | **PASS**                 |
| 標準 0 件 (構造) | **True**                 |
| 母数             | **OK**                   |
| **推奨**         | **CONTINUE_OBSERVATION** |

JSON 正本: `artifacts/monitoring/combo87106_observation_20260621_round7.json`
