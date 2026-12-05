"""Write a Bazel build for a SwiftPM package, from `swift package dump-package`.

The Gazelle plugin for Swift works from directories and does not read Package.swift: on swift-argument-parser
it turned the library into a binary (one file mentions @main) and dropped the sources in subfolders. These
rules are the manifest's own, so one generator covers every revision.

- One root BUILD.bazel holds every target, named as in the manifest. Sources, excludes and resources come from
  the manifest, and nothing else is an input. That is deliberate: a snapshot a test opens by source path is
  undeclared in SwiftPM too, and the study asks whether input hashing misses it.
- Plugins have no Bazel counterpart and are left out. Nothing a test target depends on goes through one.
- A dependency on another package becomes a label from rules_swift_package_manager.
- Files other than Swift in a regular target are inputs only when the manifest lists them as resources.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .graph import DEFAULT_DIRS
from .pins import apply_pins

BAZEL_VERSION = "9.3.2"
MODULE = """module(name = "subject")

bazel_dep(name = "rules_swift", version = "4.3.0", repo_name = "build_bazel_rules_swift")
bazel_dep(name = "apple_support", version = "2.12.0", repo_name = "build_bazel_apple_support")
bazel_dep(name = "rules_cc", version = "0.2.14")
"""
EXTERNAL = """
bazel_dep(name = "rules_swift_package_manager", version = "{version}")

swift_deps = use_extension("@rules_swift_package_manager//:extensions.bzl", "swift_deps")
swift_deps.from_package(
    declare_swift_package = False,
    resolved = "//:Package.resolved",
    swift = "//:Package.swift",
)
use_repo(swift_deps, {repos})
"""
RSPM_VERSION = "1.25.0"
BAZELRC = "common --macos_minimum_os={os} --host_macos_minimum_os={os}\nbuild --spawn_strategy=local\n"
ACCESSOR_DIR = ".tsel-bazel"
# SwiftPM generates Bundle.module for a target with resources. Bazel does not, so find them in the runfiles.
ACCESSOR = """import Foundation

private final class BundleFinder {{}}

extension Foundation.Bundle {{
    static let module: Bundle = {{
        let env = ProcessInfo.processInfo.environment
        let start = env["TEST_SRCDIR"].map {{ $0 + "/_main/{dir}" }} ?? Bundle(for: BundleFinder.self).bundlePath
        return Bundle(path: start) ?? Bundle(for: BundleFinder.self)
    }}()
}}
"""
LOADS = ('load("@build_bazel_rules_swift//swift:swift.bzl", "swift_binary", "swift_compiler_plugin", '
         '"swift_interop_hint", "swift_library", "swift_test")\n'
         'load("@rules_cc//cc:cc_library.bzl", "cc_library")\n\n'
         'package(default_visibility = ["//visibility:public"])\n\n')


def q(x) -> str:
    """A Starlark literal: JSON strings and lists are valid Starlark, booleans are not."""
    return {True: "True", False: "False"}[x] if isinstance(x, bool) else json.dumps(x)


def module_name(name: str) -> str:
    return "".join(c if c.isalnum() or c == "_" else "_" for c in name)


def repo_name(identity: str) -> str:
    return "swiftpkg_" + "".join(c if c.isalnum() else "_" for c in identity.lower())


def target_dir(t: dict) -> str:
    sub = t.get("path") or f"{DEFAULT_DIRS.get(t.get('type', 'regular'), 'Sources')}/{t['name']}"
    return sub.strip("/") or "."


def _in(d: str, sub: str) -> str:
    return sub if d == "." else f"{d}/{sub}"


def _globs(root: Path, d: str, entries: list[str]) -> list[str]:
    """Patterns for manifest paths, which may be files or folders."""
    out = []
    for e in entries:
        e = e.strip("/")
        p = _in(d, e)
        out.append(f"{p}/**" if (root / p).is_dir() else p)
    return out


def default_traits(dump: dict) -> set[str]:
    """The traits a build without --traits turns on: the default trait and everything it enables."""
    enables = {x["name"]: x.get("enabledTraits", []) for x in dump.get("traits") or []}
    on: set[str] = set()
    todo = list(enables.get("default", []))
    while todo:
        n = todo.pop()
        if n not in on:
            on.add(n)
            todo += enables.get(n, [])
    return on


def holds(cond: dict | None, traits: set[str]) -> bool:
    """Whether a manifest condition is true on macOS with these traits."""
    cond = cond or {}
    if cond.get("platformNames") and "macos" not in cond["platformNames"]:
        return False
    return not cond.get("traits") or bool(traits & set(cond["traits"]))


def _settings(t: dict, traits: set[str]) -> tuple[list[str], list[str]]:
    """(Swift flags, C defines) that hold on macOS."""
    swift, c = [], []
    for s in t.get("settings", []):
        cond = s.get("condition") or {}
        if not holds(cond, traits):
            continue
        if cond.get("config") == "release":
            continue
        for kind, v in s.get("kind", {}).items():
            val = v.get("_0") if isinstance(v, dict) else v
            if s.get("tool") == "swift":
                if kind == "define":
                    swift.append(f"-D{val}")
                elif kind == "enableExperimentalFeature":
                    swift += ["-enable-experimental-feature", val]
                elif kind == "enableUpcomingFeature":
                    swift += ["-enable-upcoming-feature", val]
                elif kind == "strictMemorySafety":
                    swift.append("-strict-memory-safety")
                elif kind == "unsafeFlags":
                    swift += list(val)
                elif kind == "swiftLanguageMode":
                    swift += ["-swift-version", str(val)]
            elif s.get("tool") in ("c", "cxx") and kind == "define":
                c.append(str(val))
    return swift, c


def _language(dump: dict) -> str:
    versions = dump.get("swiftLanguageVersions") or []
    if versions:
        return max(str(v).split(".")[0] for v in versions)
    return "6" if int(dump.get("toolsVersion", {}).get("_version", "5").split(".")[0]) >= 6 else "5"


def rule(kind: str, attrs: dict) -> str:
    body = "".join(f"    {k} = {v},\n" for k, v in attrs.items() if v not in (None, "[]"))
    return f"{kind}(\n{body})\n\n"


def build_file(root: Path, dump: dict) -> tuple[str, dict[str, str], list[str], dict[str, str]]:
    """(BUILD text, external product repos by name, notes on what was left out, resource accessors by path)."""
    targets = {t["name"]: t for t in dump.get("targets", [])}
    local_products = {p["name"]: [n for n in p.get("targets", []) if n in targets] for p in dump.get("products", [])}
    identities: dict[str, str] = {}
    for d in dump.get("dependencies", []):
        for entries in d.values():
            for e in entries:
                identities[e["identity"].lower()] = e["identity"].lower()
    repos: dict[str, str] = {}
    notes: list[str] = []
    accessors: dict[str, str] = {}
    lang = _language(dump)
    traits = default_traits(dump)

    def labels(t: dict) -> list[str]:
        out = []
        for d in t.get("dependencies", []):
            for kind in ("byName", "target", "product"):
                if kind not in d:
                    continue
                name = d[kind][0]
                cond = next((x for x in d[kind][1:] if isinstance(x, dict) and ("platformNames" in x or "traits" in x)), None)
                if not holds(cond, traits):
                    continue
                if kind != "product" and name in targets:
                    if targets[name]["type"] != "plugin":
                        out.append(f":{name}")
                elif kind != "target" and name in local_products and (kind == "byName" or not d[kind][1]):
                    out += [f":{n}" for n in local_products[name]]
                else:
                    pkg = (d[kind][1] if kind == "product" else None) or name
                    identity = identities.get(str(pkg).lower())
                    if identity is None:
                        notes.append(f"unresolved dependency {name} of {t['name']}")
                        continue
                    repos[repo_name(identity)] = identity
                    out.append(f"@{repo_name(identity)}//:{name}")
        return sorted(set(out))

    def testonly(name: str, seen: frozenset = frozenset()) -> bool:
        """A library that imports XCTest or Testing, or depends on one, can only be used by tests."""
        t = targets[name]
        d = root / target_dir(t)
        if any(("import XCTest" in s or "import Testing" in s)
               for s in (f.read_text(errors="ignore") for f in d.rglob("*.swift"))):
            return True
        return any(testonly(x[1:], seen | {name}) for x in labels(t)
                   if x.startswith(":") and x[1:] in targets and x[1:] not in seen)

    text = LOADS
    for name, t in sorted(targets.items()):
        kind, d = t.get("type", "regular"), target_dir(t)
        if kind in ("plugin", "binary", "system"):
            notes.append(f"{kind} target {name} left out")
            continue
        exclude = _globs(root, d, t.get("exclude", []))
        src_roots = [s.strip("/") for s in t.get("sources") or []]
        pats = [p if p.endswith(".swift") else f"{p}/**/*.swift" for p in (_in(d, s) for s in src_roots)] or [_in(d, "**/*.swift")]
        # a nested target's sources belong to it alone
        inner = [f"{target_dir(o)}/**" for n, o in targets.items() if n != name and target_dir(o) != d
                 and (d == "." or target_dir(o).startswith(d + "/"))]
        skip = exclude + inner
        has_c = (root / d).is_dir() and any(f.suffix in (".c", ".cc", ".cpp", ".S", ".m") or f.name.endswith(".h")
                                            for f in (root / d).rglob("*")) and not any((root / d).rglob("*.swift"))
        swift_flags, c_defs = _settings(t, traits)
        deps = labels(t)
        if has_c:
            inc = t.get("publicHeadersPath") or "include"
            text += rule("swift_interop_hint", {"name": q(f"{name}_hint"), "module_name": q(module_name(name))})
            text += rule("cc_library", {
                "name": q(name), "srcs": f"glob({q([_in(d, '**/*' + e) for e in ('.c', '.S', '.cc', '.cpp', '.h')])}, "
                                         f"exclude = {q(skip + [_in(d, inc + '/**')])}, allow_empty = True)",
                "hdrs": f"glob({q([_in(d, inc + '/**/*.h')])}, allow_empty = True)",
                "includes": q([_in(d, inc)]), "local_defines": q(c_defs), "deps": q(deps),
                "aspect_hints": q([f":{name}_hint"])})
            continue
        copts = swift_flags + [f"-D{x}" for x in sorted(traits)] + ["-package-name", module_name(dump["name"])]
        if "-swift-version" not in swift_flags:
            copts += ["-swift-version", lang]
        res = [r["path"] for r in t.get("resources", [])]
        extra = ""
        if res:
            accessor = f"{ACCESSOR_DIR}/{module_name(name)}Bundle.swift"
            accessors[accessor] = ACCESSOR.format(dir=d)
            extra = f" + {q([accessor])}"
        attrs = {"name": q(name), "module_name": q(module_name(name)),
                 "srcs": f"glob({q(pats)}, exclude = {q(skip)}){extra}", "copts": q(copts), "deps": q(deps),
                 "data": f"glob({q(_globs(root, d, res))}, allow_empty = True)" if res else None}
        if kind == "test":
            text += rule("swift_test", attrs)
        elif kind == "executable":
            text += rule("swift_binary", {**attrs, "testonly": q(True) if testonly(name) else None})
        elif kind == "macro":
            text += rule("swift_compiler_plugin", attrs)
        else:
            macros = [x for x in deps if x.startswith(":") and targets.get(x[1:], {}).get("type") == "macro"]
            attrs["deps"] = q([x for x in deps if x not in macros])
            text += rule("swift_library", {**attrs, "plugins": q(macros), "alwayslink": q(True),
                                           "testonly": q(True) if testonly(name) else None})
    return text, repos, notes, accessors


def dump_package(root: Path) -> dict:
    r = subprocess.run(["swift", "package", "dump-package"], cwd=root, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"dump-package failed: {r.stderr.strip()[-300:]}")
    return json.loads(r.stdout)


def generate(root: str | Path) -> list[str]:
    """Write the Bazel files into a checked-out package and return notes on what was left out."""
    root = Path(root)
    dump = dump_package(root)
    text, repos, notes, accessors = build_file(root, dump)
    for path, body in accessors.items():
        (root / path).parent.mkdir(exist_ok=True)
        (root / path).write_text(body)
    (root / "BUILD.bazel").write_text(text)
    module = MODULE
    if repos:
        # a lock file for the external packages, kept from revision to revision like a committed one
        r = subprocess.run(["swift", "package", "resolve"], cwd=root, capture_output=True, text=True, timeout=1200)
        if r.returncode != 0:
            raise RuntimeError(f"swift package resolve failed: {r.stderr.strip()[-300:]}")
        apply_pins(str(root))            # the same pins the oracle builds with
        module += EXTERNAL.format(version=RSPM_VERSION, repos=", ".join(q(r) for r in sorted(repos)))
    (root / "MODULE.bazel").write_text(module)
    (root / ".bazelversion").write_text(BAZEL_VERSION + "\n")
    mac = next((p["version"] for p in dump.get("platforms", []) if p["platformName"] == "macos"), "14.0")
    # Testing and recent XCTest need a recent deployment target, whatever the package supports
    (root / ".bazelrc").write_text(BAZELRC.format(os=mac if float(".".join(mac.split(".")[:2])) >= 14 else "14.0"))
    return notes


if __name__ == "__main__":
    import sys
    print("\n".join(generate(sys.argv[1])))
