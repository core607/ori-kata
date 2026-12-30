"""Isolated sample command. All data, including the upstream, is synthetic."""
import os
from pathlib import Path
import sys


def sync(reference, upstream):
    stage = "configure"
    try:
        label = os.environ["LABEL"]
        stage = "fetch"
        if upstream == "offline":
            raise TimeoutError("private fixture detail")
        stage = "decode"
        value = int(upstream)
    except (KeyError, TimeoutError, ValueError) as error:
        print("sync", reference, stage, type(error).__name__, file=sys.stderr)
        action = {"configure": "check-settings", "fetch": "retry-later", "decode": "check-input"}[stage]
        print("sync", reference, "not-saved", action)
        return 1
    counter = Path("count")
    total = int(counter.read_text()) if counter.exists() else 0
    counter.write_text(str(total + value))
    print("sync", reference, label, total + value)
    return 0


if __name__ == "__main__":
    sys.exit(sync(*sys.argv[1:]))
