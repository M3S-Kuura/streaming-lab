#!/bin/bash

if [ $# -lt 1 ]; then
    echo "Usage: $0 <protocol>" >&2
    exit 1
fi

protocol="$1"
srt_latency="$2"

ssh -o ConnectTimeout=10 aic@lab-receiver bash -s -- "$protocol" "$srt_latency" <<'EOF'
    protocol=$1
    srt_latency=$2

    cd /home/aic/lidar-streaming || exit 1

    nohup python3 src/receiver.py -b -p "$protocol" --srt-latency "$srt_latency" -o ~/benchmarks/ -s 192.168.69.2 \
        > /tmp/receiver.log 2>&1 < /dev/null &

    echo "Started receiver protocol=$protocol with PID $!"
EOF
