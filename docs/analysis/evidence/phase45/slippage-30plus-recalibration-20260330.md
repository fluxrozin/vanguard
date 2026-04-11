# E-22 30+ オッズ帯スリッページ再調整（2026-03-30）

> 証跡区分: 週次監査（**P3-3 トラック完了・2026-04-11**）  
> 仕様参照: `docs/analysis/evidence/phase45/dynamic-slippage-spec.md`

## 1. 目的

`30+` オッズ帯のスリッページ率を再調整し、設定更新可否を判断すること。

## 2. 実行コマンド

```bash
uv run task analysis:calibrate-band-slippage -- \
  --audit-path artifacts/correction_factor/weekly/slippage_band_audit_20260330.csv \
  --run-name-regex "correction_factor_2026w(11|12|13)_week_only" \
  --output-path artifacts/correction_factor/weekly/band_slippage_calibration_p3_3_20260330.json
```

## 3. 観測結果

1. 出力推奨率:
   - `3.5-10`: `0.04907786885245896`
   - `10-30`: `0.03`
   - `30+`: `0.03`
2. `slippage_band_audit_20260330.csv` の `30+` 集計:
   - 行数: `30`
   - 合計 `n_bets`: `12`
   - `mean_slippage_impact_band`: `0.0`
   - 直近週（`2026w13`）の `30+` は `n_bets=4`

## 4. 判定

1. 仕様 `dynamic-slippage-spec.md` §6 の基準（`n_bets < 30` は参考値）に照らし、`30+` は母数不足である。
2. `30+` 帯は **率据え置き（`0.03` 維持）** とする。
3. 次回更新条件は `30+` 単独で `n_bets >= 30` を満たす週次監査が蓄積された時点とする。

## 5. 成果物

- `artifacts/correction_factor/weekly/band_slippage_calibration_p3_3_20260330.json`
- `artifacts/correction_factor/weekly/slippage_band_audit_20260330.csv`

## 6. 再評価・トラック完了（2026-04-11）

### 6.1 入力（主レーン primary・週ごと最新 `slippage_band_audit.csv`）

| week_label | ソースディレクトリ（リポジトリ内）                                                 |
| ---------- | ---------------------------------------------------------------------------------- |
| `2026w11`  | `artifacts/correction_factor/correction_factor_2026w11_week_only/20260407-063426/` |
| `2026w12`  | `artifacts/correction_factor/correction_factor_2026w12_week_only/20260404-215356/` |
| `2026w13`  | `artifacts/correction_factor/correction_factor_2026w13_week_only/20260407-063437/` |
| `2026w14`  | `artifacts/correction_factor/correction_factor_2026w14_week_only/20260411-124319/` |

上記4本を **重複行なし** で縦結合した正本: `artifacts/correction_factor/weekly/slippage_band_audit_p3_3_primary_w11_to_w14_20260411.csv`

### 6.2 実行コマンド

`dynamic-slippage-spec.md` §6.1 の **`n_bets < 30` は参考値** に合わせ、`calibrate_band_slippage_rates.py` に **`--min-bets-per-band 30`** を明示する（スクリプト既定の 50 は変更しない）。

```bash
uv run task analysis:calibrate-band-slippage -- \
  --audit-path artifacts/correction_factor/weekly/slippage_band_audit_p3_3_primary_w11_to_w14_20260411.csv \
  --run-name-regex ".*" \
  --min-bets-per-band 30 \
  --output-path artifacts/correction_factor/weekly/band_slippage_calibration_p3_3_closure_20260411.json
```

### 6.3 観測結果

- `30+` 帯: **合計 `n_bets = 0`**（w11–w14 いずれの週も week_only 監査上は該当ベットなし）
- 出力 JSON: `per_band["30+"]["decision"]` は **`keep_base_insufficient_bets`**、`recommended_rate` は **`0.03`**

### 6.4 判定

1. §4 と同様、`30+` は **母数不足のため率変更なし（`0.03` 維持）** とする。
2. 本番メタ TOML の `[strategy.band_slippage_rates]` **`"30+" = 0.03`** は **変更不要**。
3. **P3-3 をトラック完了**とする。将来、`30+` で週次監査を横断して **`n_bets` が十分に蓄積**し（目安は §4 の `>= 30`）、かつ `real_confirmed_ratio` 等が `calibrate_band_slippage_rates.py` の更新条件を満たす場合に、同コマンドで再評価する。

### 6.5 追加成果物

- `artifacts/correction_factor/weekly/slippage_band_audit_p3_3_primary_w11_to_w14_20260411.csv`
- `artifacts/correction_factor/weekly/band_slippage_calibration_p3_3_closure_20260411.json`
