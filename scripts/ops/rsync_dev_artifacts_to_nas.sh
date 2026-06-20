#!/usr/bin/env bash
# 開発ホスト artifacts → NAS 同期（OOF / MILP キャッシュ保護付き）
#
# 用法:
#   bash scripts/ops/rsync_dev_artifacts_to_nas.sh [NAS_DEST]
#
# 既定 NAS_DEST: /volume1/docker/vanguard/artifacts
#
# 保護対象（--exclude）:
#   - baseline_phase_t 配下の oof_*.csv（v2c / v3 監査 OOF）
#   - l4_milp_purchased_cache（MILP 購入行キャッシュ）

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SRC="${ROOT}/artifacts/"
DEST="${1:-/volume1/docker/vanguard/artifacts}"

if [[ ! -d "${SRC}" ]]; then
  echo "artifacts ソースが無い: ${SRC}" >&2
  exit 1
fi

echo "同期: ${SRC} -> ${DEST}"
echo "除外: baseline_phase_t/**/oof_*.csv, **/l4_milp_purchased_cache/**"

rsync -av \
  --exclude='baseline_phase_t/**/oof_*.csv' \
  --exclude='baseline_phase_t/**/oof_deploy_*.csv' \
  --exclude='**/l4_milp_purchased_cache/**' \
  --exclude='**/_work_*/' \
  "${SRC}" "${DEST}/"

echo "完了: OOF CSV と MILP キャッシュは開発ホスト正本を保持"
