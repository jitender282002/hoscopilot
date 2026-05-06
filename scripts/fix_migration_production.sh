#!/bin/bash
# Quick fix for production: Update alembic_version to current head
# Run this on production server when migration error occurs

set -e

# The current head revision (update this if migrations change)
HEAD_REVISION="2242913ed826"

# Get database connection from environment
DB_USER="${POSTGRES_USER:-acuron_user}"
DB_NAME="${POSTGRES_DB:-acuron_db}"

echo "Updating alembic_version to head: $HEAD_REVISION"

# Update using docker-compose if available
if command -v docker-compose &> /dev/null; then
    docker-compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" \
        -c "UPDATE alembic_version SET version_num = '$HEAD_REVISION';"
else
    # Direct psql connection (adjust connection string as needed)
    psql -U "$DB_USER" -d "$DB_NAME" \
        -c "UPDATE alembic_version SET version_num = '$HEAD_REVISION';"
fi

echo "Migration state updated. Restart the application."

