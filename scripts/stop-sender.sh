#!/bin/bash

ssh -o ConnectTimeout=10 aic@lab-sender bash -s <<'EOF'
    PID=$(pgrep -f 'python3 src/sender\.py')

    if [ -n "$PID" ]; then
        kill -TERM "$PID"
    else
        echo "Sender process not found"
        exit 1
    fi

    echo "Stopped sender with PID: $PID"
EOF

