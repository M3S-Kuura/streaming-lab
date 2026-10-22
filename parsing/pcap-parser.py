import dpkt
import csv

PCAP_FILE = "../collection/capture_poor.pcap"
CSV_FILE = "poor-analysis.csv"

LIDAR_UDP_PORT = 2368

CHANNELS = 128
BLOCKS = 2
MEASUREMENT_SIZE = 3

PREHEADER_SIZE = 6
HEADER_SIZE = 6
BLOCK_HEADER_SIZE = 2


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


fieldnames = [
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

first_timestamp = None
packet_index = 0
total_udp_packets = 0
parsed_packets = 0
skipped_packets = 0

with open(PCAP_FILE, "rb") as pcap_file, open(
    CSV_FILE, "w", newline="", encoding="utf-8"
) as csv_file:

    pcap = dpkt.pcap.Reader(pcap_file)
    writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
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

print(f"PCAP: {PCAP_FILE}")
print(f"CSV: {CSV_FILE}")
print(f"LiDAR UDP packets: {total_udp_packets:,}")
print(f"Parsed packets: {parsed_packets:,}")
print(f"Unrecognized packets: {skipped_packets:,}")
