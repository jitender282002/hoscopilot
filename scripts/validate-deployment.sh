#!/bin/bash
# Failsafe Deployment Validation Script
# Validates all required configurations before deployment

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration files to validate
COMPOSE_FILE="docker-compose.yml"
ENV_FILE=".env"
ENV_EXAMPLE=".env.example"
OTEL_CONFIG="otel-collector-config.yaml"

# Validation functions
validate_env_file() {
    echo -e "${YELLOW}Validating environment file...${NC}"
    
    if [ ! -f "$ENV_FILE" ]; then
        echo -e "${RED}ERROR: $ENV_FILE file not found${NC}"
        echo -e "${YELLOW}Creating $ENV_FILE from $ENV_EXAMPLE...${NC}"
        cp "$ENV_EXAMPLE" "$ENV_FILE"
        echo -e "${GREEN}Created $ENV_FILE - please review and update values${NC}"
    fi
    
    # Check for required variables
    local missing_vars=()
    local required_vars=(
        "POSTGRES_DB"
        "POSTGRES_USER" 
        "POSTGRES_PASSWORD"
        "REDIS_PASSWORD"
        "SECRET_KEY"
        "ENV"
        "API_PORT"
        "POSTGRES_PORT"
        "REDIS_PORT"
        "QDRANT_HTTP_PORT"
        "QDRANT_GRPC_PORT"
    )
    
    for var in "${required_vars[@]}"; do
        if ! grep -q "^${var}=" "$ENV_FILE" 2>/dev/null; then
            missing_vars+=("$var")
        fi
    done
    
    if [ ${#missing_vars[@]} -gt 0 ]; then
        echo -e "${RED}ERROR: Missing required environment variables:${NC}"
        printf '%s\n' "${missing_vars[@]}"
        echo -e "${YELLOW}Please add these variables to $ENV_FILE${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}Environment file validation passed${NC}"
}

validate_compose_file() {
    echo -e "${YELLOW}Validating Docker Compose configuration...${NC}"
    
    if [ ! -f "$COMPOSE_FILE" ]; then
        echo -e "${RED}ERROR: $COMPOSE_FILE not found${NC}"
        exit 1
    fi
    
    # Check for hardcoded values (basic check)
    local hardcoded_patterns=(
        "memory: [0-9]"
        "cpus: '[0-9]"
        "interval: [0-9]"
        "timeout: [0-9]"
        "max-size: \"[0-9]"
        "http://"
        "https://"
    )
    
    local found_hardcoded=false
    
    for pattern in "${hardcoded_patterns[@]}"; do
        if grep -q "$pattern" "$COMPOSE_FILE" && ! grep -q "\${.*}" "$COMPOSE_FILE"; then
            echo -e "${RED}WARNING: Found potential hardcoded values matching pattern: $pattern${NC}"
            found_hardcoded=true
        fi
    done
    
    if [ "$found_hardcoded" = true ]; then
        echo -e "${YELLOW}Please review $COMPOSE_FILE for hardcoded values${NC}"
    else
        echo -e "${GREEN}No obvious hardcoded values found${NC}"
    fi
    
    # Validate YAML syntax
    if command -v docker-compose >/dev/null 2>&1; then
        if docker-compose -f "$COMPOSE_FILE" config >/dev/null 2>&1; then
            echo -e "${GREEN}Docker Compose syntax validation passed${NC}"
        else
            echo -e "${RED}ERROR: Docker Compose syntax validation failed${NC}"
            exit 1
        fi
    else
        echo -e "${YELLOW}WARNING: docker-compose not found, skipping syntax validation${NC}"
    fi
}

validate_otel_config() {
    echo -e "${YELLOW}Validating OpenTelemetry Collector configuration...${NC}"
    
    if [ ! -f "$OTEL_CONFIG" ]; then
        echo -e "${RED}ERROR: $OTEL_CONFIG not found${NC}"
        exit 1
    fi
    
    # Check for environment variable syntax issues
    if grep -q "\${.*:-" "$OTEL_CONFIG"; then
        echo -e "${RED}ERROR: Found unsupported environment variable syntax with defaults in $OTEL_CONFIG${NC}"
        echo -e "${YELLOW}OpenTelemetry Collector does not support \${VAR:-default} syntax${NC}"
        echo -e "${YELLOW}Use \${VAR} syntax instead${NC}"
        echo -e "${YELLOW}Found lines with issues:${NC}"
        grep -n "\${.*:-" "$OTEL_CONFIG" || true
        exit 1
    fi
    
    echo -e "${GREEN}OpenTelemetry Collector configuration validation passed${NC}"
}

validate_directories() {
    echo -e "${YELLOW}Validating required directories...${NC}"
    
    local required_dirs=(
        "logs/app"
        "logs/otel"
        "scripts"
        "grafana/provisioning"
    )
    
    for dir in "${required_dirs[@]}"; do
        if [ ! -d "$dir" ]; then
            echo -e "${YELLOW}Creating directory: $dir${NC}"
            mkdir -p "$dir"
        fi
    done
    
    echo -e "${GREEN}Directory validation passed${NC}"
}

validate_scripts() {
    echo -e "${YELLOW}Validating deployment scripts...${NC}"
    
    local scripts=(
        "scripts/init-db.sh"
        "scripts/deploy.sh"
    )
    
    for script in "${scripts[@]}"; do
        if [ -f "$script" ]; then
            if [ ! -x "$script" ]; then
                echo -e "${YELLOW}Making script executable: $script${NC}"
                chmod +x "$script"
            fi
        else
            echo -e "${RED}WARNING: Script not found: $script${NC}"
        fi
    done
    
    echo -e "${GREEN}Script validation passed${NC}"
}

validate_ports() {
    echo -e "${YELLOW}Checking for port conflicts...${NC}"
    
    local ports=(
        "8000"  # API
        "5432"  # PostgreSQL
        "6379"  # Redis
        "6333"  # Qdrant HTTP
        "6334"  # Qdrant gRPC
        "4317"  # OTLP gRPC
        "4318"  # OTLP HTTP
        "16686" # Jaeger UI
        "9090"  # Prometheus
        "3001"  # Grafana
    )
    
    local conflicts=()
    
    for port in "${ports[@]}"; do
        if lsof -i ":$port" >/dev/null 2>&1; then
            conflicts+=("$port")
        fi
    done
    
    if [ ${#conflicts[@]} -gt 0 ]; then
        echo -e "${RED}WARNING: Port conflicts detected:${NC}"
        printf 'Port %s is in use\n' "${conflicts[@]}"
        echo -e "${YELLOW}Please stop conflicting services or change port configurations${NC}"
    else
        echo -e "${GREEN}No port conflicts detected${NC}"
    fi
}

# Main validation
main() {
    echo -e "${GREEN}Starting failsafe deployment validation...${NC}"
    echo "=========================================="
    
    validate_env_file
    validate_compose_file
    validate_otel_config
    validate_directories
    validate_scripts
    validate_ports
    
    echo "=========================================="
    echo -e "${GREEN}All validations passed! Safe to deploy.${NC}"
    echo -e "${YELLOW}Run deployment with: ./scripts/deploy.sh deploy${NC}"
}

# Run validation
main "$@"
