"""
Lightweight logging helpers for COSM_RPG.

Deep-cleanup goal: avoid ad-hoc print spam and make output controllable.
We keep it minimal (stdlib logging only) and default to INFO.
"""

import logging
from typing import Optional


def get_logger(name: str, level: Optional[int] = None) -> logging.Logger:
    logger = logging.getLogger(name)
    if level is not None:
        logger.setLevel(level)

    # Avoid duplicate handlers if imported multiple times
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter("[%(levelname)s] %(name)s: %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    # Don't propagate to root if root is configured elsewhere
    logger.propagate = False
    if logger.level == logging.NOTSET:
        logger.setLevel(logging.INFO)
    return logger


