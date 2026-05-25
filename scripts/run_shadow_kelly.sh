#!/usr/bin/env bash
# P1 Phase 1.A: 本番 fixed と Shadow ¼ Kelly の比較ラン用スキャフォールド
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DATE="${1:-$(date +%Y%m%d)}"
OUT="artifacts/portfolio_sim_shadow/P1_${DATE}"
PROD_TOML="configs/portfolio/budget_profile_5000_180000.toml"
SHADOW_TOML="configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml"

mkdir -p "${OUT}/prod" "${OUT}/kelly_full"

cat >"${OUT}/run_manifest.json" <<EOF
{
  "phase": "P1",
  "stage": "1.A_shadow_eval_prep",
  "generated_at": "$(date -Iseconds)",
  "prod_portfolio_toml": "${PROD_TOML}",
  "shadow_portfolio_toml": "${SHADOW_TOML}",
  "output_dirs": {
    "prod": "${OUT}/prod",
    "kelly_full": "${OUT}/kelly_full"
  },
  "next_steps": [
    "週次パイプラインを prod TOML (staking_mode=fixed) で実行し ${OUT}/prod/ に成果物を保存",
    "同一週を shadow TOML (fractional_kelly, kelly_fraction=0.25) で再実行し ${OUT}/kelly_full/ に保存",
    "mvp_weekly/<week>.json から roi_proxy_corrected / max_drawdown / n_bets を取り doctrine_shadow_diff で差分 JSON を生成"
  ]
}
EOF

echo "P1 Shadow scaffold: ${OUT}"
echo "  prod:   ${PROD_TOML} (staking_mode=fixed)"
echo "  shadow: ${SHADOW_TOML} (fractional_kelly, kelly_fraction=0.25)"
echo "Manifest: ${OUT}/run_manifest.json"
