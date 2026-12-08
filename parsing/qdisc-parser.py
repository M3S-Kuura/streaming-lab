#!/usr/bin/env python3

import re
import csv
import argparse
from pathlib import Path


def parse_qdisc_file(filepath):
    results = []

    content = filepath.read_text(errors="replace")

    # Each qdisc starts with a line beginning with "qdisc"
    blocks = re.split(r"(?=^qdisc\s)", content, flags=re.MULTILINE)

    components = filepath.name.split("-")
    protocol = components[-1].split(".")[0]
    network = components[-2]

    for block in blocks:
        if not block.strip():
            continue

        entry = {
            "file": filepath.name,
            "protocol": protocol,
            "network": network,
            "qdisc": None,
            "handle": None,
            "parent": None,
            "rate": None,
            "burst": None,
            "delay": None,
            "jitter": None,
            "sent_bytes": None,
            "sent_packets": None,
            "dropped": None,
            "overlimits": None,
            "requeues": None,
            "backlog_bytes": None,
            "backlog_packets": None,
        }

        # Qdisc header
        match = re.search(r"qdisc\s+(\S+)\s+(\S+)(?:\s+parent\s+(\S+))?", block)

        if match:
            entry["qdisc"] = match.group(1)
            entry["handle"] = match.group(2)
            entry["parent"] = match.group(3)

        # Rate
        match = re.search(r"rate\s+(\S+)", block)
        if match:
            entry["rate"] = match.group(1)

        # Burst
        match = re.search(r"burst\s+(\S+)", block)
        if match:
            entry["burst"] = match.group(1)

        # Delay and jitter
        match = re.search(r"delay\s+(\S+)(?:\s+(\S+))?", block)
        if match:
            entry["delay"] = match.group(1)
            entry["jitter"] = match.group(2)

        # Sent statistics
        match = re.search(
            r"Sent\s+(\d+)\s+bytes\s+(\d+)\s+pkt\s+"
            r"\(dropped\s+(\d+),\s*overlimits\s+(\d+)\s+"
            r"requeues\s+(\d+)\)",
            block,
        )

        if match:
            entry["sent_bytes"] = int(match.group(1))
            entry["sent_packets"] = int(match.group(2))
            entry["dropped"] = int(match.group(3))
            entry["overlimits"] = int(match.group(4))
            entry["requeues"] = int(match.group(5))

        # Backlog statistics
        match = re.search(r"backlog\s+(\d+)b\s+(\d+)p", block)

        if match:
            entry["backlog_bytes"] = int(match.group(1))
            entry["backlog_packets"] = int(match.group(2))

        results.append(entry)

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Parse tc qdisc statistics from a folder."
    )

    parser.add_argument("folder", help="Folder containing qdisc statistics TXT files")

    parser.add_argument(
        "-o", "--output", default="qdisc_stats.csv", help="Output CSV filename"
    )

    args = parser.parse_args()

    folder = Path(args.folder)

    if not folder.is_dir():
        raise SystemExit(f"Directory not found: {folder}")

    all_results = []

    for filepath in sorted(folder.glob("*.txt")):
        all_results.extend(parse_qdisc_file(filepath))

    if not all_results:
        raise SystemExit("No qdisc statistics found.")

    fieldnames = list(all_results[0].keys())

    with open(args.output, "w", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_results)

    print(f"Parsed {len(all_results)} qdisc entries.")
    print(f"CSV written to: {args.output}")


if __name__ == "__main__":
    main()
