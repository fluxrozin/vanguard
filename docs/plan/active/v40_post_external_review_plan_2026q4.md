# v40 次四半期開発計画 — post 外部レビュー（2026 Q4 草案）

Status: **active** — 合議 [`v40_quarterly_plan_council_minutes_20260612.md`](../../analysis/evidence/v40_quarterly_plan_council_minutes_20260612.md) **2026-06-12 可決**  
Related: [`p2_fix_plan_20260612.md`](../../analysis/plans/p2_fix_plan_20260612.md) · [`09_vanguard_integrated_final_review.md`](../../review/09_vanguard_integrated_final_review.md) · [`development-posture.md`](../../guide/development-posture.md)

**開発姿勢**: **本番運用なし** — 本計画の成果は **spec / テスト / 開発 Shadow / evidence** に留め、Gate · 層 A · 本番 TOML 自動反映は **行わない**（本番再開合議まで）。

---

## 0. 文書の目的

外部段階レビュー（P0 · P1）完走後、**2026-06 〜 2026-09（Q4 目安）** に進める開発テーマを束ねる **傘計画** である。**2026-06-12 合議可決** — 着手の正本とする。

### 0.1 本書が答える問い

1. **P2 修正をどう進めるか** — 文書統一 · テスト · 認証 · ETL follow-up の優先順
2. **COMBO 観察を続けるか** — 継続 / 棚上げ / 本番再開時 Gate 候補
3. **本番再開を v40 に含めるか** — 現状は **含めない**（合議で覆す）

### 0.2 子計画（案）

| ID     | 計画書 / 正本                                                                              | 種別                     | トリガ            |
| ------ | ------------------------------------------------------------------------------------------ | ------------------------ | ----------------- |
| **V1** | [`p2_fix_plan_20260612.md`](../../analysis/plans/p2_fix_plan_20260612.md)                  | **主レーン**（合議可決） | なし              |
| **V2** | [`v39_combo87106_shadow_deepening_plan.md`](./v39_combo87106_shadow_deepening_plan.md)     | **継続観察**             | 定期（Gate 不要） |
| **V3** | [`v39_data_triggered_optional_lanes_plan.md`](./v39_data_triggered_optional_lanes_plan.md) | **任意**                 | データ到着        |
| **V4** | [`development-posture.md`](../../guide/development-posture.md) §4                          | **保留**                 | 本番再開合議      |

---

## 1. 背景

| 事実                                 | 意味                                                           |
| ------------------------------------ | -------------------------------------------------------------- |
| 09 総合判定 **PASS with follow-ups** | 致命的 Blocker は解消。残りは P2 保守 · ETL · 中期 M-10        |
| v39 Q3 · U4 **closed**               | Phase T プリセット · CB monitor_only 完走                      |
| PiT 監査 **260 違反**                | M-9 スクリプト完了 · **ETL 上流フォロー** がデータ品質の主戦場 |
| v40 Q4 は U3 で **見送り**           | post-review タイミングで **再起票**                            |

---

## 2. Q4 優先順（合議可決 · 2026-06-12）

| 順   | レーン   | 内容                                             | 状態                                                                                                                                                                                                                            |
| ---- | -------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | **V1-A** | P2 バッチ A（M-2〜5 · M-18 · PLAY CI）           | ✅ **2026-06-12**                                                                                                                                                                                                               |
| 2    | **V1-B** | P2 バッチ B〜C（同着 · normalize · fold テスト） | ✅ **2026-06-12**                                                                                                                                                                                                               |
| 3    | **V1-D** | 認証硬化（jti 必須）                             | ✅ **2026-06-12**（PR-P2-6）                                                                                                                                                                                                    |
| 4    | **V1-E** | M-9 ETL follow-up（上流待ち · evidence）         | 🔄 **2026-06-12**（PR-P2-8 Vanguard 側 · [remediation](../../analysis/evidence/pit_etl_remediation_entry_20260612.md) · [上流依頼](../../analysis/evidence/upstream_etl_pit_race_entry_stats_remediation_request_20260612.md)） |
| 並行 | **V2**   | COMBO-87106 round 3+ 観察                        | ✅ **round 3 2026-06-12** — [observation](../../analysis/evidence/combo87106_observation_20260612.md) · 定期観察継続                                                                                                            |
| 中期 | **M-10** | Meta スコアコード分離                            | **v41 以降**（合議可決）                                                                                                                                                                                                        |
| 保留 | **V4**   | 本番再開                                         | 別合議まで                                                                                                                                                                                                                      |

---

## 3. スコープ

### 3.1 In scope（合議可決時）

- 外部レビュー P2 修正（[`p2_fix_plan_20260612.md`](../../analysis/plans/p2_fix_plan_20260612.md)）
- COMBO 継続観察 evidence
- M-9 ETL follow-up evidence（上流調整含む）
- guide / 09 §M 完了報告（P2-full 時）

### 3.2 Out of scope

- 週次 P0-A · 層 A forward · Gate 1–4 正式
- Release B 実開催 · AUD-26 本番観察
- 本番 TOML / NAS `.env` 自動反映
- c8 本番候補 · 緊急本番載せ替え

---

## 4. 合議（2026-06-12 可決）

議題 · 選択肢: [`v40_quarterly_plan_council_entry_20260612.md`](../../analysis/evidence/v40_quarterly_plan_council_entry_20260612.md)  
議事録: [`v40_quarterly_plan_council_minutes_20260612.md`](../../analysis/evidence/v40_quarterly_plan_council_minutes_20260612.md)

可決内容（推奨案一括）:

1. P2 **主レーン** + COMBO **並行**
2. M-9 — Vanguard 内防御先行 · 完全解消は上流 ETL 待ち
3. M-10 — **v41 以降**
4. COMBO **A 継続** · 本番 **再開しない** · V1/V2 採用 · V3 任意 · V4 保留
5. 認証硬化（jti 必須）— **PR-P2-6 着手可**

---

## 5. 改訂履歴

| 日付       | 内容                                                                                                                              |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-12 | 草案起票（合議待ち · P2 メタ完走に伴う v40 再起票）                                                                               |
| 2026-06-12 | **合議可決** — 推奨案一括 · Status **active** · [minutes](../../analysis/evidence/v40_quarterly_plan_council_minutes_20260612.md) |
| 2026-06-12 | **V2 round 3 完走** — [combo87106_observation_20260612.md](../../analysis/evidence/combo87106_observation_20260612.md)            |
