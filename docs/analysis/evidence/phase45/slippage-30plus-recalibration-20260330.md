# E-22 30+ オッズ帯スリッページ再調整（2026-03-30）

> 証跡区分: 週次監査（P3-3 進捗）  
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
