from typing import TypeVar

from loguru import logger as loguru_logger
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)
LoggerType = type[loguru_logger]
