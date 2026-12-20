# Rung gates

| Rung | Independently reviewable gate |
|---|---|
| R00 | Constitution, architecture, threat boundaries, reproducible inventory tests. |
| R01 | Eight typed contracts, versioned JSON Schemas, canonical serialization and rejection tests. |
| R02 | Transactional SQLite, stable/version identity, prefix preservation, rollback, repair detection and migration tests. |
| R03 | Reproduce claim, examples, counterexample and revision with the full original record retained. |
| R04 | Trusted verifier with five distinct outcomes, rejection of self-assertion and mathematical acceptance fixture. |
| R05 | Attributed competing positions and optional evidence; round-trip unsupported dissent. |
| R06 | Scoped dependency invalidation, independent supports, cycle termination. |
| R07 | Exact-scope authorization, denied/expired/revoked/missing/prohibited cases before mutation. |
| R08 | Offline sender/responder/observer witnesses; bound expiring nonces; no replay acceptance; distinct non-response classifications. |
| R09 | Executed formal checks, with model bounds and implementation gaps disclosed. |
| R10 | Deterministic A–E acceptance suite and versioned integration contracts; no external writes or dispatch. |

## Acceptance experiments

- **A — Mathematical revision:** record “every prime is odd,” keep odd examples as examples, independently refute with 2, retain the original, and independently verify “every prime greater than 2 is odd” with the divisibility argument.
- **B — Dependency invalidation:** invalidate foundational evidence, identify affected dependents without calling them false, preserve independent supports, and prove termination on a cyclic fixture.
- **C — Communication integrity:** distinguish observed offline fixture responses from fabricated, replayed, cached and simulated records.
- **D — Authorization integrity:** show that verified evidence cannot authorize an otherwise denied mutation; confirm no side effects.
- **E — Persistence and recovery:** exercise migrations and deterministic recovery, preserve history, and detect corrupted records.

For each rung record the exact tested revision, commands, results and omissions. Use one PR per rung and verify the PR head and current main before merging. Inspect configured required checks and exact-head runs; never report a missing hosted run as a pass. Recheck main after each merge. Do not weaken a regression gate to get a green status. Keep the original license and classify local tests, hosted CI, fixture runs, formal checks and live field measurements separately.
