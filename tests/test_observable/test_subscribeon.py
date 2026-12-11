import unittest

from reactivex import Observable, abc
from reactivex import create as rx_create
from reactivex import operators as ops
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


if __name__ == "__main__":
    unittest.main()
