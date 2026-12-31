import unittest
from collections.abc import Iterator
from threading import Event, Thread, get_ident

import pytest

from reactivex import Observable, abc, from_iterable
from reactivex import create as rx_create
from reactivex import operators as ops
from reactivex.scheduler import (
    EventLoopScheduler,
    NewThreadScheduler,
    ThreadPoolScheduler,
)
from reactivex.subject import Subject
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestSubscribeOn(unittest.TestCase):
    def test_subscribe_on_normal(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_completed(250),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.subscribe_on(scheduler))

        results = scheduler.start(create)
        assert results.messages == [on_next(210, 2), on_completed(250)]
        assert xs.subscriptions == [subscribe(200, 250)]

    def test_subscribe_on_error(self) -> None:
        scheduler = TestScheduler()
        ex = "ex"
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_error(210, ex),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.subscribe_on(scheduler))

        results = scheduler.start(create)

        assert results.messages == [on_error(210, ex)]
        assert xs.subscriptions == [subscribe(200, 210)]

    def test_subscribe_on_empty(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_completed(250),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.subscribe_on(scheduler))

        results = scheduler.start(create)

        assert results.messages == [on_completed(250)]
        assert xs.subscriptions == [subscribe(200, 250)]

    def test_subscribe_on_never(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(on_next(150, 1))

        def create() -> Observable[int]:
            return xs.pipe(ops.subscribe_on(scheduler))

        results = scheduler.start(create)

        assert results.messages == []
        assert xs.subscriptions == [subscribe(200, 1000)]

    def test_subscribe_on_scheduler_forwarding(self) -> None:
        scheduler = TestScheduler()
        forwarded_sheduler: abc.SchedulerBase | None = None

        def source() -> Observable[int]:
            def subscribe(
                observer: abc.ObserverBase[int],
                _scheduler: abc.SchedulerBase | None = None,
            ) -> abc.DisposableBase:
                nonlocal forwarded_sheduler
                forwarded_sheduler = _scheduler
                assert _scheduler is not None

                def action_on_completed(_: abc.SchedulerBase, __: object) -> None:
                    observer.on_completed()

                return _scheduler.schedule_absolute(250, action_on_completed)

            return rx_create(subscribe)

        def create() -> Observable[int]:
            return source().pipe(ops.subscribe_on(scheduler))

        results = scheduler.start(create)
        assert forwarded_sheduler is scheduler
        assert results.messages == [on_completed(250)]


class Endless:
    """Iterable that never ends by itself, and tells when its generator is closed."""

    def __init__(self) -> None:
        self.started = Event()
        self.closed = Event()
        self.abort = False

    def __iter__(self) -> Iterator[int]:
        try:
            while not self.abort:
                yield 1
                self.started.set()
        finally:
            if not self.abort:
                self.closed.set()

    def assert_closed(self) -> None:
        closed = self.closed.wait(5)
        self.abort = True  # Let the thread end also when the test fails.
        assert closed


@pytest.fixture(params=["new_thread", "event_loop", "thread_pool"])
def thread_scheduler(request: pytest.FixtureRequest) -> abc.SchedulerBase:
    if request.param == "new_thread":
        return NewThreadScheduler()
    if request.param == "event_loop":
        return EventLoopScheduler()
    return ThreadPoolScheduler(max_workers=1)


def test_subscribe_on_dispose_stops_iterable(
    thread_scheduler: abc.SchedulerBase,
) -> None:
    endless = Endless()
    subscription = (
        from_iterable(endless).pipe(ops.subscribe_on(thread_scheduler)).subscribe()
    )
    assert endless.started.wait(5)

    subscription.dispose()

    endless.assert_closed()


def test_subscribe_on_take_stops_iterable(
    thread_scheduler: abc.SchedulerBase,
) -> None:
    endless = Endless()
    completed = Event()
    values: list[int] = []

    from_iterable(endless).pipe(
        ops.subscribe_on(thread_scheduler), ops.take(3)
    ).subscribe(values.append, on_completed=completed.set)

    endless.assert_closed()
    assert completed.wait(5)
    assert values == [1, 1, 1]


def test_subscribe_on_dispose_keeps_cleanup_on_source_thread() -> None:
    endless = Endless()
    source_threads: set[int] = set()
    cleanup_threads: list[int] = []
    cleaned = Event()

    def cleanup() -> None:
        cleanup_threads.append(get_ident())
        cleaned.set()

    subscription = (
        from_iterable(endless)
        .pipe(
            ops.do_action(lambda _: source_threads.add(get_ident())),
            ops.finally_action(cleanup),
            ops.subscribe_on(ThreadPoolScheduler(max_workers=2)),
        )
        .subscribe()
    )
    assert endless.started.wait(5)

    subscription.dispose()

    endless.assert_closed()
    assert cleaned.wait(5)
    assert source_threads == set(cleanup_threads)


def test_subscribe_on_value_from_other_thread_leaves_dispose_to_scheduler() -> None:
    scheduler = TestScheduler()
    source: Subject[int] = Subject()
    cleanup_threads: list[int] = []

    subscription = source.pipe(
        ops.finally_action(lambda: cleanup_threads.append(get_ident())),
        ops.subscribe_on(scheduler),
    ).subscribe()
    scheduler.start()
    subscription.dispose()

    thread = Thread(target=source.on_next, args=(1,))
    thread.start()
    thread.join()
    assert cleanup_threads == []

    scheduler.start()
    assert cleanup_threads == [get_ident()]


if __name__ == "__main__":
    unittest.main()
