#!/bin/bash

if [ $# -lt 1 ]; then
    echo "Usage: $0 <protocol>" >&2
    exit 1
fi

protocol="$1"

# Move to correct dir or exit
cd "$(dirname "$(realpath "$0")")" || exit 1

# Start all the programs in "correct" order.
bash start-sender.sh "$protocol"

bash start-receiver.sh "$protocol"

bash start-tcpdump.sh

# In 5 seconds sender and receiver should be synced.
echo "Sleeping for 5 seconds..."
sleep 5

# Here you can change the recording.
bash start-tcpreplay.sh pcaps/lidar-low-rewritten.pcap

# Wait for tcpreplay to finish.
bash query-tcpreplay.sh

# After tcpreplay finished we can stop everything.
bash stop-tcpdump.sh

bash stop-receiver.sh

bash stop-sender.sh

echo "Script finished."
