# ポートフォリオ予算 TOML の扱い

## 正本

- レース・日次・重賞・ケリー等の**円ベース**の前提は
  `configs/portfolio/budget_profile_5000_180000.toml` を**正本**とする。

## ローダ

- `load_params_from_toml(experiment, use_default_budget_profile=True)` (既定) は
  上記正本と**実験 TOML** (例: `artifacts/portfolio_opt/best_portfolio_config.toml`) を
  マージする。正本に定義するキー
  ( `portfolio_toml.BUDGET_PROFILE_TOML_KEYS` が集合として保持 )
  に該当する**実験 TOML 上の行は重複扱いとなり、読み捨てられる。**

## runtime override（P17 PRO 設定 UI）

- Web UI（`/settings`）で **commit** 確定した変更は
  `var/portfolio_runtime/active_overrides.toml` に書き込む。
- **preview** 時の `preview_hash` は
  `var/portfolio_mutation_previews/{preview_hash}.json` に一時保存する（TTL 1 時間）。
- **有効予算** = 正本 TOML + runtime override のマージ（override 優先）。
  参照 API: `GET /api/portfolio/budget`（[`api-and-data-contract.md`](api-and-data-contract.md) §6.3）。
- UI 仕様: [`webui-guide.md`](webui-guide.md) §9.4。

### Docker 実行時

- `./artifacts` は read-only のため、上記 **2 パスは `var/` 配下が正**である。
- 環境変数: `VANGUARD_PORTFOLIO_RUNTIME_OVERRIDE_PATH` /
  `VANGUARD_PORTFOLIO_MUTATION_PREVIEW_DIR`（[`docker-compose.yml`](../../docker-compose.yml) 参照）。

### v2 ライブ予測（**廃止 2026-06-04** — 旧 PRO / PLAY Web UI · 歴史資料）

> PLAY モード廃止済み。現行は v3 PRO のみ — [`webui-guide.md`](webui-guide.md) §1.1.6 · [`play_mode_removal_20260604.md`](../analysis/evidence/play_mode_removal_20260604.md)。

`session_mode=pro|play` のライブ予測では次を正とする（詳細: [`webui-guide.md`](webui-guide.md) §9.4.5）。

| 項目         | ルール                                                                                                                            |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------- |
| 有効予算     | 正本 TOML + `active_overrides.toml` を `_load_portfolio_params()` でマージ                                                        |
| 1 レース cap | PRO 有効 `max_bet_per_race`（戦術時も PRO cap で上限）                                                                            |
| 重賞特例     | v2 では **無効**（`grade_special_target=false`）                                                                                  |
| 戦術         | `pro_race_tactic` 指定時のみ `single_race_opt`。v3 数値正本は **`StandardRuntimeProfile` + `TacticDelta`**（`tactic_profile.py`） |

バックテスト・legacy UI は従来の重賞特例・`single_race_max_bet_per_race` 既定値を引き続き利用しうる。

## 例外 (単一ファイル)

- `max_bet_per_day` 等が**本系と異なる** M3 枝用の TOML
  では `load_params_from_toml(..., use_default_budget_profile=False)` とし、
  正本にマージしない (手で完結した 1 ファイル) 。

## 重複作業

- 正本系の数値を変えた場合は、**正本 1 ファイル**を更新すれば
  マージ対象の実験 TOMLは再コピー不要である。

## 手動テスト (予算正本不要)

- `use_default_budget_profile=False` により
  一時 TOML のみを読み込もうとする。

## 裁量予算 vessel（心理吸収 (c) · DEV-4 · 2026-06-09）

**本番 TOML とは別系統**の週次 1% 上限 ledger である。本格モード統計（`mvp_weekly` 等）には **混入させない**。

| 項目   | 正本                                                                                                                                                                                                                         |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コード | `src/vanguard/analysis/discretionary_budget.py`                                                                                                                                                                              |
| 保存先 | `var/discretionary_budget/<week>/ledger.jsonl`（`VANGUARD_DISCRETIONARY_BUDGET_DIR`）                                                                                                                                        |
| UI/API | **2026-06-09 正式 GO** — `GET/POST /api/portfolio/discretionary-budget/*` · PRO ダッシュボード `V2DiscretionaryBudgetCard` · OVERRIDE_LOSS 並行                                                                              |
| 合議   | [quarterly psych minutes 2026-06-09](../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md) · [dev_lane_followup](../analysis/evidence/dev_lane_followup_verification_20260609.md) |
