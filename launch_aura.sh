#!/bin/bash
# ============================================================
# AURA — Turnkey Launch Script for macOS
# Starts Backend (port 5000) and Frontend (port 8000), then opens Portal
# ============================================================

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "============================================================"
echo "  AURA — AI Universal Reality Assistant"
echo "  Starting services in: $PROJECT_DIR"
echo "============================================================"

# 1. Check Python Virtual Environment
VENV_PYTHON="$PROJECT_DIR/ac/bin/python"
if [ ! -f "$VENV_PYTHON" ]; then
    echo "[ERROR] Python virtual environment not found at $VENV_PYTHON"
    echo "Please create the 'ac' environment and install dependencies."
    exit 1
fi

# 2. Cleanup existing stale processes on ports 5000 and 8000
echo "[1/4] Ensuring ports 5000 and 8000 are clear..."
kill_port() {
    local port=$1
    local pids=$(lsof -ti :$port 2>/dev/null || true)
    if [ -n "$pids" ]; then
        echo "Releasing port $port (PIDs: $pids)..."
        kill -9 $pids 2>/dev/null || true
    fi
}
kill_port 5000
kill_port 8000

# 3. Trap exit signals for clean shutdown
cleanup() {
    echo ""
    echo "============================================================"
    echo "  Shutting down AURA services..."
    echo "============================================================"
    if [ -n "$BACKEND_PID" ]; then
        echo "Terminating backend server (PID: $BACKEND_PID)..."
        kill $BACKEND_PID 2>/dev/null || true
    fi
    if [ -n "$FRONTEND_PID" ]; then
        echo "Terminating frontend server (PID: $FRONTEND_PID)..."
        kill $FRONTEND_PID 2>/dev/null || true
    fi
    wait 2>/dev/null || true
    echo "AURA has cleanly shut down."
    exit 0
}
trap cleanup SIGINT SIGTERM EXIT

# 4. Start Backend Server
echo "[2/4] Starting Flask backend on http://127.0.0.1:5000..."
PYTHONPATH="$PROJECT_DIR" "$VENV_PYTHON" backend/app.py &
BACKEND_PID=$!

# Wait for backend health check
echo "Waiting for backend health check..."
MAX_RETRIES=25
RETRY_COUNT=0
HEALTH_OK=0

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if curl -s http://127.0.0.1:5000/api/health | grep -q "running"; then
        HEALTH_OK=1
        break
    fi
    sleep 0.5
    RETRY_COUNT=$((RETRY_COUNT + 1))
done

if [ $HEALTH_OK -eq 1 ]; then
    echo "Backend is ONLINE and responsive."
else
    echo "[WARNING] Backend health check timed out. Continuing with launch..."
fi

# 5. Start Frontend HTTP Server
echo "[3/4] Starting Frontend web server on http://127.0.0.1:8000..."
"$VENV_PYTHON" -m http.server 8000 --directory "$PROJECT_DIR/frontend" > /dev/null 2>&1 &
FRONTEND_PID=$!

# 6. Open AURA Portal in default browser
PORTAL_URL="http://127.0.0.1:8000/index.html"
echo "[4/4] Opening AURA Accessible Portal: $PORTAL_URL"
if [[ "$OSTYPE" == "darwin"* ]]; then
    open "$PORTAL_URL"
elif which xdg-open > /dev/null 2>&1; then
    xdg-open "$PORTAL_URL"
fi

echo "============================================================"
echo "  AURA IS RUNNING!"
echo "  • Portal (Mode Chooser): http://127.0.0.1:8000/index.html"
echo "  • Mode 1 (Voice Navigation): http://127.0.0.1:8000/navigation.html"
echo "  • Mode 2 (Sign Language): http://127.0.0.1:8000/communication.html"
echo "  • Full Dashboard: http://127.0.0.1:8000/dashboard.html"
echo "  • Backend API: http://127.0.0.1:5000"
echo ""
echo "  Press Ctrl+C to stop all services."
echo "============================================================"

# Keep script running to maintain background processes
wait $BACKEND_PID
