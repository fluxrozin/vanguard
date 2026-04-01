#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

SCHEDULE="${1:-0 6 * * 2}"
LOG_DIR="${REPO_ROOT}/logs/cron"
LOG_PATH="${LOG_DIR}/weekly_ops.log"

mkdir -p "${LOG_DIR}"

MARKER_BEGIN="# >>> vanguard-weekly-ops >>>"
MARKER_END="# <<< vanguard-weekly-ops <<<"
JOB_CMD="cd \"${REPO_ROOT}\" && /usr/bin/env bash \"${REPO_ROOT}/scripts/weekly/run_weekly_ops_wsl.sh\" >> \"${LOG_PATH}\" 2>&1"
JOB_LINE="${SCHEDULE} ${JOB_CMD}"

tmp_old="$(mktemp)"
tmp_new="$(mktemp)"

if crontab -l > "${tmp_old}" 2>/dev/null; then
  :
else
  : > "${tmp_old}"
fi

awk -v b="${MARKER_BEGIN}" -v e="${MARKER_END}" '
  $0 == b { in_block=1; next }
  $0 == e { in_block=0; next }
  !in_block { print $0 }
' "${tmp_old}" > "${tmp_new}"

{
  echo "${MARKER_BEGIN}"
  echo "${JOB_LINE}"
  echo "${MARKER_END}"
} >> "${tmp_new}"

crontab "${tmp_new}"

rm -f "${tmp_old}" "${tmp_new}"

echo "Installed weekly cron job:"
echo "${JOB_LINE}"
echo "Log path: ${LOG_PATH}"
