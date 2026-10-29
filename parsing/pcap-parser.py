import argparse
import csv
import sys
from pathlib import Path

import dpkt

LIDAR_UDP_PORT = 2368

CHANNELS = 128
BLOCKS = 2
MEASUREMENT_SIZE = 3

PREHEADER_SIZE = 6
HEADER_SIZE = 6
BLOCK_HEADER_SIZE = 2

FIELDNAMES = [
    "packet_index",
    "sequence_number",
    "timestamp",
    "elapsed_seconds",
    "payload_bytes",
    "packet_status",
    "valid_points",
    "invalid_points",
    "total_measurements",
    "block_0_azimuth_deg",
    "block_0_valid_points",
    "block_0_invalid_points",
    "block_1_azimuth_deg",
    "block_1_valid_points",
    "block_1_invalid_points",
]


def parse_ot128_packet(payload):
    """Parse an OT128 point-cloud packet."""

    if len(payload) < PREHEADER_SIZE + HEADER_SIZE:
        return None

    # Validate packet preamble and protocol version.
    if payload[0:4] != b"\xee\xff\x01\x04":
        return None

    header_offset = PREHEADER_SIZE
    sequence_offset = 831

    channel_count = payload[header_offset]
    block_count = payload[header_offset + 1]
    distance_unit = payload[header_offset + 3]
    sequence_number = int.from_bytes(
        payload[sequence_offset : sequence_offset + 4],
        byteorder="little",
    )

    if channel_count != CHANNELS or block_count != BLOCKS:
        return None

    if distance_unit == 0:
        return None

    offset = PREHEADER_SIZE + HEADER_SIZE

    valid_points = 0
    invalid_points = 0
    block_results = []

    for block_index in range(BLOCKS):
        if offset + BLOCK_HEADER_SIZE > len(payload):
            return None

        azimuth_raw = int.from_bytes(payload[offset : offset + 2], byteorder="little")
        azimuth_degrees = azimuth_raw / 100.0
        offset += BLOCK_HEADER_SIZE

        block_valid = 0
        block_invalid = 0

        for channel_index in range(CHANNELS):
            if offset + MEASUREMENT_SIZE > len(payload):
                return None

            distance_raw = int.from_bytes(
                payload[offset : offset + 2], byteorder="little"
            )

            if distance_raw == 0:
                block_invalid += 1
            else:
                block_valid += 1

            offset += MEASUREMENT_SIZE

        valid_points += block_valid
        invalid_points += block_invalid

        block_results.append(
            {
                "block": block_index,
                "azimuth_deg": azimuth_degrees,
                "valid_points": block_valid,
                "invalid_points": block_invalid,
            }
        )

    return {
        "sequence_number": sequence_number,
        "valid_points": valid_points,
        "invalid_points": invalid_points,
        "blocks": block_results,
    }


def open_capture_reader(pcap_file, path):
    """Return a dpkt reader appropriate for the file's extension."""
    if path.suffix.lower() == ".pcapng":
        return dpkt.pcapng.Reader(pcap_file)
    return dpkt.pcap.Reader(pcap_file)


def process_pcap(pcap_path, csv_path):
    """Process one capture file and write its analysis CSV.

    Returns (total_udp_packets, parsed_packets, skipped_packets).
    """
    first_timestamp = None
    packet_index = 0
    total_udp_packets = 0
    parsed_packets = 0
    skipped_packets = 0

    with open(pcap_path, "rb") as pcap_file, open(
        csv_path, "w", newline="", encoding="utf-8"
    ) as csv_file:

        pcap = open_capture_reader(pcap_file, pcap_path)
        writer = csv.DictWriter(csv_file, fieldnames=FIELDNAMES)
        writer.writeheader()

        for timestamp, buf in pcap:
            try:
                eth = dpkt.ethernet.Ethernet(buf)
                ip = eth.data

                if not isinstance(ip, dpkt.ip.IP):
                    continue

                if not isinstance(ip.data, dpkt.udp.UDP):
                    continue

                udp = ip.data

                if udp.dport != LIDAR_UDP_PORT:
                    continue

                total_udp_packets += 1
                packet_index += 1

                payload = udp.data

                if first_timestamp is None:
                    first_timestamp = timestamp

                elapsed = timestamp - first_timestamp

                result = parse_ot128_packet(payload)

                row = {
                    "packet_index": packet_index,
                    "sequence_number": 0,
                    "timestamp": f"{timestamp:.9f}",
                    "elapsed_seconds": f"{elapsed:.9f}",
                    "payload_bytes": len(payload),
                    "packet_status": "parsed" if result else "unrecognized",
                    "valid_points": 0,
                    "invalid_points": 0,
                    "total_measurements": 0,
                    "block_0_azimuth_deg": "",
                    "block_0_valid_points": "",
                    "block_0_invalid_points": "",
                    "block_1_azimuth_deg": "",
                    "block_1_valid_points": "",
                    "block_1_invalid_points": "",
                }

                if result is not None:
                    parsed_packets += 1

                    row.update(
                        {
                            "sequence_number": result["sequence_number"],
                            "valid_points": result["valid_points"],
                            "invalid_points": result["invalid_points"],
                            "total_measurements": (
                                result["valid_points"] + result["invalid_points"]
                            ),
                        }
                    )

                    for block in result["blocks"]:
                        i = block["block"]

                        row[f"block_{i}_azimuth_deg"] = f'{block["azimuth_deg"]:.2f}'
                        row[f"block_{i}_valid_points"] = block["valid_points"]
                        row[f"block_{i}_invalid_points"] = block["invalid_points"]

                else:
                    skipped_packets += 1

                writer.writerow(row)

            except (dpkt.UnpackError, ValueError, IndexError):
                continue

    return total_udp_packets, parsed_packets, skipped_packets


def main():
    parser = argparse.ArgumentParser(
        description="Analyze OT128 LiDAR packets in every pcap file in a folder."
    )
    parser.add_argument(
        "input_dir",
        type=Path,
        help="Folder containing .pcap / .pcapng files",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=None,
        help="Folder for the CSV files (default: same as input folder)",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Also search subfolders for capture files",
    )
    args = parser.parse_args()

    input_dir = args.input_dir
    if not input_dir.is_dir():
        sys.exit(f"Error: {input_dir} is not a folder")

    output_dir = args.output_dir or input_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    pattern_prefix = "**/" if args.recursive else ""
    pcap_files = sorted(
        p
        for ext in ("pcap", "pcapng")
        for p in input_dir.glob(f"{pattern_prefix}*.{ext}")
        if p.is_file()
    )

    if not pcap_files:
        sys.exit(f"No .pcap or .pcapng files found in {input_dir}")

    grand_total = grand_parsed = grand_skipped = 0

    for pcap_path in pcap_files:
        csv_path = output_dir / f"{pcap_path.stem}-analysis.csv"

        try:
            total, parsed, skipped = process_pcap(pcap_path, csv_path)
        except (OSError, dpkt.UnpackError, ValueError) as exc:
            print(f"[FAILED] {pcap_path}: {exc}", file=sys.stderr)
            continue

        grand_total += total
        grand_parsed += parsed
        grand_skipped += skipped

        print(f"PCAP: {pcap_path}")
        print(f"CSV: {csv_path}")
        print(f"LiDAR UDP packets: {total:,}")
        print(f"Parsed packets: {parsed:,}")
        print(f"Unrecognized packets: {skipped:,}")
        print()

    print(f"Processed {len(pcap_files)} file(s)")
    print(f"Total LiDAR UDP packets: {grand_total:,}")
    print(f"Total parsed packets: {grand_parsed:,}")
    print(f"Total unrecognized packets: {grand_skipped:,}")


if __name__ == "__main__":
    main()
