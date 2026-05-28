#!/bin/bash
# Vector 起動前に ./logs をホスト UID/GID に揃え、非 root で docker_logs + file sink を実行する。
# compose では user: "0:0" で root 起動し、本 entrypoint 内で権限を落とす。
set -euo pipefail

HOST_UID="${VANGUARD_HOST_UID:-1000}"
HOST_GID="${VANGUARD_HOST_GID:-1000}"
# マウント済み docker.sock の数値 GID を優先（ホストの docker グループと一致させる）
if [ -S /var/run/docker.sock ]; then
  DOCKER_GID="$(stat -c '%g' /var/run/docker.sock)"
elif [ -n "${VANGUARD_DOCKER_GID:-}" ]; then
  DOCKER_GID="${VANGUARD_DOCKER_GID}"
else
  DOCKER_GID="988"
fi
RUNTIME_USER=vanguard-log

if ! getent group docker >/dev/null 2>&1; then
  groupadd -g "${DOCKER_GID}" docker
elif [ "$(getent group docker | cut -d: -f3)" != "${DOCKER_GID}" ]; then
  groupmod -g "${DOCKER_GID}" docker
fi

if ! getent group "${HOST_GID}" >/dev/null 2>&1; then
  groupadd -g "${HOST_GID}" "${RUNTIME_USER}"
fi

if ! getent passwd "${HOST_UID}" >/dev/null 2>&1; then
  useradd -u "${HOST_UID}" -g "${HOST_GID}" -M -s /usr/sbin/nologin "${RUNTIME_USER}"
fi

RUNTIME_USER="$(getent passwd "${HOST_UID}" | cut -d: -f1)"
usermod -aG docker "${RUNTIME_USER}"
chown -R "${HOST_UID}:${HOST_GID}" /logs

exec runuser -u "${RUNTIME_USER}" -- vector --config-toml /etc/vector/vector.toml
