import functools
import hashlib
from collections.abc import Callable
from typing import Any

from cachetools import TTLCache
from fastapi import Request
from pydantic import BaseModel


def _build_cache_key(func: Callable, args: tuple, kwargs: dict) -> str:
    parts = [f"{func.__module__}:{func.__name__}"]
    for arg in args:
        if isinstance(arg, Request):
            continue
        parts.append(arg.model_dump_json() if isinstance(arg, BaseModel) else str(arg))
    for k, v in sorted(kwargs.items()):
        if isinstance(v, Request):
            continue
        parts.append(f"{k}={v.model_dump_json() if isinstance(v, BaseModel) else v}")
    return hashlib.md5(":".join(parts).encode()).hexdigest()


def cache(expire: int = 60) -> Callable:
    def decorator(func: Callable) -> Callable:
        _store: TTLCache = TTLCache(maxsize=128, ttl=expire)

        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            key = _build_cache_key(func, args, kwargs)
            if key in _store:
                return _store[key]
            result = await func(*args, **kwargs)
            _store[key] = result
            return result

        return wrapper

    return decorator
