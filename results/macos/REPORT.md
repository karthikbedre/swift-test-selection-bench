> Updated 2026-12-06. Target-level runs: swift-argument-parser (300 commits), swift-nio, Hummingbird, swift-syntax, SwiftLint and Vapor 4 (100 each), and Civitas (28 edits). Test-class pass on swift-argument-parser, swift-nio, Hummingbird, Vapor 4 and Civitas. Bazel: the projects' own builds for swift-syntax, SwiftLint and Civitas, generated builds for swift-argument-parser, swift-nio and Hummingbird. Real failures from CI history replayed for all six public subjects. Twenty traps, with two open-source selectors run as black boxes. Paired statistics in `STATS.md`. Vapor 5 and swift-composable-architecture were dropped because their histories do not build with this toolchain (docs/subjects.md). Regenerate with `scripts/report.py results/macos`, which copies this note from `NOTES.md`.

> **Correction: the zero-test flag (2026-12-02).** Until now `oracle.jsonl` marked `zero_tests` on 1,866 target runs of swift-nio (13 of 16 targets) and 1,895 of swift-argument-parser (6 of 7 targets). The flag was wrong. XCTest prints "Executed 0 tests" for empty wrapper suites even when the selected tests ran, and the check in use during those two runs read that line as no tests. The check was fixed on 2026-11-18, after both runs, but the recorded flags stayed. Evidence that the tests ran: the later test-class pass reran 1,473 of the flagged runs and recorded tests in 1,460 of them (the other 13 belong to one swift-nio revision whose build failed in that pass), covering every flagged target. A fresh run on 2026-12-02 of nine of the flagged targets at the last studied commits matched `swift test list` test for test (for example 244 of 244 in ArgumentParserUnitTests and 197 of 197 in NIOFSIntegrationTests). The remaining flagged runs were not rerun. The stale flags are removed from the data. No score ever used them, so no number in this report changed. The oracle now asks `swift test list` whenever a passing run shows no tests, records a harness error when tests were listed, and such a revision is left out of every score.

> **Bazel on swift-argument-parser (2026-12-02).** A Bazel build is generated from the manifest at every revision, and bazel-diff picks the test targets whose inputs changed. It selects 0.51 of test targets against 0.71 for the package graph, mostly because files that are not build inputs (CMake lists, old manifests, CI) select nothing. It misses 6 of 104 caught seeded bugs against 2 for the graph. All 6 sit in an example or tool that tests run as a separate process, which no manifest dependency declares. The graph caught the other 4 only because the same commits also changed snapshot files in the test target's folder. The plain `rdeps` query chose the same targets as hashing on 298 of 300 commits.

> **Bazel on hummingbird (2026-12-02).** The same generated build selects 0.33 of test targets against 0.87 for the package graph, and misses none of the 19 caught seeded bugs. The graph runs everything on 62 of 100 commits. Bazel selects nothing on 53 of those, mostly CI files, benchmark code and version minimums the resolved lock file already satisfied. Dependencies resolve to current versions, so an update to a dependency is not measured as it would be in a project with a committed lock file. The `rdeps` query matched hashing on all 100 commits.

> **Bazel on swift-nio (2026-12-02).** The generated build selects 0.44 of test targets against 0.70 for the package graph and misses none of the 15 caught seeded bugs. It chose the same targets as the graph on 62 commits and fewer on 38, and never more. The same swift-system pin as the oracle is applied. Every 10th commit (10 in all) was built, with no hand fixes.

> **Correction: swift-nio package graph (2026-12-02).** Comparing Bazel with the graph showed the graph selecting fewer targets than Bazel on 33 commits. The reader of `Package.swift` took a target named inside another target's dependencies for a new declaration, which left swift-nio's `NIO` target without dependencies. The package graph, Tree-sitter, compiler index and interface-only selections of swift-nio were therefore too small (46 of 147 rows for the graph). They are recomputed, the shares rise by about 0.03 for the first three, and the compiler index's net saving over 100 commits falls from about 2,370 to 2,320 seconds. No selector misses a seeded bug before or after. The other subjects do not change: their graphs are identical under the old and the fixed reader. `scripts/check-manifest-reader.py` now compares the reader with `swift package dump-package` on every distinct manifest of a run. It finds no difference on swift-nio and Civitas, and only plugin, benchmark and other conditionally declared targets on the other two, none of them test targets.

> **Correction: test-class reader (2026-12-02).** The class passes of swift-nio, hummingbird and Civitas ran before a fix to the class reader (classes found through base classes and paths with spaces), so 540 of 12,461 and 59 of 1,708 reported class results had no matching class and were left out. Their class selections are recomputed with the same reader as swift-argument-parser. No class result is left out now, and the test-class ranges do not change.

> **swift-syntax, SwiftLint and Vapor 4 (2026-12-02 to 12-05).** swift-syntax and SwiftLint keep their own Bazel builds, so `hash-cache` runs on the projects' declared inputs. swift-syntax's build has no target for `PerformanceTest`, so Bazel never selects it. Over the other 16 test targets Bazel selects 0.63 and the package graph 0.78. Neither misses a seeded bug on either subject (52 and 23 caught). In SwiftLint, `FrameworkTests` fails at every commit in this environment (it does not know Swift 6.4.2) and `IntegrationTests` lints SwiftLint's own sources, so it fails whenever they break a lint rule. A failure already present at the base commit is not counted as a miss. The compiler index misses one SwiftLint seeded bug: `GeneratedTests` reaches the changed rule configuration only through SwiftLint's rule registry, which the compiler records no reference for. Vapor 4 has one test target, so it shows its differences in the test-class pass.

> **Correction: SwiftPM's default source folders (2026-12-05).** SwiftLint keeps its sources in `Source/`, a default folder SwiftPM accepts beside `Sources/`. The package graph knew only `Sources/`, so every SwiftLint source file looked unowned and the four graph-based selectors ran everything. The graph now looks for a target in SwiftPM's default folders in SwiftPM's order, at the revision studied, and SwiftLint's selections are recomputed. No other subject's graph changes.

> **Clean-build check (2026-12-05).** The oracle reuses one build folder from commit to commit. To rule out results that depend on what an earlier commit left there, five commits spread over each of swift-argument-parser, Hummingbird, swift-nio and swift-syntax were built from a clean folder. All 20 built (swift-nio with its swift-system pin).

> **Real failures from CI history (2026-12-06).** 291 failing commits whose test job later passed on the same branch were collected from public GitHub Actions history and replayed here. 33 reproduce. The package graph, Tree-sitter and the compiler index each let one through: Markdown snapshots changed inside a test target, which they treat as documentation. Bazel, with the projects' own builds, catches all 21 it could be run on.

> **Open-source selectors (2026-12-06).** XcodeSelectiveTesting 0.16.1 and SwiftTestSelection (commit 153439c of 2026-12-05) ran on every trap. XcodeSelectiveTesting also ran on every reproduced real failure. Its 5 misses, all in SwiftLint, come from one limitation: it does not map files in `Source/`. With that folder renamed to `Sources/`, it selects every SwiftLint test target the change reaches. SwiftTestSelection ran on swift-argument-parser's real failures only: it hit a 30-minute limit on 4 of 7 and ran the whole suite on the other 3 after 13 to 17 minutes each, so the larger subjects were not attempted.

> **Correction: the compiler index's cost (2026-12-06).** An earlier version of this report said the compiler index pays for its own build. With six public subjects that holds for swift-nio and swift-argument-parser, roughly breaks even on Hummingbird, and does not hold for swift-syntax, SwiftLint or Vapor 4. When a continuous integration build already indexes, so that only the query counts, it saves time on every subject.

# Results: macos

Generated by `scripts/report.py`. Shares are of test targets. Deciding time is wall time to choose, including the compiler index's indexed build and Bazel's queries. A seeded bug is missed when a selector skips every test that catches it.

## Per subject

### civitas

Apple M6, 16 GB, macOS 27.0 (26A425), Xcode 27.2 Build version 27B52, Swift 6.4.2. Harness `fc73d5998a`.

28 commits built and tested; 10 seeded bugs, 4 caught by at least one test.

| Selector | Mean share of test targets | Test time selected | Deciding time | Selects everything | Falls back | Seeded bugs missed |
|---|---|---|---|---|---|---|
| all | 1.00 | 906 of 906 s | 0 s (0.0 s per commit) | 28 | 0 | 0 of 4 |
| graph | 0.71 | 644 of 906 s | 0 s (0.0 s per commit) | 3 | 0 | 0 of 4 |
| tree-sitter | 0.55 | 505 of 906 s | 39 s (1.4 s per commit) | 3 | 2 | 0 of 4 |
| index | 0.37 | 340 of 906 s | 163 s (5.8 s per commit) | 3 | 2 | 0 of 4 |
| interface-only | 0.30 | 267 of 906 s | 0 s (0.0 s per commit) | 3 | 0 | 2 of 4 |
| Bazel hash | 0.60 | 549 of 906 s | 103 s (3.7 s per commit) | 0 | 0 | 0 of 4 |

### hummingbird

Apple M6, 16 GB, macOS 27.0 (26A425), Xcode 27.2 Build version 27B52, Swift 6.4.2. Harness `d0309f43e7`.

100 commits built and tested; 43 seeded bugs, 19 caught by at least one test.

| Selector | Mean share of test targets | Test time selected | Deciding time | Selects everything | Falls back | Seeded bugs missed |
|---|---|---|---|---|---|---|
| all | 1.00 | 1841 of 1841 s | 0 s (0.0 s per commit) | 100 | 0 | 0 of 19 |
| graph | 0.87 | 1594 of 1841 s | 1 s (0.0 s per commit) | 86 | 0 | 0 of 19 |
| tree-sitter | 0.87 | 1594 of 1841 s | 49 s (0.5 s per commit) | 86 | 8 | 0 of 19 |
| index | 0.85 | 1545 of 1841 s | 278 s (2.8 s per commit) | 82 | 7 | 0 of 19 |
| interface-only | 0.79 | 1461 of 1841 s | 2 s (0.0 s per commit) | 76 | 0 | 0 of 19 |
| Bazel hash (generated) | 0.33 | 624 of 1841 s | 513 s (5.1 s per commit) | 32 | 0 | 0 of 19 |
| Bazel rdeps (generated) | 0.33 | 624 of 1841 s | 304 s (3.0 s per commit) | 32 | 0 | 0 of 19 |

### swift-argument-parser

Apple M6, 16 GB, macOS 27.0 (26A425), Xcode 27.2 Build version 27B52, Swift 6.4.2. Harness `957f7cdaed`.

300 commits built and tested; 174 seeded bugs, 104 caught by at least one test.

| Selector | Mean share of test targets | Test time selected | Deciding time | Selects everything | Falls back | Seeded bugs missed |
|---|---|---|---|---|---|---|
| all | 1.00 | 4319 of 4319 s | 0 s (0.0 s per commit) | 300 | 0 | 0 of 104 |
| graph | 0.71 | 3183 of 4319 s | 0 s (0.0 s per commit) | 160 | 0 | 2 of 104 |
| tree-sitter | 0.68 | 3062 of 4319 s | 249 s (0.8 s per commit) | 153 | 88 | 2 of 104 |
| index | 0.66 | 2929 of 4319 s | 588 s (2.0 s per commit) | 146 | 40 | 2 of 104 |
| interface-only | 0.52 | 2369 of 4319 s | 8 s (0.0 s per commit) | 116 | 0 | 3 of 104 |
| Bazel hash (generated) | 0.51 | 2253 of 4319 s | 1200 s (4.0 s per commit) | 94 | 0 | 6 of 104 |
| Bazel rdeps (generated) | 0.51 | 2251 of 4319 s | 649 s (2.2 s per commit) | 92 | 0 | 6 of 104 |

### swift-nio

Apple M6, 16 GB, macOS 27.0 (26A425), Xcode 27.2 Build version 27B52, Swift 6.4.2. Harness `d0309f43e7`.

100 commits built and tested; 47 seeded bugs, 15 caught by at least one test.

| Selector | Mean share of test targets | Test time selected | Deciding time | Selects everything | Falls back | Seeded bugs missed |
|---|---|---|---|---|---|---|
| all | 1.00 | 9827 of 9827 s | 0 s (0.0 s per commit) | 100 | 0 | 0 of 15 |
| graph | 0.70 | 7590 of 9827 s | 2 s (0.0 s per commit) | 38 | 0 | 0 of 15 |
| tree-sitter | 0.66 | 7188 of 9827 s | 367 s (3.7 s per commit) | 38 | 34 | 0 of 15 |
| index | 0.64 | 6963 of 9827 s | 542 s (5.4 s per commit) | 38 | 24 | 0 of 15 |
| interface-only | 0.54 | 6152 of 9827 s | 5 s (0.1 s per commit) | 38 | 0 | 0 of 15 |
| Bazel hash (generated) | 0.44 | 5514 of 9827 s | 817 s (8.2 s per commit) | 0 | 0 | 0 of 15 |
| Bazel rdeps (generated) | 0.43 | 5459 of 9827 s | 430 s (4.3 s per commit) | 0 | 0 | 0 of 15 |

### swift-syntax

Apple M6, 16 GB, macOS 27.0 (26A425), Xcode 27.2 Build version 27B52, Swift 6.4.2. Harness `43a31cf9a1`.

100 commits built and tested; 116 seeded bugs, 52 caught by at least one test.

| Selector | Mean share of test targets | Test time selected | Deciding time | Selects everything | Falls back | Seeded bugs missed |
|---|---|---|---|---|---|---|
| all | 1.00 | 7164 of 7164 s | 0 s (0.0 s per commit) | 100 | 0 | 0 of 52 |
| graph | 0.78 | 5601 of 7164 s | 3 s (0.0 s per commit) | 75 | 0 | 0 of 52 |
| tree-sitter | 0.76 | 5479 of 7164 s | 602 s (6.0 s per commit) | 71 | 48 | 0 of 52 |
| index | 0.74 | 5315 of 7164 s | 2619 s (26.2 s per commit) | 62 | 18 | 0 of 52 |
| interface-only | 0.53 | 3892 of 7164 s | 15 s (0.1 s per commit) | 50 | 0 | 10 of 52 |
| Bazel hash | 0.59 | 4217 of 7164 s | 135 s (1.3 s per commit) | 0 | 0 | 0 of 52 |

### swiftlint

Apple M6, 16 GB, macOS 27.0 (26A425), Xcode 27.2 Build version 27B52, Swift 6.4.2. Harness `bd64e88a1d`.

100 commits built and tested; 32 seeded bugs, 23 caught by at least one test.

| Selector | Mean share of test targets | Test time selected | Deciding time | Selects everything | Falls back | Seeded bugs missed |
|---|---|---|---|---|---|---|
| all | 1.00 | 3812 of 3812 s | 0 s (0.0 s per commit) | 100 | 0 | 0 of 23 |
| graph | 0.93 | 3542 of 3812 s | 0 s (0.0 s per commit) | 93 | 0 | 0 of 23 |
| tree-sitter | 0.93 | 3542 of 3812 s | 164 s (1.6 s per commit) | 93 | 16 | 0 of 23 |
| index | 0.87 | 3363 of 3812 s | 685 s (6.8 s per commit) | 86 | 2 | 1 of 23 |
| interface-only | 0.73 | 2885 of 3812 s | 6 s (0.1 s per commit) | 72 | 0 | 13 of 23 |
| Bazel hash | 0.42 | 1618 of 3812 s | 671 s (6.7 s per commit) | 42 | 0 | 0 of 23 |

### vapor

Apple M6, 16 GB, macOS 27.0 (26A425), Xcode 27.2 Build version 27B52, Swift 6.4.2. Harness `7c92fa189d`.

100 commits built and tested; 49 seeded bugs, 12 caught by at least one test.

| Selector | Mean share of test targets | Test time selected | Deciding time | Selects everything | Falls back | Seeded bugs missed |
|---|---|---|---|---|---|---|
| all | 1.00 | 3576 of 3576 s | 0 s (0.0 s per commit) | 100 | 0 | 0 of 12 |
| graph | 0.96 | 3412 of 3576 s | 0 s (0.0 s per commit) | 96 | 0 | 0 of 12 |
| tree-sitter | 0.89 | 3151 of 3576 s | 157 s (1.6 s per commit) | 89 | 14 | 0 of 12 |
| index | 0.89 | 3151 of 3576 s | 522 s (5.2 s per commit) | 89 | 8 | 0 of 12 |
| interface-only | 0.79 | 2810 of 3576 s | 2 s (0.0 s per commit) | 79 | 0 | 0 of 12 |

## Commits where the package graph runs everything (H5)

| Subject | Commits | Graph runs everything | Why |
|---|---|---|---|
| civitas | 28 | 3 (11%) | build_setting 1, unowned 1, manifest 1 |
| hummingbird | 100 | 62 (62%) | build_setting 38, manifest 10, unowned 7, build_setting + unowned 4, manifest + unowned 2, build_setting + manifest + unowned 1 |
| swift-argument-parser | 300 | 74 (25%) | build_setting 39, manifest 18, unowned 13, build_setting + manifest + unowned 2, build_setting + unowned 1, build_setting + manifest 1 |
| swift-nio | 100 | 38 (38%) | unowned 13, build_setting 11, build_setting + unowned 6, manifest 4, build_setting + manifest 3, build_setting + manifest + unowned 1 |
| swift-syntax | 100 | 18 (18%) | build_setting 12, manifest 3, unowned 2, manifest + unowned 1 |
| swiftlint | 100 | 69 (69%) | build_setting 41, unowned 23, manifest + unowned 3, manifest 2 |
| vapor | 100 | 37 (37%) | build_setting 23, manifest 11, build_setting + manifest 3 |

## What the compiler index costs (H4)

Index build is the incremental indexed build of each base. Query is the rest of its deciding time. Plain build is the oracle's incremental build of the same commit without indexing. Saved is test time not run. Net stand-alone counts the indexed build; net with a CI build assumes CI already builds with indexing on, so only the query is added.

| Subject | Commits | Index build | Query | Plain build | Test time saved | Net, stand-alone | Net, with a CI build |
|---|---|---|---|---|---|---|---|
| civitas | 28 | 157 s | 6 s | 171 s | 565 s | +402 s | +559 s |
| hummingbird | 100 | 212 s | 67 s | 411 s | 295 s | +17 s | +229 s |
| swift-argument-parser | 300 | 517 s | 70 s | 772 s | 1389 s | +802 s | +1319 s |
| swift-nio | 100 | 476 s | 66 s | 655 s | 2863 s | +2322 s | +2798 s |
| swift-syntax | 100 | 1020 s | 1599 s | 1248 s | 1849 s | -770 s | +250 s |
| swiftlint | 100 | 562 s | 123 s | 924 s | 449 s | -236 s | +326 s |
| vapor | 100 | 332 s | 190 s | 508 s | 424 s | -97 s | +235 s |

## Civitas edit catalogue (H1, H2, H2b, H3, H7, H8)

Test targets selected per edit (17 in all). Bazel and SwiftPM columns come from the rebuild study: modules that recompiled, and Bazel test targets that ran rather than came from cache.

| Edit | Kind | Module (depth) | graph | tree-sitter | index | interface-only | Bazel hash | Bazel modules compiled | Bazel tests rerun | SwiftPM modules compiled | Seeded bugs caught | Missed by |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 | public-body | CoreModels (core) | 16 | 16 | 16 | 0 | 16 | 1 | 0 | 1 | 1 | interface-only |
| c2 | public-body-operator | CoreModels (core) | 16 | 16 | 10 | 0 | 16 | 1 | 0 | 1 | 1 | interface-only |
| c3 | private-decl | CoreModels (core) | 16 | 16 | 16 | 0 | 16 | 34 | 16 | 34 | 0 | - |
| c4 | private-body | CoreModels (core) | 16 | 16 | 0 | 0 | 16 | 34 | 0 | 34 | 0 | - |
| c5 | public-decl | CoreModels (core) | 16 | 16 | 16 | 16 | 16 | 34 | 16 | 34 | 0 | - |
| c6 | public-signature | CoreModels (core) | 16 | 16 | 16 | 16 | 16 | 34 | 16 | 34 | 0 | - |
| c7 | comment-in-body | CoreModels (core) | 16 | 0 | 0 | 0 | 16 | 1 | 16 | 1 | 0 | - |
| c8 | doc-comment | CoreModels (core) | 16 | 0 | 0 | 0 | 16 | 1 | 0 | 1 | 0 | - |
| i1 | private-body | Identity (hub) | 15 | 15 | 1 | 1 | 15 | 1 | 15 | 1 | 0 | - |
| i2 | internal-body | Identity (hub) | 15 | 15 | 1 | 1 | 15 | 1 | 15 | 1 | 0 | - |
| i3 | public-body | Identity (hub) | 15 | 2 | 2 | 1 | 15 | 1 | 15 | 1 | 0 | - |
| i4 | private-decl | Identity (hub) | 15 | 15 | 1 | 1 | 15 | 30 | 15 | 30 | 0 | - |
| i5 | public-decl | Identity (hub) | 15 | 15 | 15 | 15 | 15 | 30 | 15 | 30 | 0 | - |
| i6 | public-signature | Identity (hub) | 15 | 15 | 1 | 15 | 15 | 30 | 15 | 30 | 0 | - |
| i7 | comment-in-body | Identity (hub) | 15 | 0 | 0 | 1 | 15 | 1 | 0 | 1 | 1 | - |
| i8 | resource | Identity (hub) | 15 | 15 | 15 | 15 | 15 | 0 | 15 | 0 | 0 | - |
| i9 | test-only | Identity (hub) | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | - |
| w1 | public-body | Wallet (middle) | 7 | 7 | 1 | 1 | 7 | 1 | 7 | 1 | 0 | - |
| w2 | public-body-preview | Wallet (middle) | 7 | 7 | 7 | 1 | 7 | 1 | 7 | 1 | 0 | - |
| w3 | private-decl | Wallet (middle) | 7 | 7 | 5 | 1 | 7 | 14 | 7 | 14 | 0 | - |
| w4 | private-body | Wallet (middle) | 7 | 1 | 1 | 1 | 7 | 1 | 7 | 1 | 0 | - |
| w5 | comment-in-body | Wallet (middle) | 7 | 0 | 0 | 1 | 7 | 1 | 0 | 1 | 0 | - |
| h1 | private-body | Home (leaf) | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | - |
| h2 | public-decl | Home (leaf) | 1 | 1 | 1 | 1 | 1 | 2 | 1 | 2 | 0 | - |
| n1 | ci-workflow | - (none) | 17 | 17 | 17 | 17 | 0 | 0 | 0 | 0 | 0 | - |
| n2 | script | - (none) | 17 | 17 | 17 | 17 | 0 | 0 | 0 | 0 | 0 | - |
| n3 | docs | - (none) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| n4 | manifest-comment | - (none) | 17 | 17 | 17 | 17 | 0 | 0 | 0 | 0 | 0 | - |

Mean share of the 17 test targets by edit kind:

| Edit kind | graph | tree-sitter | index | interface-only | Bazel hash |
|---|---|---|---|---|---|
| comment | 0.75 | 0.00 | 0.00 | 0.04 | 0.75 |
| doc | 0.94 | 0.00 | 0.00 | 0.00 | 0.94 |
| internal | 0.88 | 0.88 | 0.06 | 0.06 | 0.88 |
| not a source file | 0.75 | 0.75 | 0.75 | 0.75 | 0.00 |
| private | 0.65 | 0.60 | 0.21 | 0.04 | 0.65 |
| public | 0.73 | 0.65 | 0.50 | 0.39 | 0.73 |
| resource | 0.88 | 0.88 | 0.88 | 0.88 | 0.88 |
| test | 0.06 | 0.06 | 0.06 | 0.06 | 0.06 |

## Real failures from CI history

Pull-request commits whose CI test job failed and later passed on the same branch, replayed on this machine. A failure counts when a test target fails at the commit and passes at its merge base with the main line. See docs/method.md.

| Subject | Candidates | Reproduced | Did not reproduce | Did not build here | Other branch | Failing test targets in reproduced cases |
|---|---|---|---|---|---|---|
| hummingbird | 11 | 1 | 5 | 5 | 0 | 1 |
| swift-argument-parser | 112 | 7 | 94 | 11 | 0 | 8 |
| swift-nio | 50 | 4 | 43 | 3 | 0 | 8 |
| swift-syntax | 32 | 2 | 10 | 3 | 17 | 2 |
| swiftlint | 29 | 19 | 9 | 1 | 0 | 22 |
| vapor | 57 | 0 | 10 | 47 | 0 | 0 |

Reproduced failures a selector would have let through (it skipped at least one failing test target):

| Selector | Reproduced failures answered | Missed | Tool gave no answer (timeout or error) |
|---|---|---|---|
| all | 33 | 0 | 0 |
| graph | 33 | 1 | 0 |
| tree-sitter | 33 | 1 | 0 |
| index | 33 | 1 | 0 |
| interface-only | 33 | 4 | 0 |
| Bazel hash | 21 | 0 | 0 |
| XcodeSelectiveTesting | 33 | 5 | 0 |
| SwiftTestSelection | 3 | 0 | 4 |

## Traps (H9)

| Trap | Construct | Valid | graph | tree-sitter | index | interface-only | XcodeSelectiveTesting | SwiftTestSelection |
|---|---|---|---|---|---|---|---|---|
| T001 | protocol extension default for a requirement Swift calls implicitly (CustomStringConvertible.description via string interpolation) | yes | caught, wide | caught | **missed** | **missed** | caught, wide | **missed** |
| T002 | synthesized Codable | yes | caught, wide | caught | **missed** | **missed** | caught, wide | caught |
| T003 | synthesized Hashable | yes | caught, wide | caught | caught | caught, wide | caught, wide | caught |
| T004 | new overload | yes | caught, wide | caught | caught | caught, wide | caught, wide | caught, wide |
| T005 | constrained protocol extension added in Core | yes | caught, wide | caught, wide | caught | **missed** | caught, wide | caught, wide |
| T006 | property wrapper | yes | caught, wide | caught, wide | caught | **missed** | caught, wide | caught |
| T007 | result builder | yes | caught, wide | caught, wide | caught | **missed** | caught, wide | caught |
| T008 | attached member macro | yes | caught, wide | **missed** | **missed** | **missed** | caught, wide | **missed** |
| T009 | freestanding expression macro | yes | caught, wide | **missed** | **missed** | **missed** | caught, wide | **missed** |
| T010 | custom operator | yes | caught, wide | caught | caught | **missed** | caught, wide | caught |
| T011 | conditional compilation | yes | caught, wide | caught | caught | **missed** | caught, wide | caught |
| T012 | @_exported import | yes | caught, wide | caught | caught | **missed** | caught, wide | caught, wide |
| T013 | default argument value | yes | caught, wide | caught | caught | caught, wide | caught, wide | caught |
| T014 | enum case added | yes | caught, wide | caught | caught | caught, wide | caught, wide | caught, wide |
| T015 | resource file | yes | caught, wide | caught, wide | caught, wide | caught, wide | caught, wide | caught, wide |
| T017 | formatting-only edit in a line-sensitive file | yes | caught, wide | caught, wide | caught, wide | **missed** | caught, wide | caught, wide |
| T018 | @dynamicMemberLookup | yes | caught, wide | caught, wide | caught | **missed** | caught, wide | caught |
| T019 | associated type default | yes | caught, wide | caught | caught | caught, wide | caught, wide | caught, wide |
| T020 | typealias retarget | yes | caught, wide | caught | caught | caught, wide | caught, wide | caught, wide |
| T021 | test runs a built executable | yes | **missed** | **missed** | **missed** | **missed** | **missed** | caught |


## Test-class pass (H6)

### civitas-classes

24 commits and 4 caught seeded bugs with per-class results. 0 of 1598 reported class results had no matching class in the source and are left out.

| Selector | Share of targets | Share of classes | Class test time selected | Targets kept whole | Seeded bugs missed |
|---|---|---|---|---|---|
| all | 1.00 | 1.00 | 3.7 of 3.7 s | - | 0 of 4 |
| graph | 0.70 | 0.73 | 2.9 of 3.7 s | - | 0 of 4 |
| tree-sitter | 0.52 | 0.54 | 2.1 of 3.7 s | 1 of 213 | 0 of 4 |
| index | 0.31 | 0.32 | 1.3 of 3.7 s | 46 of 127 | 0 of 4 |
| interface-only | 0.22 | 0.23 | 0.9 of 3.7 s | - | 2 of 4 |
| Bazel hash | 0.70 | 0.73 | 2.9 of 3.7 s | - | 0 of 4 |

### hummingbird-classes

28 commits and 17 caught seeded bugs with per-class results. 0 of 1708 reported class results had no matching class in the source and are left out.

| Selector | Share of targets | Share of classes | Class test time selected | Targets kept whole | Seeded bugs missed |
|---|---|---|---|---|---|
| all | 1.00 | 1.00 | 4136.4 of 4136.4 s | - | 0 of 17 |
| graph | 0.89 | 0.92 | 3919.4 of 4136.4 s | - | 0 of 17 |
| tree-sitter | 0.89 | 0.87 | 3677.4 of 4136.4 s | 0 of 100 | 0 of 17 |
| index | 0.85 | 0.78 | 3384.8 of 4136.4 s | 0 of 95 | 0 of 17 |
| interface-only | 0.62 | 0.72 | 3234.3 of 4136.4 s | - | 0 of 17 |

### swift-argument-parser-classes

60 commits and 40 caught seeded bugs with per-class results. 0 of 5477 reported class results had no matching class in the source and are left out.

| Selector | Share of targets | Share of classes | Class test time selected | Targets kept whole | Seeded bugs missed |
|---|---|---|---|---|---|
| all | 1.00 | 1.00 | 629.8 of 629.8 s | - | 0 of 40 |
| graph | 0.85 | 0.90 | 526.8 of 629.8 s | - | 0 of 40 |
| tree-sitter | 0.78 | 0.81 | 429.7 of 629.8 s | 22 of 265 | 0 of 40 |
| index | 0.73 | 0.66 | 384.9 of 629.8 s | 66 of 248 | 0 of 40 |
| interface-only | 0.48 | 0.56 | 301.0 of 629.8 s | - | 1 of 40 |

### swift-nio-classes

52 commits and 6 caught seeded bugs with per-class results. 0 of 12461 reported class results had no matching class in the source and are left out.

| Selector | Share of targets | Share of classes | Class test time selected | Targets kept whole | Seeded bugs missed |
|---|---|---|---|---|---|
| all | 1.00 | 1.00 | 2574.0 of 2574.0 s | - | 0 of 6 |
| graph | 0.60 | 0.75 | 1990.3 of 2574.0 s | - | 0 of 6 |
| tree-sitter | 0.52 | 0.64 | 1684.9 of 2574.0 s | 0 of 430 | 0 of 6 |
| index | 0.50 | 0.59 | 1622.2 of 2574.0 s | 7 of 414 | 0 of 6 |
| interface-only | 0.30 | 0.39 | 1117.6 of 2574.0 s | - | 0 of 6 |

### vapor-classes

59 commits and 16 caught seeded bugs with per-class results. 0 of 4800 reported class results had no matching class in the source and are left out.

| Selector | Share of targets | Share of classes | Class test time selected | Targets kept whole | Seeded bugs missed |
|---|---|---|---|---|---|
| all | 1.00 | 1.00 | 2009.3 of 2009.3 s | - | 0 of 16 |
| graph | 1.00 | 1.00 | 2009.3 of 2009.3 s | - | 0 of 16 |
| tree-sitter | 0.88 | 0.73 | 1441.2 of 2009.3 s | 0 of 52 | 0 of 16 |
| index | 0.88 | 0.60 | 1325.1 of 2009.3 s | 0 of 52 | 0 of 16 |
| interface-only | 0.71 | 0.71 | 1439.2 of 2009.3 s | - | 0 of 16 |


