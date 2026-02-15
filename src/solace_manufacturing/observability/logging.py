from __future__ import annotations

import logging
import sys


def setup_logging(log_level: str = "INFO", json_format: bool = False) -> None:
    """Configure application logging.

    Uses structlog for JSON output if available, falls back to stdlib.
    """
    level = getattr(logging, log_level.upper(), logging.INFO)

    if json_format:
        try:
            import structlog

            structlog.configure(
                processors=[
                    structlog.contextvars.merge_contextvars,
                    structlog.processors.add_log_level,
                    structlog.processors.TimeStamper(fmt="iso"),
                    structlog.processors.JSONRenderer(),
                ],
                wrapper_class=structlog.make_filtering_bound_logger(level),
                logger_factory=structlog.PrintLoggerFactory(),
            )
            return
        except ImportError:
            pass

    # Fallback to stdlib
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-5.5s [%(name)s] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
        stream=sys.stderr,
        force=True,
    )
