# Doctrine Integration P4-OPT-1 / OPT-3 — holdout 窓・interior penalty — 2026-05-28

## 概要

P4 ポートフォリオ Optuna の **OOF 分布と層 B gate10 分布の乖離**、および **Hard 段階で bounds 内 `doctrine_penalty ≈ 0`** 問題に対し、合議可決済みの P4-OPT-1 / OPT-3 を実装・スモーク実走した。

**本番 TOML 置換は禁止**（Layer B / 研究のみ）。Firm bounded 維持方針は変わらない。

## 実装

| ID    | 内容                                                                  | パス                                                |
| ----- | --------------------------------------------------------------------- | --------------------------------------------------- |
| OPT-1 | `mvp_weekly` 週を holdout 窓 (`holdout_mid4`) として objective に追加 | `src/vanguard/analysis/p4_holdout_window.py`        |
| OPT-3 | Hard 段階で bounds 内 zone/KL **常時ペナルティ**                      | `portfolio_optimizer._doctrine_interior_penalty` 等 |
| CLI   | `--holdout-weeks` / `--doctrine-interior-penalty`                     | `portfolio_optimizer.py`                            |

### P4-OPT-1（holdout 窓）

- 既定週: `2026w10`–`2026w13`（層 B mid4 と同一）
- 窓ラベル: `holdout_mid4`
- mvp_weekly CSV は `normalize_mvp_weekly_for_portfolio_sim` で `odds` / `post_final_position` を DB 補完または `target_win` フォールバック
- 結合 CSV は `output_root/holdout_cache/` にキャッシュ

### P4-OPT-3（interior penalty）

- `_doctrine_interior_penalty`: zone 中心乖離 + KL 曝露を bounds 外 violation とは別に常時加算
- `doctrine_alpha > 0` かつ `use_interior_penalty=True` のとき `_objective_value` に加算
- **Hard 段階 (`--doctrine-alpha-stage hard`) では既定 ON**（`--doctrine-interior-penalty` で明示も可）
- trial user_attr: `zone_share_a/b/c`, `kl_violation`, `doctrine_interior_penalty`

## スモーク実走（3 trials）

```bash
uv run python -m vanguard.analysis.portfolio_optimizer \
  --doctrine-alpha-stage hard \
  --enforce-doctrine-bounds-sampling \
  --trials 3 \
  --jobs 1 \
  --holdout-weeks 2026w10,2026w11,2026w12,2026w13 \
  --output-root artifacts/portfolio_opt/hard_opt13_smoke_20260528/
```

| 項目                     | 値                                                                       |
| ------------------------ | ------------------------------------------------------------------------ |
| holdout 行数             | 3703（w10–w13 結合）                                                     |
| interior penalty         | **True**（hard 自動有効）                                                |
| best trial               | **2** · score **≈-2.618**                                                |
| holdout_mid4 roi3 (best) | **≈1.191**                                                               |
| OOF roi3 mean (best)     | 2024_2025 **≈0.606** · 2023_2024 **≈0.637**                              |
| ログ                     | `artifacts/portfolio_opt/hard_opt13_smoke_20260528_run.log`              |
| trials CSV               | `artifacts/portfolio_opt/hard_opt13_smoke_20260528/portfolio_trials.csv` |

3 窓（OOF×2 + holdout×1）が objective に入り、`holdout_mid4_*` 列が `portfolio_trials.csv` に出力されることを確認した。

## テスト

- `tests/unit/analysis/test_p4_holdout_window.py`（結合・キャッシュ・正規化）
- `tests/unit/analysis/test_doctrine_penalty.py`（interior penalty・集約・objective）
- `uv run task quality:backend` — **969 passed**

## 含意

- OPT-1 により **gate10 と同分布の holdout 窓が目的関数に直接入る** — 50t 本番 run の前段スモークとして利用可能である。
- OPT-3 により Hard 段階でも **α=0.20 が bounds 内探索に意味を持つ** — trial 36 型の「bounds 内 ROI 競争のみ」への偏りを緩和する設計意図である。
- 本番採用・TOML 置換の根拠にはならない（既存 Firm bounded 維持合議は維持）。

## 参照

- [OPT-2/4 gate10 evidence](./doctrine_integration_P4_opt_gate10_20260528.md)
- [portfolio opt methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)
