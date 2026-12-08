#!/bin/bash

if [ $# -lt 1 ]; then
    echo "Usage: $0 <protocol>" >&2
    exit 1
fi

protocol="$1"
srt_latency="120"

cd /home/jereson/dev/lidar-streaming/ || exit 1

python3 src/receiver.py -b -p "$protocol" --srt-latency "$srt_latency" -o ~/benchmarks/ &
PID_RECEIVER=$!

python3 src/sender.py -b -e 2369 -p "$protocol" --srt-latency "$srt_latency" &
PID_SENDER=$!

cleanup() {
    kill "$PID_RECEIVER" "$PID_SENDER" 2>/dev/null
    wait 2>/dev/null
    exit 130
}

trap cleanup INT TERM

wait

