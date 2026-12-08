
import socket
import logging
import os
from logging.handlers import TimedRotatingFileHandler

# Configuration
UDP_IP = "0.0.0.0"
UDP_PORT = 20001
BUFFER_SIZE = 8192

# Create log directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "RAWAIS")
os.makedirs(LOG_DIR, exist_ok=True)

# Configure file logging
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

# Configure console logging
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)

# Configure logger
logger = logging.getLogger("AISLogger")
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(console_handler)

# Create UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((UDP_IP, UDP_PORT))

print(f"AIS UDP logger listening on {UDP_IP}:{UDP_PORT}")

try:
    while True:
        data, address = sock.recvfrom(BUFFER_SIZE)

        # Decode received data
        message = data.decode("ascii", errors="replace")

        # Process individual NMEA sentences
        for line in message.splitlines():

            line = line.strip()

            if not line:
                continue

            # Log AIS messages
            if line.startswith(("!AIVDM", "!AIVDO")):

                logger.info(
                    "UDP %s:%s %s",
                    address[0],
                    address[1],
                    line
                )

except KeyboardInterrupt:
    print("\nStopping AIS logger...")

finally:
    sock.close()
    logging.shutdown()
    print("AIS logger stopped.")
