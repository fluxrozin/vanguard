# 週次 portfolio 監査の自己ラッチ防止 — 2026-08-14

## 要点

- **目的**: 前週 `stop` が翌週の見送り率監査を 0 円にし、再び `stop` する循環を止める。
- **変更**: 見送り率用のシミュレーションは TOML 戦略のまま（乗数 1.0）。監視用 would-apply のみ記録する。
- **再実行**: 2026w25〜w32 の portfolio 監査を再実行済み。見送り 100% は解消し、主因は予測差ゲートに戻った。
- **本番 TOML / ライブ賭け金**: 変更なし。

---

## 1. 事実（変更前）

| 週      | 前週 action | 監査に掛かった乗数 | 見送り率 |
| ------- | ----------- | -----------------: | -------: |
| 2026w24 | shrink      |                0.5 |     0.86 |
| 2026w25 | **stop**    |              **0** |      1.0 |
| 2026w32 | stop        |                  0 |      1.0 |

`run_weekly_pipeline._run_portfolio_audit` が `apply_combined_guardrail_multiplier` で前週 `operation_recommendation` を賭け金に載せていた。  
`action=stop` → 乗数 0 → `staking_mode=halt` → 関門通過レースも `allocation_zero` → `no_bet_rate=1` → 再 stop。

---

## 2. 変更内容

| 項目     | 内容                                                                                      |
| -------- | ----------------------------------------------------------------------------------------- |
| 実装     | `build_weekly_portfolio_health_audit_context`（`guardrail_multiplier.py`）                |
| 配線     | `scripts/run_weekly_pipeline.py` の `_run_portfolio_audit`                                |
| 監視記録 | `*_auto_halt_precheck.json` に `portfolio_health_audit`（would-apply · latch_prevention） |
| テスト   | `tests/unit/analysis/test_guardrail_multiplier.py`                                        |
| 文書     | `operations-guide.md` §4.2.3 · `api-and-data-contract.md` I3                              |

---

## 3. 再実行結果（2026-08-14）

コマンド: `uv run task analysis:rerun-portfolio-audit-week` → `analysis:mvp-weekly-summary`  
対象: **2026w25〜w32**（バックアップ: `race_decision_pre_latch_fix_20260814.csv` · `*_pre_latch_fix_20260814.json`）

| 週      | 見送り率（旧） | 見送り率（新） | BET レース | レース単位の主因（新）      |
| ------- | -------------: | -------------: | ---------: | --------------------------- |
| 2026w25 |            1.0 |          0.764 |         17 | 予測差 51 · 対象外 4        |
| 2026w26 |            1.0 |          0.681 |         23 | 予測差 44 · 対象外 5        |
| 2026w27 |            1.0 |          0.764 |         17 | 予測差 53 · 対象外 2        |
| 2026w28 |            1.0 |          0.778 |          8 | 予測差 28                   |
| 2026w29 |            1.0 |          0.792 |         15 | 予測差 54 · 対象外 3        |
| 2026w30 |            1.0 |          0.736 |         19 | 予測差 51 · 対象外 2        |
| 2026w31 |            1.0 |          0.861 |         10 | 予測差 53 · EV 4 · 対象外 5 |
| 2026w32 |            1.0 |          0.708 |         21 | 予測差 46 · EV 3 · 対象外 2 |

読み方:

1. **配分ゼロの自己ラッチは消えた**（再実行後のレース主因に `allocation_zero` が並ばない）。
2. 残る見送りの本丸は **予測差ゲート**（`min_confidence_gap`）。
3. 見送り率がなお 0.35 超のため、週次 `recommended_action=stop` は当面残る（別レーンの課題）。

ログ確認例（w32）: `health_audit_guardrail_multiplier=1.0` · `monitoring_would_apply_multiplier=0.0` · `prior_operation_action=stop`。

---

## 4. Done 条件

1. 前週 `stop` でも監査 params の `guardrail_multiplier` は 1.0 ✅
2. `monitoring_would_apply_multiplier` は 0.0 を記録できる ✅
3. 単体テスト PASS ✅
4. 本番 TOML 自動反映なし ✅
5. w25〜w32 再実行で見送り 100% が解消 ✅

---

## 5. 次アクション

1. 予測差ゲート感度（影）— ✅ [`confidence_gap_sensitivity_post_latch_20260814.md`](confidence_gap_sensitivity_post_latch_20260814.md)（閾値緩和は否決維持）
2. 見送り率が 0.35 を下回る週が続くか、次週以降の通常 P0-A で確認する
3. 閾値以外（週次メタの確率差の質）は別レーンで検討する

---

## 6. 更新履歴

| 日付       | 内容                                        |
| ---------- | ------------------------------------------- |
| 2026-08-14 | 初版実装                                    |
| 2026-08-14 | w25〜w32 再実行 · 前後比較表 · 次アクション |
