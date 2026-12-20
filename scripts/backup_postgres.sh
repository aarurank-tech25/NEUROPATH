#!/usr/bin/env bash
# Production PostgreSQL custom-format backup script with pg_restore verification & retention.
# Usage: DATABASE_URL="postgresql://user:pass@host:5432/db" ./scripts/backup_postgres.sh
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-backups/postgres}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "[backup] ERROR: DATABASE_URL environment variable is required." >&2
  exit 1
fi

mkdir -p "$BACKUP_DIR"
TIMESTAMP="$(date -u +%Y%m%d_%H%M%S)"
BACKUP_FILE="${BACKUP_DIR}/neuropath_${TIMESTAMP}.dump"

echo "[backup] Creating custom-format backup: ${BACKUP_FILE}"
pg_dump --dbname="$DATABASE_URL" -Fc --no-owner --no-acl -f "$BACKUP_FILE"

echo "[backup] Verifying archive with pg_restore --list..."
ENTRY_COUNT="$(pg_restore --list "$BACKUP_FILE" | grep -v '^;' | wc -l | tr -d ' ')"
echo "[backup] Verification OK (${ENTRY_COUNT} archive entries)."

echo "[backup] Pruning backups older than ${RETENTION_DAYS} days..."
find "$BACKUP_DIR" -type f -name 'neuropath_*.dump' -mtime "+${RETENTION_DAYS}" -delete

echo "[backup] Completed successfully: ${BACKUP_FILE}"
