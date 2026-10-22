#!/bin/bash

ssh -o ConnectTimeout=10 aic@lab-receiver bash -s <<'EOF'
    PID=$(pgrep -f 'python3 src/receiver\.py')

    if [ -n "$PID" ]; then
        kill -TERM "$PID"
    else
        echo "Receiver process not found"
        exit 1
    fi

    echo "Stopped receiver with PID: $PID"
EOF
