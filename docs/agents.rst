RxPY for coding agents
----------------------

A short, practical guide to using RxPY (the ``reactivex`` package) correctly: when
to choose it, the few ideas that explain most of its behaviour, and the mistakes
that come up most often. Every code block on this page is executed by the test
suite, so it runs as written. A machine-readable index of the documentation is in
`llms.txt <llms.txt>`_.

When to use it, and when not to
...............................

Use RxPY when you compose **streams of events over time**: merging several sources,
combining their latest values, debouncing, windowing, retrying, timing out, and
fanning one source out to many consumers.

Prefer something else when:

* you only need ``async``/``await`` over I/O: use :mod:`asyncio` (or ``anyio``)
  directly;
* the data is synchronous and finite: use generators, comprehensions and
  :mod:`itertools`;
* you need backpressure: Rx has none. A fast producer is not slowed down by a slow
  consumer.

Install and import
..................

.. code:: console

    pip install reactivex

Requires Python 3.11 or newer. The package has one runtime dependency
(``typing-extensions``) and ships type information (``py.typed``).

.. code:: python

    import reactivex as rx
    from reactivex import operators as ops

Import the ``operators`` module as ``ops``. Do not use
``from reactivex.operators import *``: the operators ``map``, ``filter``, ``zip``,
``sum`` and others would shadow the builtins.

The model in five lines
.......................

1. An *observable* describes a stream. Building one does nothing.
2. Work starts at ``subscribe`` (or ``run``). Each subscription runs the source
   again: observables are *cold* unless you share them.
3. An observable emits zero or more values, then either completes or fails. After
   that it emits nothing more.
4. Operators return **new** observables. They never change the one you call them on.
5. Time and threads are handled by *schedulers*, not by ``sleep`` or by your own
   threads.

.. code:: python

    import reactivex as rx

    calls: list[int] = []

    def work(_: object) -> rx.Observable[int]:
        calls.append(1)
        return rx.of(1, 2, 3)

    source = rx.defer(work)
    assert calls == []        # building it ran nothing
    source.subscribe()
    source.subscribe()
    assert len(calls) == 2    # each subscription ran the source again

Two styles, same operators
..........................

Every operator is available as a **method** on ``Observable`` (fluent style) and as
a **function** in ``reactivex.operators`` that you pass to ``pipe`` (functional
style). They behave identically.

.. code:: python

    import reactivex as rx
    from reactivex import operators as ops

    words = rx.of("Alpha", "Beta", "Gamma")

    fluent = words.map(len).filter(lambda n: n >= 5)
    functional = words.pipe(ops.map(len), ops.filter(lambda n: n >= 5))

    assert fluent.to_list().run() == functional.to_list().run() == [5, 5]

**Prefer the fluent style.** The type checker infers the element type through the
chain, including the parameters of your ``lambda`` functions. Inside ``pipe``, a
bare ``lambda`` cannot see the type of the source, so use a typed function there.
Chains that mix both styles are fine.

Getting values out
..................

.. list-table::
   :header-rows: 1
   :widths: 28 72

   * - Call
     - What it does
   * - ``source.subscribe(on_next, on_error, on_completed)``
     - Starts the source and returns a ``Disposable``. Returns immediately.
   * - ``source.run()``
     - Blocks until the source completes and returns its **last** value.
   * - ``source.to_list().run()``
     - Collects every value into a list.
   * - ``await source``
     - Inside ``asyncio``: waits for completion and returns the last value.

.. code:: python

    import asyncio

    import reactivex as rx

    numbers = rx.of(1, 2, 3).map(lambda x: x * 2)

    assert numbers.run() == 6
    assert numbers.to_list().run() == [2, 4, 6]

    async def main() -> int:
        return await numbers

    assert asyncio.run(main()) == 6

``run()`` raises ``SequenceContainsNoElementsError`` if the source completes without
a value.

Errors
......

An error ends the stream. **If you subscribe without an ``on_error`` callback, the
error is re-raised**, and ``run()`` raises it too. Handle errors with an
``on_error`` callback or with an operator.

.. code:: python

    import reactivex as rx
    from reactivex import operators as ops

    failing = rx.throw(ValueError("boom"))

    assert failing.catch(rx.of("fallback")).run() == "fallback"

    seen: list[str] = []
    failing.subscribe(on_next=print, on_error=lambda e: seen.append(str(e)))
    assert seen == ["boom"]

    attempts: list[int] = []

    def flaky(_: object) -> rx.Observable[int]:
        attempts.append(1)
        if len(attempts) < 3:
            return rx.throw(ValueError("not yet"))
        return rx.of(42)

    assert rx.defer(flaky).pipe(ops.retry(3)).run() == 42

Other operators for failure: ``on_error_resume_next``, ``timeout`` and ``finally_action``.

Hot sources and sharing
.......................

A cold source (``rx.of``, ``rx.defer``, ``rx.interval``) starts afresh for every
subscriber. A ``Subject`` is a hot source: it is both an observable and an observer,
and subscribers see only what is pushed after they subscribe. To make one cold
source serve several subscribers, use ``share()`` (or ``publish()`` followed by
``connect()``).

.. code:: python

    from reactivex.subject import Subject

    subject: Subject[int] = Subject()
    doubled: list[int] = []
    subject.map(lambda x: x * 2).subscribe(doubled.append)

    subject.on_next(1)
    subject.on_next(2)
    assert doubled == [2, 4]

Time, threads and schedulers
............................

Time-based sources and operators (``timer``, ``interval``, ``delay``, ``debounce``,
``timeout``, ``buffer_with_time``) run on a *scheduler*. By default that is a
background thread, so your callbacks arrive on **that thread**.

* ``observe_on(scheduler)`` moves the **downstream** callbacks to another scheduler.
  Use it to hand results to a GUI thread or an event loop.
* ``subscribe_on(scheduler)`` moves the act of **subscribing**, and therefore the
  work of the source, to another scheduler.

.. code:: python

    import threading

    import reactivex as rx
    from reactivex import operators as ops
    from reactivex.scheduler import NewThreadScheduler

    on_worker = (
        rx.of(1, 2, 3)
        .pipe(ops.observe_on(NewThreadScheduler()))
        .map(lambda _: threading.current_thread().name != "MainThread")
        .run()
    )
    assert on_worker is True

For ``asyncio`` use ``AsyncIOScheduler`` from ``reactivex.scheduler.eventloop`` so that
timers run on your event loop:

.. code:: python

    import asyncio

    import reactivex as rx
    from reactivex.scheduler.eventloop import AsyncIOScheduler

    async def main() -> int:
        loop = asyncio.get_running_loop()
        return await rx.timer(0.01, scheduler=AsyncIOScheduler(loop))

    assert asyncio.run(main()) == 0

Subscriptions to long-lived sources (``interval``, a ``Subject``, a UI event) keep
running until you call ``dispose()`` on the returned ``Disposable``, or end the
stream with ``take(n)`` or ``take_until(other)``.

Testing without sleeping
........................

Do not test time-based code with ``time.sleep``. Use ``TestScheduler``, which runs
virtual time deterministically and records every notification with its time. See
:doc:`testing` for more.

.. code:: python

    from reactivex.testing import ReactiveTest, TestScheduler

    on_next = ReactiveTest.on_next
    on_completed = ReactiveTest.on_completed

    scheduler = TestScheduler()
    source = scheduler.create_hot_observable(
        on_next(150, 1), on_next(210, 2), on_next(220, 3), on_completed(250)
    )

    results = scheduler.start(lambda: source.map(lambda x: x * 10))

    assert results.messages == [on_next(210, 20), on_next(220, 30), on_completed(250)]

Names from other Rx libraries
.............................

RxPY follows the ReactiveX operator set and uses ``snake_case`` for names. If you
know Rx.NET or RxJS, the operators you reach for first are:

.. list-table::
   :header-rows: 1
   :widths: 30 30 40

   * - Rx.NET
     - RxJS
     - RxPY
   * - ``Select``
     - ``map``
     - ``map``
   * - ``Where``
     - ``filter``
     - ``filter``
   * - ``SelectMany``
     - ``mergeMap``
     - ``flat_map``
   * - ``Select`` + ``Switch``
     - ``switchMap``
     - ``switch_map``
   * - ``Throttle``
     - ``debounceTime``
     - ``debounce``
   * - ``Sample``
     - ``sampleTime``
     - ``sample``
   * - ``Do``
     - ``tap``
     - ``do_action`` or ``tap``
   * - ``Aggregate``
     - ``reduce``
     - ``reduce``
   * - ``StartWith``
     - ``startWith``
     - ``start_with``
   * - ``Zip``, ``CombineLatest``
     - ``zip``, ``combineLatest``
     - ``zip``, ``combine_latest`` (emit **tuples**)
   * - ``Retry``, ``Catch``
     - ``retry``, ``catchError``
     - ``retry``, ``catch``

Common mistakes
...............

* **Nothing happens.** The pipeline was built but never subscribed to. Call
  ``subscribe`` or ``run``.
* **An exception from nowhere.** An error reached a subscription with no ``on_error``.
  Add one, or use ``catch``.
* **The work runs twice.** Two subscriptions to a cold source ran it twice. Use
  ``share()`` or a ``Subject``.
* **Blocking inside a callback.** ``on_next`` runs on the source's thread. Do not
  call ``run()`` or sleep in it. Hand the value on with ``observe_on``.
* **A shadowed builtin.** ``from reactivex.operators import *`` replaces ``map``,
  ``filter`` and ``sum``. Use ``ops.``.
* **A misplaced argument.** When an operator has several optional parameters, pass
  them by keyword (``replay(buffer_size=3, window=0.5)``). RxPY does not guess
  which parameter a positional value was meant for.
* **Unbounded memory.** There is no backpressure. Bound a fast source with
  ``take``, ``sample``, ``debounce`` or ``buffer_with_time``.

Where to read more
..................

* :doc:`get_started`: a longer tutorial.
* :doc:`style_guide`: fluent and functional style in depth.
* :doc:`operators`: every operator, grouped by purpose.
* :doc:`reference`: the full API.
