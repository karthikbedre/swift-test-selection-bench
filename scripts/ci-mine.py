#!/usr/bin/env python3
"""Collect CI failures to replay: fail-then-pass at the level of a CI test job: on one pull-request branch, a test job fails at one commit
and the same job (same name) passes at a later commit. Whole runs are no good as the unit, because some
projects' runs almost never pass (swift-nio's nightly-toolchain and benchmark jobs fail routinely).
Jobs for benchmarks, formatting, documentation, WebAssembly and nightly toolchains are left out.

    scripts/ci-mine.py <owner/repo> <subject repo> <end commit> <out.jsonl>

Reads the GitHub Actions API through the `gh` command line tool. The studied period runs from the date of the
101st first-parent commit before the end commit to the end commit's date. One JSON line per failing commit."""
import json, re, subprocess, sys, time, datetime as dt
from pathlib import Path
SKIP = re.compile(r"benchmark|soundness|format|lint|docs?\b|documentation|wasm|webassembly|nightly|api breakage|license|cxx interop|android|static sdk|musl|embedded", re.I)
TEST = re.compile(r"test", re.I)

def api(path):
    for attempt in range(6):
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
        if r.returncode == 0:
            return json.loads(r.stdout)
        if "rate limit" in r.stderr.lower():
            time.sleep(120)
        else:
            time.sleep(3 * (attempt + 1))
    return {}

slug, repo, end, out_path = sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4]
name = repo.name
revs = subprocess.run(["git", "-C", str(repo), "rev-list", "--first-parent", "--max-count=101", end], capture_output=True, text=True).stdout.split()
date = lambda r: subprocess.run(["git", "-C", str(repo), "show", "-s", "--format=%cI", r], capture_output=True, text=True).stdout.strip()[:10]
start, stop = date(revs[-1]), date(revs[0])
runs, day = [], dt.date.fromisoformat(start)
while day <= dt.date.fromisoformat(stop):
    nxt = min(day + dt.timedelta(days=6), dt.date.fromisoformat(stop)); page = 1
    while True:
        d = api(f"repos/{slug}/actions/runs?event=pull_request&created={day}..{nxt}&per_page=100&page={page}")
        w = d.get("workflow_runs", []); runs += w
        if len(w) < 100 or page >= 10: break
        page += 1
    day = nxt + dt.timedelta(days=1)
runs = sorted({r["id"]: r for r in runs}.values(), key=lambda r: r["created_at"])
jobs_by = {}   # (head repo, branch, job name) -> [(time, sha, conclusion, run id, failed step)]
for r in runs:
    if r["conclusion"] not in ("success", "failure"):
        continue
    for j in api(f"repos/{slug}/actions/runs/{r['id']}/jobs?per_page=100").get("jobs", []):
        n = j["name"]
        steps = " ".join(s["name"] for s in j.get("steps", []))
        if not (TEST.search(n) or TEST.search(steps)) or SKIP.search(n) or j["conclusion"] not in ("success", "failure"):
            continue
        step = next((s["name"] for s in j.get("steps", []) if s["conclusion"] == "failure"), "")
        key = ((r.get("head_repository") or {}).get("full_name"), r["head_branch"], n)
        jobs_by.setdefault(key, []).append((r["created_at"], r["head_sha"], j["conclusion"], r["id"], step))
out, seen = open(out_path, "w"), {}
for (hr, br, jn), seq in jobs_by.items():
    seq.sort()
    for i, (t, sha, concl, rid, step) in enumerate(seq):
        if concl != "failure":
            continue
        later = next((x for x in seq[i + 1:] if x[2] == "success" and x[1] != sha), None)
        if later is None:
            continue
        rec = seen.setdefault(sha, {"subject": name, "branch": f"{hr}:{br}", "fail_sha": sha, "fail_run": rid,
                                    "pass_sha": later[1], "created": t, "failed_jobs": []})
        rec["failed_jobs"].append([jn, step])
for rec in seen.values():
    out.write(json.dumps(rec) + "\n")
mac = sum(any("macos" in j.lower() or "xcode" in j.lower() for j, _ in r["failed_jobs"]) for r in seen.values())
print(f"{name}: {start}..{stop}, {len(runs)} PR runs, {len(seen)} failing commits with a test job that later passed ({mac} with a macOS job)", flush=True)
