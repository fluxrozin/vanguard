# 再現手順

## 要点

- **目的**: U4 本番ラインアップ (標準/集中/守備) の長期性能監査を **deploy_rescore Stage1** で再現する
- **判断**: 採用テストではない。結果後の設定変更は禁止
- **FPA004 対照**: [`fpa004_fpa005_stage1_comparison.md`](./fpa004_fpa005_stage1_comparison.md)
- **いま関係あること**: Step 1〜2 済み CSV があれば Step 3 のみで `docs/review/20260614_u4_production_performance_audit_fpa005_deploy/` が再生成される

## パイプライン（3 Step）

### Step 1 — v2c OOF full に deploy 再スコア（DB 必須 · 9999 レース · 数時間）

```bash
OOF=artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv
WORKDIR=artifacts/baseline_phase_t/u4_deploy_stage1_audit
OUT="${WORKDIR}/oof_deploy_rescore.csv"

uv run task analysis:rescore-predictions-meta-deploy -- \
  --input "$OOF" \
  --output "$OUT" \
  --resume
```

- 失敗記録: `${WORKDIR}/rescore_failures.json`
- 証跡ログ例: `${WORKDIR}/deploy_rescore_20260614_024039.log`

### Step 2 — 監査用 CSV（`calibrated_score` ← `pred_proba_deploy`）

```bash
AUDIT_CSV="${WORKDIR}/oof_deploy_calibrated_for_audit.csv"

uv run python - <<'PY'
import pandas as pd
from pathlib import Path

src = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv")
dst = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_for_audit.csv")
df = pd.read_csv(src)
deploy = pd.to_numeric(df["pred_proba_deploy"], errors="coerce")
base = pd.to_numeric(df.get("calibrated_score", df["pred_proba"]), errors="coerce")
df["calibrated_score"] = deploy.where(deploy.notna(), base)
df.to_csv(dst, index=False)
print(f"wrote {dst} rows={len(df)} deploy_rows={deploy.notna().sum()} fallback_rows={deploy.isna().sum()}")
PY
```

### Step 3 — U4 性能監査（FPA004 同条件 · 4961 レース）

```bash
uv run python scripts/run_five_presets_performance_audit.py \
  --lineup u4_production \
  --oof-path artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_for_audit.csv \
  --performance-test-start 2025-01-01 \
  --performance-test-end 2026-06-07 \
  --review-id 20260614_u4_production_performance_audit_fpa005_deploy
```

## 入力

- Stage1 CSV: `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_for_audit.csv`
- `stage1_source`: `deploy_rescore`
- 設定: `artifacts/portfolio_opt/best_portfolio_config.toml`
- 期間: `2025-01-01--2026-06-07`
- ラインアップ: `u4_production`

## 注意

- OOF 実データ終端: `2026-06-07`
- 封印テストは実施しない (`sealed_test_period: null`)。
- settlement supplement は OOF レース数と乖離時に自動再出力される。
- Step 1 は **同一 CSV・同一モデル**なら再実行不要（期間変更は Step 3 の `--performance-test-*` のみで可）。
