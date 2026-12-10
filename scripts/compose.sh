#!/usr/bin/env sh
set -eu
COMPOSE_DISABLE_ENV_FILE=1 exec docker compose "$@"
