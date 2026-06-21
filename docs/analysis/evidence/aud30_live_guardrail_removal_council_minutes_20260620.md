# AUD-30 — ライブ週次ガードレール削除 — 合議議事録 — 2026-06-20

**準備資料**: [council entry](./aud30_live_guardrail_removal_council_entry_20260620.md)  
**実装計画**: [`aud30_live_guardrail_removal_plan_20260620.md`](../plans/aud30_live_guardrail_removal_plan_20260620.md)

## 要点

- **この文書の目的**: AUD-30 の削除範囲と Phase 分けを合議で固定する。
- **読者が取る判断**: **Phase 1 を v42 主レーンで実装**する。監視は残し、live への週次適用だけを消す。
- **いま関係あること**: plan **active** · 実装着手可

---

## 1. 開催

| 項目       | 内容                                                                  |
| ---------- | --------------------------------------------------------------------- |
| 合議日     | **2026-06-20**                                                        |
| セッション | **AUD-30 ライブ週次ガードレール削除**                                 |
| 親合議     | [v42 minutes](./v42_quarterly_plan_council_minutes_20260620.md) V42-2 |

---

## 2. 決議

| 票番          | 質問                                       | 結果     | 採用                    |
| ------------- | ------------------------------------------ | -------- | ----------------------- |
| **Q-AUD30-1** | live `apply_live_portfolio_guardrail` 削除 | **可決** | Phase 1 で削除          |
| **Q-AUD30-2** | `VANGUARD_LIVE_GUARDRAIL_ENABLED` 廃止     | **可決** | フラグ完全削除          |
| **Q-AUD30-3** | 週次 JSON `guardrail_multiplier` 維持      | **可決** | 記録のみ継続            |
| **Q-AUD30-4** | MILP 安全柵 · fallback 維持                | **可決** | §4.2.4 変更なし         |
| **Q-AUD30-5** | Phase 2（rollback · UX）                   | **可決** | **v42 対象外** — 再合議 |

---

## 3. 実装優先順

| 順  | 作業                                                                  |
| --- | --------------------------------------------------------------------- |
| 1   | `prediction_service.py` — live guardrail 呼び出し削除                 |
| 2   | `config.py` — `VANGUARD_LIVE_GUARDRAIL_ENABLED` 削除                  |
| 3   | `guardrail_multiplier.py` — live 専用関数の整理または deprecated 削除 |
| 4   | テスト更新 · spec §4.14 · ops §4.2.3a/4.2.4                           |
| 5   | evidence closure 起票                                                 |

---

## 4. 更新履歴

| 日付       | 内容                               |
| ---------- | ---------------------------------- |
| 2026-06-20 | 初版 — Phase 1 可決 · Phase 2 延期 |
