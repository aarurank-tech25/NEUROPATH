# NEUROPATH — PostgreSQL Backup & Restore Guide

## 1. Automated Daily Backups

### Managed PostgreSQL (Recommended for Production)
Enable automated daily snapshots and Point-in-Time Recovery (PITR) directly in your provider dashboard (Neon, Supabase, Render, RDS, or Cloud SQL).

### Self-Hosted / Cron (`scripts/backup_postgres.sh`)
Schedule daily at `02:00 UTC` via `crontab -e`:

```cron
0 2 * * * DATABASE_URL="$PROD_DATABASE_URL" RETENTION_DAYS=7 /opt/neuropath/scripts/backup_postgres.sh >> /var/log/neuropath_backup.log 2>&1
```

### Local Docker / Windows (`scripts/backup_postgres.ps1`)
```powershell
.\scripts\backup_postgres.ps1 -RetentionDays 7
```

All backups use PostgreSQL custom format (`-Fc`), verify integrity with `pg_restore --list`, never print passwords, and prune archives older than `RETENTION_DAYS` (default `7` days).

## 2. Safe Restore Procedure (Always Test on a Separate Database First)

> **Warning:** Never restore directly over an active production or development database without verifying on a staging/temporary database first.

```bash
# 1. Inspect archive contents
pg_restore --list backups/postgres/neuropath_YYYYMMDD_HHMMSS.dump

# 2. Create a fresh empty database for verification
createdb --dbname="$ADMIN_DATABASE_URL" neuropath_restore_test

# 3. Restore into the new database
pg_restore --no-owner --no-acl -d "$RESTORE_DATABASE_URL" backups/postgres/neuropath_YYYYMMDD_HHMMSS.dump

# 4. Confirm table count & Alembic revision
psql "$RESTORE_DATABASE_URL" -c "\dt" -c "SELECT version_num FROM alembic_version;"
```
