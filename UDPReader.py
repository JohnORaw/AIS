


import socket
import logging
from logging.handlers import TimedRotatingFileHandler

# Configuration
UDP_IP = "0.0.0.0"
UDP_PORT = 20001

# Set up logging (rotate at midnight), keep last months logs
handler = TimedRotatingFileHandler(
    "udp", when="h", interval=1, backupCount=31
)

handler.suffix = "%Y-%m-%d.log"

formatter = logging.Formatter("%(asctime)s - %(message)s")
handler.setFormatter(formatter)

logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(handler)

# UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((UDP_IP, UDP_PORT))

print(f"Listening on {UDP_IP}:{UDP_PORT}...")

while True:
    data, addr = sock.recvfrom(1024)
    message = data.decode(errors="ignore")

    log_entry = f"{addr[0]}:{addr[1]} - {message}"

    print(log_entry)
    logger.info(log_entry)

