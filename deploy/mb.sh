#!/bin/sh
set -eu
MB_ENCRYPTION_SECRET_KEY=$(cat /run/secrets/encryption)
MB_SESSION_SECRET_KEY=$(cat /run/secrets/session)
export MB_ENCRYPTION_SECRET_KEY MB_SESSION_SECRET_KEY
exec /app/run_metabase.sh
