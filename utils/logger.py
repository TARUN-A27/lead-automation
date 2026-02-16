import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

LOG_FILE = os.path.join(LOG_DIR, "lead_scoring.log")

logger = logging.getLogger("lead_scoring")
logger.setLevel(logging.INFO)
logger.propagate = False  # prevent double logging via root logger

# Prevent duplicate handlers on Flask reload
if not logger.handlers:
    # 🔹 File handler (UTF-8 + rotation)
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,   # 5 MB
        backupCount=3,
        encoding="utf-8"
    )

    # 🔹 Console handler
    stream_handler = logging.StreamHandler()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    file_handler.setFormatter(formatter)
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
