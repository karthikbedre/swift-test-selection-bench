#!/usr/bin/env python3
"""Remove log tails from oracle files before publishing them.

    scripts/strip-logs.py <file> [<file> ...]

Log tails hold local paths and run to megabytes. The file is rewritten in place, so keep a copy first if
the logs are still needed.
"""
import json
import sys

for path in sys.argv[1:]:
    rows = []
    for line in open(path):
        r = json.loads(line)
        for part in (r.get("build", {}), r.get("targets", {})):
            for e in part.values():
                e.pop("log_tail", None)
        rows.append(json.dumps(r))
    with open(path, "w") as fh:
        fh.write("\n".join(rows) + "\n")
    print(f"{path}: {len(rows)} rows")
