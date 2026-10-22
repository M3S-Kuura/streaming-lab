#!/bin/bash

ssh -o ConnectTimeout=10 aic@lab-lidar bash -s <<'EOF'
	while true
	do
		OUTPUT="$(pgrep -l tcpreplay)"

		if [ -n "$OUTPUT" ]; then
			echo "tcpreplay running..."
			sleep 25
		else
			echo "tcpreplay stopped..."
			break
		fi
	done
EOF
