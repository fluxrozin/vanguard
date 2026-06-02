#!/usr/bin/env bash
# L1-3: 合議可決後の本番切替（開発ホスト artifacts/models · 手順書・NAS 同期は別途）。
# デフォルトは dry-run。実適用には CONFIRM_L1_3_CUTOVER=1 が必須。
# 正本: docs/analysis/evidence/layer1_pure_l1_3_prep_20260602.md
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

L1_RUN_DIR="${L1_RUN_DIR:-artifacts/backtest/layer1_pure_wf_l1_1_i2_20260602/20260602-121724}"
L1_META_RUN_DIR="${L1_META_RUN_DIR:-artifacts/meta_model/meta_model_layer1_pure_l1_1_i2_shadow_w22_20260602/20260602-133848}"
C02_MODELS="${C02_MODELS:-artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260601-184216/models}"
BACKUP_DIR="${BACKUP_DIR:-artifacts/models_backup_c02_l1_3_pre_cutover_20260602}"
BANNED_JSON="${BANNED_JSON:-configs/layer1_pure/banned_feature_columns.json}"
GUARD_OUT="${GUARD_OUT:-artifacts/doctrine_integration/l1_3_stage1_feature_guard_20260602.json}"

log() { echo "[l1_3] $(date -Iseconds) $*"; }

log "Step 0: L1-1 stage1 禁止列ガード"
uv run python -c "
import json
from pathlib import Path
from vanguard.analysis.layer1_pure_guard import assert_layer1_training_columns_pure, collect_layer1_pure_violations

banned = Path('${BANNED_JSON}')
l1 = Path('${L1_RUN_DIR}/models/stage1_feature_columns.json')
raw = json.loads(l1.read_text(encoding='utf-8'))
cols = raw if isinstance(raw, list) else raw['feature_columns']
viol = collect_layer1_pure_violations(cols, banned_path=banned)
assert_layer1_training_columns_pure(cols, banned_path=banned)
out = {'l1_run_dir': '${L1_RUN_DIR}', 'n_features': len(cols), 'violations': viol,
       'market_cols_present': {k: k in cols for k in ['log_odds','implied_prob','popularity']}}
Path('${GUARD_OUT}').parent.mkdir(parents=True, exist_ok=True)
Path('${GUARD_OUT}').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('guard_ok', len(cols), 'violations', len(viol))
"

if [[ "${CONFIRM_L1_3_CUTOVER:-0}" != "1" ]]; then
  log "DRY-RUN: 以下を実施するには CONFIRM_L1_3_CUTOVER=1 を付与すること"
  log "  1) backup c02 → ${BACKUP_DIR}"
  log "  2) cp L1-1 ${L1_RUN_DIR}/models → artifacts/models/"
  log "  3) meta live: ${L1_META_RUN_DIR} から meta_* を artifacts/models/ へ（要 persist 手順確認）"
  log "  4) NAS rsync + docker compose restart api（operations-guide §5.1.3）"
  log "  5) P0 TOML を layer1_pure 鎖へ差替（profitability + meta · execution-backlog）"
  log "  rollback: cp ${BACKUP_DIR}/* → artifacts/models/"
  exit 0
fi

log "Step 1: backup c02 models → ${BACKUP_DIR}"
mkdir -p "${BACKUP_DIR}"
cp -a artifacts/models/. "${BACKUP_DIR}/"

log "Step 2: deploy L1-1 stage1 → artifacts/models"
cp -a "${L1_RUN_DIR}/models/." artifacts/models/

log "Step 3: deploy L1 meta live artifacts（shadow Run 由来 · 合議後は専用 meta Run へ差替推奨）"
if [[ -d "${L1_META_RUN_DIR}" ]]; then
  for f in meta_model.joblib meta_feature_columns.json meta_fill_values.json meta_run_meta.json; do
    if [[ -f "${L1_META_RUN_DIR}/${f}" ]]; then
      cp -a "${L1_META_RUN_DIR}/${f}" artifacts/models/
      log "  copied ${f}"
    fi
  done
  if [[ -f "${L1_META_RUN_DIR}/models/meta_model.joblib" ]]; then
    cp -a "${L1_META_RUN_DIR}/models/." artifacts/models/
    log "  copied models/ subtree"
  fi
else
  echo "WARN: L1_META_RUN_DIR not found: ${L1_META_RUN_DIR}" >&2
fi

log "Step 4: post-cutover checklist（手動）"
log "  - grep log_odds artifacts/models/stage1_feature_columns.json → 無いこと（L1 pure）"
log "  - NAS rsync artifacts/models → /volume1/docker/vanguard/artifacts/models/"
log "  - docker compose restart api"
log "  - prediction_source_divergence 1 回"
log "Done L1-3 cutover (dev host). NAS/API は手動。"
