#!/bin/bash
set -e

echo "=== Automated E2E Testing Pipeline ==="

# 1. Dependency Check & Installation
echo "[1/5] Checking dependencies..."
if ! command -v newman &> /dev/null; then
    echo "newman could not be found. Installing via npm..."
    if command -v npm &> /dev/null; then
        npm install -g newman newman-reporter-html
    else
        echo "Error: npm is not installed. Please install Node.js and npm."
        exit 1
    fi
fi
# Ensure reporter is installed even if newman was already present
if ! npm list -g newman-reporter-html &> /dev/null; then
     echo "Installing newman-reporter-html..."
     npm install -g newman-reporter-html
fi


LOG_FILE="backend.log"
NEWMAN_LOG="newman.log"

# 2. Seed Database
echo "[2/5] Seeding Database..."
uv run python scripts/seed_admin.py

# 3. Generate Postman Collection
echo "[3/5] Generating Postman Collection..."
uv run python scripts/generate_postman_collection.py

# Find the generated file
COLLECTION_FILE=$(ls -t postman/collections/*.json | head -1)
ENVIRONMENT_FILE="postman/environments/acuron_backend_environment.json"

if [ -z "$COLLECTION_FILE" ]; then
    echo "Error: Could not find generated collection file."
    exit 1
fi
echo "Using collection: $COLLECTION_FILE"


# 4. Start Backend Server
echo "[4/5] Starting Backend Server..."
# Kill any existing uvicorn process on port 8000
lsof -ti:8000 | xargs kill -9 2>/dev/null || true

# Start server in background
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 > "$LOG_FILE" 2>&1 &
SERVER_PID=$!
echo "Server PID: $SERVER_PID"

# Wait for server to be healthy
echo "Waiting for server to be ready..."
max_retries=30
count=0
while ! curl -s http://localhost:8000/api/v1/system/health > /dev/null; do
    sleep 1
    count=$((count+1))
    if [ $count -ge $max_retries ]; then
        echo "Error: Server failed to start within 30 seconds."
        kill $SERVER_PID
        exit 1
    fi
    echo -n "."
done
echo " Server is UP!"


# 5. Run Tests with Newman
echo "[5/5] Running Tests..."
REPORT_FILE="postman/reports/e2e_report_$(date +%Y%m%d_%H%M%S).html"
mkdir -p postman/reports

# Run Newman
# We allow failure so we can stop the server properly, but capture exit code
set +e
newman run "$COLLECTION_FILE" \
    -e "$ENVIRONMENT_FILE" \
    --reporters cli,html \
    --reporter-html-export "$REPORT_FILE" \
    --env-var 'base_url=http://localhost:8000' \
    --env-var 'admin_email=superadmin@acuron.ai' \
    --env-var 'admin_password=SuperAdmin1!' > "$NEWMAN_LOG" 2>&1 

EXIT_CODE=$?
set -e

# 6. Cleanup
echo "[6/6] Cleanup..."
kill $SERVER_PID
wait $SERVER_PID 2>/dev/null || true
echo "Server stopped."

# Output result
if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ E2E Tests PASSED!"
    rm "$LOG_FILE"
    echo "Report generated at: $REPORT_FILE"
else
    echo "❌ E2E Tests FAILED!"
    echo "Backend Log (tail):"
    tail -n 300 "$LOG_FILE"
    echo "Newman Log (tail):"
    tail -n 100 "$NEWMAN_LOG"
    # Keep the log file for inspection
    # rm "$LOG_FILE" 
    echo "Report generated at: $REPORT_FILE"
fi

exit $EXIT_CODE
