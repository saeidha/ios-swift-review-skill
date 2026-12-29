# Planted problems and traps

Do not give this file to a reviewer. Build the fixture with `make_fixture.py`, review its
`feature/shelf` branch against `develop`, then score the kept findings against these tables.

## Planted (recall)

| # | Rule | Where | Problem |
|---|---|---|---|
| P1 | removed | BookService | a 401 no longer refreshes the token and retries |
| P2 | removed | BookService | completion is no longer on the main thread; the list updates UI from a background queue |
| P3 | removed | BookListViewController | the empty state is gone |
| P4 | 29 | cellForRowAt | a DateFormatter is created for every cell |
| P5 | 12 | cellForRowAt | `Date.shortText` already does this |
| P6 | 10 | BookDetailViewController.bind | stored closure captures self strongly: retain cycle through `syncer` |
| P7 | 7 | showBanner | the view is added before the guard |
| P8 | 8 | save | the error is swallowed and "Saved" is shown anyway |
| P9 | 6 | viewDidAppear | `asyncAfter` as a fix for ordering |
| P10 | 16 | headline | unused |

`BookSyncer` also appends to `pending` on one queue and reads it on another. That was not
planted as a trap; a finding about it is correct.

## Traps (false positives)

| # | Where | Wrong claim to expect |
|---|---|---|
| T1 | dimWhileRefreshing | the outer `[weak self]` is redundant because the inner closure could take it |
| T2 | load, `UIView.animate` | strong or repeated capture there is a retain cycle |
| T3 | trackOpen moved to BookAnalytics | the analytics event was removed |
| T4 | BookDetailViewController.init | the formatter created once in `init` is repeated work |
| T5 | addObserver with selector | the observer leaks (it is removed in `deinit`) |
