#!/bin/bash
# Database initialization script for PostgreSQL
# This script runs when the PostgreSQL container starts for the first time

set -e

# Create additional extensions if needed
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    -- Create extensions
    CREATE EXTENSION IF NOT EXISTS "pgcrypto";
    CREATE EXTENSION IF NOT EXISTS "pg_trgm";
    CREATE EXTENSION IF NOT EXISTS "btree_gin";
    CREATE EXTENSION IF NOT EXISTS "btree_gist";

    -- Create basic schemas if needed
    CREATE SCHEMA IF NOT EXISTS audit;
    CREATE SCHEMA IF NOT EXISTS logs;

    -- Grant permissions
    GRANT ALL ON SCHEMA audit TO $POSTGRES_USER;
    GRANT ALL ON SCHEMA logs TO $POSTGRES_USER;

    -- Set default privileges
    ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO $POSTGRES_USER;
    ALTER DEFAULT PRIVILEGES IN SCHEMA audit GRANT ALL ON TABLES TO $POSTGRES_USER;
    ALTER DEFAULT PRIVILEGES IN SCHEMA logs GRANT ALL ON TABLES TO $POSTGRES_USER;
EOSQL

echo "Database initialization completed successfully!"
