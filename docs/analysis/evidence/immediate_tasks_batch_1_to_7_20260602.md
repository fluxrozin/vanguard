# 即時タスク一括（1〜7）— 2026-06-02

## 概要

[`comprehensive_review_repo_head_20260602.md`](../analysis/evidence/comprehensive_review_repo_head_20260602.md) follow-up のうち、**DB 待ち以外で今すぐ実行可能**だった 7 項目を一括消化した。

---

## 1. 日次プローブ

| コマンド                                            | 結果                |
| --------------------------------------------------- | ------------------- |
| `uv run task analysis:probe-doctrine-forward-weeks` | ✅ JSON 更新        |
| `uv run task analysis:probe-p6-skip-races`          | ✅ `any_skip=false` |

### forward probe サマリ（2026-06-02T02:17 UTC）

| 項目             | 値                                                   |
| ---------------- | ---------------------------------------------------- |
| `p0_ready`       | **true**（w22 · 705 行 · `prod_weekly_exists=true`） |
| `w1_ready`       | **false**（w23–w26 · 0 行）                          |
| `db_ready_count` | 0（Doctrine W1–W4）                                  |

**解釈**: w22 DB は到達済みだが w23 は未到達。P0-A w23 全鎖・Doctrine W1 本実行は **引き続き w23 待ち**。

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

---

## 2. L1-0 — Layer1 純粋レーン TOML テンプレート

| 項目                      | 結果                                                                             |
| ------------------------- | -------------------------------------------------------------------------------- |
| 新規テンプレート          | ✅ `configs/backtest/walk_forward_layer1_pure.template.toml`                     |
| spec 追記                 | ✅ [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md) §4.1 |
| backlog L1-0              | ✅ [`execution-backlog.md`](../guide/execution-backlog.md)                       |
| `ModelConfig` warn テスト | ✅ `uv run pytest tests/unit/test_profitability_model_config_layer1_pure.py -q`  |

---

## 3. R-repo_head-006 — `tactic_profile_v2` docstring

| 項目                   | 結果                                                                                                                                    |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Gate 2 evidence リンク | ✅ **既存** — `src/vanguard/config.py` L290–297（[`tactic_preset_redesign_oof_20260530.md`](./tactic_preset_redesign_oof_20260530.md)） |

追加変更なし（2026-06-02 時点で充足済み）。

---

## 4. P17 Stage 5 監視

**実行**: `bash scripts/monitor_p17_stage5.sh` · `uv run pytest -k "single_race.*410" -q`

| 区分                        | 結果                                        | 備考                                                           |
| --------------------------- | ------------------------------------------- | -------------------------------------------------------------- |
| Legacy API HTTP 410         | ✅ **3 passed**（TestClient + auth bypass） | 無認証 curl は **401**（OAuth 壁 · 想定内）                    |
| `/pro` `/play`              | ✅ **307**                                  | 未ログインリダイレクト（Docker 起動後 · 2026-06-02T11:24 JST） |
| `/legacy`                   | ✅ **200**                                  | 参照 UI                                                        |
| PLAY isolation pytest       | ✅ **4 passed**                             | monitor スクリプト内                                           |
| forward probe（monitor 内） | ✅ §1 と同値                                | exit 2 は `w1_ready=false` のみ                                |
| **4b** 本番旧 API ログ      | ⏳ w23 到達後                               | checklist §P17 Stage 5                                         |

**判定**: Stage 5 **4a（410 挙動）** は単体テストで PASS。**4b** は w23 週次完走後。

---

## 5. BetTypeSpec staging PAT 観察

**実行**（w23 forward 前に可能な範囲）:

```bash
env VANGUARD_BET_TYPE_SPEC=1 VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1 \
  uv run task app:verify-bet-type-spec-staging
uv run pytest tests/unit/test_bet_type_spec.py -q
```

| 項目                                             | 結果                                                                                  |
| ------------------------------------------------ | ------------------------------------------------------------------------------------- |
| `verify_bet_type_spec_staging --require-enabled` | ✅ `all_pass=true`                                                                    |
| 証跡 JSON                                        | ✅ `artifacts/monitoring/mvp_weekly/bet_type_spec_staging_verify_20260602_batch.json` |
| 単体テスト                                       | ✅ **38 passed**（layer1_pure · bet_type_spec · 410 含む）                            |
| **1 週目視**（実運用 forward）                   | ⏳ **2026w23** P0-A 後（C25-GO-2）                                                    |

層 B（w10–w13 案 C PASS）済み。PAT は実運用レーンでの目視 — [staging](./doctrine_integration_bet_type_spec_staging_20260602.md) §PAT。

---

## 6. Gate 2–4 正式合議 — 下書き精査

| Gate   | 下書き                                                                                    | §B（層 B）                    | §A（層 A）                 | 合議前タスク残           |
| ------ | ----------------------------------------------------------------------------------------- | ----------------------------- | -------------------------- | ------------------------ |
| Gate 1 | [`gate1_formal_draft_20260528.md`](./doctrine_integration_gate1_formal_draft_20260528.md) | 充足                          | w23–w24 連続2週 PASS 待ち  | forward 到達後 weekly    |
| Gate 2 | [`gate2_formal_draft_20260528.md`](./doctrine_integration_gate2_formal_draft_20260528.md) | 充足（P3/P6/P10 waiver 含む） | P6 SKIP 数値 · P12 週次    | forward 到達後 replay    |
| Gate 3 | [`gate3_formal_draft_20260528.md`](./doctrine_integration_gate3_formal_draft_20260528.md) | P8/P9/P11 層 B 完走           | 層 A 2週                   | forward 到達後           |
| Gate 4 | [`gate4_formal_draft_20260528.md`](./doctrine_integration_gate4_formal_draft_20260528.md) | P14 waiver · P5 Stage2        | 層 A **4週** · P17 Stage 5 | w23+ · Stage 5 統計 1 週 |

**精査結論**: 下書き・層 B 証跡は **合議可能な状態**。正式判定は **`w1_ready=true` 後の層 A weekly 完走**がトリガー。本バッチでは下書き内容の再確認とプローブ日付の更新のみ実施。

---

## 7. P4 ポートフォリオ最適化バックログ

| ID       | 内容                               | 状態          |
| -------- | ---------------------------------- | ------------- |
| P4-OPT-1 | holdout 窓 objective               | ✅ 2026-05-28 |
| P4-OPT-2 | OOF top-K → gate10 連動 best       | ✅            |
| P4-OPT-3 | Hard bounds 内 doctrine ペナルティ | ✅            |
| P4-OPT-4 | trial 横並び replay 監査           | ✅            |

**再実行**: `uv run task analysis:p4-opt-gate10-audit` — **`status: PASS`** · `audit_exit=0`（約 4.6 分 · 本番 TOML 置換前提にはしない）。

正本: [`doctrine_integration_P4_portfolio_opt_methodology_20260528.md`](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md) §5

---

## 判定

| タスク            | 完了                                     |
| ----------------- | ---------------------------------------- |
| 1 日次プローブ    | ✅                                       |
| 2 L1-0            | ✅                                       |
| 3 Nit docstring   | ✅（既存充足）                           |
| 4 P17 Stage 5     | ✅（4a のみ · 4b は w23 待ち）           |
| 5 BetTypeSpec PAT | ✅（技術検証 · forward 目視は w23 待ち） |
| 6 Gate 2–4 準備   | ✅                                       |
| 7 P4 バックログ   | ✅                                       |

## 参照

- [`execution-backlog.md`](../guide/execution-backlog.md)
- [`strategy-and-roadmap.md`](../guide/strategy-and-roadmap.md) §日次オペ
- [`doctrine-integration-checklist.md`](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
