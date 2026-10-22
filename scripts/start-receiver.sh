#!/bin/bash

if [ $# -lt 1 ]; then
    echo "Usage: $0 <protocol>" >&2
    exit 1
fi

protocol="$1"

ssh -o ConnectTimeout=10 aic@lab-receiver bash -s -- "$protocol" <<'EOF'
    protocol=$1

    cd /home/aic/toyota-streaming/gstreamer || exit 1

    nohup python3 src/receiver.py -b -p "$protocol" -o ~/benchmarks/ -s 192.168.69.2 hesai \
        > /tmp/receiver.log 2>&1 < /dev/null &

    echo "Started receiver protocol=$protocol with PID $!"
EOF
