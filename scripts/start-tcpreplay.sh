#!/bin/bash

if [[ -z "$1" ]]; then
    echo "Usage: $0 <pcap_file>"
    exit 1
fi

PCAP="$1"

ssh -o ConnectTimeout=10 aic@lab-lidar bash -s -- "$PCAP" <<'EOF'
    PCAP="$1"

    cd /home/aic || exit 1

    if [[ ! -f "$PCAP" ]]; then
        echo "Error: PCAP file not found: $PCAP" >&2
        exit 1
    fi

    nohup tcpreplay --duration=30 -i ens19 "$PCAP" \
        > /tmp/tcpreplay.log 2>&1 < /dev/null &

    echo "Started tcpreplay with PID $!"
EOF
