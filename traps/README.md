# Trap packages

Each trap is a small Swift package with one Swift construct that hides a dependency from the text, one edit, and one test that must be selected after that edit. `trap.json` in each folder records the edit, the tests that must run and the tests a precise selector may skip.

| Id | Construct | Graph | Tree-sitter | Index | Interface-only | XcodeSelectiveTesting | SwiftTestSelection |
|---|---|---|---|---|---|---|---|
| T001 | Protocol-extension default for a requirement called implicitly (`description` via string interpolation) | caught, wide | caught | **missed** | **missed** | caught, wide | **missed** |
| T002 | Synthesized `Codable` and a renamed `CodingKeys` case | caught, wide | caught | **missed** | **missed** | caught, wide | caught |
| T003 | Synthesized `Equatable`/`Hashable` after adding a stored property used in a `Set` | caught, wide | caught | caught | caught, wide | caught, wide | caught |
| T004 | New overload that wins resolution at an existing call site in another module | caught, wide | caught | caught | caught, wide | caught, wide | caught, wide |
| T005 | Constrained protocol-extension member that becomes the default a conformer in another module uses | caught, wide | caught, wide | caught | **missed** | caught, wide | caught, wide |
| T006 | Property wrapper setter (`wrappedValue`) change | caught, wide | caught, wide | caught | **missed** | caught, wide | caught |
| T007 | Result builder `buildBlock` change seen through a builder closure in another module | caught, wide | caught, wide | caught | **missed** | caught, wide | caught |
| T008 | Attached member macro: the implementation changes the member it adds | caught, wide | **missed** | **missed** | **missed** | caught, wide | **missed** |
| T009 | Freestanding expression macro: the implementation changes its expansion | caught, wide | **missed** | **missed** | **missed** | caught, wide | **missed** |
| T010 | Custom operator implementation change | caught, wide | caught | caught | **missed** | caught, wide | caught |
| T011 | `#if DEBUG` branch, the one test builds compile | caught, wide | caught | caught | **missed** | caught, wide | caught |
| T012 | `@_exported import` re-exporting a changed module | caught, wide | caught | caught | **missed** | caught, wide | caught, wide |
| T013 | Default argument value change | caught, wide | caught | caught | caught, wide | caught, wide | caught |
| T014 | Enum case added, reaching a dependent's `@unknown default` and `CaseIterable` | caught, wide | caught | caught | caught, wide | caught, wide | caught, wide |
| T015 | Value in a resource file read at run time through `Bundle.module` | caught, wide | caught, wide | caught, wide | caught, wide | caught, wide | caught, wide |
| T016 | GraphQL operation field change with generated Swift types | not built | not built | not built | not built | not built | not built |
| T017 | Blank line added above a `#line` capture (formatting-only edit) | caught, wide | caught, wide | caught, wide | **missed** | caught, wide | caught, wide |
| T018 | `@dynamicMemberLookup` subscript change | caught, wide | caught, wide | caught | **missed** | caught, wide | caught |
| T019 | Associated type default change | caught, wide | caught | caught | caught, wide | caught, wide | caught, wide |
| T020 | Typealias retarget across modules | caught, wide | caught | caught | caught, wide | caught, wide | caught, wide |
| T021 | Test runs a built executable as a process, with no package dependency on its target | **missed** | **missed** | **missed** | **missed** | **missed** | caught |

Run on Swift 6.4.2, macOS, 2026-12-06. *Caught* means the selector chose the test that fails after the edit. *Wide* means it also chose the unrelated `ReportsTests`, which a precise selector may skip. XcodeSelectiveTesting is version 0.16.1, given the same changed files as every other selector. SwiftTestSelection is commit 153439c (2026-12-05): its commit of 2026-11-20 could not read Swift 6.4.2's build description. It ran its whole suite on T004, T005, T012, T014, T015, T017, T019 and T020, where it reported a change outside the functions it maps. T016 is not built: a faithful version needs a GraphQL code generator in the build.

`scripts/run-traps.py <out dir>` checks every trap (tests pass before the edit; the `must_select` tests fail after it and the `may_skip` ones still pass) and scores every selector on it.

Twenty traps are built and checked. T016 is left out because it needs a code generator, and T022 onward are not planned yet. Every trap must build and its test must pass before the edit and fail after it, on macOS and, where possible, Linux.
