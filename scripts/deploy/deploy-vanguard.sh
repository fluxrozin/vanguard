#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <project_path> [--rollback]" >&2
  echo "  --rollback  git で 1 コミット戻してから compose を再ビルドする (M-23)" >&2
  exit 2
fi

project_path="$1"
rollback=false
if [ "${2:-}" = "--rollback" ]; then
  rollback=true
fi

if [ "${project_path#/}" = "${project_path}" ]; then
  echo "project_path must be an absolute path: ${project_path}" >&2
  exit 2
fi

if [ ! -d "${project_path}" ]; then
  echo "project_path does not exist: ${project_path}" >&2
  exit 2
fi

if [ ! -d "${project_path}/.git" ]; then
  echo "project_path is not a git repository: ${project_path}" >&2
  exit 2
fi

cd "${project_path}"

# bind mount ./var の所有者と API コンテナ uid/gid を揃える（未設定時は deploy 実行ユーザー）
export VANGUARD_HOST_UID="${VANGUARD_HOST_UID:-$(id -u)}"
export VANGUARD_HOST_GID="${VANGUARD_HOST_GID:-$(id -g)}"

mkdir -p \
  var/predictions \
  var/play_mode \
  var/portfolio_runtime \
  var/portfolio_mutation_previews \
  logs

echo "Using VANGUARD_HOST_UID=${VANGUARD_HOST_UID} VANGUARD_HOST_GID=${VANGUARD_HOST_GID}"

if [ "${rollback}" = true ]; then
  previous_sha="$(git rev-parse HEAD)"
  echo "Rolling back one commit from ${previous_sha}"
  git reset --hard HEAD~1
  echo "Now at $(git rev-parse HEAD)"
else
  git pull --ff-only
fi

docker compose up -d --build --wait
docker compose ps

api_port="${VANGUARD_UI_PORT:-}"
if [ -z "${api_port}" ] && [ -f ".env" ]; then
  api_port="$(awk -F'=' '/^VANGUARD_UI_PORT=/{print $2; exit}' .env)"
fi
api_port="${api_port:-8000}"

curl --fail --silent --show-error --connect-timeout 5 "http://127.0.0.1:${api_port}/health" > /dev/null
if [ "${rollback}" = true ]; then
  echo "Rollback deploy completed successfully."
else
  echo "Deploy completed successfully."
fi
