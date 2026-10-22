#!/bin/bash
set -euo pipefail

if [ $# -lt 1 ]; then
    echo "Usage: $0 <prefix>" >&2
    exit 1
fi

prefix="$1"
remote="aic@lab-receiver"
remote_dir="/home/aic/benchmarks"
local_dir="benchmark"

# Create the local folder if it doesn't exist
mkdir -p "$local_dir"

# List the files in the remote folder (top level only, like the old `rm *`)
copied=()
while IFS= read -r -d '' f; do
    if scp -o ConnectTimeout=10 "$remote:$remote_dir/$f" "$local_dir/${prefix}${f}"; then
        copied+=("$f")
    else
        echo "Failed to copy $f, leaving it on the remote" >&2
    fi
done < <(ssh -o ConnectTimeout=10 "$remote" "cd '$remote_dir' && find . -maxdepth 1 -type f -printf '%f\0'")

# Delete only the files that were copied successfully
if [ ${#copied[@]} -gt 0 ]; then
    printf '%s\0' "${copied[@]}" | ssh -o ConnectTimeout=10 "$remote" "cd '$remote_dir' && xargs -0 rm --"
fi
