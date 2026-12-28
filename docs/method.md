# Method

## Research question

How do you decide which tests a change can break, and how often is that decision wrong?

The contribution is an independent yardstick, not one more selector: five approaches measured on the same pinned commits, judged for safety three ways, with every fallback counted.

## Definitions

- **Selector:** given a base and a head revision, returns a set of tests to run.
- **Safe:** for every commit, every test that fails at head (and is not flaky) is selected.
- **Precise:** few selected tests could not have failed. Measured as the share of test targets selected, and as the share of selected tests with no path to any failure or mutant.
- **Overhead:** wall time to decide, including any build the selector needs before it can decide.
- **End-to-end time:** overhead + build of what runs + test time of what runs.

## Unit of selection

Test targets first, because that is what CI systems run and what every approach can express. A second pass selects test classes inside the selected targets.

### Test-class pass

The target-level runs showed the selectors converging wherever a hub module sits under most test targets (H6). The second pass asks whether they diverge one level down.

- **Unit.** A test class: an `XCTestCase` subclass, or a swift-testing suite (a type holding `@Test` functions, with or without `@Suite`). A type extended across files is one unit. Top-level `@Test` functions in a target form one unit per target.
- **Oracle.** Each selected test target still runs once, alone. Per-test results come from the swift-testing XML report (`--xunit-output`) and from XCTest's console lines, which this SwiftPM does not write to XML. A unit fails when any of its tests fails. A seeded bug's killers are the units that fail with it and pass without it.
- **Run everything, package graph, Bazel hash and interface-only** cannot see inside a target, so they select every unit of the targets they select.
- **Tree-sitter.** Inside each selected test target, the changed names are first spread through the target's helper declarations (fixtures, extensions, shared setup) until nothing new is added. A unit is selected when one of its files spells one of those names. A target reached only through the chain rule, without spelling any changed name itself, keeps all its units, and that is recorded as a fallback.
- **Compiler index.** A unit is selected when one of its files appears among the files that refer to the changed declarations, spread through the target's helper files the same way. Targets reached only through the chain rule keep all their units.
- **Commits.** Only commits and seeded bugs where the package graph did not run everything: the pass measures what finer selection adds where target selection already narrowed.
- **Measures.** Share of units selected, test time of the selected units, units missed per seeded bug, and the share of selected targets where finer selection fell back to all units.

## Change reading (shared by all selectors)

Each commit is compared with its first parent. Changed files are sorted into classes, each with one rule:

| Class | Examples | Rule |
|---|---|---|
| Swift source | `Sources/**.swift` | selector-specific |
| Swift test | `Tests/**.swift` | that test target runs |
| Manifest | `Package.swift`, `Package.resolved`, `.xcodeproj` | everything runs |
| Build setting | `.xcconfig`, `.xctestplan`, CI config, toolchain pins | everything runs |
| Resource | fixtures, snapshots, assets, string catalogs | owning target's dependents (key matching planned) |
| GraphQL | `.graphql` operations and schema | owning target's dependents (generated-type mapping planned) |
| Docs | Markdown, DocC, license | nothing runs |
| Unowned | a file no target owns | everything runs, unless it sits in a separate nested package |

## Selectors

1. **Run everything.** Baseline for safety and time.
2. **Hash-based caching (Bazel).** Every target's inputs are hashed at base and head, and test targets whose hash changed are selected, using an existing tool (`bazel-diff` or `target-determinator`). See "Bazel arm" below.
3. **Package graph.** Owning targets of changed files, then every test target that depends on them directly or indirectly. The graph comes from `swift package dump-package`, or from a Tree-sitter reader of `Package.swift` when no toolchain is present.
4. **Tree-sitter syntax selector.** See the README for the five steps. Escalation rules, which carry most of the research contribution:
   - Members Swift calls without the caller spelling them widen to the owning type: `description`, `debugDescription`, `body`, `hash(into:)`, `==`, `encode(to:)`, `init(from:)`, `CodingKeys`, `rawValue`, `makeIterator`, `callAsFunction`, `id`, `wrappedValue`, result-builder methods and initializers.
   - Stored-property changes widen to the owning type (memberwise init, synthesized `Codable`, `Equatable`, `Hashable`).
   - Protocol requirements and protocol-extension members widen to the protocol and every conforming type, following refinement.
   - Inside the changed target, a declaration that uses a changed name is itself changed, until nothing new is added.
   - Fallback to the package graph for: macro declarations and uses, any attribute that may generate code, custom operators and precedence groups, `@propertyWrapper`, `@resultBuilder`, `@dynamicMemberLookup`, `@dynamicCallable`, `@_exported`, changes under `#if`, top-level code and imports, line-sensitive files (`#line`, `#file`, `#function` and similar) for formatting-only edits, and parse errors that touch the changed declarations.
   - The answer is intersected with the package-graph answer.
   - Planned and not run: the same rules on SwiftParser, to separate parser mistakes from the limits of syntax alone.
5. **Compiler index.** Build the base revision with indexing on, map the changed lines to declarations exactly as the Tree-sitter selector does, look up their USRs in IndexStoreDB (`tools/index-query`), follow references inside the changed module to the declarations that contain them, map referring files to targets, apply the chain rule and intersect with the package graph. Changes under `#if` and declarations the index does not hold fall back to the package graph. Blind spots are recorded, not patched: implicit calls with no recorded reference (trap T001, where the plain index lookup skips the failing test), compiler-synthesized conformances and code outside the built configuration.

6. **Interface-only (a deliberately unsafe variant).** Selects the changed target's own tests, and its dependents' tests only when a change touches a public or open declaration's signature. Body edits and private or internal declarations never reach dependents. It states the common intuition that only interface changes matter downstream, so its missed seeded bugs measure what that intuition costs.

## Hypotheses

H1 to H3 come from the study's starting question. H4 to H9 were added once the pilot showed where the selectors agree.

| | Hypothesis | Measured on | What would refute it |
|---|---|---|---|
| H1 | The package graph runs every downstream test target for any edit to a module, whatever the edit kind. | Civitas, all subjects | (holds by construction; the baseline) |
| H2 | Tree-sitter selects a downstream test target only when it spells a name the edit reaches. On private and body edits it selects fewer targets than the graph, with no missed seeded bugs. | Civitas edit catalogue | Equal shares on private and body edits, or misses |
| H2b | The interface-only variant selects fewest targets but misses seeded bugs on body edits. | Civitas edit catalogue | No misses |
| H3 | Bazel recompiles downstream modules only when a module's compiled interface (`.swiftmodule`) changes, but reruns every downstream test target on any source edit, because test binaries link the changed object files. It selects fewer targets than the graph only on edits to files that are not build inputs. | Civitas, Bazel execution log | Downstream tests skipped after a body edit |
| H4 | Almost all of the compiler index's deciding time is its indexed build. When the index comes from a build CI runs anyway, its added cost is the indexing overhead plus the query, which is small. | Civitas, swift-argument-parser | Indexing overhead close to a full build |
| H5 | Commits that touch only CI, scripts, build settings or unowned files are common, and at target level they erase any gain from name-level selection. Bazel's input hashing ignores most of them. | All subjects | Small share of such commits |
| H6 | Where a hub module sits under most test targets, selectors agree at target level and differ at test-class level. | swift-nio, Vapor, swift-composable-architecture | No divergence at class level |
| H7 | The deeper the edited module sits in the graph, the larger the gap between the graph and the name-level selectors. | Civitas, edits at core, hub, middle and leaf modules | Gap independent of depth |
| H8 | Comment-only and formatting-only edits select the same targets as body edits for the graph and Bazel, and nothing downstream for Tree-sitter and the compiler index. | Civitas edit catalogue | Name-level selectors select downstream |
| H9 | Constructs the compiler records no reference for (implicit `description`, synthesized `Codable`, `Equatable` and `Hashable`) are where the compiler index is unsafe and Tree-sitter's widening rules are not. | Traps T001 to T004 | Index catches them |

## Controlled subject: Civitas

Real history mixes edit kinds and rarely isolates one. Civitas, the generated city-services app from the author's open source modularization benchmark (`ios-modularization-benchmark`), gives a controlled case: 20 modules (4 core, 16 domains) and 17 test targets, in the **tree** topology only, where each domain is one module importing the domains it uses. Module topology is out of scope here.

- The tree-topology sources are copied into `subjects/civitas/` with a `Package.swift` generated from the Tuist manifest, and built for macOS. One file, `DesignSystem/Sources/MacOSShims.swift`, turns the handful of iOS-only SwiftUI modifiers into no-ops. No benchmark edit touches it.
- `scripts/make-civitas.py` builds a local git repository: a base commit, then one commit per catalogue edit, applied cumulatively so each commit's diff is exactly one edit. Dates and authors are fixed, so the commit hashes are reproducible.
- Edit kinds: private body, internal body, public body, new private declaration, new public declaration, public signature (a defaulted parameter), comment-only, resource, test-only, CI workflow, script and docs. Each source kind is placed in a core module (CoreModels), a domain hub (Identity), a middle domain (Wallet) and a leaf (Home) where the code allows. Body edits rewrite an expression without changing behaviour (operands swapped), so the line holds an operator and seeded bugs can be planted on it.
- The usual harness runs on the resulting history: every selector, the oracle, and two seeded bugs per edit.
- Civitas tests run in milliseconds, so test time saved is not reported for it. It reports share selected, missed seeded bugs, deciding time, and for Bazel the compile actions run.

## Bazel arm

Part A, Bazel as the hash-based selector:

1. **Civitas first.** BUILD files are generated from the same module list (`swift_library` and `swift_test` from `rules_swift`, macOS). Then swift-argument-parser through `rules_swift_package_manager`, recording every hand fix (expected around C targets, resources and plugins).
2. **Selection.** `bazel-diff` hashes every target at base and head. Selected: test targets whose hash changed. Its time to decide is the overhead. `bazel query 'kind(".*_test", rdeps(//..., set(<changed files>)))'` is recorded as the file-to-target baseline.
3. **Rebuild versus rerun (H3).** `scripts/rebuild-study.py` replays the history in one kept worktree. At each commit `bazel test //...` runs with the build event log, which gives the modules that ran a `SwiftCompile` action and the test targets that ran rather than came from cache. `swift build --build-tests -v` then gives the modules SwiftPM recompiled. Bazel caches a test by its built binary, so it reports two numbers: the targets whose inputs changed (target-determinator, before building) and the tests that actually reran (after building, skipped when the linked binary is byte-identical).
4. **Selector.** `tsel/selectors/hash_cache.py` (moved out of `planned.py`) produces the same `selections.jsonl` rows, so `analyze.py` scores it alongside the others.

### Public SwiftPM subjects (plan, 2026-12-02)

The public subjects have no Bazel build, so one is generated at every revision studied. `rules_swift_package_manager` supplies the external packages. Build files for a subject's own targets come from `swift_gazelle_plugin`, the Gazelle plugin that used to ship with it.

1. Order: swift-argument-parser (no C targets), hummingbird, then swift-nio (C shims).
2. At a revision, the generated files (`MODULE.bazel`, `.bazelversion`, BUILD files) are written into a scratch worktree and never committed to the subject. A generated target that does not build is fixed in the generator, by a rule that applies to every revision. Hand fixes are listed below with the reason.
3. The Gazelle plugin works from directories and does not read `Package.swift`. Where that loses something the manifest says (custom paths, excluded files, resources, executables that tests run), build files are written from `swift package dump-package` instead, and the subject's row says which generator made it.
4. Selection: `bazel-diff generate-hashes` at base and at head, each after generating the files, then `bazel-diff get-impacted-targets`, keeping test targets. target-determinator is not used here, because it checks out revisions itself and would not see the generated files.
5. Deciding overhead is generation plus hashing at both revisions plus the comparison. The hashes of a base that was the previous head are still recomputed, as a run on a fresh machine would.
6. Baseline: `bazel query 'kind(".*_test", rdeps(//..., set(<changed files>)))'` at head. Deleted files and files Bazel does not know are dropped from the set and counted.
7. The rows are written under `hash-cache-generated` and `bazel-rdeps`, beside the other selectors, and scored against the same oracle record.

What the run should show: whether Bazel avoids the commits where the package graph runs everything (a CI file, a script, a file no target owns), and whether that costs safety. The risk is an undeclared input, such as a snapshot a test reads from the source tree. The oracle decides what is a miss. A generated build is as good as its declared inputs, so misses that come from the generator are labelled apart from misses of input hashing.

Which generator: `tsel/bazelgen.py`, from `swift package dump-package` (rule 3). `swift_gazelle_plugin` 0.2.2 was tried first on swift-argument-parser. It needed a newer `aspect_bazel_lib` to load on Bazel 9, then turned the `ArgumentParser` library into a `swift_binary`, gave modules hyphenated names, put subfolders in packages of their own and left out their sources, and knew nothing of the resources in the manifest.

Hand fixes:

- swift-argument-parser: none per revision. The generator adds a `Bundle.module` accessor for targets with resources, because SwiftPM writes one and Bazel does not. Every 30th of the 300 commits (10 in all) was built with `bazel build //...`, and all 10 built. Command plugins have no Bazel counterpart and are left out.
- hummingbird: none per revision. The generator reads package traits (default traits on), strict memory safety and the lock file `swift package resolve` writes. Every 10th of the 100 commits (10 in all) was built, and all 10 built with every external package.

Dependency versions: the subjects commit no lock file, so the generated build resolves one, kept from revision to revision as a committed file would be, and it holds the versions current on the day of the run. A commit that raises a minimum version the lock file already satisfies changes no input and selects nothing (checked by hand: changing the swift-log pin does impact the test targets). Old dependency versions are not reconstructed, for this selector or for the oracle. A change to a dependency's traits alone also selected nothing on one commit, and that may be a gap in the generated build.

Undeclared inputs: the generated build declares what the manifest declares. Two kinds of input are not in this manifest, a built executable that a test runs as a separate process and a snapshot folder the manifest excludes but the tests open by source path. Selections follow from that, and a project that wrote its own Bazel build would have to declare both. Misses that come from them are counted as misses, and named as undeclared inputs.

Part B, Bazel-native subjects: public Swift projects that build with `rules_swift` or `rules_apple`, have real test targets and history, and build on the study Mac.

## Compiler-index cost (H4)

The pilot charged the compiler index a full indexed build of the base revision for every commit, which made it slower than running everything on swift-argument-parser. That overstates its cost where CI builds anyway. Each Civitas and swift-argument-parser revision is therefore also built three ways: plain `swift build --build-tests`, the same with `--enable-index-store`, and the index query alone. The study reports both the stand-alone overhead and the added overhead (indexed minus plain build, plus query).

## Safety oracles

1. **Real failures from CI history.** For each subject, every pull-request CI run in the studied period is read from the GitHub Actions API, one week at a time (the API returns at most 1,000 runs per query). A candidate is a commit at which a test job failed while the same job, on the same branch, passed at a later commit. Whole runs are not the unit, because some projects' runs almost never pass (swift-nio's nightly-toolchain and benchmark jobs fail routinely), and jobs for benchmarks, formatting, documentation, WebAssembly and nightly toolchains are left out. `scripts/ci-mine.py` collects them (lists in `results/macos/ci-failures/candidates/`) and `scripts/ci-failures.py` then fetches each failing commit, takes its merge base with the subject's main line as the base, as a pull request's checks see it, and runs the oracle at both. The change's real failures are the test targets that fail at the failing commit and pass at the base. A candidate whose failure does not reproduce on this Mac (often a Linux-only failure) is kept and labelled, and not scored. Pull requests against another branch are labelled and left out.
2. **Seeded failures.** For each replayed commit, up to two mutants are placed on lines the commit changed, chosen with a fixed seed from twelve simple operators in `tsel/mutate.py` (comparison and boolean flips, plus or minus one, a changed string literal, a dropped negation). A mutant's killers are the test targets that fail with it and pass without it. A selector is unsafe for a mutant when it skips every killer. An established mutation tool was not used, so the operators are simpler than published mutation operator sets.
Two open-source Swift selectors also run as black boxes: XcodeSelectiveTesting 0.16.1, given the same changed files as every other selector, and SwiftTestSelection (commit 153439c), which builds base and head and follows a function graph read from SIL. Both run on all traps. On the reproduced real failures, XcodeSelectiveTesting runs on every subject. SwiftTestSelection runs on swift-argument-parser only: there, on 7 reproduced failures, it hit a 30-minute limit on 4 and ran the whole suite on the other 3 after 13 to 17 minutes each. On this package it can never narrow: it falls back whenever the package has a target that is not a Swift module, and the two command plugins count as such. All 3 also changed files that are not Swift, which is a second reason to fall back. The larger subjects would mostly time out, so they were not run.

3. **Traps.** Twenty small packages in `traps/`, each holding one Swift construct that hides a dependency from the text, one edit, and one test that must be selected. Each trap is checked first: its tests pass before the edit and the chosen test fails after it.

Every failure is re-run twice; a test that passes on re-run is labelled flaky and excluded from misses.

## Per-commit record

For each commit and selector: tests selected, missed failures, tests that could not have failed, selection time, end-to-end time, and which fallback rules fired.

## Environment and pinning

Every subject is pinned to an end commit; replay takes the preceding first-parent commits. Toolchain versions are recorded per run. Runs happen on an Apple silicon Mac and in Linux containers; Linux results are reported only for subjects whose tests run on Linux.

## Threats to validity

- Mutants are stand-ins for real faults; the real-failure oracle checks how far they agree.
- Few fail-then-pass commits exist in some subjects; traps cover constructs real history may not reach.
- Tree-sitter grammar gaps (newer Swift syntax) cause parse-error fallbacks; the SwiftParser variant measures this directly.
- Target-level build time is approximated from a full test build; per-target builds are measured on a sample.
- Six public subjects and one controlled app cannot represent every codebase. Civitas is built for macOS with a one-file shim, and its edits are synthetic.
- One machine and one toolchain (Apple M6, Xcode 27.2, Swift 6.4.2). Two planned subjects were replaced or dropped because their pinned histories do not build with this toolchain (see `docs/subjects.md`).
- Seeded bugs come from twelve simple operators, not an established mutation tool, and some subjects have few that any test catches.

## Worked example

`fixtures/sample-modular` holds a `Models` module with a `Character` type and a computed `displayName`, two features that import `Models`, and an app module that uses both features. Editing the body of `displayName`:

- The package graph selects all four test targets.
- The Tree-sitter selector selects `ModelsTests`, `CharacterFeatureTests` (spells `displayName`) and `AppCoreTests` (chain rule), and skips `EpisodeFeatureTests`.

Trap `T001` is the harder, safety case: a protocol extension supplies `description`, which string interpolation calls without anyone spelling it. A plain name search misses the failing test; the package graph catches it; the Tree-sitter selector catches it only by following the conformance from `Invoice` to `Formatter`.
