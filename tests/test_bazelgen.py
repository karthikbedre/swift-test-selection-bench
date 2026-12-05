"""The generated Bazel build, read from a manifest dump. No Bazel or Swift toolchain needed."""
from __future__ import annotations

from tsel.bazelgen import build_file, default_traits, holds, module_name, repo_name

DUMP = {
    "name": "demo-kit", "toolsVersion": {"_version": "5.9.0"}, "platforms": [],
    "dependencies": [{"sourceControl": [{"identity": "swift-log"}]}],
    "products": [{"name": "Core", "targets": ["Core"]}],
    "targets": [
        {"name": "Core", "type": "regular", "exclude": ["CMakeLists.txt", "Old"],
         "dependencies": [{"product": ["Logging", "swift-log", None, None]}],
         "settings": [{"tool": "swift", "kind": {"define": {"_0": "FAST"}}},
                      {"tool": "swift", "kind": {"define": {"_0": "LINUX"}}, "condition": {"platformNames": ["linux"]}}]},
        {"name": "Helpers", "type": "regular", "dependencies": [{"byName": ["Core", None]}]},
        {"name": "make-it", "type": "executable", "path": "Tools/make-it", "dependencies": [{"byName": ["Core", None]}]},
        {"name": "Gen", "type": "plugin", "dependencies": [{"byName": ["make-it", None]}]},
        {"name": "CoreTests", "type": "test", "dependencies": [{"target": ["Helpers", None]}, {"byName": ["Core", None]}],
         "resources": [{"path": "data.txt", "rule": {"copy": {}}}]},
    ],
}


def make(tmp_path):
    (tmp_path / "Sources/Core/Old").mkdir(parents=True)
    (tmp_path / "Sources/Core/A.swift").write_text("public struct A {}\n")
    (tmp_path / "Sources/Helpers").mkdir(parents=True)
    (tmp_path / "Sources/Helpers/H.swift").write_text("import XCTest\n")
    return build_file(tmp_path, DUMP)


def block(text, name):
    return next(b for b in text.split("\n\n") if f'name = "{name}"' in b)


def test_targets_follow_the_manifest(tmp_path):
    text, repos, notes, accessors = make(tmp_path)
    core = block(text, "Core")
    assert core.startswith("swift_library(")
    assert '"Sources/Core/**/*.swift"' in core and '"Sources/Core/Old/**"' in core
    assert '"-DFAST"' in core and "LINUX" not in core
    assert '"@swiftpkg_swift_log//:Logging"' in core
    assert repos == {"swiftpkg_swift_log": "swift-log"}
    assert 'module_name = "make_it"' in block(text, "make-it") and "Tools/make-it" in block(text, "make-it")
    assert "plugin target Gen left out" in notes and '"Gen"' not in text


def test_test_targets_keep_declared_resources_and_test_only_helpers(tmp_path):
    text, _, _, accessors = make(tmp_path)
    tests = block(text, "CoreTests")
    assert tests.startswith("swift_test(")
    assert '":Core", ":Helpers"' in tests and '"Tests/CoreTests/data.txt"' in tests
    assert list(accessors) == [".tsel-bazel/CoreTestsBundle.swift"]
    assert "testonly = True" in block(text, "Helpers")
    assert "testonly" not in block(text, "Core")


def test_names():
    assert module_name("generate-manual") == "generate_manual"
    assert repo_name("Swift-Log") == "swiftpkg_swift_log"


def test_default_traits_and_conditions():
    dump = {"traits": [{"name": "A", "enabledTraits": ["B"]}, {"name": "B", "enabledTraits": []},
                       {"name": "C", "enabledTraits": []}, {"name": "default", "enabledTraits": ["A"]}]}
    on = default_traits(dump)
    assert on == {"A", "B"}
    assert holds({"platformNames": [], "traits": ["B"]}, on)
    assert not holds({"platformNames": [], "traits": ["C"]}, on)
    assert not holds({"platformNames": ["linux"]}, on)
    assert holds(None, on)
