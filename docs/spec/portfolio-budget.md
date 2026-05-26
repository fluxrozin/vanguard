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

- Web UI（`/pro/settings`）で **commit** 確定した変更は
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

### 既知ギャップ

- ライブ予測 API は現状 `best_portfolio_config.toml` のみ参照。
  effective 予算の予測への配線は未完了（[`webui-guide.md`](webui-guide.md) §9.4.3）。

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
