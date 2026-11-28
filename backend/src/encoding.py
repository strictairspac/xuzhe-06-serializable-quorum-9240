import json
from hashlib import sha256
from time import time_ns
from uuid import uuid4


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def checksum(value) -> str:
    return sha256(canonical(value).encode()).hexdigest()


def now_ms() -> int:
    return time_ns() // 1_000_000


def new_id() -> str:
    return str(uuid4())
