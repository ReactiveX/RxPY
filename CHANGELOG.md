---
last_commit_released: 17085c488c7f768b746c8d0cabc1e47fa9fbabf8
name: reactivex
updaters:
  - command: ./scripts/shipit_bump_version.sh {version}
---

# Changelog

All notable changes to this project will be documented in this file. Starting
with version 5.0.0-rc.1, entries are generated automatically by
[EasyBuild.ShipIt](https://github.com/easybuild-org/EasyBuild.ShipIt) from
conventional-commit messages.

PyPI uses PEP 440 (`5.0.0rc1`), while ShipIt records SemVer (`5.0.0-rc.1`) in
this file; the release script normalizes between them.

## 6.3.0 - 2027-01-01

### 🐞 Bug Fixes

* *(observable)* Accept a zero delay in generate_with_relative_time (#947) ([c9da80d7](https://github.com/ReactiveX/RxPY/commit/c9da80d7dee6541e6a288eb75dc7c19beec54fe7))
* *(operators)* Keep the source active after a synchronous subscription delay (#939) ([c56a6ad2](https://github.com/ReactiveX/RxPY/commit/c56a6ad2681a1ac8bdadb94743c6f129295ad2c7))
* *(operators)* Stop the source on dispose with subscribe_on (#946) ([0f57eb4a](https://github.com/ReactiveX/RxPY/commit/0f57eb4a27382cf8384d17c122939eaf4a9e4768))
* *(operators)* Reject zero slice steps (#944) ([5a0d6d10](https://github.com/ReactiveX/RxPY/commit/5a0d6d1009b7cb118bcd903d31a53113b1c0df5a))
* *(operators)* Complete first after reentrant source notifications (#942) ([17085c48](https://github.com/ReactiveX/RxPY/commit/17085c488c7f768b746c8d0cabc1e47fa9fbabf8))

### ⚡ Performance Improvements

* *(operators)* Drain sequence_equal backlogs with a deque (#945) ([e7e28562](https://github.com/ReactiveX/RxPY/commit/e7e285622c63a535a697442fb9952e1d5126ec6c))

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/8205d2fe33f1eaa859ad0ce6c4808653ba86e7aa..17085c488c7f768b746c8d0cabc1e47fa9fbabf8)</small></strong>

## 6.2.0 - 2026-12-28

### 🚀 Features

* *(operators)* Add do_* operators for lifecycle side effects (#934) ([3ae14571](https://github.com/ReactiveX/RxPY/commit/3ae14571988c9268b16d4ece491d1b83799126ba))

### 🐞 Bug Fixes

* Create a fresh for_in iterator for each subscription (#929) ([30376780](https://github.com/ReactiveX/RxPY/commit/3037678019cb332a9155532b893ea7a4e6f29cde))
* *(observable)* Cancel pending on_error_resume_next subscriptions (#924) ([72ad9406](https://github.com/ReactiveX/RxPY/commit/72ad9406ad81ae76d6942d2af34e6d266e077d10))
* *(observable)* Return the last element for index -1 (#936) ([08604c2e](https://github.com/ReactiveX/RxPY/commit/08604c2ec8c90cf44486e0670f700809b06eb4ca))
* *(observable)* Close generators created by from_iterable when the subscription ends (#935) ([697b1f1a](https://github.com/ReactiveX/RxPY/commit/697b1f1aecf84e006a0ec89303e80b5e5858cd44))
* *(operators)* Keep values sent while a boundary closes a buffer (#922) ([5eb4f0fa](https://github.com/ReactiveX/RxPY/commit/5eb4f0fac3ca024f262ca88af2fba909df609c7c))
* *(operators)* Let interrupts stop window and buffer delivery (#927) ([e690a44a](https://github.com/ReactiveX/RxPY/commit/e690a44ae9e71070012c44749875144a8c450325))
* *(operators)* Keep values sent while window_when or window_with_time_or_count closes (#928) ([e83a2e4f](https://github.com/ReactiveX/RxPY/commit/e83a2e4ff44474cb7f73545337109a49e6fae670))
* *(operators)* Restart indexes for each map_indexed subscription (#925) ([fa9c5ec8](https://github.com/ReactiveX/RxPY/commit/fa9c5ec80a1519c2f4d97ffd9f6afe7dabad39b9))
* *(operators)* Complete sample when a finite sampler finishes first (#923) ([cd360e27](https://github.com/ReactiveX/RxPY/commit/cd360e27b888220ebde33ff46d3d77d0ff8b5959))
* *(operators)* Recheck the while_do condition on each subscription (#937) ([d1e0392f](https://github.com/ReactiveX/RxPY/commit/d1e0392f48e31c961c6b00909820b643a5eddbe8))
* *(scheduler)* Recover virtual time after an action raises (#919) ([dd4ab82e](https://github.com/ReactiveX/RxPY/commit/dd4ab82e82beab4ad1771827f9f4fbadb071dc46))

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/a01cd388b4892c2f5a2502f5415d97053d9f18eb..8205d2fe33f1eaa859ad0ce6c4808653ba86e7aa)</small></strong>

## 6.1.2 - 2026-12-11

### 🐞 Bug Fixes

* Make NotSet hashable and update type checker mention in docs (#908) ([f750de96](https://github.com/ReactiveX/RxPY/commit/f750de964b18ef30d3dae76f6031c47239345dd1))
* Forget one-shot wx timers once they fire (#909) ([39310dad](https://github.com/ReactiveX/RxPY/commit/39310dada3453c6983f9efe29691f102af582397))
* Expose subject_factory and mapper in fluent multicast (#911) ([2081c3da](https://github.com/ReactiveX/RxPY/commit/2081c3da54f9c7a35050aaf964e2d998c4580fec))
* *(operators)* Keep a window open when a count-window subscriber raises (#898) ([4c00d001](https://github.com/ReactiveX/RxPY/commit/4c00d0013f80fb2778c96817c3ce7703cd88f0fd))
* *(operators)* Serialize reentrant count-window notifications (#888) ([2d6a1c90](https://github.com/ReactiveX/RxPY/commit/2d6a1c90c5b0c61e4985da8a65cb60d8807c1c03))
* *(operators)* 将迭代器读取错误交给订阅者处理 (#889) ([47270147](https://github.com/ReactiveX/RxPY/commit/472701476dcf2850e0343c2261ae2800da8d289a))

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/f73bd11c64c997ddc7265ea54ee7f9e1d562eff6..a01cd388b4892c2f5a2502f5415d97053d9f18eb)</small></strong>

## 6.1.1 - 2026-11-15

### 🐞 Bug Fixes

* Restart dead EventLoopScheduler thread (#828) ([f73bd11c](https://github.com/ReactiveX/RxPY/commit/f73bd11c64c997ddc7265ea54ee7f9e1d562eff6))
* *(from_iterable)* Do not swallow exceptions thrown by downstream observers (#869) ([e4574be1](https://github.com/ReactiveX/RxPY/commit/e4574be1ff572bef32defe521a2a526c5ee689e0))

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/44f68588f7f1b7b04ee9c55b83c7b3ef8aaa96b5..f73bd11c64c997ddc7265ea54ee7f9e1d562eff6)</small></strong>

## 6.1.0 - 2026-10-24

### 🚀 Features

* *(operators)* Add zip_latest (#711) ([92b8293c](https://github.com/ReactiveX/RxPY/commit/92b8293cfee1d70268ceeef9cfc2b28fcd7c0152))

### 🐞 Bug Fixes

* Use identity for with_latest_from readiness (#856) ([8283fced](https://github.com/ReactiveX/RxPY/commit/8283fcede9bbf61c1b0f8f1152438d848df3546b))
* Drain bounded merge subscriptions without recursion (#857) ([ff5ddae9](https://github.com/ReactiveX/RxPY/commit/ff5ddae92e9ae8e8b90d05189598045b5004be58))
* *(observable)* Release using resources when subscription raises (#851) ([aba9634c](https://github.com/ReactiveX/RxPY/commit/aba9634c5b5304db6ed2b405ea3a3db6666c597b))
* *(observable)* Isolate and complete callback subscriptions (#852) ([808cca54](https://github.com/ReactiveX/RxPY/commit/808cca547b9ff56fd2201ef1f36a069b80410f78))
* *(observable)* Isolate recovery source iterators per subscription (#849) ([4aa2dc92](https://github.com/ReactiveX/RxPY/commit/4aa2dc92035c31d190c05dcca703c254e6bfd6e3))
* *(operators)* Terminate window on closing mapper failure (#843) ([8d10d7e5](https://github.com/ReactiveX/RxPY/commit/8d10d7e5e69ae11a7b46ba629be38e0821c418be))
* *(operators)* Snapshot groups during terminal fanout (#844) ([0f6d183a](https://github.com/ReactiveX/RxPY/commit/0f6d183a7f82e7ff36cb2d7ce64a412753c26fac))
* *(operators)* Keep sequence comparer arguments in source order (#854) ([668b59ee](https://github.com/ReactiveX/RxPY/commit/668b59ee5defbc6117ff8d38ce87fa2ec276a0a0))
* *(operators)* Create zip iterable iterator per subscription (#855) ([c987a150](https://github.com/ReactiveX/RxPY/commit/c987a150d4dfa33f7ebf6c7ce653df675bdb45d0))
* *(operators)* Preserve pending debounce values during reentrant delivery (#847) ([aa3de73e](https://github.com/ReactiveX/RxPY/commit/aa3de73ee73d74b9f7cbea902da9cad356f75374))
* *(operators)* Latch timeout before subscribing to fallback (#846) ([2d59bab1](https://github.com/ReactiveX/RxPY/commit/2d59bab16057c6688ade39eac387f26e64affe5a))
* *(operators)* Snapshot join recipients before callback fanout (#848) ([6957eba5](https://github.com/ReactiveX/RxPY/commit/6957eba505150a009766a0ca2c7c976843d8dc6b))
* *(operators)* Release each mapped delay only once (#845) ([2a509d91](https://github.com/ReactiveX/RxPY/commit/2a509d916e84e8ec281c049df46e6e7d4c5c7f64))
* *(operators)* Preserve source-relative mixed slice bounds (#853) ([717d0f34](https://github.com/ReactiveX/RxPY/commit/717d0f347455b2893b143e00ef0da73896ec351b))

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/d009aa11b192f98662d544567997fd96a70af7fd..44f68588f7f1b7b04ee9c55b83c7b3ef8aaa96b5)</small></strong>

## 6.0.0 - 2026-10-16

### 🏗️ Breaking changes

* Drop Python 3.10 and support Python 3.15 (#836) ([3a3a1da5](https://github.com/ReactiveX/RxPY/commit/3a3a1da5197fab721eb29f47b1f83be0109518ca))

### 🚀 Features

* *(operators)* Add concat_all and complete operator index (#837) ([89d8b298](https://github.com/ReactiveX/RxPY/commit/89d8b298e812d7db083c87245db3d0580216a38b))

### 🐞 Bug Fixes

* *(docs)* Restore Read the Docs build (#838) ([9595a7b3](https://github.com/ReactiveX/RxPY/commit/9595a7b3990171e5c771d659c6140df091202329))
* *(notification)* Compare OnNext payloads by value (#831) ([591396ac](https://github.com/ReactiveX/RxPY/commit/591396ac86380b2af4c968294cecbcae16e17099))
* *(operators)* Synchronize window_with_time_or_count (#812) ([50e613bc](https://github.com/ReactiveX/RxPY/commit/50e613bc9467af6ae08c528085857bca3a0397f3))
* *(operators)* Route distinct comparer failures to on_error (#833) ([42d3698d](https://github.com/ReactiveX/RxPY/commit/42d3698df4b729dda74eeeb7105f6222c13c3d6a))
* *(operators)* Preserve None values in skip_last (#835) ([34d125f3](https://github.com/ReactiveX/RxPY/commit/34d125f300998ca80d7832249701560adfa2e9d8))
* *(operators)* Preserve fallback scheduler after timeout completion (#834) ([2d0321ae](https://github.com/ReactiveX/RxPY/commit/2d0321ae1da20f73f0b9e30ddf134f996b835761))

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/b286407307ace6670f6f0072a8438bc912165d43..d009aa11b192f98662d544567997fd96a70af7fd)</small></strong>

## 5.1.0 - 2026-07-27

### 🚀 Features

* *(operators)* Add tap as an alias for do_action (#804) ([95c54ac3](https://github.com/ReactiveX/RxPY/commit/95c54ac3652aed2bf78035c9846cb5867ee58172))

### 🐞 Bug Fixes

* *(gtk)* Call gi.require_version before importing gi.repository (#749) ([2b9e3f33](https://github.com/ReactiveX/RxPY/commit/2b9e3f338246acb7b0037c2a2d9b0882a980ce62))
* *(operators)* Accept concurrent.futures.Future wherever futures are accepted (#806) ([19da6ac1](https://github.com/ReactiveX/RxPY/commit/19da6ac1487e97bb973fcc4dafc69cee4a1e12a7))
* *(scheduler)* Use wall clock time for now() in event loop schedulers (#809) ([361951c7](https://github.com/ReactiveX/RxPY/commit/361951c7237ae100f33f81e89144935adb281509))

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/10ccc0a3deba0d004a8f9b6079802ffdb73d1edd..b286407307ace6670f6f0072a8438bc912165d43)</small></strong>

## 5.0.0 - 2026-07-20

### 🐞 Bug Fixes

* *(scripts)* Keep uv.lock in sync and scope the version sed to [project] (#802) ([10ccc0a3](https://github.com/ReactiveX/RxPY/commit/10ccc0a3deba0d004a8f9b6079802ffdb73d1edd))

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/915311e3e002b933f2eb4d59c9eac1cab327ff78..10ccc0a3deba0d004a8f9b6079802ffdb73d1edd)</small></strong>

## 5.0.0-rc.2 - 2026-07-20

### 🐞 Bug Fixes

* *(operators)* Reset retry budget per subscription to fix retry+repeat (#765) ([c3f19d5e](https://github.com/ReactiveX/RxPY/commit/c3f19d5e83403f70d44331daf0b5a86d410f76d4))

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/2975deb528c9eec73c76cf8bb53fc8780f31de45..915311e3e002b933f2eb4d59c9eac1cab327ff78)</small></strong>

## 5.0.0-rc.1 - 2026-04-20

<strong><small>[View changes on Github](https://github.com/ReactiveX/RxPY/compare/8b59bc7394f1b6a8a78e2fc4b5efe200d4f47f89..2975deb528c9eec73c76cf8bb53fc8780f31de45)</small></strong>

- Typing: Added `Action` and `StartableFactory` to `reactivex.typing.__all__`,
  making them part of the explicit public API surface.
- Docs: Added missing docstring to `on_error_resume_next` operator.
- Operators: Fixed scheduler forwarding in `pairwise`, `to_marbles`, and
  `delay_with_mapper` (subscription-delay path). These operators now pass the
  `scheduler` argument through to `source.subscribe(...)` and, in the case of
  `delay_with_mapper`, to the subscription-delay observable, consistent with
  all other pipeable operators. Closes #480 (partial — the operators listed
  in the issue that were not yet fixed).
- CI: Skip `tests/test_scheduler/test_mainloop/test_tkinterscheduler.py` on
  PyPy (all platforms). The module creates a Tk root at import time; PyPy's
  `_tkinter` finalizer calls `threading.notify_all` during interpreter
  shutdown and aborts the xdist worker, failing whichever unrelated test
  was running. Previously guarded only on macOS+PyPy.
- Fix: `reactivex.timer(duetime, period)` now correctly resets the initial
  delay on each resubscription (e.g. via `repeat()`). Previously `nonlocal
  duetime` in the subscribe closure mutated the shared outer variable so
  subsequent subscriptions would use the stale absolute time computed by the
  first subscription, causing the timer to fire immediately instead of waiting
  for `duetime`. Fixes #697.
- Testing: Fixed pyright strict-mode type errors in `tests/test_subject/` (added type
  annotations to closure containers, callback function parameters, and narrowed `None`
  checks). Removed `tests/test_subject/` from the pyright exclude list.
- Testing: Fixed ruff lint issues in `tests/test_scheduler/` (import ordering,
  f-string upgrades, `object` base class removal) and removed it from the
  ruff exclude list. `tests/test_subject/` also removed from the ruff exclude
  list as it already passed all checks.
- Testing: Fixed pyright (standard-mode) type errors in `tests/test_scheduler/`:
  corrected `@classmethod` overrides of `VirtualTimeScheduler.add`,
  fixed `[None]`-typed list variables, updated optional-import suppression
  comments (`# type: ignore[import-untyped]`), narrowed callback parameter
  types, and aligned `ScheduledItemTestScheduler` method signatures with the
  `Scheduler` base class.
- CI: Standardised `actions/setup-python` to `@v5` across all workflow jobs.

## 5.0.0-alpha.2

- Documentation header formatting fixes.

## 5.0.0-alpha.1

- **Fluent method chaining** — operators are now available as methods on
  `Observable` in addition to the existing `pipe()` style. Both work
  interchangeably and can be mixed freely. Implemented via eleven category
  mixins (transformation, filtering, combination, error handling,
  windowing/buffering, multicasting, etc.). Zero breaking changes from 4.x —
  all existing `pipe()`-based code continues to work. (#743)
- Migrated project tooling from Poetry to `uv`.
- Replaced Black + isort with Ruff for formatting and linting.
- Dropped Python 3.8; added support for Python 3.11, 3.12, 3.13.
- Added `scheduler` parameter to `run()` for consistent scheduling control.
- Fixed `subscribe_on` not forwarding scheduler to the source. Thanks to
  @MainRo
- Minor internal: renamed `ReplaySubject.window` to `ReplaySubject._window`
  to free the `window` name for the new method.

## 4.0.0

- Renamed the distribution from `rx` to `reactivex` (`pip install reactivex`).
- Flattened the package: `Observable` and operators now live at the top level
  (`rx.core` gone).
- Raised minimum Python to 3.7.
- Full pyright-strict type coverage; `disallow_untyped_defs` enforced.
- Migrated from `setup.py` to Poetry.
- Improved scheduler type annotations and asyncio thread-safety.
- Internal operators renamed with a leading underscore (`_map`, `_filter`,
  etc.).
- Marble-diagram documentation added for every operator.
- Test scheduler and marble-testing improvements. Thanks to @MainRo

## 3.0.0

- Replaced method chaining with a pipe-based functional API as the
  recommended style.
- Dropped Python 2 support; Python 3.6+ only.
- Renamed the `concurrency` package to `scheduler`; split mainloop and
  eventloop schedulers into their own modules.
- Simplified variadic operator signatures (`amb`, `combine_latest`, `concat`,
  `merge`, `on_error_resume_next`, `catch`, `zip`) — the leading `Iterable`
  argument is gone.
- Removed `result_mapper` from `join`, `group_join`, `zip`, `generate`.
- Added comprehensive type hints and a `py.typed` marker (PEP 561).
- Collapsed `AnonymousObservable` into `Observable`.
- Renamed `catch_exception` to `catch`.
- Added `TrampolineScheduler` and priority-queue scheduler improvements.
- Replaced the blocking observable with a single `run()` function.

## 2.0.0-alpha

- Extension methods and extension class methods have been removed. This
  makes it much easier for editors and IDEs to validate the code and
  perform code completion.
- Python 3.6+ only with type hints
- Google docstring style.

## 1.5.0

- Refactored virtual time scheduling. Fixes #95. Thanks to @djarb
- Fixed Visual Studio project files and moved to ide folder.
- Remove timer operations from base `SchedulerBase` class.
- Scheduler.now is now a property to align with Rx.NET
- Bugfix for periodic scheduling. Fixes #91. Thanks to @frederikaalund
- Demonize all threads in `TimeoutScheduler`. Fixes #90
- Enable subscription with duck-typed observer.
- Added new core module. Observable, Observer, Scheduler and Disposable
  are now ABCs.
- Synced backpressure with RxJS to fix #87
- Do not overwrite scheduler keyword arg. Fixes #85. Thanks to @rjayatilleka
- Added async iterator example.
- Added support for awaiting observables
- Fixed issue #83 with `int + datetime.datetime` in timer.py. Thanks to @AlexMost

## 1.2.6

- Fixes for TwistedScheduler raising AlreadyCalled error #78. Thanks to
  @mchen402 and @jcwilson.
- Use CurrentThreadScheduler as default for just/return_value. Fixes #76

## 1.2.5

- Added wxscheduler.py for use with wxPython applications thanks to
  @bosonogi
- Added eventletscheduler.py for use with Eventlet thanks to @jalandip
- Protect generators that are not thread safe. Fixes #71

## 1.2.4

- Threads are now daemonic by default. Thus they will exit if parent
  thread exits which should probably be what most people want.
- Fix for recursive scheduling, thanks to @smeder
- Fix for NewThreadScheduler. Now uses EventLoopScheduler to make sure
  scheduled actions by scheduled actions happens on the same thread.
- Uses shields.io to uniformize and fix the badges, thanks to @DavidJFelix

## 1.2.3

- Fix optional parameter in `delay_subscription`. Thanks to @angelsanz.
- Simplified `adapt_call` in `util.py` which makes higher order functions
  accept more forms of callables.
- Fix for Python 2.7 in `timeflies_qt.py`.

## 1.2.2

- Added Qt mainloop scheduler thanks to @jdreaver.
- Bugfix, wse `threading.RLock` instead of `threading.Lock` since
  `BehaviorSubject` may share lock with "child" operator at subscribe
  time. Fixes #50

## 1.2.1

- Fix to preserve the original error message for exceptions #44, thanks
  to @hangtwenty
- Fixed bug in `combine_latest()`. Fixes #48.
- Added `to_marbles()` and `from_marbles()`. Available from module
  `rx.testing.marbles`.
- Added [Getting Started](https://github.com/ReactiveX/RxPY/blob/master/notebooks/Getting%20Started.ipynb)
  IPython Notebook.
- Added `share()` as alias for `publish().ref_count()`.
- Added error handling example at https://github.com/ReactiveX/RxPY/blob/master/examples/errors/failing.py

## 1.2.0

- Removed impl. of `merge_observable` and made it an alias of `merge_all`
- Bugfix for #40. Every subscription needs it's own iterator in `from_()`.
  Thanks to @hangtwenty.
- Bugfix in `from_string()` debug method.
- Added `TkInterScheduler.schedule_periodic()` thanks to @pillmuncher. #39
- Bugfix for #35. Refactored `zip_array` to use `zip` instead.
- AsyncIOScheduler now works with Python-2.7 and Trollius. Fixes #37
  thanks to @hangtwenty.
- Added `with_latest_from` extension method #34. Thanks to @pillmuncher.

## 1.1.0

- Transducers via `Observable.transduce()`
- `adapt_call` no longer requires the inspect module
- Support callable instance, instance method, and class method for `adapt_call`
  thanks to @succhiello.
- Added example using concurrent futures for compute-intensive task
  parallelization, thanks to @38elements.
- Got chess example working again under Python 2.7 thansks to @enobayram.
- Added example for async generator.
- Many PEP 8 fixes.

## 1.0.0

- Fixed bug in ScheduledDisposable#dispose. Only dispose if not disposed
- Fixed typo in `Pattern#_and`. Should be `Pattern#and_`
- Fixed bug. Replaced push with append  in controlledsubject.py
- Refeactored `observer_from_notifier` to `Observer.from_notification`
- Added missing rx.linq.observable.blocking from setup.py
- Added missing rx.joins from setup.py
- Removed some non git files files that were added to the package by accident
- Added `Observable#to_iterable()`
- Fixed examples. Use `debounce` instead of `throttle`
- Fixed wrong aliases for `select_switch`.
- Added join patterns. `Observable.when` and `Observable#and_`
- Added `BlockingObservable`and operators `for_each` and `to_iterable`
- Started adding docstrings as reStructuredText in order for PyCharm to infer
  types. Operators will eventually be converted to new syntax
- Refactored operators to use C# like extensionmethods using function decorators
- More PEP8 alignment

## 0.15.0

- Python slicing and indexing of observables. Thus you can write xs[1:-1:2]
- Aligned backpressure with RxJS
- Renamed all `select()` to `map()` and `where()` to `map()`
- `from_` is now an alias for `from_iterable`. Removed `from_array`
- Fixes for `flat_map`/`flat_map`. Selector may return iterable

## 0.14.0

- Made `ScheduledObserver` thread safe
- Thread safe handling for `take_while` and `group_join`
- Removed dependecy on six (https://pythonhosted.org/six/)
- Added support for IronPython (by removing six)
- Aggregate is now an alias for reduce

## 0.13.0

- Aligning throttle type operator naming with RxJS and RxJava
- Added `throttle_last()` as alias for `sample()`
- Renamed `throttle()` to `debounce()` and added `throttle_with_timeout()` as
  alias
- Renamed `any()` to `some()`
- Simplified `sequence_equal()`
- Bugfix for `take()` when no count given
- Removed internal operator `final_value()` which did exactly the same as
  `last()`
- Added `to_iterable()` as alias to `to_list()`
- Added `throttle_first()`
