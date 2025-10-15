#!/bin/bash

LOG_FILE="/var/log/multi-chamber-app.log"
LOCK_FILE="/tmp/multi-chamber-app.lock"
APP_DIR="/home/Bot"
VENV_PATH="multi_chamber_test/venv/bin/activate"
PID_FILE="/tmp/multi-chamber-app.pid"
ERROR_COUNT=0
WARNING_COUNT=0

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$LOG_FILE"
    echo "$1"
}

# Function to check and report errors
check_error() {
    if [ $1 -ne 0 ]; then
        log_message "ERROR: $2"
        ((ERROR_COUNT++))
        return 1
    else
        log_message "OK: $2"
        return 0
    fi
}

# Function to check and report warnings (non-critical)
check_warning() {
    if [ $1 -ne 0 ]; then
        log_message "WARNING: $2"
        ((WARNING_COUNT++))
        return 1
    else
        log_message "OK: $2"
        return 0
    fi
}

log_message "====== Starting System Checks ======"

# Check if already running
if [ -f "$LOCK_FILE" ]; then
    log_message "Application already running"
    exit 1
fi

# Create lock file
touch "$LOCK_FILE"
trap "rm -f $LOCK_FILE $PID_FILE" EXIT

# Kill the boot splash if it's still running
sudo killall fbi 2>/dev/null || true
sudo plymouth quit 2>/dev/null || true

# 1. Check if running as correct user
if [ "$USER" != "Bot" ]; then
    check_error 1 "Not running as Bot user (current: $USER)"
else
    check_error 0 "Running as Bot user"
fi

# 2. Check if application directory exists
if [ ! -d "$APP_DIR" ]; then
    check_error 1 "Application directory not found: $APP_DIR"
else
    check_error 0 "Application directory exists"
    cd "$APP_DIR"
fi

# 3. Check if virtual environment exists
if [ ! -f "$VENV_PATH" ]; then
    check_error 1 "Virtual environment not found: $VENV_PATH"
else
    check_error 0 "Virtual environment found"
fi

# 4. Check if main application exists
if [ ! -f "multi_chamber_test/main.py" ]; then
    check_error 1 "Main application not found: multi_chamber_test/main.py"
else
    check_error 0 "Main application found"
fi

# 5. Check if printer module exists (WARNING only - not critical)
PRINTER_MODULE=$(find multi_chamber_test -name "printer.py" -type f 2>/dev/null | head -n1)
if [ -z "$PRINTER_MODULE" ]; then
    check_warning 1 "Printer module not found - printer features may not work"
else
    check_warning 0 "Printer module found at: $PRINTER_MODULE"
fi

# 6. Check user groups
GROUPS_OK=1
for group in lp dialout plugdev gpio i2c; do
    if groups Bot | grep -q "\b$group\b"; then
        log_message "OK: Bot is in $group group"
    else
        log_message "ERROR: Bot is not in $group group"
        GROUPS_OK=0
        ((ERROR_COUNT++))
    fi
done

# 7. Check if X server is running
log_message "Waiting for X server..."
timeout=30
while ! xset q &>/dev/null && [ $timeout -gt 0 ]; do 
    sleep 1
    ((timeout--))
done

if [ $timeout -eq 0 ]; then
    check_error 1 "X server not ready after 30 seconds"
else
    check_error 0 "X server is running"
fi

# 8. Check display environment
export DISPLAY=:0
export XAUTHORITY=/home/Bot/.Xauthority
export TK_SILENCE_DEPRECATION=1

# 9. Check monitor connection
HDMI_PORT=$(xrandr 2>/dev/null | grep " connected" | grep -v "disconnected" | head -n1 | cut -d" " -f1)
if [ -z "$HDMI_PORT" ]; then
    check_error 1 "No monitor detected on any HDMI port"
else
    check_error 0 "Monitor detected on $HDMI_PORT"
fi

# 10. Check udev rules for printer (WARNING only)
if [ -f "/etc/udev/rules.d/99-zebra-printer.rules" ]; then
    check_warning 0 "Printer udev rules exist"
else
    check_warning 1 "Printer udev rules missing - printer may not work properly"
fi

# 11. Check if printer device exists (INFO only)
if [ -e "/dev/zebra_printer" ]; then
    log_message "INFO: Printer device available at /dev/zebra_printer"
else
    log_message "INFO: Printer device not found - printer features disabled"
fi

# 12. Check GPIO access
if [ -e "/dev/gpiochip0" ]; then
    check_error 0 "GPIO device available"
else
    check_error 1 "GPIO device not found"
fi

# 13. Check I2C access
if [ -e "/dev/i2c-1" ]; then
    check_error 0 "I2C device available"
else
    check_error 1 "I2C device not found"
fi

# 14. Check log file permissions
if [ -w "$LOG_FILE" ]; then
    check_error 0 "Log file is writable"
else
    # Try to create it
    sudo touch "$LOG_FILE" 2>/dev/null
    sudo chown Bot:Bot "$LOG_FILE" 2>/dev/null
    if [ -w "$LOG_FILE" ]; then
        check_error 0 "Log file created and is writable"
    else
        check_error 1 "Cannot write to log file: $LOG_FILE"
    fi
fi

# 15. Check required packages
PACKAGES_OK=1
for pkg in openbox unclutter xserver-xorg xinit; do
    if dpkg -l | grep -q "^ii  $pkg "; then
        log_message "OK: Package $pkg is installed"
    else
        log_message "ERROR: Package $pkg is not installed"
        PACKAGES_OK=0
        ((ERROR_COUNT++))
    fi
done

log_message "====== Check Summary ======"
log_message "Critical errors: $ERROR_COUNT"
log_message "Warnings: $WARNING_COUNT"

if [ $ERROR_COUNT -gt 0 ]; then
    log_message "ERROR: System checks failed with $ERROR_COUNT critical errors"
    log_message "Please fix the errors above before starting the application"
    exit 1
fi

if [ $WARNING_COUNT -gt 0 ]; then
    log_message "WARNING: $WARNING_COUNT warnings found, but continuing anyway..."
fi

log_message "All critical checks passed! Starting application..."

# Configure display
xrandr --output $HDMI_PORT --mode 1920x1080 --primary
if [ "$HDMI_PORT" = "HDMI-1" ]; then
    xrandr --output HDMI-2 --off
else
    xrandr --output HDMI-1 --off
fi

# Wait for display to stabilize
sleep 2

# Disable screen blanking
xset s off
xset -dpms
xset s noblank

# Fix X11 permissions
xhost +local: 2>/dev/null || true

# Set environment variables
export PRINTER_DEVICE="/dev/zebra_printer"
export GPIOZERO_PIN_FACTORY=lgpio

# Activate virtual environment
source "$VENV_PATH"

# Hide mouse cursor
unclutter -idle 5 &

# Start application and save PID
log_message "Launching Multi-Chamber Test Application on $HDMI_PORT"
log_message "Printer support: $([ -e '/dev/zebra_printer' ] && echo 'ENABLED' || echo 'DISABLED')"

# Start the application in background and save PID
python -m multi_chamber_test.main 2>&1 | tee -a "$LOG_FILE" &
APP_PID=$!
echo $APP_PID > "$PID_FILE"

# Wait for the application
wait $APP_PID

log_message "Application terminated"
