#!/bin/bash

case "$1" in
    start)
        echo "Starting Multi-Chamber Test Application..."
        /home/Bot/start_multi_chamber.sh
        ;;
    stop)
        echo "Stopping Multi-Chamber Test Application..."
        /home/Bot/stop_multi_chamber.sh
        ;;
    restart)
        echo "Restarting Multi-Chamber Test Application..."
        /home/Bot/stop_multi_chamber.sh
        sleep 2
        /home/Bot/start_multi_chamber.sh
        ;;
    status)
        PID_FILE="/tmp/multi-chamber-app.pid"
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 $PID 2>/dev/null; then
                echo "Multi-Chamber Test Application is running (PID: $PID)"
                ps -p $PID -o pid,vsz,rss,comm
            else
                echo "Multi-Chamber Test Application is not running (stale PID file)"
            fi
        else
            echo "Multi-Chamber Test Application is not running"
        fi
        ;;
    log)
        echo "=== Last 50 lines of log ==="
        tail -n 50 /var/log/multi-chamber-app.log
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|log}"
        exit 1
        ;;
esac
