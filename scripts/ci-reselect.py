#!/usr/bin/env python3
"""Add selectors to a finished CI-failure replay, for the reproduced failures only, keeping every test result.

    scripts/ci-reselect.py <subject repo> <ci dir> <selector> [<selector> ...]

The old file is kept as ci-selections.jsonl.bak.
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tsel.changes import read_changes
from tsel.graph import load_graph
from tsel.replay import manifests_at
from tsel.selectors import SELECTORS

repo, d, names = str(Path(sys.argv[1]).resolve()), Path(sys.argv[2]), sys.argv[3:]
path = d / "ci-selections.jsonl"
shutil.copy(path, path.with_suffix(".jsonl.bak"))
rows = [json.loads(l) for l in open(path)]
insts = {n: SELECTORS[n]() for n in names}
for row in rows:
    if not row.get("reproduced"):
        continue
    changes = read_changes(repo, row["base"], row["fail_sha"])
    graph = load_graph(repo, ["."], manifest_text=manifests_at(repo, row["fail_sha"], ["."]), rev=row["fail_sha"])
    for n, s in insts.items():
        row["selections"][n] = s.select(changes, graph).to_json()
    print(row["fail_sha"][:8], {n: sorted(row["selections"][n]["tests"]) == sorted(row["failing_targets"]) for n in names}, flush=True)
path.write_text("".join(json.dumps(r) + "\n" for r in rows))
