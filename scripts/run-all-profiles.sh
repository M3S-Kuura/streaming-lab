#!/bin/bash
# run-all-profiles.sh
# Usage: ./run-all-profiles.sh [runs_per_profile]

cd "$(dirname "$(realpath "$0")")" || exit 1

REMOTE="aic@lab-sender"      # <-- the machine where tc is applied
DEV="ens19"
EXPERIMENT="./play-lab.sh"
COPY_SCRIPT="./copy-data.sh"

# name | tbf rate | burst | latency | delay | jitter | loss
PROFILES=(
#  "lan        1gbit    256kbit 100ms  1ms    0.2ms  0%"
#  "wifi            100mbit  64kbit  300ms  5ms    3ms    0.2%"
  "4g              30mbit   32kbit  500ms  40ms   15ms   0.5%"
#  "5g              200mbit  128kbit 300ms  15ms   5ms    0.1%"
#  "moving-cellular 20mbit   32kbit  500ms  60ms   25ms   1%"
#  "poor-mobile     5mbit    16kbit  800ms  120ms  40ms   3%"
)

PROTOCOLS=("default", "")

remote() { ssh "$REMOTE" "$@"; }

reset_qdisc() {
  echo ">>> Resetting qdisc on $REMOTE:$DEV"
  remote "sudo tc qdisc del dev $DEV root 2>/dev/null; true"
}

# Always clean up, even on Ctrl-C or error
trap reset_qdisc EXIT
trap 'exit 130' INT TERM

apply_profile() {
  local rate=$1 burst=$2 latency=$3 delay=$4 jitter=$5 loss=$6
  remote "sudo tc qdisc replace dev $DEV root handle 1: tbf rate $rate burst $burst latency $latency && \
          sudo tc qdisc replace dev $DEV parent 1:1 handle 10: netem delay $delay $jitter loss $loss"
}

# Start from a clean state
reset_qdisc

for entry in "${PROFILES[@]}"; do
  read -r name rate burst latency delay jitter loss <<< "$entry"

  echo "=================================================="
  echo " Profile: $name"
  echo "=================================================="

  # Log what is actually active, for the record
  remote "tc -s qdisc show dev $DEV"

  for protocol in "udp" "rtp" "srt"
  do
      echo "--- $name: protocol == $protocol ---"

      # Reset qdisc to ensure a clean state for this protocol
      reset_qdisc

      if ! apply_profile "$rate" "$burst" "$latency" "$delay" "$jitter" "$loss"; then
          echo "!!! Failed to apply profile $name for $protocol" >&2
          continue
      fi

      # Log the freshly applied qdisc
      remote "tc -s qdisc show dev $DEV"

      export PROFILE_NAME="$name" PROTOCOL="$protocol"

      run_latency=$(( ${latency%ms} * 2 ))

      "$EXPERIMENT" "$PROTOCOL" "$run_latency" || \
          echo "!!! Run $protocol of $name exited with an error" >&2

      "$COPY_SCRIPT" "${PROFILE_NAME}-${PROTOCOL}-"

      # Save stats for this protocol only
      remote "tc -s qdisc show dev $DEV" \
          > "qdisc-stats-${name}-${protocol}.txt"
  done

done

echo "All profiles done."
