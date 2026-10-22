#!/bin/bash

if [ $# -lt 1 ]; then
    echo "Usage: $0 <protocol>" >&2
    exit 1
fi

protocol="$1"

ssh -o ConnectTimeout=10 aic@lab-sender bash -s -- "$protocol" <<'EOF'
    protocol=$1

    cd /home/aic/toyota-streaming/gstreamer || exit 1

    source .venv/bin/activate

    nohup python3 src/sender.py -b -p "$protocol" -a 192.168.69.3 hesai \
        > /tmp/sender.log 2>&1 < /dev/null &

    echo "Started sender protocol=$protocol with PID $!"
EOF
