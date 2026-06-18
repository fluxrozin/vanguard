# v39 U2 · 正式 T-G6 — 実施不要（方針改定）

- generated_at: `2026-06-09`
- status: **`U2_WAIVED`** · **`T-G6_WAIVED`**
- 親計画: [`v39_quarterly_development_plan_2026q3.md`](../../history/plans/quarterly/v39_quarterly_development_plan_2026q3.md)
- 関連: [`phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md`](./phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md)

## 要点

- **この文書の目的**: 6月監査（U2-A）· Q3 検証（U2-B）· **正式 T-G6** を **実施しない** 方針を記録する。
- **読者が取る判断**: データ待ちは **不要**。T-G6-proxy 完走で Phase T 能動レーンは **完了** とする。
- **いま関係あること**: 次は **U3 四半期合議**（2026-09 以降）のみ。

---

## 1. 改定内容

| 項目          | 旧位置づけ                                | 新位置づけ                                        |
| ------------- | ----------------------------------------- | ------------------------------------------------- |
| **U2-A**      | 6月 OOF → R5-final audit                  | **waived**                                        |
| **U2-B**      | Q3 DB → sealed_2026Q3                     | **waived**                                        |
| **正式 T-G6** | sealed_2026Q3 到着後 · Release C 候補判定 | **waived** — T-G6-proxy で足りる · **実施しない** |

---

## 2. 改定理由

1. **本番運用なし** — 開発モードでは U2 成果は本番 TOML に反映しない。
2. **Phase R** — **administrative_ng_close** 済み。R5-final は採用判断を変えない記録専用だった。
3. **Phase T** — **active_lane_closed**。**正式 T-G6 も waived**（T-G6-proxy 完走済み）。
4. **U1 完走** — COMBO 深掘り完了。データ待ちで開発を止めない。

---

## 3. 正式 T-G6 について

| 用語           | 意味                                                           |
| -------------- | -------------------------------------------------------------- |
| **T-G6-proxy** | 簡易版の事前チェック — **2026-06-08 完走**                     |
| **正式 T-G6**  | 未来データだけ使う最終採用試験（Release C 向け）— **実施不要** |

本番運用なしモードでは **正式 T-G6 を実行しない**。sealed_2026Q3 の DB 到着を待たない。

---

## 4. 再開条件（本番運用再開時のみ · 既定では不要）

[`development-posture.md`](../../guide/development-posture.md) §4 で本番運用を再開するとき、**Release C を新規に起票する場合に限り** 正式 T-G6 を再評価してよい。自動再開しない。

- R5-final post-close audit — **既定では不要**
- 正式 T-G6 — **既定では不要**

---

## 5. 禁止事項（継続）

- U2 省略を理由に **c8 本番候補化** · Phase R 再開 · 本番 TOML 無断変更 — **禁止**
- 過去 evidence の **遡及改訂** — **禁止**

---

## 6. doc 同期

- [`v39_data_triggered_optional_lanes_plan.md`](../../history/plans/quarterly/v39_data_triggered_optional_lanes_plan.md)
- [`v39_quarterly_checklist.md`](../../history/plans/quarterly/v39_quarterly_checklist.md)
- [`development-posture.md`](../../guide/development-posture.md) §5.1
- [`execution-backlog.md`](../../guide/execution-backlog.md) 次アクション節
