# P2 対応完了報告（外部レビュー 09 向け · 2026-06-13）

## 要点

- **対象**: 統合レビュー [`09_vanguard_integrated_final_review.md`](../../review/09_vanguard_integrated_final_review.md) §F P2 · §D · §E' follow-up · §M
- **結論**: **P2-full 完了** — バッチ A〜E ✅ · M-9 データ PiT PASS ✅ · `quality:backend` 緑
- **正本**: [`p2_fix_plan_20260612.md`](../plans/p2_fix_plan_20260612.md)
- **延期**: M-10 Meta スコアコード分離 — **v41 以降**（spec 正本のみ P2 スコープ外）

---

## PR 対応表

| PR        | 内容                                | 状態              |
| --------- | ----------------------------------- | ----------------- |
| PR-P2-0   | メタ · guide 同期 · 09 §M           | ✅                |
| PR-P2-1   | M-2 · M-3                           | ✅                |
| PR-P2-2   | M-4 · M-5 · M-18 · PLAY CI          | ✅                |
| PR-P2-3   | 同着 fixture                        | ✅                |
| PR-P2-4   | `_normalize_weights`                | ✅                |
| PR-P2-5   | DL-m4 · fold · guard CI · NAS 設計  | ✅                |
| PR-P2-6   | jti · auth · preview                | ✅                |
| PR-P2-7   | auto_halt レガシー · 封印 tactic UI | ✅                |
| PR-P2-8   | M-9 ETL · PiT 監査                  | ✅ **2026-06-13** |
| PR-P2-9\* | NAS scheduled · EV-m1 · TC-n1       | ✅ **2026-06-12** |
| PR-P2-M   | M-10 Meta コード分離                | v41 以降          |

\* PR 番号は実 PR に合わせて確定する。

---

## M-9 データ PiT（PR-P2-8 · 2026-06-13 完走）

| 段階            | 日付       | 内容                                                    | evidence                                                                                                                                         |
| --------------- | ---------- | ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| 初回監査        | 2026-06-12 | 総合式 260 違反検出                                     | [`pit_race_entry_stats_audit_20260612.md`](pit_race_entry_stats_audit_20260612.md)                                                               |
| 上流依頼        | 2026-06-12 | ETL バックフィル依頼                                    | [`upstream_etl_pit_race_entry_stats_remediation_request_20260612.md`](upstream_etl_pit_race_entry_stats_remediation_request_20260612.md)         |
| 上流回答        | 2026-06-13 | 2019 行欠落解消 · 中央式 22 件                          | [`upstream_etl_pit_race_entry_stats_remediation_response_20260613.md`](upstream_etl_pit_race_entry_stats_remediation_response_20260613.md)       |
| 監査式合意      | 2026-06-13 | PASS 正本 = `horse_finish_jra`                          | [`upstream_etl_pit_race_entry_stats_audit_formula_agreement_20260613.md`](upstream_etl_pit_race_entry_stats_audit_formula_agreement_20260613.md) |
| 22 件 follow-up | 2026-06-13 | 偽陽性（中止・失格中間走）· exception_cd 改訂提案       | [`upstream_etl_pit_race_entry_stats_22_followup_20260613.md`](upstream_etl_pit_race_entry_stats_22_followup_20260613.md)                         |
| 再監査 PASS     | 2026-06-13 | seed 固定 · 中央式 **violation_count = 0**              | [`pit_race_entry_stats_reaudit_pass_20260613.md`](pit_race_entry_stats_reaudit_pass_20260613.md)                                                 |
| ETL 状況報告    | 2026-06-13 | 改訂 SQL 採用 · 突合 PASS · M-9 完走連絡                | [`upstream_etl_pit_race_entry_stats_vanguard_status_report_20260613.md`](upstream_etl_pit_race_entry_stats_vanguard_status_report_20260613.md)   |
| **ETL 了承**    | 2026-06-13 | 双方クローズ · 合意書付録 A 記入 · check-integrity 組込 | [`upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md`](upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md)           |

**監査式（確定）**: `horse_finish_jra` · `exception_cd IN ('0','4','5','6','7')` · 1000 頭サンプル · decrease = 0 必須。

**再発防止（ETL）**: `jvstable check-integrity` 日次 — PiT / 行欠落チェック組込済み（了承返信 §2）。

**実装（Vanguard）**: `src/vanguard/analysis/pit_race_entry_stats_audit.py` · `scripts/audit_pit_race_entry_stats.py`（`--finish-scope jra` 既定）。

---

## ETL 不要タスク（2026-06-12 完走）

| ID / テーマ        | 内容                                                         | 主な成果物                                                                |
| ------------------ | ------------------------------------------------------------ | ------------------------------------------------------------------------- |
| NAS scheduled 実装 | 週次 NAS 実行 · artifacts/integration pytest · 月次 PiT 監査 | `.github/workflows/nas-scheduled.yml` · `scripts/ci/nas_scheduled_run.sh` |
| EV-m1              | Stage1 vs 層 A 採用ゲート対照表                              | `methodology-and-metrics.md` §3.7 · `glossary.md`                         |
| TC-n1              | 重要モジュール coverage CI 下限                              | `ci:coverage` · CI backend-quality                                        |

## P2 外 follow-up 深掘り（2026-06-12 完走）

| ID   | 内容                      | 主な追加                                                           |
| ---- | ------------------------- | ------------------------------------------------------------------ |
| M-12 | 予算縮小 · 100 円未満除外 | `test_tactic_stake_policy.py`                                      |
| M-14 | live shrink 到達          | `test_prediction_service_guardrail.py`                             |
| M-20 | 防衛一覧 · gate 境界      | `operations-guide.md` §4.2.4 · `test_doctrine_gate1_boundaries.py` |
| M-21 | v2/v3 mapper · 表示ラベル | `check_pro_race_tactic_mapper.mjs` · CI                            |
| B-4  | CD × CI ゲート            | `check_cd_workflow_ci_gate.py` · CI                                |

---

## P2 Major 解消サマリ

| ID / テーマ          | 解消内容                                         |
| -------------------- | ------------------------------------------------ |
| M-2 · M-3            | plain-language 除外 · 開発姿勢日付正本           |
| M-4 · M-5 · M-18     | EV 式 · 戦術プリセット · roi_proxy 凍結          |
| PLAY · grep CI       | obsolete 注記 · `ci:docs-spec-pro-play-residual` |
| 同着 fixture         | `test_settlement_dead_heat.py`                   |
| TC-m3                | `normalize_portfolio_weights` 一本化             |
| DL-m4 · fold · guard | defaults 対照 · 外側 fold テスト · guard CI      |
| OS-m1〜m3            | jti 必須 · auth deny-by-default · preview TTL    |
| auto_halt · 封印 UI  | レガシー削除 · 封印 tactic 422                   |
| M-9                  | PiT 監査定例化 · ETL 連携 · **改訂後 PASS**      |
| NAS · EV-m1 · TC-n1  | 定例 CI · ゲート対照 · coverage 下限             |

---

## 検証 — 状態

| コマンド                                                         | 状態 | 備考                                           |
| ---------------------------------------------------------------- | ---- | ---------------------------------------------- |
| `uv run task quality:backend`                                    | ✅   | 2026-06-13 緑                                  |
| `uv run task ci:coverage`                                        | ✅   | TC-n1 · 下限 55%                               |
| `uv run task ci:pytest-skip-baseline`                            | ✅   | M-22 維持                                      |
| `uv run task ci:cd-workflow-gate`                                | ✅   | B-4                                            |
| `node scripts/ci/check_pro_race_tactic_mapper.mjs`               | ✅   | M-21                                           |
| `uv run task analysis:audit-pit-race-entry-stats:etl-crosscheck` | ✅   | M-9 · seed 固定 · violation_count = 0 · exit 0 |
| NAS scheduled（初回）                                            | ⏳   | secrets 設定後 · 手動 dispatch 可              |

---

## 残 follow-up（P2 スコープ外）

| 項目                   | 状態     | 備考                                                                      |
| ---------------------- | -------- | ------------------------------------------------------------------------- |
| M-10 Meta コード分離   | v41 以降 | spec 正本 [`meta-score-semantics.md`](../../spec/meta-score-semantics.md) |
| NAS scheduled 初回実行 | 運用待ち | 実装済み · secrets 後 dispatch                                            |
| 総合式 PiT 監査        | 診断のみ | 地方・海外合間の +2 は参考指標（PASS 対象外）                             |

---

## 09 総合判定への位置づけ

- **P0/P1** は 2026-06-12 完走済み（[`p0_closure_report_20260612.md`](p0_closure_report_20260612.md) · [`p1_closure_report_20260612.md`](p1_closure_report_20260612.md)）。
- **P2-full** は **2026-06-13 完走** — M-10 コード分離を除く 09 §F P2 項目は解消。
- **PASS with follow-ups** の残: **M-10 中期** のみ。

---

## 締め作業（本報告）

| 作業             | evidence / 更新先                                                                                |
| ---------------- | ------------------------------------------------------------------------------------------------ |
| PiT 監査 PASS    | [`pit_race_entry_stats_reaudit_pass_20260613.md`](pit_race_entry_stats_reaudit_pass_20260613.md) |
| 09 §M 完了追記   | [`09_vanguard_integrated_final_review.md`](../../review/09_vanguard_integrated_final_review.md)  |
| backlog 同期     | [`execution-backlog.md`](../../guide/execution-backlog.md)                                       |
| 下書き supersede | [`p2_closure_report_20260612_draft.md`](p2_closure_report_20260612_draft.md)                     |

---

## 改訂履歴

| 日付       | 内容                                      |
| ---------- | ----------------------------------------- |
| 2026-06-13 | 確定版起票 — P2-full 完走 · M-9 PASS 反映 |
