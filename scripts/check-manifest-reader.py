#!/usr/bin/env python3
"""Compare the Tree-sitter manifest reader with `swift package dump-package` on a subject's history.

    scripts/check-manifest-reader.py <subject repo> <results dir>

Every distinct manifest among the run's head revisions is read both ways (macOS needs the Swift toolchain).
Selection uses the reader, so any difference is an edge the selectors got wrong. Prints one line per
difference and a count.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tsel.graph import load_graph
from tsel.replay import manifests_at

repo, out = sys.argv[1], Path(sys.argv[2])
wt = Path(repo).resolve().parent / f".tsel-manifest-check-{Path(repo).name}"
seen: dict[str, str] = {}
for l in open(out / "selections.jsonl"):
    rev = json.loads(l)["head"]
    seen.setdefault(manifests_at(repo, rev, ["."]).get(".", ""), rev)
subprocess.run(["git", "-C", repo, "worktree", "add", "--force", "--detach", str(wt), next(iter(seen.values()))],
               check=True, capture_output=True)
bad = 0
try:
    for text, rev in seen.items():
        subprocess.run(["git", "-C", str(wt), "checkout", "--force", "--detach", rev], check=True, capture_output=True)
        a = load_graph(repo, ["."], manifest_text={".": text}, rev=rev)
        b = load_graph(str(wt), ["."])
        if b.approximate:
            print(rev[:8], "dump-package failed, not compared")
            bad += 1
            continue
        da, db = a.describe(), b.describe()
        for t in sorted(set(da) | set(db)):
            if da.get(t) != db.get(t):
                bad += 1
                print(rev[:8], t, "reader:", da.get(t), "dump-package:", db.get(t))
finally:
    subprocess.run(["git", "-C", repo, "worktree", "remove", "--force", str(wt)], capture_output=True)
print(f"{Path(repo).name}: {len(seen)} distinct manifests, {bad} differences")
