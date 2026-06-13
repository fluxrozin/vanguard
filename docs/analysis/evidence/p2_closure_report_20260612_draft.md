# P2 対応完了報告（下書き · ETL 待ち · 2026-06-12）

> **Status**: **draft** — P2-full 確定は **M-9 上流 ETL 再監査 PASS** 後。本書は ETL 不要分の完走記録と残ブロッカーを固定する。

## 要点

- **対象**: 統合レビュー [`09_vanguard_integrated_final_review.md`](../../review/09_vanguard_integrated_final_review.md) §F P2 · §D · §E' follow-up
- **結論（暫定）**: **P2-code-complete ✅** · バッチ D/E（Vanguard 側）✅ · **P2-full ⏳**（ETL · M-10 除く）
- **正本**: [`p2_fix_plan_20260612.md`](../plans/p2_fix_plan_20260612.md)

---

## PR 対応表

| PR        | 内容                                          | 状態                              |
| --------- | --------------------------------------------- | --------------------------------- |
| PR-P2-0   | メタ · guide 同期 · 09 §M                     | ✅                                |
| PR-P2-1   | M-2 · M-3                                     | ✅                                |
| PR-P2-2   | M-4 · M-5 · M-18 · PLAY CI                    | ✅                                |
| PR-P2-3   | 同着 fixture                                  | ✅                                |
| PR-P2-4   | `_normalize_weights`                          | ✅                                |
| PR-P2-5   | DL-m4 · fold · guard CI · NAS 設計            | ✅                                |
| PR-P2-6   | jti · auth · preview                          | ✅                                |
| PR-P2-7   | auto_halt レガシー · 封印 tactic UI           | ✅                                |
| PR-P2-8   | M-9 Vanguard 側 · 上流依頼                    | 🔄 監査式合意済 · 中央式 0 件待ち |
| PR-P2-9\* | NAS scheduled 実装 · EV-m1 · TC-n1 · 本下書き | ✅ **2026-06-12**                 |
| PR-P2-M   | M-10 Meta コード分離                          | v41 以降                          |

\* PR 番号は実 PR に合わせて確定する。

---

## ETL 不要タスク（2026-06-12 完走）

| ID / テーマ        | 内容                                                         | 主な成果物                                                                |
| ------------------ | ------------------------------------------------------------ | ------------------------------------------------------------------------- |
| NAS scheduled 実装 | 週次 NAS 実行 · artifacts/integration pytest · 月次 PiT 監査 | `.github/workflows/nas-scheduled.yml` · `scripts/ci/nas_scheduled_run.sh` |
| EV-m1              | Stage1 vs 層 A 採用ゲート対照表                              | `methodology-and-metrics.md` §3.7 · `glossary.md`                         |
| TC-n1              | 重要モジュール coverage CI 下限                              | `ci:coverage` · CI backend-quality                                        |
| P2-full 下書き     | 本報告                                                       | 本ファイル                                                                |

## P2 外 follow-up 深掘り（2026-06-12 完走）

| ID   | 内容                      | 主な追加                                                           |
| ---- | ------------------------- | ------------------------------------------------------------------ |
| M-12 | 予算縮小 · 100 円未満除外 | `test_tactic_stake_policy.py`                                      |
| M-14 | live shrink 到達          | `test_prediction_service_guardrail.py`                             |
| M-20 | 防衛一覧 · gate 境界      | `operations-guide.md` §4.2.4 · `test_doctrine_gate1_boundaries.py` |
| M-21 | v2/v3 mapper · 表示ラベル | `check_pro_race_tactic_mapper.mjs` · CI                            |
| B-4  | CD × CI ゲート            | `check_cd_workflow_ci_gate.py` · CI                                |

---

## P2-full 残ブロッカー

| #   | 項目                          | 状態 | 解除条件                                                   |
| --- | ----------------------------- | ---- | ---------------------------------------------------------- |
| 1   | M-9 データ PiT 正しさ         | 🔄   | 行欠落 ✅ · 監査式合意 ✅ · **中央式 22 件** ETL follow-up |
| 2   | M-10 Meta スコアコード分離    | 延期 | v41 合議後                                                 |
| 3   | 09 §M 最終完了追記            | ⏳   | 上記 1 完了後                                              |
| 4   | Status → **closed**（本報告） | ⏳   | P2-full 合議可決後                                         |

---

## 検証 — 状態

| コマンド                                           | 状態 | 備考                              |
| -------------------------------------------------- | ---- | --------------------------------- |
| `uv run task quality:backend`                      | ✅   | 2026-06-12 緑                     |
| `uv run task ci:coverage`                          | ✅   | TC-n1 · 下限 55% · 実測 58%       |
| `uv run task ci:pytest-skip-baseline`              | ✅   | M-22 維持                         |
| `uv run task ci:cd-workflow-gate`                  | ✅   | B-4                               |
| `node scripts/ci/check_pro_race_tactic_mapper.mjs` | ✅   | M-21                              |
| NAS scheduled（初回）                              | ⏳   | secrets 設定後 · 手動 dispatch 可 |

---

## 09 総合判定への位置づけ

- **P0/P1** は 2026-06-12 完走済み。
- **P2 Vanguard 内** は本下書き時点で **実装・文書・CI ゲートまで完走**（M-9 データ · M-10 除く）。
- **PASS with follow-ups** の follow-up 残: **M-9 監査式合意**（239/22 件 · 行欠落は解消） · **M-10 中期**。

---

## 改訂履歴

| 日付       | 内容                                                                                                                                    |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-12 | 下書き起票（ETL 待ち · P2 残タスク ETL 不要分）                                                                                         |
| 2026-06-13 | M-9 上流回答反映 — 行欠落解消 · §7 条件 2 未達 · [`pit_race_entry_stats_reaudit_20260613.md`](pit_race_entry_stats_reaudit_20260613.md) |
