#!/bin/bash

ssh -o ConnectTimeout=10 aic@lab-receiver bash -s <<'EOF'
    PID=$(pgrep -f tcpdump)

    if [ -n "$PID" ]; then
        kill -TERM "$PID"
    else
        echo "tcpdump process not found"
        exit 1
    fi

    echo "Stopped tcpdump with PID: $PID"
EOF
