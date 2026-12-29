"""Print a canonical digest for cross-process stability checks."""

import json
import sys
from pathlib import Path

from msr.protocol.canonical import digest


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m msr.protocol.digest_cli PATH", file=sys.stderr)
        return 2
    payload = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    print(digest(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
