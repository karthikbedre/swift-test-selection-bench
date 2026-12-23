# Subjects

Pinned in `subjects/subjects.json`. Target counts are from each `Package.swift` at its pin. Each subject's last 100 first-parent commits are studied (300 for swift-argument-parser), plus up to two seeded bugs per commit.

| Subject | Test targets | Targets | Runs on | Why it is here |
|---|---|---|---|---|
| [swift-nio](https://github.com/apple/swift-nio) | 16 | ~60 | Linux, macOS | Deep graph with one central module (NIOCore), the case where target-level selection reruns nearly everything |
| [swift-syntax](https://github.com/swiftlang/swift-syntax) | 17 | ~50 | Linux, macOS | Layered modules, no external dependencies, large generated sources |
| [swift-argument-parser](https://github.com/apple/swift-argument-parser) | 7 | ~21 | Linux, macOS | Small and fast; property wrappers and snapshot fixtures exercise fallbacks and resource rules |
| [Hummingbird](https://github.com/hummingbird-project/hummingbird) | 4 | ~13 | Linux, macOS | Mid-size framework with a chain of feature modules |
| [Vapor 4](https://github.com/vapor/vapor/tree/vapor-4) (branch `vapor-4`) | 1 | ~7 | Linux, macOS | One large test target: where selection finer than targets should pay off |
| [SwiftLint](https://github.com/realm/SwiftLint) | 9 | ~22 | macOS | Its maintainers keep a Bazel build beside `Package.swift`, so Bazel selection uses the project's own declared inputs |
| Civitas | 17 | 20 | macOS | The author's open-source city services app (tree topology), with 28 controlled single edits |

## Replaced and dropped (2026-12-02)

Checked with clean builds on Swift 6.4.2, because an incremental build can hide a commit that no longer builds:

- **Vapor main** (Vapor 5 alpha) builds only at its newest 14 commits. Older ones target macOS 26.2 and pin a dependency revision that needs macOS 27 APIs. The `vapor-4` branch builds across its last 100 commits and replaces it.
- **swift-composable-architecture** builds only at its newest 20 commits (from 2026-06-08, mostly documentation changes). Older ones fail on a main-actor key path the compiler now rejects. Dropped. swift-syntax's macro tests and traps T008 and T009 cover macros instead.
- **swift-syntax** keeps its own Bazel build too, for 16 of its 17 test targets (none for `PerformanceTest`).

Alternates: swift-openapi-generator (generated code, reference tests) and sourcekit-lsp (13 test targets, but its manifest needs the toolchain loader and its tests are slow).

## Early observation from a selection-only trial (no tests run)

On the last 60 commits of swift-argument-parser and swift-nio, most commits where the Tree-sitter selector ran fewer test targets than the package graph were documentation-comment edits. On swift-nio, about one source file in five has a Tree-sitter parse error somewhere (empty tuple expressions, `sending`, compound `#if` conditions), so the parse-error fallback fires often. This supports running the same rules on SwiftParser as a separate arm.
