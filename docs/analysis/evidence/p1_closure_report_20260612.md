# P1 対応完了報告（外部レビュー 09 向け · 2026-06-12）

## 要点

- **対象**: 統合レビュー [`09_vanguard_integrated_final_review.md`](../../review/09_vanguard_integrated_final_review.md) §F P1 推奨順 14 項目（M-13〜M-22）
- **結論**: **P1-full 完了** — 実装 PR #15 · PiT 監査 evidence 起票 · `quality:backend` 緑
- **正本**: 計画 [`p1_fix_plan_20260612.md`](../plans/p1_fix_plan_20260612.md) · PiT 監査 [`pit_race_entry_stats_audit_20260612.md`](./pit_race_entry_stats_audit_20260612.md)

## PR 対応表

| PR  | 項目       | main マージ | 主な変更                                                               |
| --- | ---------- | ----------- | ---------------------------------------------------------------------- |
| #15 | M-13〜M-22 | `bb16a0f`   | P1 推奨 14 項目一括 · 232 TOML legacy opt-in · CI skip ベースライン 等 |

## 実施一覧

| #   | ID       | 内容                              | 主な変更                                               | 状態   |
| --- | -------- | --------------------------------- | ------------------------------------------------------ | ------ |
| 1   | M-13     | MILP 柵                           | `milp_selector.py` · `test_milp_guardrails.py`         | ✅     |
| 2   | M-14     | live guardrail_multiplier         | `prediction_service.py` · `guardrail_multiplier.py`    | ✅     |
| 3   | M-20     | fallback circuit 既定 ON + 防衛表 | `prediction_service.py` · `operations-guide.md` §4.2.4 | ✅     |
| 4   | M-24     | 推論欠損列 fail-loud              | `inference_engine.py`                                  | ✅     |
| 5   | M-8      | meta strict odds_t30_source       | `meta_model_runner.py`                                 | ✅     |
| 6   | M-7      | legacy include_odds opt-in        | `profitability_runner.py` · 232 TOML                   | ✅     |
| 7   | M-11     | calib_for_save rank blend         | `model.py`                                             | ✅     |
| 8   | M-16〜18 | run_meta 再現性                   | `run_reproducibility_meta.py`                          | ✅     |
| 9   | M-23     | デプロイロールバック              | `deploy-vanguard.sh --rollback`                        | ✅     |
| 10  | M-15     | greedy 100 円再丸め               | `portfolio_simulator.py`                               | ✅     |
| 11  | M-10     | Meta スコア意味論                 | `docs/spec/meta-score-semantics.md`（spec のみ）       | ✅\*   |
| 12  | M-21     | v2/v3 tactic mapper               | `scripts/ci/check_pro_race_tactic_mapper.mjs`          | ✅     |
| 13  | M-9      | PiT 監査                          | `scripts/audit_pit_race_entry_stats.py` · 本監査       | ✅\*\* |
| 14  | M-22     | pytest skip CI ベースライン       | `scripts/ci/check_pytest_skip_baseline.py` · CI        | ✅     |

\* M-10: コード分離（EV と Meta スコア）は **中期 follow-up** — spec 正本のみ P1 完了。  
\*\* M-9: 監査 **260 違反** — スクリプト・定例実行は完了。データ品質は ETL フォロー（[`pit_race_entry_stats_audit_20260612.md`](./pit_race_entry_stats_audit_20260612.md)）。

## 検証 — 状態

| コマンド                                           | 状態      | 備考                              |
| -------------------------------------------------- | --------- | --------------------------------- |
| `uv run task quality:backend`                      | ✅        | lint / format / type / test       |
| `uv run task ci:pytest-skip-baseline`              | ✅        | M-22                              |
| `node scripts/ci/check_pro_race_tactic_mapper.mjs` | ✅        | M-21                              |
| PiT 監査（要 DB）                                  | ✅ 実行済 | 260 違反 · exit 2 — evidence 参照 |
| `uv run task docs:format:check`                    | ✅        | P1 追加 docs                      |

## P1 Major 解消サマリ

| ID       | 解消内容                                            |
| -------- | --------------------------------------------------- |
| M-13     | MILP halt · kelly cap · guardrail 乗数              |
| M-14     | live `guardrail_multiplier` 配線                    |
| M-15     | greedy 縮小後 floor_100                             |
| M-7      | legacy odds レーン opt-in 必須化                    |
| M-8      | meta CSV strict `odds_t30_source`                   |
| M-9      | PiT 監査スクリプト + 2026-06-12 定例実行            |
| M-10     | Meta スコア意味論 spec（`meta-score-semantics.md`） |
| M-11     | calib_for_save rank blend 合成一致                  |
| M-16〜18 | run_meta git_sha · config 凍結 · gate 中間状態      |
| M-20     | fallback circuit 既定 ON · 防衛一覧                 |
| M-21     | v2/v3 tactic mapper CI 契約                         |
| M-22     | pytest skip 件数ベースライン                        |
| M-23     | deploy `--rollback`                                 |
| M-24     | 推論欠損列 warning + 閾値 fail                      |

## 09 総合判定への位置づけ

- **P0 Blocker 5 件 + M-6/M-12** は P0 完了（§K）。
- **P1 Major 14 件** は **2026-06-12 時点でコード・文書・テスト上は解消** した（M-10 コード分離 · M-9 データ品質を除く）。
- **09 §A** の `8557b64` FAIL スナップショットは維持。**bb16a0f 追記**で Blocker · P1 Major は解消済みとし、残り **P2** · **M-10 中期** · **M-9 ETL フォロー** を follow-up とする。

## 締め作業（本報告）

| 作業          | evidence                                                                                        |
| ------------- | ----------------------------------------------------------------------------------------------- |
| PiT 定例監査  | [`pit_race_entry_stats_audit_20260612.md`](./pit_race_entry_stats_audit_20260612.md)            |
| 09 §L 追記    | [`09_vanguard_integrated_final_review.md`](../../review/09_vanguard_integrated_final_review.md) |
| 監査 SQL 修正 | `scripts/audit_pit_race_entry_stats.py`（`race_entries` JOIN · JSONB 合計式）                   |

## 改訂履歴

| 日付       | 内容                                         |
| ---------- | -------------------------------------------- |
| 2026-06-12 | P1 全件完了（簡易版）                        |
| 2026-06-12 | P1 締め — PR 表 · 検証表 · PiT evidence 追記 |
