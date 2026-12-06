#!/usr/bin/env python3
"""Replay failures from public CI history on this machine and score every selector on them.

    scripts/ci-failures.py <subject repo> <candidates.jsonl> <out dir> [selector ...]

A candidate is a pull-request commit whose CI test step failed and whose branch later passed (collected
from the GitHub Actions API, see docs/method.md). For each one:
1. fetch the failing commit and take its merge base with the subject's main line as the base, as a pull
   request's checks see it,
2. run the oracle at the base and at the failing commit (failures are rerun, flaky ones are labelled),
3. keep the test targets that fail at the failing commit and pass at the base: those are the change's real
   failures. A candidate whose failure does not reproduce here (often a Linux-only or infrastructure
   failure) is kept with `reproduced: false` and not scored,
4. run every selector on base..failing commit.
Writes ci-selections.jsonl and ci-oracle.jsonl, and resumes if rerun.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tsel.changes import read_changes
from tsel.graph import load_graph
from tsel.oracle import run_oracle, usable
from tsel.replay import manifests_at
from tsel.selectors import SELECTORS
from tsel.selectors.hash_cache import _has_bazel

repo, cands, out = str(Path(sys.argv[1]).resolve()), Path(sys.argv[2]), Path(sys.argv[3]).resolve()
out.mkdir(parents=True, exist_ok=True)
subjects = {s["name"]: s for s in json.load(open(Path(__file__).resolve().parents[1] / "subjects" / "subjects.json"))["subjects"]}
end = subjects[Path(repo).name]["end_commit"]
# a pull request against another branch (Vapor 5 on main, when the subject is Vapor 4) would get an ancient
# merge base, so only bases on the subject's own recent main line count
main_line = set(subprocess.run(["git", "-C", repo, "rev-list", "--first-parent", "--max-count=600", end],
                          capture_output=True, text=True).stdout.split())
done = set()
if (out / "ci-selections.jsonl").exists():
    done = {json.loads(l)["fail_sha"] for l in open(out / "ci-selections.jsonl")}


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)


def failing(o: dict) -> set[str]:
    return {t for t, e in o["targets"].items() if e["code"] != 0 and not e.get("flaky")}


wt = str(out / "oracle-worktree")
for line in open(cands):
    c = json.loads(line)
    sha = c["fail_sha"]
    if sha in done:
        continue
    row = {**c, "reproduced": False}
    if git("cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        git("fetch", "-q", "origin", sha)
    base = git("merge-base", sha, end).stdout.strip()
    if git("cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        row["skipped"] = "commit not fetchable"
    elif base not in main_line:
        row["skipped"] = "branch is not based on the studied main line"
    else:
        row["base"] = base
        at_base = run_oracle(repo, base, str(out / "ci-oracle.jsonl"), worktree=wt)
        at_fail = run_oracle(repo, sha, str(out / "ci-oracle.jsonl"), worktree=wt)
        if not usable(at_base) or not usable(at_fail):
            row["skipped"] = "did not build here"
        else:
            new = sorted(failing(at_fail) - failing(at_base))
            row["failing_targets"] = new
            row["reproduced"] = bool(new)
            changes = read_changes(repo, base, sha)
            graph = load_graph(repo, ["."], manifest_text=manifests_at(repo, sha, ["."]), rev=sha)
            names = sys.argv[4:] or ["run-all", "package-graph", "tree-sitter", "compiler-index", "interface-only"] + (
                ["hash-cache"] if _has_bazel(repo, sha) else [])
            row["files"] = [f.path for f in changes.files]
            row["selections"] = {n: SELECTORS[n]().select(changes, graph).to_json() for n in names}
    with open(out / "ci-selections.jsonl", "a") as fh:
        fh.write(json.dumps(row) + "\n")
    print(sha[:8], "reproduced" if row["reproduced"] else row.get("skipped", "not reproduced"), row.get("failing_targets", ""), flush=True)
