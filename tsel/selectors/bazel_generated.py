"""Bazel selection for SwiftPM subjects that have no Bazel build: the files are generated per revision.

hash-cache-generated: at base, then at head, check out the revision, write the Bazel files (tsel/bazelgen.py)
and hash every target with bazel-diff. Test targets whose hash differs are selected. Generation, hashing at
both revisions and the comparison all count as deciding overhead.

bazel-rdeps: the file-to-target baseline. At head, the test targets in
`rdeps(//..., set(<changed files>))`. Changed files that are deleted, or that no target uses, are dropped
from the set and counted in the rules.

If the files cannot be generated or the tool fails at either revision, everything is selected and the rule
says why.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from ..bazelgen import generate
from ..changes import ChangeSet
from ..graph import Graph
from .base import Selection, Selector


class GeneratedError(Exception):
    pass


def find_bazel_diff() -> str | None:
    env = os.environ.get("TSEL_BAZEL_DIFF")
    if env:
        return env
    local = Path.home() / ".cache" / "tsel" / "bin" / "bazel-diff"
    return str(local) if local.exists() else shutil.which("bazel-diff")


def _last_line(text: str) -> str:
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return lines[-1][:200] if lines else ""


class Generated(Selector):
    """One kept worktree per repository, moved to each revision in turn."""

    def __init__(self, cache_dir: str | None = None, bazel: str | None = None):
        self.cache_dir = Path(cache_dir or os.environ.get("TSEL_CACHE", Path.home() / ".cache" / "tsel"))
        self.bazel = bazel or os.environ.get("TSEL_BAZEL") or shutil.which("bazelisk") or "bazel"

    def checkout(self, repo: str, rev: str) -> Path:
        wt = self.cache_dir / "bazel-generated" / hashlib.sha1(os.path.realpath(repo).encode()).hexdigest()[:16]
        if not wt.exists():
            wt.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "-C", repo, "worktree", "add", "--force", "--detach", str(wt), rev],
                           check=True, capture_output=True)
        else:
            subprocess.run(["git", "-C", str(wt), "checkout", "--force", "--detach", rev], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(wt), "clean", "-fdq", "-e", "bazel-*"], check=True, capture_output=True)
        try:
            generate(wt)
        except Exception as e:          # whatever the generator cannot read, the selector treats as "run everything"
            raise GeneratedError(f"generate:{_last_line(str(e))}") from e
        return wt

    def to_tests(self, labels: list[str], graph: Graph) -> set[str]:
        names = {graph.targets[t].name: t for t in graph.test_targets()}
        return {names[n] for n in (l.rsplit(":", 1)[-1] for l in labels) if n in names}

    def everything(self, graph: Graph, why: str) -> Selection:
        return Selection(self.name, graph.test_targets(), all_tests=True, rules=[why])


class HashCacheGenerated(Generated):
    name = "hash-cache-generated"

    def _hashes(self, tool: str, wt: Path, out: str) -> None:
        r = subprocess.run([tool, "generate-hashes", "-w", str(wt), "-b", self.bazel, out], capture_output=True, text=True)
        if r.returncode != 0:
            raise GeneratedError(f"bazel-diff:{_last_line(r.stderr)}")

    def _select(self, changes: ChangeSet, graph: Graph) -> Selection:
        tool = find_bazel_diff()
        if tool is None:
            return self.everything(graph, "no-bazel-diff")
        with tempfile.TemporaryDirectory(prefix="tsel-bazel-diff-") as tmp:
            a, b, out = f"{tmp}/base.json", f"{tmp}/head.json", f"{tmp}/impacted.txt"
            try:
                self._hashes(tool, self.checkout(changes.repo, changes.base), a)
                wt = self.checkout(changes.repo, changes.head)
                self._hashes(tool, wt, b)
            except GeneratedError as e:
                return self.everything(graph, f"fallback:{e}")
            r = subprocess.run([tool, "get-impacted-targets", "-w", str(wt), "-b", self.bazel,
                                "--startingHashes", a, "--finalHashes", b, "-o", out], capture_output=True, text=True)
            if r.returncode != 0:
                return self.everything(graph, f"fallback:bazel-diff:{_last_line(r.stderr)}")
            labels = [l.strip() for l in Path(out).read_text().splitlines() if l.startswith("//")]
        return Selection(self.name, self.to_tests(labels, graph), rules=[f"bazel-impacted:{len(labels)}"])


class BazelRdeps(Generated):
    name = "bazel-rdeps"

    def _select(self, changes: ChangeSet, graph: Graph) -> Selection:
        try:
            wt = self.checkout(changes.repo, changes.head)
        except GeneratedError as e:
            return self.everything(graph, f"fallback:{e}")
        paths = sorted({f.path for f in changes.files})
        known_r = subprocess.run([self.bazel, "query", 'kind("source file", deps(//...)) intersect //:*'],
                                 cwd=wt, capture_output=True, text=True)
        if known_r.returncode != 0:
            return self.everything(graph, f"fallback:query:{_last_line(known_r.stderr)}")
        known = set(known_r.stdout.split("\n"))
        labels = [f"//:{p}" for p in paths if f"//:{p}" in known]
        rules = [f"files-not-inputs:{len(paths) - len(labels)}"]
        if not labels:
            return Selection(self.name, set(), rules=rules)
        quoted = " ".join(f'"{l}"' for l in labels)
        r = subprocess.run([self.bazel, "query", f'kind(".*_test", rdeps(//..., set({quoted})))'],
                           cwd=wt, capture_output=True, text=True)
        if r.returncode != 0:
            return self.everything(graph, f"fallback:query:{_last_line(r.stderr)}")
        return Selection(self.name, self.to_tests(r.stdout.split("\n"), graph), rules=rules)
