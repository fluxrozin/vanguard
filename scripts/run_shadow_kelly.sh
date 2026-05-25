#!/usr/bin/env bash
# P1 Phase 1.A: 本番 fixed と Shadow ¼ Kelly の比較ラン用スキャフォールド
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DATE="${1:-$(date +%Y%m%d)}"
WEEK_LABEL="${2:-}"
OUT="artifacts/portfolio_sim_shadow/P1_${DATE}"
PROD_TOML="configs/portfolio/budget_profile_5000_180000.toml"
SHADOW_TOML="configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml"
MVP_WEEKLY_DIR="artifacts/monitoring/mvp_weekly"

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
    "週次パイプラインを prod TOML (staking_mode=fixed) で実行",
    "同一週を shadow TOML (fractional_kelly, kelly_fraction=0.25) で --portfolio-config-path 指定して再実行",
    "mvp_weekly_summary に --shadow-weekly-path で shadow 週次 JSON を渡す",
    "scripts/compare_shadow_kelly_week.py で差分 JSON を生成"
  ]
}
EOF

echo "P1 Shadow scaffold: ${OUT}"
echo "  prod:   ${PROD_TOML} (staking_mode=fixed)"
echo "  shadow: ${SHADOW_TOML} (fractional_kelly, kelly_fraction=0.25)"
echo "Manifest: ${OUT}/run_manifest.json"

if [[ -n "${WEEK_LABEL}" ]]; then
  PROD_JSON="${MVP_WEEKLY_DIR}/${WEEK_LABEL}.json"
  SHADOW_JSON="${MVP_WEEKLY_DIR}/${WEEK_LABEL}_shadow_kelly_full.json"
  if [[ -f "${PROD_JSON}" && -f "${SHADOW_JSON}" ]]; then
    uv run python scripts/compare_shadow_kelly_week.py \
      --prod-weekly-path "${PROD_JSON}" \
      --shadow-weekly-path "${SHADOW_JSON}" \
      --output-path "${OUT}/${WEEK_LABEL}_staking_mode_shadow_diff.json"
  else
    echo "週次 JSON が未生成のため差分スキップ: prod=${PROD_JSON} shadow=${SHADOW_JSON}"
    echo "週次パイプライン実行後に bash scripts/run_shadow_kelly.sh ${DATE} ${WEEK_LABEL} を再実行すること"
  fi
fi
