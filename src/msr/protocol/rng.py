"""Named deterministic RNG streams. Integer outputs only."""

import hashlib

from msr.protocol.errors import ProtocolError


class NamedRng:
    """Counter-mode SHA-256 stream keyed by environment seed and stream name."""

    def __init__(self, seed: int, stream: str) -> None:
        if seed < 0:
            raise ProtocolError("RNG seed must be nonnegative")
        if not stream:
            raise ProtocolError("RNG stream name is required")
        self._seed = seed
        self._stream = stream
        self._counter = 0

    @property
    def counter(self) -> int:
        return self._counter

    def next_u64(self) -> int:
        material = f"{self._seed}:{self._stream}:{self._counter}".encode()
        self._counter += 1
        return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")
