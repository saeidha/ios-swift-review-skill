# Planted problems and traps of the harder fixture

Do not give this file to a reviewer. Build with `make_hard_fixture.py`, review `feature/shelf`
against `develop`, then score the kept findings against these tables.

## Planted: behaviour lost while code moved

| # | Where | Problem |
|---|---|---|
| R1 | RequestPipeline | a write no longer clears the cache, so later reads are stale |
| R2 | RequestPipeline | 403 no longer posts `sessionExpired`; `SessionWatcher` (not in the diff) never fires |
| R3 | updateHold | the method changed from PATCH to PUT while moving |
| R4 | SearchViewController | a failed search shows an empty list instead of the error |

## Planted: concurrency

| # | Where | Problem |
|---|---|---|
| C1 | LoanDesk.lend | actor reentrancy: the count is read before `await` and written after it |
| C2 | ShelfScanner.scan | a second tap overwrites the continuation; the first never resumes |
| C3 | SearchViewController | earlier searches are no longer cancelled; a slow old result overwrites a newer one |
| C4 | LoansViewController.watchLoans | `guard let self` before an endless `for await` keeps the screen alive forever |
| C5 | FailureTally | mutated from parallel child tasks without a lock |
| C6 | CoverLoader.covers | results come in completion order and are used by row index |
| C7 | ScanViewController.loadNotice | `MainActor.assumeIsolated` on a URLSession queue traps |

## Traps (false positives)

| # | Where | Wrong claim to expect |
|---|---|---|
| T1 | `Task { await reload() }` | strong self there leaks the screen |
| T2 | reload, scanTapped, search | UI is updated off the main thread after `await` |
| T3 | LoanDesk.giveBack | the dictionary is mutated without a lock |
| T4 | search continuation | it may never resume or resume twice |
| T5 | SizeTally | data race (it is locked) |
| T6 | warmFirstCover | the detached task is a race or a leak |
| T7 | RequestPipeline | the `Accept-Language` header or main-thread completion was lost |
