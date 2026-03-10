# Custom Logger Using Loguru as detailed in https://medium.com/1mgofficial/
# how-to-override-uvicorn-logger-in-fastapi-using-loguru-124133cdcd4e
import json
import logging
import sys
from contextvars import ContextVar
from pathlib import Path

from loguru import logger

# Context variable holding the current request ID.
# Set per-request by RequestIDMiddleware; defaults to "app" outside of requests.
request_id_ctx: ContextVar[str] = ContextVar("request_id_ctx", default="app")


def _request_id_patcher(record: dict) -> None:
    """Loguru patcher that injects the current request_id from contextvars into every log record."""
    record["extra"]["request_id"] = request_id_ctx.get()


class InterceptHandler(logging.Handler):
    loglevel_mapping = {50: "CRITICAL", 40: "ERROR", 30: "WARNING", 20: "INFO", 10: "DEBUG", 0: "NOTSET"}

    def emit(self, record):
        try:
            level = logger.level(record.levelname).name
        except AttributeError:
            level = self.loglevel_mapping[record.levelno]

        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        log = logger.bind()
        log.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


class CustomizeLogger:
    @classmethod
    def make_logger(cls, config_path: Path):
        config = cls.load_logging_config(config_path)
        logging_config = config.get("logger")

        logger = cls.customize_logging(
            logging_config.get("path"),
            level=logging_config.get("level"),
            retention=logging_config.get("retention"),
            rotation=logging_config.get("rotation"),
            format=logging_config.get("format"),
        )
        return logger

    @classmethod
    def customize_logging(cls, filepath: Path, level: str, rotation: str, retention: str, format: str):
        logger.remove()
        logger.configure(patcher=_request_id_patcher)
        logger.add(sys.stdout, enqueue=True, backtrace=True, level=level.upper(), format=format)

        # Intercept all stdlib loggers that should be routed through loguru.
        # Setting propagate=False prevents duplicate output (stdlib handler + loguru).
        intercept_handler = InterceptHandler()
        logging.basicConfig(handlers=[intercept_handler], level=0)

        for _log in [
            "uvicorn",
            "uvicorn.access",
            "uvicorn.error",
            "fastapi",
            "sqlalchemy",
            "sqlalchemy.engine",
            "sqlalchemy.engine.Engine",
        ]:
            _logger = logging.getLogger(_log)
            _logger.handlers = [intercept_handler]
            _logger.propagate = False

        return logger.bind(request_id=None, method=None)

    @classmethod
    def load_logging_config(cls, config_path):
        config = None
        with open(config_path) as config_file:
            config = json.load(config_file)
        return config
