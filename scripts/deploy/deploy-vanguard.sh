#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <project_path>" >&2
  exit 2
fi

project_path="$1"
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
git pull --ff-only
docker compose up -d --build
docker compose ps

ui_port="${VANGUARD_UI_PORT:-}"
if [ -z "${ui_port}" ] && [ -f ".env" ]; then
  ui_port="$(awk -F'=' '/^VANGUARD_UI_PORT=/{print $2; exit}' .env)"
fi
ui_port="${ui_port:-8000}"

curl --fail --silent --show-error "http://127.0.0.1:${ui_port}/api/races/dates" > /dev/null
echo "Deploy completed successfully."
