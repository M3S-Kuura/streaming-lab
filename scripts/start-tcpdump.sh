#!/bin/bash

ssh -o ConnectTimeout=10 aic@lab-receiver bash -s <<'EOF'

    nohup tcpdump -i lo -nn -w "/home/aic/benchmarks/capture_$(date '+%Y%m%d_%H%M%S').pcap" 'udp dst port 2368' \
        > /tmp/tcpdump.log 2>&1 < /dev/null &

    echo "Started tcpdump with PID $!"
EOF

