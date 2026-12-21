import logging
import os
from logging.handlers import RotatingFileHandler
from time import perf_counter

from backend.core.config import ROOT

logger = logging.getLogger("botti")


def setup_logging():
    if logger.handlers:
        return
    directory = ROOT / os.getenv("BOTTI_LOG_DIR", "logs")
    directory.mkdir(parents=True, exist_ok=True)
    file = RotatingFileHandler(directory / "app.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for handler in (logging.StreamHandler(), file):
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        logger.addHandler(handler)


async def log_requests(request, call_next):
    start = perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = getattr(request.scope.get("route"), "path", "-")
        level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
        logger.log(level, "%s %s %d %.1f ms", request.method, route, status, (perf_counter() - start) * 1000)
