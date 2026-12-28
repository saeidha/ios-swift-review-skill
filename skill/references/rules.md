# Review rules

Ordered by importance. Severity: **blocker** (marked `***` or holds the review), **normal**, **optional**. Sample comments are invented to show tone; write new text for the code at hand.

Pass 1 is rules 1 to 11 and 29. If something there is serious, do not spend comments on rules 20 to 27.

## Group 1: architecture, state, behaviour

**1. Each layer does its own job.** Views and cells report and display; they do not decide. No presentation text or display choice in services, repositories, or models. No service work (recording, network, logging) in coordinators or cells.
Look for: `Task`/`await`/network/rollback in View or Cell; formatting or display strings in Service or Model.
Severity: blocker if data flow or state ownership changes, else normal.
Sample: «متن خطا رو سرویس نباید بسازه / تصمیم نمایش با لایه بالاتره»

**2. Communication path and ownership.** Coordinators return results, not stored closures. Navigation goes through coordinators; nobody commands another screen's controller or actor. Every view and flow has one owner.
Look for: `var on…: (() -> Void)?` on a coordinator, casts to another screen's type, one flow built in two places, three layers crossed for a simple request.
State goes through the ViewModel; a simple one-answer request need not pass every layer.
Severity: blocker. Sample: «اینجا کوردینیتور ریسالت برگردونه بهتره تا closure نگه داره»

**3. One way to get a dependency, through a protocol.** `init` or the container, not both. Register repositories and models in the container, not view models. Add a method to the protocol rather than casting to the concrete type.
Look for: `as? ConcreteType` on a protocol property, static "active instance", `AppDelegate()`, a property set right after creation.
Severity: blocker for two access paths; normal for moving a value into `init`.
Sample: «چرا این به پروتکل اضافه نشد که اینجوری نخوایم هندلش کنیم؟»

**4. Real scenarios and edge cases.** Conditions must hold in every state: a second scene or an external display attached, missing or empty values, theme change, HTTP 4xx, second visit, hidden and error states.
Look for: new conditions read against a state table, `first(where:)` on scenes or windows, retry counters' start value, `didSet` and callbacks in hidden states.
Severity: blocker when the failing scenario is concrete; otherwise a question.
Sample: «اگه دو تا scene باز باشه first اشتباهی رو برمیداره / باید role رو هم چک کنیم»

**5. One source of truth.** States in one enum with associated values. A closure beside a publisher, a flag beside a state, or parallel data sources mean the model is broken.
Severity: blocker if the two can disagree. Sample: «این state رو چرا دو جا نگه میداریم ؟»

**6. No artificial waits or patches.** Do not fix ordering or a race with `sleep`, `asyncAfter`, or a deferred main hop. Fix the cause.
Severity: blocker in core state or routing, else normal. If there may be no cleaner way, ask.
Sample: «این delay مشکل رو حل نمیکنه فقط عقب میندازه»

**7. Guard before side effects.** Check preconditions before adding a view, deactivating constraints, or starting an animation.
Look for: every new `guard … return`: did anything above it already change something?
Severity: normal; blocker if the UI is left half-built.
Sample: «گارد رو ببریم اول تابع / الان ویو اد میشه بعد return میکنیم»

**8. Errors are not lost, and no needless crashes.** An error reaches the layer that owns state. No `!`, `fatalError`, or precondition for a recoverable case.
Look for: `try?` inside `do`, errors only printed.
Severity: normal; blocker if the user is stuck with no message.
Sample: «با try? خطا رو از دست میدیم. do catch بزاریم»

**9. Every hop to main needs a reason.** A function that always updates UI is better `@MainActor` than checking the thread.
Before commenting: find which thread the caller is on (notification, network completion, SDK callback).
Severity: normal, as a question. Sample: «این همین الان روی main هست فکر کنم. async لازمه ؟»

**10. Strong self.** Stored closures, sinks, and long work need `[weak self]`. Not `UIView.animate`: it creates no cycle, do not comment.
Severity: normal and short. Sample: «add weak self»

**11. Cleanup on reuse and deinit.** Every new callback, observer, and timer is removed in `prepareForReuse`, `deinit`, or the end method.
Before commenting: read the existing cleanup; `removeObserver(self)` may already cover it.
Severity: normal; blocker if a cell shows old data. Sample: «توی reuse این observer رو برنمیداریم ؟»

**29. Repeated work must be worth repeating.** On a path that runs often (state emission, scroll, cell display, location or map update, layout), do not rebuild expensive objects, redo unchanged work, or do heavy work on the main thread. Memory must not grow without a limit.
Look for: a publisher without `removeDuplicates`; a full reload for one change; a formatter, converter or image created on each call; sorting, decoding or disk reads on main; a cache or array that only grows; an observer or map layer added again on each restart.
Before commenting: find the caller and how often it runs. A one-time path is not a finding. If the frequency is unknown, ask.
Severity: normal; blocker if memory grows without limit or the user would see it on every scroll or location update.
Sample: «این formatter با هر سل دوباره ساخته میشه / یه بار بسازیم نگهش داریم»

## Group 2: simple, not duplicated, maintainable

**12. Search before adding.** A new model, function, case, or analytics event may already exist. Name the existing one in the comment. Similar fields alone are not enough. Sample: «این رو که قبلا داشتیم»

**13. Merge identical bodies.** Cases, branches, overloads, or methods that differ by one thing. Sample: «این دو تا case بدنشون یکیه ادغامشون کن»

**14. Complexity with no gain.** A class around one subview, a pass-through function, a condition the state already guarantees. A class is good when it owns state and behaviour. Sample: «برای یه label کلاس جدا لازمه ؟»

**15. Remove comments that add nothing.** Repeats the code, tells history or why a fix was made, describes machinery elsewhere, cites a design file, or reads as AI-written. Allowed: the layout doc block from ios-swift-style, an API contract, one short line for an unclear number or algorithm.
Test each added block: not obvious from name and signature? about this line? true in six months? one sentence?
Severity: normal, never a blocker. **One comment per file.** Sample: «not necessary comment»

**16. Dead code.** Unused members, imports, parameters, commented-out code.
Before commenting: search the whole repository, including selectors, xibs, and protocol requirements. Sample: «این جایی صدا زده نمیشه»

**17. Break up crowded functions and bindings.** Logic inside a sink, closure, setter, or `didSet` becomes a named function; nested types move out. A short function called once may stay inline. Sample: «این closure خیلی بزرگ شده. یه تابع ازش دربیار»

**18. Plain `if` over a clever expression.** No ternary used to run actions, no `compactMap` over a temporary array to pick a value, no empty branch. Merging equal guards is optional. Collection transforms with `zip`, `compactMap`, `reduce` are good. Sample: «خیلی پیچوندش»

**19. Code lives on its type.** A helper that only works on `Array`, `UIImage`, or a model becomes an extension or a method there. Sample: «این میتونه extension باشه»

## Group 3: readability and style

Serious enough to comment, not enough to hold a merge on its own. Read ios-swift-style for the exact rules.

**20. Member order and MARK.** Sample: «private ها رو ببر پایین»

**21. Lowest access.** `private` when unused outside, `final` without subclasses; `private` over `fileprivate`. Check other files first. Sample: «make it private»

**22. `static` follows Apple's API.** See below.

**23. Names say what happens.** Vague `get…`, platform names, a view-like name for a number, unclear argument labels. Offer a better name or say what is unclear. Sample: «fetchData خیلی کلیه. بگو چی رو میگیره»

**24. Resources, localization, constants.** `UIImage(resource:)`; localized user text; analytics parameters from an enum; environment ids from build config. A leaked secret is a blocker. Sample: «UIImage(resource:) بزاریم»

**25. A short comment where code is unclear.** Magic numbers, bit operations, audio parameters. A well-named constant is better. Sample: «این عدد از کجا اومده ؟ یه اسم بهش بده»

**26. `self.` and blank lines.** Lowest priority; one comment per file. Sample: «self» / «remove additional WS»

**27. New warnings and stray logs.** Unused bindings, `print` outside `#if DEBUG`. Sample: «warning»

**28. MR scope and contracts.** Unrelated changes go back. A backend contract problem is raised with its owner, not worked around in the app. Sample: «این تغییر مال این MR نیست»

## Rule 22 in detail: `static`

What Apple says:

- "Type properties are useful for defining values that are universal to *all* instances" (The Swift Programming Language, Properties).
- Stored type properties are lazily initialized on first access, only once, even from several threads (same page). This is why `static let shared` with a `private init` is the singleton form ([Managing a Shared Resource Using a Singleton](https://developer.apple.com/documentation/swift/managing-a-shared-resource-using-a-singleton)).
- A type method belongs to the type; in a class, `class` instead of `static` lets subclasses override it (The Swift Programming Language, Methods).
- "Prefer methods and properties to free functions" and begin factory method names with `make` ([API Design Guidelines](https://www.swift.org/documentation/api-design-guidelines/)).

Correct, do not comment: constants shared by every instance as `static let`; a shared instance with a `private init`; factory methods; an operation on the type with no instance state; a `private static` helper (Apple gives no rule here and ios-swift-style allows it).

Comment when:

- a stored `static var` is shared mutable state;
- a static is a hidden global that code reaches for instead of an injected dependency, so it cannot be replaced in a test;
- behaviour that belongs to an instance was made static, with its state passed back in as parameters;
- `class` is used where nothing overrides it.
