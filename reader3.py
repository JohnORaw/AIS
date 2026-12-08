import socket
import logging
import os
import csv
import json
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
from pyais import decode

# --------------------------------------------------
# Configuration
# --------------------------------------------------

UDP_IP = "0.0.0.0"
UDP_PORT = 20001
BUFFER_SIZE = 8192

# --------------------------------------------------
# Create log directory
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")

os.makedirs(LOG_DIR, exist_ok=True)

# --------------------------------------------------
# Raw AIS logging with midnight rotation
# --------------------------------------------------

log_file = os.path.join(LOG_DIR, "ais.log")

file_handler = TimedRotatingFileHandler(
    log_file,
    when="midnight",
    interval=1,
    backupCount=30,
    encoding="utf-8",
    utc=False
)

file_handler.suffix = "%Y-%m-%d"

formatter = logging.Formatter(
    "%(asctime)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

file_handler.setFormatter(formatter)

console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)

logger = logging.getLogger("AISLogger")
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(console_handler)

# --------------------------------------------------
# CSV output
# --------------------------------------------------

CSV_FIELDS = [
    "received",
    "source_ip",
    "source_port",
    "message_type",
    "mmsi",
    "shipname",
    "callsign",
    "latitude",
    "longitude",
    "sog",
    "cog",
    "heading",
    "navigation_status",
    "decoded_data"
]


def save_csv(source_ip, source_port, message):
    """Save decoded AIS message to daily CSV file."""

    now = datetime.now()

    filename = os.path.join(
        LOG_DIR,
        f"ais_decoded_{now.strftime('%Y-%m-%d')}.csv"
    )

    # Convert decoded AIS message to dictionary
    decoded = message.asdict()

    row = {
        "received": now.strftime("%Y-%m-%d %H:%M:%S"),
        "source_ip": source_ip,
        "source_port": source_port,
        "message_type": decoded.get("msg_type", ""),
        "mmsi": decoded.get("mmsi", ""),
        "shipname": decoded.get("shipname", ""),
        "callsign": decoded.get("callsign", ""),
        "latitude": decoded.get("lat", decoded.get("latitude", "")),
        "longitude": decoded.get("lon", decoded.get("longitude", "")),
        "sog": decoded.get("speed", decoded.get("sog", "")),
        "cog": decoded.get("course", decoded.get("cog", "")),
        "heading": decoded.get("heading", ""),
        "navigation_status": decoded.get("status", decoded.get("navigation_status", "")),
        "decoded_data": json.dumps(decoded)
    }

    file_exists = os.path.exists(filename)

 with open(filename, "a", newline="", encoding="utf-8") as csvfile:

        writer = csv.DictWriter(
            csvfile,
            fieldnames=CSV_FIELDS
        )

        if not file_exists or os.path.getsize(filename) == 0:
            writer.writeheader()

        writer.writerow(row)


# --------------------------------------------------
# Multipart AIS message handling
# --------------------------------------------------

# Store incomplete multipart messages
fragments = {}


def process_ais(line, address):

    try:
        parts = line.split(",")

        if len(parts) < 7:
            return

        total = int(parts[1])
        number = int(parts[2])
        sequence = parts[3]
        channel = parts[4]

        # Single-part AIS message
        if total == 1:
            message = decode(line)

        else:
            # Identify multipart message
            key = (
                address[0],
                address[1],
                parts[0],
                sequence,
                channel
            )
 if key not in fragments:
                fragments[key] = {}

            fragments[key][number] = line

            # Wait until all fragments arrive
            if len(fragments[key]) < total:
                return

            # Reassemble in the correct order
            sentences = [
                fragments[key][i]
                for i in range(1, total + 1)
            ]

            del fragments[key]

            message = decode(*sentences)

        # Save decoded message
        save_csv(address[0], address[1], message)

        # Display decoded information
        decoded = message.asdict()

        print(
            "DECODED:",
            "MMSI =", decoded.get("mmsi", ""),
            "Type =", decoded.get("msg_type", ""),
            "Position =",
            decoded.get("lat", decoded.get("latitude", "")),
            decoded.get("lon", decoded.get("longitude", "")),
            "SOG =", decoded.get("speed", decoded.get("sog", "")),
            "COG =", decoded.get("course", decoded.get("cog", ""))
        )

    except Exception as error:
        logger.error("AIS decode error: %s | %s", error, line)


# --------------------------------------------------
# UDP socket
# --------------------------------------------------

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((UDP_IP, UDP_PORT))

print(f"AIS UDP logger listening on {UDP_IP}:{UDP_PORT}")
print(f"Log directory: {LOG_DIR}")

# --------------------------------------------------
# Main receive loop
# --------------------------------------------------

try:

    while True:

        data, address = sock.recvfrom(BUFFER_SIZE)

        # Decode UDP packet as ASCII
        message = data.decode("ascii", errors="replace")

        # Process individual NMEA sentences
        for line in message.splitlines():

            line = line.strip()

            if not line:
                continue

            if line.startswith(("!AIVDM", "!AIVDO")):

                # Save original AIS sentence
                logger.info(
                    "UDP %s:%s %s",
                    address[0],
                    address[1],
                    line
                )

                # Decode AIS sentence
                process_ais(line, address)


except KeyboardInterrupt:

    print("\nStopping AIS logger...")

finally:

    sock.close()
    logging.shutdown()

    print("AIS logger stopped.")


