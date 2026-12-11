import unittest

from reactivex import Observable, abc
from reactivex import operators as ops
from reactivex.disposable import Disposable
from reactivex.scheduler import ImmediateScheduler
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestPairwise(unittest.TestCase):
    def test_pairwise_empty(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(on_next(180, 5), on_completed(210))

        def create() -> Observable[tuple[int, int]]:
            return xs.pipe(ops.pairwise())

        results = scheduler.start(create)

        assert results.messages == [on_completed(210)]

        assert xs.subscriptions == [subscribe(200, 210)]

    def test_pairwise_single(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5), on_next(210, 4), on_completed(220)
        )

        def create() -> Observable[tuple[int, int]]:
            return xs.pipe(ops.pairwise())

        results = scheduler.start(create)

        assert results.messages == [on_completed(220)]
        assert xs.subscriptions == [subscribe(200, 220)]

    def test_pairwise_completed(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
            on_completed(360),
        )

        def create() -> Observable[tuple[int, int]]:
            return xs.pipe(ops.pairwise())

        results = scheduler.start(create)

        assert results.messages == [
            on_next(240, (4, 3)),
            on_next(290, (3, 2)),
            on_next(350, (2, 1)),
            on_completed(360),
        ]

        assert xs.subscriptions == [subscribe(200, 360)]

    def test_pairwise_not_completed(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
        )

        def create() -> Observable[tuple[int, int]]:
            return xs.pipe(ops.pairwise())

        results = scheduler.start(create)

        assert results.messages == [
            on_next(240, (4, 3)),
            on_next(290, (3, 2)),
            on_next(350, (2, 1)),
        ]

        assert xs.subscriptions == [subscribe(200, 1000)]

    def test_pairwise_error(self) -> None:
        error = Exception()
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_error(290, error),
            on_next(350, 1),
            on_completed(360),
        )

        def create() -> Observable[tuple[int, int]]:
            return xs.pipe(ops.pairwise())

        results = scheduler.start(create)

        assert results.messages == [on_next(240, (4, 3)), on_error(290, error)]

        assert xs.subscriptions == [subscribe(200, 290)]

    def test_pairwise_disposed(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
            on_completed(360),
        )

        def create() -> Observable[tuple[int, int]]:
            return xs.pipe(ops.pairwise())

        results = scheduler.start(create, disposed=280)

        assert results.messages == [on_next(240, (4, 3))]

        assert xs.subscriptions == [subscribe(200, 280)]

    def test_pairwise_forwards_scheduler_to_source(self) -> None:
        captured: dict[str, abc.SchedulerBase | None] = {}
        expected: abc.SchedulerBase = ImmediateScheduler()

        def source_subscribe(
            observer: abc.ObserverBase[int],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            captured["scheduler"] = scheduler
            observer.on_completed()
            return Disposable()

        source: Observable[int] = Observable(source_subscribe)
        source.pipe(ops.pairwise()).subscribe(scheduler=expected)

        assert captured["scheduler"] is expected
