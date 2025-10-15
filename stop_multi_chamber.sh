#!/bin/bash

PID_FILE="/tmp/multi-chamber-app.pid"
LOCK_FILE="/tmp/multi-chamber-app.lock"

echo "Stopping Multi-Chamber Test Application..."

# Method 1: Use PID file
if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill -0 $PID 2>/dev/null; then
        echo "Stopping application (PID: $PID)..."
        kill $PID
        sleep 2
        
        # Force kill if still running
        if kill -0 $PID 2>/dev/null; then
            echo "Force stopping application..."
            kill -9 $PID
        fi
        
        rm -f "$PID_FILE"
        echo "Application stopped."
    else
        echo "Application not running (stale PID file)"
        rm -f "$PID_FILE"
    fi
else
    echo "PID file not found."
fi

# Method 2: Kill by process name
echo "Checking for any remaining python processes..."
pkill -f "python -m multi_chamber_test.main"

# Clean up lock file
if [ -f "$LOCK_FILE" ]; then
    rm -f "$LOCK_FILE"
    echo "Lock file removed."
fi

# Kill unclutter too
pkill unclutter 2>/dev/null

echo "Multi-Chamber Test Application stopped."
