# AUD-30 — ライブ週次ガードレール削除 — 実装計画 — 2026-06-20

Status: **closed** — 2026-06-20 Phase 1 完了 — Phase 2 UX 2026-06-21 — [closure](../evidence/aud30_live_guardrail_removal_closure_20260620.md) · [Phase 2](../evidence/aud30_live_guardrail_removal_phase2_closure_20260621.md)  
Related: [`operations-guide.md`](../../guide/operations-guide.md) §4.2.3a · [`v42_post_batch_closure_plan_2026q3.md`](../../plan/active/v42_post_batch_closure_plan_2026q3.md) X1 · [`api-and-data-contract.md`](../../spec/api-and-data-contract.md) §4.14 I3

**本番 TOML 自動反映禁止** — コード整理 · spec 同期 · evidence 完走後にのみ運用方針を固定する。

---

## 要点

- **この文書の目的**: 本番ライブへの週次ガードレール適用を **コードから削除** し、監視のみの姿勢を固定する。
- **読者が取る判断**: Phase 1 を v42 主レーンで実装する。週次 JSON の記録と MILP 安全柵は **残す**。
- **いま関係あること**: 当面 `VANGUARD_LIVE_GUARDRAIL_ENABLED=0` だが、**フラグごと廃止**する。

---

## 1. 背景

| 事実                  | 意味                                                         |
| --------------------- | ------------------------------------------------------------ |
| 2026-06-14 運用者合意 | 購入停止・週次ガードレールの live 適用は段階的に削除する意向 |
| 現状既定              | `VANGUARD_LIVE_GUARDRAIL_ENABLED=0` — 監視のみ               |
| 総合レビュー          | R-i3-001 解消済み — `guardrail_multiplier=0` が正本          |
| 開発姿勢              | 本番運用なし — 実装はコード整理が主目的                      |

---

## 2. 削除 vs 維持

### 2.1 Phase 1 で削除

| 対象                                        | パス / シンボル                                                        |
| ------------------------------------------- | ---------------------------------------------------------------------- |
| live ガードレール適用                       | `guardrail_multiplier.apply_live_portfolio_guardrail` の live 呼び出し |
| 環境変数                                    | `VANGUARD_LIVE_GUARDRAIL_ENABLED`（`config.py`）                       |
| ガードレール起因の live `staking_mode=halt` | `prediction_service._load_portfolio_params()` 経路                     |

### 2.2 維持（削除しない）

| 対象                                           | 理由              |
| ---------------------------------------------- | ----------------- |
| 週次 `mvp_weekly` · `operation_recommendation` | 監視正本          |
| `guardrail_multiplier` 週次合成                | 週次 JSON 記録    |
| PRO/Dev ダッシュボード表示                     | 運用者の目視      |
| MILP 安全柵 · fallback サーキット · 予算 cap   | §4.2.4 別層       |
| `auto_halt` precheck `monitoring_only`         | CB 監視           |
| `temporary_bet_size_scale`                     | 手動縮小 override |

### 2.3 Phase 2（2026-06-21 完走 · rollback 記録は保留）

| 対象                                     | 備考                | 状態                                                                                           |
| ---------------------------------------- | ------------------- | ---------------------------------------------------------------------------------------------- |
| 購入停止向け UX 読み替え                 | Frontend ラベル整理 | ✅ [Phase 2 closure](../evidence/aud30_live_guardrail_removal_phase2_closure_20260621.md)      |
| 週次 `run_weekly_pipeline` rollback 記録 | 別途合議            | **可決** — ops §4.2.3b — [minutes](../evidence/v43_pending_councils_batch_minutes_20260621.md) |

---

## 3. 実装フェーズ

| Phase | 内容                       | 成果物                                                            | Gate            |
| ----- | -------------------------- | ----------------------------------------------------------------- | --------------- |
| **0** | 本計画合議                 | 本ファイル · council minutes                                      | **可決**        |
| **1** | live 経路削除 · テスト更新 | `prediction_service.py` · `config.py` · `guardrail_multiplier.py` | pytest          |
| **2** | spec / ops 同期            | `api-and-data-contract.md` · `operations-guide.md` §4.2.3a/4.2.4  | docs lint       |
| **3** | evidence 完走              | `aud30_live_guardrail_removal_closure_20260620.md`                | quality:backend |

---

## 4. 完了条件（Done）

| #   | 条件                                                                       |
| --- | -------------------------------------------------------------------------- |
| 1   | live 経路で `apply_live_portfolio_guardrail` が呼ばれない                  |
| 2   | `VANGUARD_LIVE_GUARDRAIL_ENABLED` が削除または deprecated 不可（完全削除） |
| 3   | 週次 JSON に `guardrail_multiplier` が引き続き記録される                   |
| 4   | `test_guardrail_multiplier.py` · preview 系テスト PASS                     |
| 5   | spec §4.14 I3 と ops §4.2.4 が整合                                         |

---

## 5. リスク

| リスク                                     | 対策                                                  |
| ------------------------------------------ | ----------------------------------------------------- |
| 本番再開時に live 停止が欲しくなる         | 履歴 evidence · `temporary_bet_size_scale` で手動縮小 |
| テストが `LIVE_GUARDRAIL_ENABLED=1` に依存 | テストを監視専用パスに更新                            |
| I3 契約との矛盾                            | multiplier=0 正本を維持 · live 適用削除のみ           |

---

## 6. 更新履歴

| 日付       | 内容                               |
| ---------- | ---------------------------------- |
| 2026-06-20 | 初版 — v42 合議可決 · Phase 1 着手 |
