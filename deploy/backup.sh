#!/bin/sh
# Nightly backup of the database. Keeps the dumps of the last 14 days.
# Cron runs it, see docs/deployment.md.
set -eu

# The dumps contain the reports, so only the user running the script may read them
umask 077

# Run from the repository folder, wherever cron starts the script
cd "$(dirname "$0")/.."
mkdir -p backups

file="backups/qm_$(date +%F).dump"

# User and database name come from the environment of the db container (set from .env)
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > "$file.part"
mv "$file.part" "$file"
echo "$(date '+%F %T') saved $file ($(du -h "$file" | cut -f1))"

find backups -name 'qm_*.dump' -mtime +14 -delete
