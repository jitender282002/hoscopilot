#!/usr/bin/env bash

# ------------------------------------------------------------
# check_and_start.sh
# ------------------------------------------------------------
# This script:
# 1. Waits for the database to be ready
# 2. Runs database migrations
# 3. Optionally creates a superadmin user
# 4. Starts the FastAPI application
# ------------------------------------------------------------

set -e  # Exit on error

# Log function for better output
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1"
}

# Debug: Print environment variables
log "Environment variables:"
printenv | sort

# Debug: Check if required variables are set
log "Checking required environment variables..."
for var in POSTGRES_USER POSTGRES_PASSWORD POSTGRES_DB; do
    if [ -z "${!var}" ]; then
        log "Error: $var is not set"
        exit 1
    fi
    log "$var=${!var}"
done

# Wait for the database to be ready
wait_for_db() {
    local max_retries=30
    local retry_count=0
    
    # Use environment variables directly
    local pg_user="${POSTGRES_USER}"
    local pg_db="${POSTGRES_DB}"
    local pg_host="${POSTGRES_HOST:-postgres}"
    
    log "Waiting for database to be ready..."
    until pg_isready -h "$pg_host" -U "$pg_user" -d "$pg_db" || [ $retry_count -ge $max_retries ]; do
        retry_count=$((retry_count+1))
        log "Attempt $retry_count: Waiting for PostgreSQL to be ready..."
        sleep 2
    done

    if [ $retry_count -ge $max_retries ]; then
        log "Error: Could not connect to PostgreSQL after $max_retries attempts"
        exit 1
    fi

    log "PostgreSQL is ready"
}

# Run migrations and optionally create superadmin
run_migrations_and_superadmin() {
    log "Checking database migration status..."
    
    # Ensure DATABASE_URL is set
    if [ -z "${DATABASE_URL}" ]; then
        log "Error: DATABASE_URL is not set"
        exit 1
    fi
    
    log "Using DATABASE_URL: ${DATABASE_URL}"
    
    # Wait a bit more for database to be fully ready
    sleep 2
    
    # First, check current database state
    local current_rev=$(docker-compose exec -T postgres psql -U acuron_user -d acuron_db -t -c "SELECT version_num FROM alembic_version;" 2>/dev/null | tr -d ' \n' || echo "")
    local head_rev="a30fe4d07b02"
    
    log "Current database revision: ${current_rev:-unknown}"
    log "Expected head revision: ${head_rev}"
    
    # If database is already at head, skip migrations
    if [ "$current_rev" = "$head_rev" ]; then
        log "Database is already at head revision, skipping migrations"
        migration_success=true
    else
        # Run migrations with retry logic
        local max_retries=2
        local retry_count=0
        local migration_success=false
        
        while [ $retry_count -lt $max_retries ]; do
            log "Migration attempt $((retry_count + 1)) of $max_retries..."
            if uv run alembic upgrade head 2>&1; then
                migration_success=true
                log "Database migrations completed successfully"
                break
            else
                retry_count=$((retry_count + 1))
                if [ $retry_count -lt $max_retries ]; then
                    log "Migration attempt $retry_count failed, retrying in 3 seconds..."
                    sleep 3
                else
                    log "Warning: Migrations failed, but checking if we can continue..."
                    # Check current state again
                    local new_rev=$(docker-compose exec -T postgres psql -U acuron_user -d acuron_db -t -c "SELECT version_num FROM alembic_version;" 2>/dev/null | tr -d ' \n' || echo "")
                    if [ "$new_rev" = "$head_rev" ] || [ -n "$new_rev" ]; then
                        log "Database has a valid revision (${new_rev}), continuing despite migration errors..."
                        migration_success=true
                        break
                    else
                        log "Error: Database state is invalid and migrations failed"
                        log "Attempting to stamp database to head..."
                        if uv run alembic stamp head 2>&1 | grep -q "stamped\|head"; then
                            log "Database stamped to head, continuing..."
                            migration_success=true
                            break
                        fi
                    fi
                fi
            fi
        done
    fi
    
    if [ "$migration_success" = false ]; then
        log "Warning: Migration check failed, but attempting to continue..."
        log "Server will start but database state should be verified manually"
    fi

    if [[ "${ALLOW_SUPERADMIN_CREATION}" == "true" ]] && 
       [[ -n "${SUPERADMIN_EMAIL}" ]] && 
       [[ -n "${SUPERADMIN_USERNAME}" ]] && 
       [[ -n "${SUPERADMIN_PASSWORD}" ]]; then
        log "Creating initial superadmin user..."
        if ! uv run python -m app.bootstrap.cli.main superadmin create \
            --email "${SUPERADMIN_EMAIL}" \
            --username "${SUPERADMIN_USERNAME}" \
            --password "${SUPERADMIN_PASSWORD}"; then
            log "Warning: Superadmin creation failed or skipped"
        fi
    else
        log "Superadmin auto-creation disabled or incomplete environment provided"
    fi
}

# Start the FastAPI application
start_app() {
    log "Starting FastAPI application in ${ENV} mode..."
    if [[ "$ENV" == "development" ]]; then
        exec uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --reload-dir /app
    else
        exec uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
    fi
}

# Main execution flow
log "Starting application initialization..."
wait_for_db
run_migrations_and_superadmin
start_app
