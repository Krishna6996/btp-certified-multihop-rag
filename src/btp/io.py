"""JSONL in, JSONL out. Every experiment writes per-question rows; aggregate
metrics are ALWAYS derived from these files, never printed inline."""
import json
import os
from dataclasses import is_dataclass, asdict
from typing import Any, Iterable, List


def _enc(obj):
    if is_dataclass(obj):
        return asdict(obj)
    raise TypeError(f"not serializable: {type(obj)}")


def write_jsonl(path: str, rows: Iterable[Any]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=_enc) + "\n")


def append_jsonl(path: str, row: Any) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(row, default=_enc) + "\n")


def read_jsonl(path: str) -> List[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]
