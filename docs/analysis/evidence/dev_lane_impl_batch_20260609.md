# 開発レーン実装バッチ — rank_ratio · P7 shrink · P4-OPT · 裁量予算

- generated_at: **2026-06-09**
- 開発モード（本番 TOML 自動反映なし）

## 0. 要点

| ID    | 項目                                     | 状態    | 正本コード / CLI                                                   |
| ----- | ---------------------------------------- | ------- | ------------------------------------------------------------------ |
| DEV-1 | **rank_ratio** (`popularity / n_horses`) | ✅ 実装 | `zone.py` · `append_rank_ratio_zone_columns` · `features.py`       |
| DEV-2 | **P7 shrink** (`guardrail_multiplier`)   | ✅ 実装 | `guardrail_multiplier.py` · `PortfolioParams.guardrail_multiplier` |
| DEV-3 | **P4-OPT 2>4>1>3 統合**                  | ✅ CLI  | `p4_opt_pipeline.py` · `analysis:p4-opt-pipeline`                  |
| DEV-4 | **裁量予算 vessel** (週次 1%)            | ✅ 実装 | `discretionary_budget.py` · `VANGUARD_DISCRETIONARY_BUDGET_DIR`    |

**WIN5**: 変更なし（凍結 · 非対応）。

## 1. DEV-1 rank_ratio

- Layer1 禁止列は維持（`banned_feature_columns.json` に `rank_ratio` 登録済）
- Portfolio 観測: `attach_zone_columns_to_candidates` · `append_rank_ratio_zone_columns`
- 特徴量パイプライン: `popularity` があるとき `features.py` で観測列のみ付与

## 2. DEV-2 P7 shrink

- 乗数原理: `stake_after_guardrail = stake * guardrail_multiplier`
- 合成ソース: 前週 `operation_recommendation` · auto-halt warn (0.5) · runtime `temporary_bet_size_scale`
- 配線: 週次 `run_weekly_pipeline` 券種別監査 · ライブ `_load_portfolio_params`
- **本番 auto-halt 自動停止は変更なし**（監視 JSON のみ）

## 3. DEV-3 P4-OPT パイプライン

優先度 **2>4>1>3**:

1. OPT-2 gate10 best 選定
2. OPT-4 横並び replay 監査
3. OPT-1+3（`--run-optimization` 時）holdout objective + doctrine interior penalty

```bash
uv run task analysis:p4-opt-pipeline
uv run task analysis:p4-opt-pipeline -- --run-optimization --optimization-trials 3
```

## 4. DEV-4 裁量予算

- 上限: 週次 `kelly_bankroll` の **1%**
- 保存: `var/discretionary_budget/<week>/ledger.jsonl`
- API/UI 配線: **2026-06-09** — `GET /api/portfolio/discretionary-budget/{week_label}` · `POST /api/portfolio/discretionary-budget/record` · PRO ダッシュボード `V2DiscretionaryBudgetCard`

## 5. 関連クローズ（同日）

- フォローアップ検証 PASS: [`dev_lane_followup_verification_20260609.md`](./dev_lane_followup_verification_20260609.md)
- P1 研究・記録: [`phase_p1_research_record_closure_20260609.md`](./phase_p1_research_record_closure_20260609.md)
- P0 能動レーン: [`phase_t_p0_research_l1_candidate_closure_20260609.md`](./phase_t_p0_research_l1_candidate_closure_20260609.md)
- AUD-6〜10 再 BT: [`phase_p1_unreflected_impl_bt_20260609.md`](./phase_p1_unreflected_impl_bt_20260609.md)
