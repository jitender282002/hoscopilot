#!/bin/bash

# Audit Monitoring Script
# This script checks audit logs for security anomalies and sends alerts if needed
# Part of Acuron.AI audit monitoring system

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LOG_FILE="${PROJECT_ROOT}/logs/audit_monitoring.log"
ALERT_EMAIL="${ALERT_EMAIL:-alerts@acuron.ai}"

# Ensure logs directory exists
mkdir -p "$(dirname "$LOG_FILE")"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG_FILE"
}

# Error handling
error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $*" | tee -a "$LOG_FILE" >&2
    exit 1
}

# Send alert function
send_alert() {
    local subject="$1"
    local message="$2"

    # Log the alert
    log "ALERT: $subject"

    # Send email if configured
    if command -v mail >/dev/null 2>&1 && [[ -n "$ALERT_EMAIL" ]]; then
        echo "$message" | mail -s "$subject" "$ALERT_EMAIL" 2>/dev/null || log "Failed to send email alert"
    fi

    # Store in Redis if available
    if command -v redis-cli >/dev/null 2>&1; then
        echo "$(date '+%Y-%m-%d %H:%M:%S'): $subject - $message" | redis-cli -x set last_audit_alert 2>/dev/null || log "Failed to store alert in Redis"
    fi
}

# Main monitoring function
run_audit_check() {
    log "Starting audit log monitoring check"

    # Change to project root for proper Python path
    cd "$PROJECT_ROOT"

    # Run audit check command
    if python -m app.bootstrap.cli.main audit check --format json; then
        log "Audit check completed successfully"

        # Parse JSON output for anomalies
        local result
        result=$(python -m app.bootstrap.cli.main audit check --format json 2>/dev/null || echo '{}')

        # Check for anomalies using Python
        local anomaly_count
        anomaly_count=$(echo "$result" | python -c "
import json, sys
try:
    data = json.load(sys.stdin)
    print(data.get('total_anomalies', 0))
except:
    print(0)
")

        if [[ "$anomaly_count" -gt 0 ]]; then
            local critical_count
            critical_count=$(echo "$result" | python -c "
import json, sys
try:
    data = json.load(sys.stdin)
    print(data.get('severity_counts', {}).get('critical', 0))
except:
    print(0)
")

            local warning_count
            warning_count=$(echo "$result" | python -c "
import json, sys
try:
    data = json.load(sys.stdin)
    print(data.get('severity_counts', {}).get('warning', 0))
except:
    print(0)
")
            local message
            local subject="Security Alert: $anomaly_count audit anomalies detected"
            message="Audit monitoring detected $anomaly_count anomalies in the last 15 minutes.

Critical: $critical_count
Warnings: $warning_count

Check the audit logs for detailed information.
Timestamp: $(date '+%Y-%m-%d %H:%M:%S')
"

            send_alert "$subject" "$message"
        else
            log "No security anomalies detected"
        fi

    else
        error "Audit check command failed"
    fi
}

# Health check function
health_check() {
    log "Running health check"

    # Check if CLI is accessible
    if ! python -m app.bootstrap.cli.main --help >/dev/null 2>&1; then
        error "CLI not accessible"
    fi

    # Check database connectivity
    cd "$PROJECT_ROOT"
    if ! python -c "
import asyncio
from app.bootstrap.application import get_container
from app.infrastructure.db.unit_of_work import UnitOfWork

async def test_db():
    container = get_container()
    async with container(UnitOfWork) as uow:
        # Simple query to test connectivity
        result = await uow.session.execute('SELECT 1')
        return result.scalar_one()

try:
    asyncio.run(test_db())
    print('Database connection OK')
except Exception as e:
    print(f'Database connection failed: {e}')
    exit(1)
" 2>/dev/null; then
        error "Database health check failed"
    fi

    log "Health check passed"
}

# Cleanup old logs function
cleanup_logs() {
    local log_retention_days="${LOG_RETENTION_DAYS:-30}"

    log "Cleaning up logs older than $log_retention_days days"

    # Clean up monitoring logs
    if [[ -f "$LOG_FILE" ]]; then
        # Create a backup of the current log
        cp "$LOG_FILE" "${LOG_FILE}.backup"

        # Keep only recent entries
        temp_file=$(mktemp)
        awk -v cutoff="$(date -d "$log_retention_days days ago" '+%Y-%m-%d')" '
            $0 ~ "[" cutoff { found=1 }
            found { print }
        ' "$LOG_FILE" > "$temp_file"
        mv "$temp_file" "$LOG_FILE"

        log "Log cleanup completed"
    fi
}

# Main execution
main() {
    case "${1:-check}" in
        "check")
            run_audit_check
            ;;
        "health")
            health_check
            ;;
        "cleanup")
            cleanup_logs
            ;;
        "all")
            health_check
            run_audit_check
            cleanup_logs
            ;;
        *)
            echo "Usage: $0 [check|health|cleanup|all]"
            echo "  check   - Run audit anomaly check (default)"
            echo "  health  - Run health checks"
            echo "  cleanup - Clean up old logs"
            echo "  all     - Run all checks and cleanup"
            exit 1
            ;;
    esac
}

# Execute main function
main "$@"
