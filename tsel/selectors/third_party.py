"""Two open-source Swift test selectors, run as black boxes on the same changes as the others.

- xcode-selective-testing: XcodeSelectiveTesting (github.com/mikeger/XcodeSelectiveTesting, MIT), version
  0.16.1. Target level: it walks the package's dependency graph from the targets that own the changed
  files. It is given exactly the changed files every other selector sees (`--changed-files`).
- swift-test-impact: SwiftTestSelection (github.com/twodayslate/SwiftTestSelection, PolyForm Noncommercial),
  commit 153439c of 2026-12-05. Test level: it builds base and head and follows a function dependency graph
  read from the compiler's SIL. The commit of 2026-11-20 could not read Swift 6.4.2's build description, so
  the newest commit is used. Its selected tests are reported here as their test targets.

Both need a checkout of the head revision. Binaries come from ~/.cache/tsel/bin or $TSEL_XST and $TSEL_STI.
If a tool fails, everything is selected and the rule says why, as for the other selectors.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

from ..changes import ChangeSet
from ..graph import Graph
from .base import Selection, Selector


# it builds base and head in full, about 15 to 20 minutes per change on swift-argument-parser
TIMEOUT = int(os.environ.get("TSEL_STI_TIMEOUT", "1800"))


def _tool(env: str, name: str) -> str | None:
    if os.environ.get(env):
        return os.environ[env]
    local = Path.home() / ".cache" / "tsel" / "bin" / name
    return str(local) if local.exists() else shutil.which(name)


def _last(text: str) -> str:
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return lines[-1][:200] if lines else ""


class _HeadCheckout(Selector):
    cache = "third-party"

    def checkout(self, repo: str, rev: str) -> Path:
        root = Path(os.environ.get("TSEL_CACHE", Path.home() / ".cache" / "tsel"))
        wt = root / self.cache / hashlib.sha1(os.path.realpath(repo).encode()).hexdigest()[:16]
        if not wt.exists():
            wt.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "-C", repo, "worktree", "add", "--force", "--detach", str(wt), rev],
                           check=True, capture_output=True)
        else:
            subprocess.run(["git", "-C", str(wt), "checkout", "--force", "--detach", rev], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(wt), "clean", "-fdq"], check=True, capture_output=True)
        return wt

    @staticmethod
    def by_name(graph: Graph, names: set[str]) -> set[str]:
        return {t for t in graph.test_targets() if graph.targets[t].name in names}


class XcodeSelectiveTesting(_HeadCheckout):
    name = "xcode-selective-testing"
    cache = "xcode-selective-testing"

    def _select(self, changes: ChangeSet, graph: Graph) -> Selection:
        tool = _tool("TSEL_XST", "xcode-selective-test")
        if tool is None:
            return Selection(self.name, graph.test_targets(), all_tests=True, rules=["no-tool"])
        files = sorted({p for f in changes.files for p in (f.path, f.old_path) if p})
        if not files:
            return Selection(self.name, set(), rules=["no-changes"])
        wt = self.checkout(changes.repo, changes.head)
        cmd = [tool, "."] + [x for f in files for x in ("--changed-files", f)] + ["--json"]
        r = subprocess.run(cmd, cwd=wt, capture_output=True, text=True)
        if r.returncode != 0:
            return Selection(self.name, graph.test_targets(), all_tests=True, rules=[f"tool-failed:{_last(r.stderr)}"])
        start = r.stdout.find("[")
        try:
            rows = json.loads(r.stdout[start:]) if start >= 0 else []
        except json.JSONDecodeError:
            return Selection(self.name, graph.test_targets(), all_tests=True, rules=["tool-output-unreadable"])
        names = {x["name"] for x in rows if x.get("testTarget")}
        return Selection(self.name, self.by_name(graph, names), rules=[f"tool-targets:{len(rows)}"])


class SwiftTestImpact(_HeadCheckout):
    name = "swift-test-impact"
    cache = "swift-test-impact"

    def _select(self, changes: ChangeSet, graph: Graph) -> Selection:
        tool = _tool("TSEL_STI", "swift-test-impact")
        if tool is None:
            return Selection(self.name, graph.test_targets(), all_tests=True, rules=["no-tool"])
        wt = self.checkout(changes.repo, changes.head)
        try:
            r = subprocess.run([tool, "select", "--base", changes.base, "--head", changes.head, "--package-path", ".",
                                "--format", "json"], cwd=wt, capture_output=True, text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return Selection(self.name, graph.test_targets(), all_tests=True, rules=[f"tool-timeout:{TIMEOUT}s"])
        if r.returncode != 0:
            return Selection(self.name, graph.test_targets(), all_tests=True, rules=[f"tool-failed:{_last(r.stderr)}"])
        try:
            out = json.loads(r.stdout)
        except json.JSONDecodeError:
            return Selection(self.name, graph.test_targets(), all_tests=True, rules=["tool-output-unreadable"])
        if out.get("fullRunReasons"):
            return Selection(self.name, graph.test_targets(), all_tests=True,
                             rules=[f"tool-full-run:{str(x)[:120]}" for x in out["fullRunReasons"]])
        names = {t.split(".", 1)[0] for t in out.get("selectedTests", [])}
        return Selection(self.name, self.by_name(graph, names),
                         rules=[f"tool-tests:{len(out.get('selectedTests', []))}/{out.get('totalTests')}"])
