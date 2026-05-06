#!/bin/bash
# CI/CD Deployment Script for Acuron Backend
# This script handles deployment in CI/CD pipelines

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="acuron-be"
ENVIRONMENT=${ENVIRONMENT:-production}
COMPOSE_FILE="docker-compose.yml"
PROD_COMPOSE_FILE="docker-compose.prod.yml"

echo -e "${GREEN}Starting deployment for ${PROJECT_NAME} in ${ENVIRONMENT} environment${NC}"

# Check required environment variables
check_env_vars() {
    echo -e "${YELLOW}Checking required environment variables...${NC}"
    
    required_vars=(
        "POSTGRES_DB"
        "POSTGRES_USER"
        "POSTGRES_PASSWORD"
        "REDIS_PASSWORD"
        "SECRET_KEY"
        "ENV"
    )
    
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ]; then
            echo -e "${RED}ERROR: Environment variable $var is not set${NC}"
            exit 1
        fi
    done
    
    echo -e "${GREEN}All required environment variables are set${NC}"
}

# Clean up previous deployment
cleanup() {
    echo -e "${YELLOW}Cleaning up previous deployment...${NC}"
    docker compose -f ${COMPOSE_FILE} -f ${PROD_COMPOSE_FILE} down -v --remove-orphans || true
    docker system prune -f
}

# Build and start services
deploy() {
    echo -e "${YELLOW}Building and starting services...${NC}"
    
    # Build images
    docker compose -f ${COMPOSE_FILE} -f ${PROD_COMPOSE_FILE} build --no-cache
    
    # Start services
    docker compose -f ${COMPOSE_FILE} -f ${PROD_COMPOSE_FILE} up -d
    
    echo -e "${GREEN}Services deployed successfully${NC}"
}

# Health checks
health_check() {
    echo -e "${YELLOW}Performing health checks...${NC}"
    
    # Wait for services to be ready
    sleep 30
    
    # Check app health
    if curl -f http://localhost:8000/api/health; then
        echo -e "${GREEN}Application health check passed${NC}"
    else
        echo -e "${RED}Application health check failed${NC}"
        docker compose -f ${COMPOSE_FILE} -f ${PROD_COMPOSE_FILE} logs app
        exit 1
    fi
    
    # Check database
    if docker compose -f ${COMPOSE_FILE} -f ${PROD_COMPOSE_FILE} exec -T postgres pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}; then
        echo -e "${GREEN}Database health check passed${NC}"
    else
        echo -e "${RED}Database health check failed${NC}"
        exit 1
    fi
}

# Run database migrations
migrate() {
    echo -e "${YELLOW}Running database migrations...${NC}"
    docker compose -f ${COMPOSE_FILE} -f ${PROD_COMPOSE_FILE} exec -T app uv run alembic upgrade head
    echo -e "${GREEN}Database migrations completed${NC}"
}

# Main deployment flow
main() {
    check_env_vars
    cleanup
    deploy
    health_check
    migrate
    
    echo -e "${GREEN}Deployment completed successfully!${NC}"
    echo -e "${YELLOW}Application is running at: http://localhost:8000${NC}"
}

# Handle script arguments
case "${1:-deploy}" in
    "deploy")
        main
        ;;
    "cleanup")
        cleanup
        ;;
    "health")
        health_check
        ;;
    "migrate")
        migrate
        ;;
    *)
        echo "Usage: $0 {deploy|cleanup|health|migrate}"
        exit 1
        ;;
esac
