"""
bot/logging_config.py
─────────────────────
Sets up dual-sink logging: rotating file + coloured console.
Import and call `get_logger(name)` anywhere in the project.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR  = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_CONSOLE_FMT = "%(asctime)s  %(levelname)-8s  %(message)s"
_FILE_FMT    = "%(asctime)s  %(levelname)-8s  [%(name)s]  %(message)s"
_DATE_FMT    = "%Y-%m-%dT%H:%M:%S"


def _setup_root_logger() -> None:
    """Configure root logger once; subsequent calls are no-ops."""
    root = logging.getLogger()
    if root.handlers:
        return  # already initialised

    root.setLevel(logging.DEBUG)

    os.makedirs(LOG_DIR, exist_ok=True)

    # ── File handler (DEBUG+, rotating 5 MB × 3 files) ──────────────────────
    fh = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(_FILE_FMT, datefmt=_DATE_FMT))

    # ── Console handler (INFO+) ──────────────────────────────────────────────
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter(_CONSOLE_FMT, datefmt=_DATE_FMT))

    root.addHandler(fh)
    root.addHandler(ch)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger, initialising root handlers if needed."""
    _setup_root_logger()
    return logging.getLogger(name)
