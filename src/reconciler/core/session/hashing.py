from __future__ import annotations

import hashlib
from pathlib import Path

from reconciler.core.domain.value_objects import FileHash

_CHUNK = 1024 * 1024  # 1 MB chunks for streaming


def compute_file_hash(path: Path) -> FileHash:
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(_CHUNK):
            h.update(chunk)
    return FileHash(h.hexdigest())
