"""Every operator must give each subscription its own state.

Each case builds one observable and subscribes to it twice. The second
subscription must see exactly what a first subscription to a newly built
observable sees at the same virtual time.
"""

import inspect
from collections.abc import Callable
from operator import add
from typing import Any

import pytest

import reactivex as rx
from reactivex import Observable
from reactivex import operators as ops
from reactivex.disposable import SerialDisposable
from reactivex.observer import Observer
from reactivex.subject import Subject
from reactivex.testing import ReactiveTest, Recorded, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed

Source = Observable[Any]
Build = Callable[[Source, TestScheduler], Source]


def even(x: int) -> bool:
    return x % 2 == 0


def small(x: int) -> bool:
    return x < 3


def small_indexed(x: int, index: int) -> bool:
    return x + index < 4


def after(duration: float) -> Callable[..., Source]:
    """Create a mapper to a new timer, whatever it is called with."""
    return lambda *_: rx.timer(duration)


def nothing(*_: object) -> None:
    pass


def failing(source: Source) -> Source:
    return source.pipe(ops.concat(rx.throw(ValueError("failed"))))


def pairs(source: Source) -> Source:
    return source.pipe(ops.pairwise())


def flatten(windows: Source) -> Source:
    """Turn a sequence of windows into a sequence of (index, list)."""
    return windows.pipe(
        ops.flat_map_indexed(
            lambda window, index: window.pipe(
                ops.to_list(), ops.map(lambda values: (index, values))
            )
        )
    )


# The source emits 1, 2, 3, 4 at 10, 20, 30, 40 and completes at 50. Name a
# second case for the same operator "operator:variant".
OPERATORS: dict[str, Build] = {
    "all": lambda s, _: s.pipe(ops.all(small)),
    "amb": lambda s, _: s.pipe(ops.amb(rx.timer(5))),
    "as_observable": lambda s, _: s.pipe(ops.as_observable()),
    "average": lambda s, _: s.pipe(ops.average()),
    "buffer": lambda s, _: s.pipe(ops.buffer(rx.interval(15))),
    "buffer_toggle": lambda s, _: s.pipe(ops.buffer_toggle(rx.interval(15), after(12))),
    "buffer_when": lambda s, _: s.pipe(ops.buffer_when(after(15))),
    "buffer_with_count": lambda s, _: s.pipe(ops.buffer_with_count(2, 1)),
    "buffer_with_time": lambda s, _: s.pipe(ops.buffer_with_time(25, 15)),
    "buffer_with_time_or_count": lambda s, _: s.pipe(
        ops.buffer_with_time_or_count(25, 2)
    ),
    "catch": lambda s, _: failing(s).pipe(ops.catch(rx.of(9))),
    "catch:handler": lambda s, _: failing(s).pipe(ops.catch(lambda _e, _s: rx.of(9))),
    "combine_latest": lambda s, _: s.pipe(ops.combine_latest(s)),
    "concat": lambda s, _: s.pipe(ops.concat(s, rx.of(9))),
    "concat_all": lambda s, _: s.pipe(ops.map(after(15)), ops.concat_all()),
    "concat_map": lambda s, _: s.pipe(ops.concat_map(after(15))),
    "contains": lambda s, _: s.pipe(ops.contains(3)),
    "count": lambda s, _: s.pipe(ops.count()),
    "count:predicate": lambda s, _: s.pipe(ops.count(even)),
    "debounce": lambda s, _: s.pipe(ops.debounce(5)),
    "default_if_empty": lambda s, _: s.pipe(ops.skip(9), ops.default_if_empty(0)),
    "delay": lambda s, _: s.pipe(ops.delay(7)),
    "delay_subscription": lambda s, _: s.pipe(ops.delay_subscription(7)),
    "delay_with_mapper": lambda s, _: s.pipe(
        ops.delay_with_mapper(rx.timer(3), after(7))
    ),
    "dematerialize": lambda s, _: s.pipe(ops.materialize(), ops.dematerialize()),
    "distinct": lambda s, _: s.pipe(ops.distinct(even)),
    "distinct_until_changed": lambda s, _: s.pipe(ops.distinct_until_changed(small)),
    "do": lambda s, _: s.pipe(ops.do(Observer())),
    "do_action": lambda s, _: s.pipe(ops.do_action(nothing)),
    "do_after_next": lambda s, _: s.pipe(ops.do_after_next(nothing)),
    "do_after_terminate": lambda s, _: s.pipe(ops.do_after_terminate(nothing)),
    "do_on_dispose": lambda s, _: s.pipe(ops.do_on_dispose(nothing)),
    "do_on_subscribe": lambda s, _: s.pipe(ops.do_on_subscribe(nothing)),
    "do_on_terminate": lambda s, _: s.pipe(ops.do_on_terminate(nothing)),
    # The conditions depend on the time only, and end after one more round.
    "do_while": lambda s, scheduler: s.pipe(
        ops.do_while(lambda _: scheduler.clock % 100 == 50)
    ),
    "element_at": lambda s, _: s.pipe(ops.element_at(2)),
    "element_at_or_default": lambda s, _: s.pipe(ops.element_at_or_default(9, 0)),
    "exclusive": lambda s, _: s.pipe(ops.map(after(15)), ops.exclusive()),
    "expand": lambda s, _: s.pipe(
        ops.expand(lambda x: rx.of(x * 2) if x < 8 else rx.empty())
    ),
    "filter": lambda s, _: s.pipe(ops.filter(even)),
    "filter_indexed": lambda s, _: s.pipe(ops.filter_indexed(small_indexed)),
    "finally_action": lambda s, _: s.pipe(ops.finally_action(nothing)),
    "find": lambda s, _: s.pipe(ops.find(lambda x, _i, _s: x == 3)),
    "find_index": lambda s, _: s.pipe(ops.find_index(lambda x, _i, _s: x == 3)),
    "first": lambda s, _: s.pipe(ops.first(even)),
    "first_or_default": lambda s, _: s.pipe(ops.first_or_default(lambda x: x > 9, 0)),
    "flat_map": lambda s, _: s.pipe(ops.flat_map(after(15))),
    "flat_map:iterable": lambda s, _: s.pipe(ops.flat_map([7, 8])),
    "flat_map_indexed": lambda s, _: s.pipe(
        ops.flat_map_indexed(lambda x, i: rx.of((x, i)))
    ),
    "flat_map_latest": lambda s, _: s.pipe(ops.flat_map_latest(after(5))),
    "fork_join": lambda s, _: s.pipe(ops.fork_join(s)),
    "group_by": lambda s, _: flatten(s.pipe(ops.group_by(even))),
    "group_by_until": lambda s, _: flatten(
        s.pipe(ops.group_by_until(even, None, after(15)))
    ),
    "group_join": lambda s, _: flatten(
        s.pipe(ops.group_join(s, after(15), after(15)), ops.map(lambda pair: pair[1]))
    ),
    "ignore_elements": lambda s, _: s.pipe(ops.ignore_elements()),
    "is_empty": lambda s, _: s.pipe(ops.is_empty()),
    "join": lambda s, _: s.pipe(ops.join(s, after(15), after(15))),
    "last": lambda s, _: s.pipe(ops.last(small)),
    "last_or_default": lambda s, _: s.pipe(ops.last_or_default(0, lambda x: x > 9)),
    "map": lambda s, _: s.pipe(ops.map(lambda x: x + 1)),
    "map_indexed": lambda s, _: s.pipe(ops.map_indexed(lambda x, i: (x, i))),
    "materialize": lambda s, _: s.pipe(ops.materialize(), ops.map(str)),
    "max": lambda s, _: s.pipe(ops.max()),
    "max_by": lambda s, _: s.pipe(ops.max_by(small)),
    "merge": lambda s, _: s.pipe(ops.merge(s)),
    "merge:max_concurrent": lambda s, _: s.pipe(
        ops.map(after(15)), ops.merge(max_concurrent=2)
    ),
    "merge_all": lambda s, _: s.pipe(ops.map(after(15)), ops.merge_all()),
    "min": lambda s, _: s.pipe(ops.min()),
    "min_by": lambda s, _: s.pipe(ops.min_by(small)),
    "multicast": lambda s, _: s.pipe(
        ops.multicast(
            subject_factory=lambda _: Subject(), mapper=lambda xs: xs.pipe(ops.zip(xs))
        )
    ),
    "observe_on": lambda s, scheduler: s.pipe(ops.observe_on(scheduler)),
    "on_error_resume_next": lambda s, _: failing(s).pipe(ops.on_error_resume_next(s)),
    "pairwise": lambda s, _: s.pipe(ops.pairwise()),
    "partition": lambda s, _: rx.merge(*s.pipe(ops.partition(even))),
    "partition_indexed": lambda s, _: rx.merge(
        *s.pipe(ops.partition_indexed(small_indexed))
    ),
    "pluck": lambda s, _: s.pipe(ops.map(lambda x: {"key": x}), ops.pluck("key")),
    "pluck_attr": lambda s, _: s.pipe(ops.pluck_attr("real")),
    "publish": lambda s, _: s.pipe(ops.publish(lambda xs: xs.pipe(ops.zip(xs)))),
    "publish_value": lambda s, _: s.pipe(
        ops.publish_value(0, lambda xs: xs.pipe(ops.zip(xs)))
    ),
    "reduce": lambda s, _: s.pipe(ops.reduce(add)),
    "reduce:seed": lambda s, _: s.pipe(ops.reduce(add, 10)),
    "ref_count": lambda s, _: s.pipe(ops.publish(), ops.ref_count()),
    "repeat": lambda s, _: s.pipe(ops.repeat(2)),
    "repeat:infinite": lambda s, _: s.pipe(ops.repeat(), ops.take(6)),
    "replay": lambda s, scheduler: s.pipe(
        ops.replay(2, mapper=lambda xs: xs.pipe(ops.zip(xs)), scheduler=scheduler)
    ),
    "retry": lambda s, _: failing(s).pipe(ops.retry(2)),
    "retry:infinite": lambda s, _: failing(s).pipe(ops.retry(), ops.take(6)),
    "sample": lambda s, _: s.pipe(ops.sample(15)),
    "sample:observable": lambda s, _: s.pipe(ops.sample(rx.interval(15))),
    "scan": lambda s, _: s.pipe(ops.scan(add)),
    "scan:seed": lambda s, _: s.pipe(ops.scan(add, 10)),
    "sequence_equal": lambda s, _: s.pipe(ops.sequence_equal(s)),
    "sequence_equal:iterable": lambda s, _: s.pipe(ops.sequence_equal([1, 2, 3, 4])),
    "share": lambda s, _: s.pipe(ops.share()),
    "single": lambda s, _: s.pipe(ops.single(lambda x: x == 3)),
    "single_or_default": lambda s, _: s.pipe(ops.single_or_default(lambda x: x > 9, 0)),
    "single_or_default_async": lambda s, _: s.pipe(
        ops.skip(9), ops.single_or_default_async(True, 0)
    ),
    "skip": lambda s, _: s.pipe(ops.skip(2)),
    "skip_last": lambda s, _: s.pipe(ops.skip_last(2)),
    "skip_last_with_time": lambda s, _: s.pipe(ops.skip_last_with_time(15)),
    "skip_until": lambda s, _: s.pipe(ops.skip_until(rx.timer(15))),
    "skip_until_with_time": lambda s, _: s.pipe(ops.skip_until_with_time(15)),
    "skip_while": lambda s, _: s.pipe(ops.skip_while(small)),
    "skip_while_indexed": lambda s, _: s.pipe(ops.skip_while_indexed(small_indexed)),
    "skip_with_time": lambda s, _: s.pipe(ops.skip_with_time(15)),
    "slice": lambda s, _: s.pipe(ops.slice(0, 4, 2)),
    "slice:negative": lambda s, _: s.pipe(ops.slice(-3, 3)),
    "some": lambda s, _: s.pipe(ops.some(even)),
    "starmap": lambda s, _: pairs(s).pipe(ops.starmap(add)),
    "starmap_indexed": lambda s, _: pairs(s).pipe(
        ops.starmap_indexed(lambda a, b, i: (a, b, i))
    ),
    "start_with": lambda s, _: s.pipe(ops.start_with(8, 9)),
    "subscribe_on": lambda s, scheduler: s.pipe(ops.subscribe_on(scheduler)),
    "sum": lambda s, _: s.pipe(ops.sum()),
    "switch_latest": lambda s, _: s.pipe(ops.map(after(5)), ops.switch_latest()),
    "switch_map": lambda s, _: s.pipe(ops.switch_map(after(5))),
    "switch_map_indexed": lambda s, _: s.pipe(
        ops.switch_map_indexed(lambda x, i: rx.of((x, i)))
    ),
    "take": lambda s, _: s.pipe(ops.take(2)),
    "take_last": lambda s, _: s.pipe(ops.take_last(2)),
    "take_last_buffer": lambda s, _: s.pipe(ops.take_last_buffer(2)),
    "take_last_with_time": lambda s, _: s.pipe(ops.take_last_with_time(25)),
    "take_until": lambda s, _: s.pipe(ops.take_until(rx.timer(25))),
    "take_until_with_time": lambda s, _: s.pipe(ops.take_until_with_time(25)),
    "take_while": lambda s, _: s.pipe(ops.take_while(small)),
    "take_while_indexed": lambda s, _: s.pipe(ops.take_while_indexed(small_indexed)),
    "take_with_time": lambda s, _: s.pipe(ops.take_with_time(25)),
    "tap": lambda s, _: s.pipe(ops.tap(nothing)),
    "throttle_first": lambda s, _: s.pipe(ops.throttle_first(15)),
    "throttle_with_mapper": lambda s, _: s.pipe(ops.throttle_with_mapper(after(5))),
    "throttle_with_timeout": lambda s, _: s.pipe(ops.throttle_with_timeout(5)),
    "time_interval": lambda s, _: s.pipe(ops.time_interval()),
    "timeout": lambda s, _: s.pipe(ops.timeout(5, rx.of(9))),
    "timeout_with_mapper": lambda s, _: s.pipe(
        ops.timeout_with_mapper(rx.timer(15), after(5), rx.of(9))
    ),
    "timestamp": lambda s, _: s.pipe(ops.timestamp()),
    "to_dict": lambda s, _: s.pipe(ops.to_dict(str)),
    "to_iterable": lambda s, _: s.pipe(ops.to_iterable(), ops.map(list)),
    "to_list": lambda s, _: s.pipe(ops.to_list()),
    "to_marbles": lambda s, scheduler: s.pipe(ops.to_marbles(10, scheduler)),
    "to_set": lambda s, _: s.pipe(ops.to_set()),
    "while_do": lambda s, scheduler: s.pipe(
        ops.while_do(lambda _: scheduler.clock % 100 < 50)
    ),
    "window": lambda s, _: flatten(s.pipe(ops.window(rx.interval(15)))),
    "window_toggle": lambda s, _: flatten(
        s.pipe(ops.window_toggle(rx.interval(15), after(12)))
    ),
    "window_when": lambda s, _: flatten(s.pipe(ops.window_when(after(15)))),
    "window_with_count": lambda s, _: flatten(s.pipe(ops.window_with_count(2, 1))),
    "window_with_time": lambda s, _: flatten(s.pipe(ops.window_with_time(25, 15))),
    "window_with_time_or_count": lambda s, _: flatten(
        s.pipe(ops.window_with_time_or_count(25, 2))
    ),
    "with_latest_from": lambda s, _: s.pipe(ops.with_latest_from(rx.interval(15))),
    "zip": lambda s, _: s.pipe(ops.zip(s)),
    "zip_latest": lambda s, _: s.pipe(ops.zip_latest(s)),
    "zip_with_iterable": lambda s, _: s.pipe(ops.zip_with_iterable([7, 8, 9])),
    "zip_with_list": lambda s, _: s.pipe(ops.zip_with_list([7, 8, 9])),
}

FACTORIES: dict[str, Build] = {
    "amb": lambda s, _: rx.amb(s, rx.timer(5)),
    "case": lambda s, _: rx.case(lambda: 1, {1: s}),
    "catch": lambda s, _: rx.catch(failing(s), s),
    "catch_with_iterable": lambda s, _: rx.catch_with_iterable([failing(s), s]),
    "combine_latest": lambda s, _: rx.combine_latest(s, s),
    "concat": lambda s, _: rx.concat(s, s),
    "concat_with_iterable": lambda s, _: rx.concat_with_iterable([s, s]),
    "create": lambda s, _: rx.create(
        lambda observer, scheduler: s.subscribe(observer, scheduler=scheduler)
    ),
    "defer": lambda s, _: rx.defer(lambda _: s),
    "empty": lambda _s, _: rx.empty(),
    "for_in": lambda s, _: rx.for_in([1, 2], lambda _: s),
    "fork_join": lambda s, _: rx.fork_join(s, s),
    "from_": lambda _s, _: rx.from_([1, 2]),
    "from_callable": lambda _s, _: rx.from_callable(lambda: 1),
    "from_callback": lambda _s, _: rx.from_callback(lambda callback: callback(1))(),
    "from_iterable": lambda _s, _: rx.from_iterable([1, 2]),
    "from_list": lambda _s, _: rx.from_list([1, 2]),
    "from_marbles": lambda _s, _: rx.from_marbles("--1--2--|", timespan=10),
    "cold": lambda _s, _: rx.cold("--1--2--|", timespan=10),
    "generate": lambda _s, _: rx.generate(0, small, lambda x: x + 1),
    "generate_with_relative_time": lambda _s, _: rx.generate_with_relative_time(
        0, small, lambda x: x + 1, lambda _: 10
    ),
    "if_then": lambda s, _: rx.if_then(lambda: True, s),
    "interval": lambda _s, _: rx.interval(10).pipe(ops.take(3)),
    "just": lambda _s, _: rx.just(1),
    "merge": lambda s, _: rx.merge(s, s),
    "of": lambda _s, _: rx.of(1, 2),
    "on_error_resume_next": lambda s, _: rx.on_error_resume_next(failing(s), s),
    "range": lambda _s, _: rx.range(3),
    "repeat_value": lambda _s, _: rx.repeat_value(1, 3),
    "return_value": lambda _s, _: rx.return_value(1),
    "throw": lambda s, _: rx.throw(ValueError("failed")).pipe(ops.catch(s)),
    "timer": lambda _s, _: rx.timer(10, 10).pipe(ops.take(3)),
    "using": lambda s, _: rx.using(lambda: None, lambda _: s),
    "with_latest_from": lambda s, _: rx.with_latest_from(s, rx.interval(15)),
    "zip": lambda s, _: rx.zip(s, s),
    "zip_latest": lambda s, _: rx.zip_latest(s, s),
}

# These share one subject between subscriptions on purpose. Once the source has
# completed, so has the subject, like Publish().RefCount() in Rx.NET. They only
# start afresh when every subscription is disposed before that.
DISPOSED_EARLY = (100, 125)
SHARED = {"partition", "partition_indexed", "ref_count", "share"}

NOT_TESTED = {
    "to_future": "returns a future",
    "compose": "returns a function",
    "pipe": "returns whatever the last function returns",
    "from_aiter": "needs an asyncio loop, covered by test_fromaiter.py",
    "from_future": "the future runs once",
    "hot": "emits at fixed times, whoever is subscribed",
    "never": "emits nothing to compare",
    "start": "runs once and replays the result",
    "start_async": "runs once and replays the result",
    "to_async": "runs once per call and replays the result",
}

CASES = [
    *(pytest.param(name, build, id=f"ops.{name}") for name, build in OPERATORS.items()),
    *(pytest.param(name, build, id=f"rx.{name}") for name, build in FACTORIES.items()),
]


def observe(
    build: Build, first: tuple[float, float] | None = None
) -> list[Recorded[Any]]:
    """Return what a subscription made at 1000 receives.

    If `first` is given, the same observable also has another subscription,
    made and disposed at those two times.
    """
    scheduler = TestScheduler()
    source = scheduler.create_cold_observable(
        *(on_next(10 * x, x) for x in range(1, 5)), on_completed(50)
    )
    observable = build(source, scheduler)

    def subscribe(subscribed: float, disposed: float) -> list[Recorded[Any]]:
        observer = scheduler.create_observer()
        subscription = SerialDisposable()

        def start(*_: object) -> None:
            subscription.disposable = observable.subscribe(
                observer, scheduler=scheduler
            )

        def stop(*_: object) -> None:
            subscription.dispose()

        scheduler.schedule_absolute(subscribed, start)
        scheduler.schedule_absolute(disposed, stop)
        return observer.messages

    if first is not None:
        subscribe(*first)
    messages = subscribe(1000, 2000)
    scheduler.start()
    return messages


@pytest.mark.parametrize(("name", "build"), CASES)
@pytest.mark.parametrize(
    "first",
    [
        pytest.param((100, 900), id="after the first ends"),
        pytest.param(DISPOSED_EARLY, id="after the first is disposed early"),
        pytest.param((985, 1900), id="while the first is running"),
    ],
)
def test_subscriptions_are_independent(
    name: str, build: Build, first: tuple[float, float]
) -> None:
    if name in SHARED and first != DISPOSED_EARLY:
        pytest.skip("shares its subject between subscriptions")

    expected = observe(build)
    assert expected, "the case must emit something to compare"
    assert observe(build, first) == expected


def public_functions(module: Any) -> set[str]:
    return {
        name
        for name, value in vars(module).items()
        if inspect.isfunction(value)
        and value.__module__ == module.__name__
        and not name.startswith("_")
    }


@pytest.mark.parametrize(
    ("module", "cases"),
    [
        pytest.param(ops, OPERATORS, id="operators"),
        pytest.param(rx, FACTORIES, id="factories"),
    ],
)
def test_every_public_function_has_a_case(module: Any, cases: dict[str, Build]) -> None:
    tested = {name.partition(":")[0] for name in cases}
    missing = public_functions(module) - tested - NOT_TESTED.keys()
    assert not missing, "add a case, or a reason to NOT_TESTED"
