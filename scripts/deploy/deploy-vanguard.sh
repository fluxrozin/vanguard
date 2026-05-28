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
docker compose up -d --build --wait
docker compose ps

api_port="${VANGUARD_UI_PORT:-}"
if [ -z "${api_port}" ] && [ -f ".env" ]; then
  api_port="$(awk -F'=' '/^VANGUARD_UI_PORT=/{print $2; exit}' .env)"
fi
api_port="${api_port:-8000}"

curl --fail --silent --show-error --connect-timeout 5 "http://127.0.0.1:${api_port}/health" > /dev/null
echo "Deploy completed successfully."
