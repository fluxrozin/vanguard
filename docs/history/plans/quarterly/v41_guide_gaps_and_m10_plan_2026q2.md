# v41 次四半期開発計画 — 指南書ギャップ · M-10（2026 Q2 草案）

Status: **closed** — W1–W4 完走 · W5 **waived** · W6 保留 — [closure](../../analysis/evidence/v41_quarterly_plan_closure_20260620.md) **2026-06-20**  
Related: [`meta-score-semantics.md`](../../../spec/meta-score-semantics.md) · [`backtest_reporting_guide.md`](../../../guide/backtest_reporting_guide.md) · [`fpa003_fpa004_performance_audit_20260613.md`](../../../analysis/evidence/fpa003_fpa004_performance_audit_20260613.md) · [`development-posture.md`](../../../guide/development-posture.md)

**開発姿勢**: **本番運用なし** — 本計画の成果は **spec / テスト / 開発 Shadow / evidence** に留め、Gate · 層 A · 本番 TOML 自動反映は **行わない**。

---

## 0. 文書の目的

v40（P2 完走 · FPA 監査完走）後、**2026-06 〜 2026-09（Q2 目安）** に進める開発テーマを束ねる **傘計画** である。**2026-06-13 合議可決** — 着手の正本とする。

### 0.1 本書が答える問い

1. **M-10 Meta スコアコード分離**をどう進めるか
2. **指南書ギャップ**（DSR/PBSR · CLV · 封印テスト · PNG 図表）をどの順で埋めるか
3. **COMBO / FPA 定期監視**を v41 にどう位置づけるか

### 0.2 子計画

| ID     | 計画書 / 正本                                                                        | 種別           | トリガ |
| ------ | ------------------------------------------------------------------------------------ | -------------- | ------ |
| **W1** | [`meta-score-semantics.md`](../../../spec/meta-score-semantics.md) — M-10 コード分離 | **主レーン**   | なし   |
| **W2** | 指南書ギャップ — DSR/PBSR · `odds_at_decision` / CLV                                 | **即時着手可** | なし   |
| **W3** | COMBO-87106 定期観察（v40 V2 継承）                                                  | **並行**       | 月次   |
| **W4** | FPA 定期性能監視（U4 / legacy_five）                                                 | **並行**       | 月次   |
| **W5** | 封印テスト窓 · PNG 図表（matplotlib）                                                | **中期**       | データ |
| **W6** | 本番再開準備                                                                         | **保留**       | 別合議 |

---

## 1. 背景

| 事実                         | 意味                                                                                                                                                                |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| v40 V1 **2026-06-13 完走**   | P2-full · M-9 ETL follow-up 完了                                                                                                                                    |
| FPA003/FPA004 **2026-06-13** | 性能監査パイプライン仕上げ · `continue_review`                                                                                                                      |
| 指南書ギャップ               | DSR/PBSR · CLV · 封印窓 · PNG が未完了 — [`fpa003_fpa004_performance_audit_20260613.md`](../../../analysis/evidence/fpa003_fpa004_performance_audit_20260613.md) §4 |
| M-10                         | spec 正本のみ — コード分離は v41 主レーン                                                                                                                           |

---

## 2. Q2 優先順（合議可決 · 2026-06-13）

| 順   | レーン   | 内容                                    | 状態                                                                                                                                               |
| ---- | -------- | --------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | **W2-a** | DSR/PBSR を監査パイプラインに配線       | ✅ **2026-06-13** — `guide_comparison_statistics` · FPA 再生成は次回定期                                                                           |
| 2    | **W2-b** | `odds_at_decision` 中間ログ必須化 · CLV | ✅ **2026-06-13** — `standard_v3_audit_collect`                                                                                                    |
| 3    | **W1**   | M-10 Meta スコアコード分離（案 A）      | ✅ **2026-06-13** — [evidence](../../../analysis/evidence/m10_meta_ev_separation_20260613.md)                                                      |
| 並行 | **W3**   | COMBO-87106 round 4+                    | ✅ **round 4 2026-06-13** — [observation](../../../analysis/evidence/combo87106_observation_20260613.md)                                           |
| 並行 | **W4**   | FPA 月次再実行                          | ✅ **2026-06-13 再生成完走** — DSR/PBSR · CLV · equity PNG                                                                                         |
| 中期 | **W5**   | 封印窓 · PNG                            | **waived** — PNG 完走 · 封印窓は本番運用なしのため **必須にしない** — [closure](../../../analysis/evidence/v41_quarterly_plan_closure_20260620.md) |
| 保留 | **W6**   | 本番再開                                | 別合議まで                                                                                                                                         |

---

## 3. スコープ

### 3.1 In scope

- M-10 コード分離（Meta スコアと EV 確率の分離 · 案 A 優先）
- 指南書 §6.4 DSR/PBSR · §5.2 CLV の監査パイプライン完走
- COMBO / FPA 定期 evidence
- v40 傘計画のクローズ同期

### 3.2 Out of scope

- 本番 TOML / NAS prod 自動反映
- Gate 1–4 正式 · 層 A forward
- 性能監査での閾値探索

---

## 4. 合議（2026-06-13 可決）

議題 · 選択肢: [`v41_quarterly_plan_council_entry_20260613.md`](../../../analysis/evidence/v41_quarterly_plan_council_entry_20260613.md)  
議事録: [`v41_quarterly_plan_council_minutes_20260613.md`](../../../analysis/evidence/v41_quarterly_plan_council_minutes_20260613.md)

可決内容（推奨案一括）:

1. **W1 主レーン** + **W2 即時** + COMBO/FPA **並行**
2. M-10 — 案 A（Stage1 確率を EV に · Meta は MILP 重みのみ）を **第一実装**
3. 指南書ギャップ W2-a/b — **2026-06-13 着手完走**
4. COMBO **A 継続** · 本番 **再開しない**
5. v40 Status → **closed**（本計画に引き継ぎ）

---

## 5. 改訂履歴

| 日付       | 内容                                                                                                  |
| ---------- | ----------------------------------------------------------------------------------------------------- |
| 2026-06-13 | 草案起票 · **合議可決** — W2-a/b 完走 · W3 round 4 · W1 着手                                          |
| 2026-06-13 | W1 M-10 案 A 完走 · W4 FPA 再生成完走 · W5 PNG equity 完走（封印窓はデータ待ち）                      |
| 2026-06-20 | **closed** — W5 waived · [closure](../../../analysis/evidence/v41_quarterly_plan_closure_20260620.md) |
