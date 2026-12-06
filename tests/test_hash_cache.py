"""The Bazel hash-cache selector without Bazel: subjects with no Bazel build select everything."""
from __future__ import annotations

from tsel.changes import read_changes
from tsel.graph import load_graph
from tsel.selectors import SELECTORS

from test_selectors import ALL_SAMPLE, ROOT, commit_edit, make_repo


def test_package_without_bazel_selects_everything(tmp_path):
    repo = make_repo(tmp_path, ROOT / "fixtures" / "sample-modular")
    base, head = commit_edit(repo, "Sources/Models/Character.swift", '"\\(name) #\\(id)"', '"\\(name) (#\\(id))"')
    graph = load_graph(str(repo), prefer_toolchain=False)
    sel = SELECTORS["hash-cache"]().select(read_changes(str(repo), base, head), graph)
    assert {t.split("::")[1] for t in sel.tests} == ALL_SAMPLE
    assert sel.all_tests and sel.rules == ["no-bazel-build"]


def test_numbered_bazel_shards_map_to_their_swiftpm_target(tmp_path):
    from tsel.selectors.hash_cache import map_labels
    repo = make_repo(tmp_path, ROOT / "fixtures" / "sample-modular")
    graph = load_graph(str(repo), prefer_toolchain=False)
    name = sorted(graph.targets[t].name for t in graph.test_targets())[0]
    tests, unmapped = map_labels([f"//Tests:{name}_01", f"//Tests:{name}_11", "//:analyze"], graph)
    assert map_labels([f"//Tests/{name}"], graph)[0] == tests
    assert {graph.targets[t].name for t in tests} == {name}
    assert unmapped == ["//:analyze"]
