# Doctrine Integration — 任意項目一括完了 — 2026-05-28

## 概要

データ待ち期間の **任意項目 3 件**（P17 HTTP 監視・B+-4 再 replay・P4-OPT 研究）を一括実行し、証跡を起票した。Gate 正式・層 A 本実行は対象外である。

## 1. P17 Stage 5 HTTP 監視（Docker 起動後）

```bash
docker compose up -d api frontend
bash scripts/monitor_p17_stage5.sh
```

| チェック                                    | 期待    | 結果         |
| ------------------------------------------- | ------- | ------------ |
| `/api/predictions/single-race-options`      | 410     | **410**      |
| `/api/predictions/single-race-ui-overrides` | 410     | **410**      |
| `/pro`                                      | 200/307 | **200**      |
| `/play`                                     | 200/307 | **200**      |
| `/legacy`                                   | 200/307 | **200**      |
| PLAY 分離単体テスト                         | PASS    | **2 passed** |

**注**: スクリプト終了コードは forward プローブ（`w1_ready=false`）により **2** となるが、HTTP 監視目的は **充足**である。ログ: `/tmp/p17_monitor_20260528_optional.log`（ローカル実行時）

**未完了（DB 待ち）**: 新 PRO 統計 1 週蓄積・本番アクセスログで旧 API ゼロ確認。

## 2. B+-4 再 replay（prod TOML 検証リフレッシュ）

TOML 変更なしだが、現行 prod 設定の再現性確認として w10–w13 を再実行した。

```bash
FALLBACK=artifacts/meta_model/.../20260526-010822/run_meta.json
for w in 2026w10 2026w11 2026w12 2026w13; do
  uv run task analysis:rerun-portfolio-audit-week -- \
    --week-label "$w" --run-meta-path "$FALLBACK" \
    --portfolio-config-path configs/portfolio/budget_profile_5000_180000.toml \
    --variant-label prod_post_p3_go_refresh --no-sync-run-meta
done
```

| 週  | n_bets | 粗 ROI |
| --- | ------ | ------ |
| w10 | 52     | 0.541  |
| w11 | 73     | 1.191  |
| w12 | 81     | 0.459  |
| w13 | 71     | 0.881  |

初回 B+-4（2026-05-28 午前）と **n_bets 一致**（P3 kl_filter 後の差分記録は安定）。

成果物: `artifacts/monitoring/mvp_weekly/*_prod_post_p3_go_refresh_*`

## 3. P4-OPT 研究（優先度 2>4>1>3 再検証）

### OPT-4（監査）

```bash
uv run task analysis:p4-opt-gate10-audit -- \
  --replay-id 20260528_optional --trials 1,36
```

| candidate    | gate10 | mean ROI |
| ------------ | ------ | -------- |
| trial 36     | FAIL   | 0.487    |
| trial 1      | PASS   | 1.733    |
| firm_bounded | —      | 1.273    |

JSON: `artifacts/portfolio_sim_shadow/p4_opt4_20260528_optional/p4_opt4_audit_20260528_optional.json`

### OPT-2（gate10 best 選定）

```bash
uv run task analysis:p4-opt-gate10-select -- \
  --replay-id 20260528_optional --top-k 5
```

| 項目             | 値                           |
| ---------------- | ---------------------------- |
| study best (OOF) | trial **36**                 |
| gate10 best      | trial **47** · ROI **1.753** |
| divergence       | **true**                     |

JSON: `artifacts/portfolio_sim_shadow/p4_opt2_20260528_optional/p4_opt2_gate10_select_20260528_optional.json`

### OPT-1 / OPT-3

実装スモークは [holdout interior](./doctrine_integration_P4_opt_holdout_interior_20260528.md)（2026-05-28）を正本とする。本バッチでは **単体テスト再 PASS** で回帰確認:

```bash
uv run pytest tests/unit/analysis/test_p4_holdout_window.py \
  tests/unit/analysis/test_p4_gate10_tools.py \
  tests/unit/analysis/test_doctrine_penalty.py -q
```

**本番 TOML 置換**: 引き続き **禁止**（Firm bounded 維持）。

## 関連

| テーマ             | パス                                                                                   |
| ------------------ | -------------------------------------------------------------------------------------- |
| 必須バッチ（前段） | [pre_data_wait_ops_batch](./doctrine_integration_pre_data_wait_ops_batch_20260528c.md) |
| P17 kickoff        | [stage5 kickoff](./doctrine_integration_P17_stage5_kickoff_20260527.md)                |
| P4 methodology     | [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)         |
