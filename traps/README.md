# Trap packages

Each trap is a small Swift package with one Swift construct that hides a dependency from the text, one edit, and one test that must be selected after that edit. `trap.json` in each folder records the edit, the tests that must run and the tests a precise selector may skip.

| Id | Construct | Result: is the failing test selected? |
|---|---|---|
| T001 | Protocol-extension default for a requirement called implicitly (`description` via string interpolation) | Missed by the compiler index and the interface-only variant. Tree-sitter selects it and skips the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T002 | Synthesized `Codable` and a renamed `CodingKeys` case | Missed by the compiler index and the interface-only variant. Tree-sitter selects it and skips the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T003 | Synthesized `Equatable`/`Hashable` after adding a stored property used in a `Set` | Every selector selects it. Tree-sitter and the compiler index skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T004 | New overload that wins resolution at an existing call site in another module | Every selector selects it. Tree-sitter and the compiler index skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T005 | Constrained protocol-extension member that becomes the default a conformer in another module uses | Missed by the interface-only variant. The compiler index skips the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T006 | Property wrapper setter (`wrappedValue`) change | Missed by the interface-only variant. The compiler index skips the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T007 | Result builder `buildBlock` change seen through a builder closure in another module | Missed by the interface-only variant. The compiler index skips the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T008 | Attached member macro: the implementation changes the member it adds | Missed by Tree-sitter, the compiler index and the interface-only variant. Only the package graph selects it (Swift 6.4.2, macOS, 2026-12-05) |
| T009 | Freestanding expression macro: the implementation changes its expansion | Missed by Tree-sitter, the compiler index and the interface-only variant. Only the package graph selects it (Swift 6.4.2, macOS, 2026-12-05) |
| T010 | Custom operator implementation change | Missed by the interface-only variant. Tree-sitter and the compiler index skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T011 | `#if DEBUG` branch, the one test builds compile | Missed by the interface-only variant. Tree-sitter and the compiler index skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T012 | `@_exported import` re-exporting a changed module | Missed by the interface-only variant. Tree-sitter and the compiler index skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T013 | Default argument value change | Every selector selects it. Tree-sitter and the compiler index skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T014 | Enum case added, reaching a dependent's `@unknown default` and `CaseIterable` | Every selector selects it. Tree-sitter and the compiler index skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T015 | Value in a resource file read at run time through `Bundle.module` | Every selector selects it, and none can skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T016 | GraphQL operation field change with generated Swift types | Not built: a faithful version needs a GraphQL code generator in the build |
| T017 | Blank line added above a `#line` capture (formatting-only edit) | Missed by the interface-only variant. No selector skips the unrelated test, by the line-sensitive rule (Swift 6.4.2, macOS, 2026-12-05) |
| T018 | `@dynamicMemberLookup` subscript change | Missed by the interface-only variant. The compiler index skips the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T019 | Associated type default change | Every selector selects it. Tree-sitter and the compiler index skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T020 | Typealias retarget across modules | Every selector selects it. Tree-sitter and the compiler index skip the unrelated test (Swift 6.4.2, macOS, 2026-12-05) |
| T021 | Test runs a built executable as a process, with no package dependency on its target | Every selector skips it (Swift 6.4.2, macOS, 2026-12-05) |

`scripts/run-traps.py <out dir>` checks every trap (tests pass before the edit; the `must_select` tests fail after it and the `may_skip` ones still pass) and scores every selector on it.

Twenty traps are built and checked. T016 is left out because it needs a code generator, and T022 onward are not planned yet. Every trap must build and its test must pass before the edit and fail after it, on macOS and, where possible, Linux.
