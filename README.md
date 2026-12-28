# swift-test-selection-bench

An independent benchmark of change-based test selection for Swift: which tests can a change break, and how often is that decision wrong?

When a pull request changes a few files in a codebase split into many Swift packages, most tests cannot be affected, yet continuous integration often runs all of them. This repository measures five ways of choosing the tests to run, plus two open-source Swift selectors run as black boxes, on the same pinned commits, and judges each for safety (never skipping a test that would fail), precision (not running tests that could not fail) and overhead (time spent deciding). It publishes the selectors, the harness, trap packages and every result, so tool authors can check their own selectors.

> **Status.** Complete on one Apple silicon Mac for six public subjects and one controlled app ([report](results/macos/REPORT.md), [paired statistics](results/macos/STATS.md)): 800 real commits and 28 controlled edits, 229 seeded bugs that some test catches, 33 real failures from public CI history reproduced on the Mac, and 20 trap packages. Linux runs were a pilot only.

## Contents

- [Research question and hypotheses](#research-question-and-hypotheses)
- [Key findings](#key-findings)
- [Approaches compared](#approaches-compared)
- [Subjects](#subjects)
- [Reproducing the results](#reproducing-the-results)
- [Results and data](#results-and-data)
- [Repository layout](#repository-layout)
- [Threats to validity](#threats-to-validity)
- [Citing](#citing)
- [License](#license)

## Research question and hypotheses

**How do you decide which tests a change can break, and how often is that decision wrong?**

The study began with one hypothesis: a Tree-sitter selector that stays inside the package graph, and falls back to it whenever syntax cannot settle a question, recovers most of the precision of a compiler index at a fraction of the cost. The first results do not support it. Hypotheses H1 to H9, covering edit kind, module depth, Bazel, the cost of the compiler index, commits that select everything, test-class granularity and Swift constructs the compiler records no reference for, are defined in [docs/method.md](docs/method.md#hypotheses).

## Key findings

Measured on an Apple M6 Mac mini (16 GB, macOS 27.0, Xcode 27.2, Swift 6.4.2). Shares are the mean share of test targets selected per real commit. A seeded bug or real failure is missed when a selector skips every test that catches it.

| Subject | Commits | Package graph | Tree-sitter | Compiler index | Bazel hashing | Graph runs everything | Seeded bugs caught |
|---|---|---|---|---|---|---|---|
| swift-argument-parser | 300 | 0.71 | 0.68 | 0.66 | 0.51 (generated) | 25% of commits | 104 |
| swift-nio | 100 | 0.70 | 0.66 | 0.64 | 0.44 (generated) | 38% | 15 |
| Hummingbird | 100 | 0.87 | 0.87 | 0.85 | 0.33 (generated) | 62% | 19 |
| swift-syntax | 100 | 0.78 | 0.76 | 0.74 | 0.63 (own build) | 18% | 52 |
| SwiftLint | 100 | 0.93 | 0.93 | 0.87 | 0.42 (own build) | 69% | 23 |
| Vapor 4 | 100 | 0.96 | 0.89 | 0.89 | not run | 37% | 12 |
| Civitas (controlled edits) | 28 | 0.71 | 0.55 | 0.37 | 0.60 (own build) | 11% | 4 |

*Own build* is the Bazel build the project keeps itself (Civitas: the benchmark's). *Generated* means one written from `Package.swift` at every revision ([method](docs/method.md)), which declares what the manifest declares and no more. swift-syntax's Bazel build has no target for `PerformanceTest`, so both of its shares in that column's comparison are over the other 16 test targets (graph 0.78 there too). Every selector's difference from the package graph is tested commit by commit in [STATS.md](results/macos/STATS.md).

1. **Files that are not Swift decide most of the cost.** The package graph runs every test on 18 to 69 percent of real commits, because a continuous integration file, a build setting, the manifest or a file no target owns changed.
2. **On real history the name-level selectors barely narrow at target level.** Tree-sitter and the compiler index choose 0 to 7 points fewer test targets than the package graph on the public subjects. In Civitas's controlled single edits the compiler index chooses half as many.
3. **Tree-sitter rarely narrows.** The names a private or body edit reaches spread through the changed module to common names such as `body`, `register` or `update`, which nearly every dependent spells.
4. **The compiler index pays for its own build on some subjects, not all.** Counting its indexed build of every base, it saves test time net on swift-nio (2,322 s over 100 commits), swift-argument-parser (802 s over 300) and Civitas, breaks even on Hummingbird, and costs time on swift-syntax (770 s, mostly queries), SwiftLint (236 s) and Vapor 4 (97 s). When a continuous integration build already indexes, only the query counts, and it saves time on every subject.
5. **Bazel's gain comes from files that are not build inputs.** It selects 0.33 to 0.63 of test targets against 0.70 to 0.93 for the package graph, because a change to a continuous integration file, a script or a benchmark selects nothing. With the projects' own Bazel builds (swift-syntax, SwiftLint, Civitas) it misses none of 79 caught seeded bugs and none of 21 reproduced real failures. With generated builds it misses 6 of 104 seeded bugs in swift-argument-parser, all in programs that tests run as a separate process and no manifest dependency declares.
6. **Bazel rebuilds less but reruns the same tests.** After 9 of the 10 body edits in Civitas, Bazel and SwiftPM recompile only the edited module. The exception changes a private stored property's initial value in the core module, and every dependent module recompiles. Bazel still reruns every dependent test unless the linked binary comes out byte-identical, which happened on 3 of the 10 (Civitas rebuild study).
7. **Test-class selection is where name-level selectors pay.** Inside the selected targets, choosing test classes cuts class test time against the package graph by 6 to 34 percent on swift-argument-parser, swift-nio, Hummingbird and Vapor 4, with the compiler index ahead of Tree-sitter in every subject. Vapor 4 has one test target, so nearly all of its gain is at this level (28 percent for Tree-sitter, 34 for the compiler index).
8. **Undeclared inputs defeat almost every selector.** A test that runs a built executable defeats every graph-based selector and XcodeSelectiveTesting on trap T021 (Bazel was not run on the traps), and the graph-based selectors and Bazel on seeded bugs of that kind in swift-argument-parser. Of 33 real failures from CI history, the package graph, Tree-sitter and the compiler index each let one through: a change to Markdown snapshots inside a test target, which every graph-based selector reads as documentation.
9. **What the compiler records no reference for defeats the compiler index.** It misses a protocol default called through string interpolation (T001), keys written by synthesized `Codable` code (T002), a seeded bug in SwiftLint reached only through its rule registry, and changes to macro implementations (T008, T009), which defeat Tree-sitter too.
10. **"Only interface changes matter downstream" is unsafe.** A variant that skips dependents for body and private edits misses 28 of 229 caught seeded bugs (13 of 23 in SwiftLint, 10 of 52 in swift-syntax), 4 of 33 real failures and 13 of 20 traps.
11. **Two open-source tools, run as black boxes.** XcodeSelectiveTesting 0.16.1 works at target level like the package graph and catches every trap except T021. On real failures it misses 5 of 33, all in SwiftLint, because it does not map files in `Source/`, a default folder SwiftPM also accepts. SwiftTestSelection is the only selector that catches T021, and it misses T001, T008 and T009. On real history it is too slow to use: on swift-argument-parser it hit a 30-minute limit on 4 of 7 real failures and ran the whole suite on the other 3 after 13 to 17 minutes each. It runs the whole suite for any change to a package with a target that is not a Swift module, and swift-argument-parser's two command plugins count as such.

Full tables, including deciding time, fallbacks, per-edit results, real failures and traps: [results/macos/REPORT.md](results/macos/REPORT.md). What was corrected along the way, and why: the notes at the top of the same file.

## Approaches compared

| Selector | What decides selection | Unit |
|---|---|---|
| Run everything | Nothing: every test runs | Target |
| Package graph | Test targets that depend on the targets owning the changed files | Target |
| Tree-sitter | Changed names that dependent code spells, bounded by the package graph, with fallbacks for constructs syntax cannot settle | Target and test class |
| Compiler index | Symbol references from an indexed build of the base revision ([`tools/index-query`](tools/index-query)) | Target and test class |
| Bazel hash | Test targets whose input hash changed between base and head, through [target-determinator](https://github.com/bazel-contrib/target-determinator) | Target |
| Bazel hash, generated build | The same, through [bazel-diff](https://github.com/Tinder/bazel-diff), on a Bazel build written from `Package.swift` at every revision | Target |
| Interface-only (unsafe on purpose) | Dependents only when a public declaration's signature changed | Target |
| [XcodeSelectiveTesting](https://github.com/mikeger/XcodeSelectiveTesting) 0.16.1 | Its own dependency walk from the changed files (black box) | Target |
| [SwiftTestSelection](https://github.com/twodayslate/SwiftTestSelection) at `153439c` | A function graph read from SIL of base and head builds (black box, traps and swift-argument-parser only) | Test |

How the Tree-sitter selector works, its fallback rules and the safety oracles: [docs/method.md](docs/method.md).

## Subjects

| Subject | Pinned end commit | Why it is here |
|---|---|---|
| [swift-argument-parser](https://github.com/apple/swift-argument-parser) | `d7b6cebecb27` | Small and fast. Property wrappers and snapshot fixtures exercise fallbacks |
| [swift-nio](https://github.com/apple/swift-nio) | `b440f7bae889` | Deep graph with one central module |
| [Hummingbird](https://github.com/hummingbird-project/hummingbird) | `5a550f27b0cf` | Mid-size framework with a chain of feature modules |
| [swift-syntax](https://github.com/swiftlang/swift-syntax) | `721d33a2c7f1` | Layered modules, large generated sources, macro tests, and its own Bazel build |
| [SwiftLint](https://github.com/realm/SwiftLint) | `f5466bf609af` | Its maintainers keep a Bazel build beside `Package.swift` |
| [Vapor 4](https://github.com/vapor/vapor/tree/vapor-4) | `cf69b535b3d5` | One large test target, where selection inside targets has to pay |
| Civitas | `7f25fc0307c0` | A 20-module SwiftUI app with 28 single-edit commits by kind and module depth, built for SwiftPM and Bazel ([subjects/civitas](subjects/civitas)) |

Vapor's main branch (Vapor 5 alpha) and swift-composable-architecture were planned but do not build across their pinned histories with this toolchain. The reasons are in [docs/subjects.md](docs/subjects.md).

All pins and toolchain notes are in [`subjects/subjects.json`](subjects/subjects.json), with reasons in [docs/subjects.md](docs/subjects.md). Civitas comes from [ios-modularization-benchmark](https://github.com/karthikbedre/ios-modularization-benchmark), tree topology only.

## Reproducing the results

Requirements: an Apple silicon Mac with Xcode (27.2 here), Python 3.10 or newer, git, and for the Bazel arm `bazelisk` and the target-determinator binary.

```bash
git clone https://github.com/karthikbedre/swift-test-selection-bench
cd swift-test-selection-bench
python3.12 -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
scripts/build-index-query.sh            # picks the indexstore-db branch that matches swift --version
pytest                                  # all tests pass, none skipped

scripts/run-subject.sh swift-argument-parser 300       # target-level study, resumable
scripts/units-study.py ../subjects/swift-argument-parser results/macos/swift-argument-parser \
    results/macos/swift-argument-parser-classes 60     # test-class pass
scripts/rebuild-study.py ../subjects/civitas 7f25fc0307c08ba759423d03986776c8ac276a84 28 results/macos/civitas-rebuild
scripts/run-traps.py results/macos/traps
scripts/report.py results/macos > results/macos/REPORT.md
pip install -e '.[figures]' && scripts/figures.py results/macos results/macos/figures
```

Step-by-step instructions, expected run times and what each run records: [docs/mac-mini.md](docs/mac-mini.md) and [docs/running.md](docs/running.md). Selection alone needs only Python and git, because files are read from git history:

```bash
tsel select ../swift-nio HEAD~1 HEAD    # what each selector picks for the last commit
```

## Results and data

| Path | Contents |
|---|---|
| [`results/macos/REPORT.md`](results/macos/REPORT.md) | Every table: per subject, commits that select everything, compiler index cost, Civitas edit catalogue, traps, test-class pass |
| `results/macos/<subject>/selections.jsonl` | Per commit and seeded bug: what each selector chose, its rules and its deciding time |
| `results/macos/<subject>/oracle.jsonl` | Per commit and seeded bug: build time, and each test target's result and time |
| `results/macos/<subject>/machine.json` | Machine, toolchain, indexstore-db branch, dependency pins and harness commit |
| `results/macos/<subject>-classes/` | Test-class pass: per-class selections and per-class oracle results |
| `results/macos/civitas-rebuild/rebuild.jsonl` | Per edit: modules Bazel and SwiftPM recompiled, Bazel tests rerun |
| `results/macos/traps/traps.jsonl` | Per trap: validity and each selector's choice, the two open-source tools included |
| `results/macos/ci-failures/` | Real failures from CI history: the candidates collected, and per candidate whether it reproduced, its failing targets and each selector's choice |
| [`results/macos/STATS.md`](results/macos/STATS.md) | Each selector against the package graph, commit by commit: mean difference with a bootstrap interval, Wilcoxon signed-rank test and effect size |
| `results/macos/figures/` | The seven paper figures (300 dpi PNG), each with a CSV of exactly the values it plots |
| [`results/pilot-linux-swift6.0.3/`](results/pilot-linux-swift6.0.3) | Linux pilot, not comparable with the Mac runs |

## Repository layout

```
tsel/                     the package: change reading, package graph, selectors, oracle, seeded bugs, test classes
  selectors/              run-all, package-graph, tree-sitter, compiler-index, interface-only, Bazel (own and
                          generated builds), and wrappers for two open-source tools
  bazelgen.py             writes a Bazel build from a package's manifest
tools/index-query/        Swift tool on IndexStoreDB that the compiler-index selector calls
subjects/                 pinned subjects, and the Civitas package and edit catalogue
traps/                    trap packages, one Swift construct each
scripts/                  study, test-class pass, rebuild study, traps, CI-failure collection and replay, report,
                          statistics, figures
fixtures/sample-modular/  the worked example from docs/method.md
docs/                     method, running, Mac guide, subjects
results/                  published runs
tests/                    unit tests
```

## Threats to validity

- One machine and one toolchain. Timings are reported as relative comparisons between selectors on the same runs.
- Seeded bugs come from twelve simple operators (`tsel/mutate.py`), not an established mutation tool, and some subjects have few that any test catches (4 in Civitas, 12 in Vapor 4, 15 in swift-nio).
- Of 291 failures collected from public CI history, 33 reproduce on this Mac. Many of the rest are Linux-only, and most of Vapor's do not build with this toolchain.
- Civitas edits are synthetic, and the app is built for macOS with a one-file shim for iOS-only SwiftUI modifiers.
- swift-nio needs swift-system pinned to 1.6.6, because it commits no `Package.resolved` and newer swift-system versions clash with its tests.
- The generated Bazel builds declare only what the manifest declares, and resolve external dependencies to current versions, because the subjects commit no lock file.
- Two planned subjects were replaced or dropped because their histories do not build with this toolchain.

More in [docs/method.md](docs/method.md#threats-to-validity).

## Citing

If you use the benchmark, the traps or the results, please cite it. Metadata is in [CITATION.cff](CITATION.cff), and GitHub shows a citation box from it.

Findings are shared with the maintainers of each selector tool before publication.

## License

- **Code** (`tsel/`, `scripts/`, `tools/`, `tests/`, `traps/`, `fixtures/`, `subjects/`): MIT, see [LICENSE](LICENSE). The Civitas sources in `subjects/civitas` come from [ios-modularization-benchmark](https://github.com/karthikbedre/ios-modularization-benchmark), also MIT.
- **Results and documentation** (`results/`, `docs/`): Creative Commons Attribution 4.0 International (CC BY 4.0), see [results/LICENSE](results/LICENSE) and [docs/LICENSE](docs/LICENSE). You may reuse and adapt them with credit.

The subject repositories are not included. The harness clones them at their pinned commits, under their own licenses.
