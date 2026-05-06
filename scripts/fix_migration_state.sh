#!/bin/bash
# Fix migration state when database references non-existent migration
# This script updates the alembic_version table to point to a valid revision

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}=== Fixing Alembic Migration State ===${NC}"

# Get database connection info from environment or use defaults
DB_USER="${POSTGRES_USER:-acuron_user}"
DB_NAME="${POSTGRES_DB:-acuron_db}"
DB_HOST="${POSTGRES_HOST:-localhost}"

# Check current migration state
echo -e "${YELLOW}Checking current migration state...${NC}"
CURRENT_VERSION=$(docker-compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT version_num FROM alembic_version;" 2>/dev/null | xargs)

if [ -z "$CURRENT_VERSION" ]; then
    echo -e "${RED}ERROR: Could not read current version from database${NC}"
    exit 1
fi

echo -e "Current version in database: ${CURRENT_VERSION}"

# Get valid head revision from code
echo -e "${YELLOW}Checking valid head revision from code...${NC}"
HEAD_VERSION=$(docker-compose exec -T app uv run alembic heads 2>&1 | grep -oE '[a-f0-9]{12}' | head -1)

if [ -z "$HEAD_VERSION" ]; then
    echo -e "${RED}ERROR: Could not determine head revision${NC}"
    exit 1
fi

echo -e "Head revision in code: ${HEAD_VERSION}"

# Check if current version exists in code
if docker-compose exec -T app uv run alembic history 2>&1 | grep -q "$CURRENT_VERSION"; then
    echo -e "${GREEN}Current version exists in code. No fix needed.${NC}"
    exit 0
fi

echo -e "${RED}Current version '${CURRENT_VERSION}' does not exist in code!${NC}"
echo -e "${YELLOW}This usually means a migration was applied but the file was removed.${NC}"
echo ""
echo -e "${YELLOW}Options:${NC}"
echo "1. Update to head (recommended if no uncommitted migrations exist)"
echo "2. Update to a specific revision"
echo "3. Exit without changes"
echo ""
read -p "Choose option (1/2/3): " choice

case $choice in
    1)
        TARGET_VERSION="$HEAD_VERSION"
        echo -e "${YELLOW}Updating to head: ${TARGET_VERSION}${NC}"
        ;;
    2)
        echo "Available revisions:"
        docker-compose exec -T app uv run alembic history 2>&1 | grep -E "^[a-f0-9]{12}"
        read -p "Enter revision ID: " TARGET_VERSION
        ;;
    3)
        echo -e "${YELLOW}Exiting without changes${NC}"
        exit 0
        ;;
    *)
        echo -e "${RED}Invalid choice${NC}"
        exit 1
        ;;
esac

# Verify target version exists
if ! docker-compose exec -T app uv run alembic history 2>&1 | grep -q "$TARGET_VERSION"; then
    echo -e "${RED}ERROR: Target revision '${TARGET_VERSION}' does not exist${NC}"
    exit 1
fi

# Confirm update
echo ""
echo -e "${YELLOW}WARNING: This will update alembic_version from '${CURRENT_VERSION}' to '${TARGET_VERSION}'${NC}"
echo -e "${YELLOW}Make sure you understand the implications before proceeding.${NC}"
read -p "Continue? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    echo -e "${YELLOW}Aborted${NC}"
    exit 0
fi

# Update the database
echo -e "${YELLOW}Updating alembic_version table...${NC}"
docker-compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" -c "UPDATE alembic_version SET version_num = '$TARGET_VERSION';" 2>&1

if [ $? -eq 0 ]; then
    echo -e "${GREEN}Successfully updated alembic_version to ${TARGET_VERSION}${NC}"
    echo -e "${YELLOW}You can now run: docker-compose exec app uv run alembic upgrade head${NC}"
else
    echo -e "${RED}ERROR: Failed to update alembic_version${NC}"
    exit 1
fi

