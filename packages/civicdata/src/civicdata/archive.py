"""Safe local raw-document storage used by Phase 2 ingestion."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path


@dataclass(frozen=True)
class ArchivedFile:
    sha256: str
    storage_key: str
    size_bytes: int


class FilesystemRawStore:
    """Content-addressed filesystem storage that never overwrites archived bytes."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def archive(self, content: bytes) -> ArchivedFile:
        digest = sha256(content).hexdigest()
        key = f"sha256/{digest[:2]}/{digest}"
        destination = (self.root / key).resolve()
        if self.root not in destination.parents:
            raise ValueError("Storage key escaped archive root")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            destination.write_bytes(content)
        return ArchivedFile(sha256=digest, storage_key=key, size_bytes=len(content))

    def read(self, storage_key: str) -> bytes:
        candidate = (self.root / storage_key).resolve()
        if self.root not in candidate.parents:
            raise ValueError("Storage key escaped archive root")
        return candidate.read_bytes()
