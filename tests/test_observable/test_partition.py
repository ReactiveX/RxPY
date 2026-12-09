import unittest
from typing import Any

from reactivex import Observable, abc
from reactivex import operators as ops
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


def is_even(num: int) -> bool:
    return +num % 2 == 0


class TestPartition(unittest.TestCase):
    def test_partition_empty(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(on_next(180, 5), on_completed(210))

        subscription1: list[abc.DisposableBase | None] = [None]
        subscription2: list[abc.DisposableBase | None] = [None]
        observables: list[Observable[int]] = []

        results1 = scheduler.create_observer()
        results2 = scheduler.create_observer()

        def action0(scheduler: abc.SchedulerBase, state: Any) -> None:
            observables.extend(xs.pipe(ops.partition(is_even)))

        scheduler.schedule_absolute(ReactiveTest.created, action0)

        def action1(scheduler: abc.SchedulerBase, state: Any) -> None:
            subscription1[0] = observables[0].subscribe(results1)
            subscription2[0] = observables[1].subscribe(results2)

        scheduler.schedule_absolute(ReactiveTest.subscribed, action1)

        def action2(scheduler: abc.SchedulerBase, state: Any) -> None:
            sub1 = subscription1[0]
            assert sub1 is not None
            sub1.dispose()
            sub2 = subscription2[0]
            assert sub2 is not None
            sub2.dispose()

        scheduler.schedule_absolute(ReactiveTest.disposed, action2)

        scheduler.start()
        assert results1.messages == [on_completed(210)]

        assert results2.messages == [on_completed(210)]

        assert xs.subscriptions == [subscribe(200, 210)]

    def test_partition_single(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5), on_next(210, 4), on_completed(220)
        )

        observables: list[Observable[int]] = []
        subscription1: list[abc.DisposableBase | None] = [None]
        subscription2: list[abc.DisposableBase | None] = [None]

        results1 = scheduler.create_observer()
        results2 = scheduler.create_observer()

        def action0(scheduler: abc.SchedulerBase, state: Any) -> None:
            observables.extend(xs.pipe(ops.partition(is_even)))

        scheduler.schedule_absolute(ReactiveTest.created, action0)

        def action1(scheduler: abc.SchedulerBase, state: Any) -> None:
            subscription1[0] = observables[0].subscribe(results1)
            subscription2[0] = observables[1].subscribe(results2)

        scheduler.schedule_absolute(ReactiveTest.subscribed, action1)

        def action2(scheduler: abc.SchedulerBase, state: Any) -> None:
            sub1 = subscription1[0]
            assert sub1 is not None
            sub1.dispose()
            sub2 = subscription2[0]
            assert sub2 is not None
            sub2.dispose()

        scheduler.schedule_absolute(ReactiveTest.disposed, action2)

        scheduler.start()

        assert results1.messages == [on_next(210, 4), on_completed(220)]

        assert results2.messages == [on_completed(220)]

        assert xs.subscriptions == [subscribe(200, 220)]

    def test_partition_each(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5), on_next(210, 4), on_next(220, 3), on_completed(230)
        )

        observables: list[Observable[int]] = []
        subscription1: list[abc.DisposableBase | None] = [None]
        subscription2: list[abc.DisposableBase | None] = [None]
        results1 = scheduler.create_observer()
        results2 = scheduler.create_observer()

        def action0(scheduler: abc.SchedulerBase, state: Any) -> None:
            observables.extend(xs.pipe(ops.partition(is_even)))

        scheduler.schedule_absolute(ReactiveTest.created, action0)

        def action1(scheduler: abc.SchedulerBase, state: Any) -> None:
            subscription1[0] = observables[0].subscribe(results1)
            subscription2[0] = observables[1].subscribe(results2)

        scheduler.schedule_absolute(ReactiveTest.subscribed, action1)

        def action2(scheduler: abc.SchedulerBase, state: Any) -> None:
            sub1 = subscription1[0]
            assert sub1 is not None
            sub1.dispose()
            sub2 = subscription2[0]
            assert sub2 is not None
            sub2.dispose()

        scheduler.schedule_absolute(ReactiveTest.disposed, action2)

        scheduler.start()

        assert results1.messages == [on_next(210, 4), on_completed(230)]

        assert results2.messages == [on_next(220, 3), on_completed(230)]

        assert xs.subscriptions == [subscribe(200, 230)]

    def test_partition_completed(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
            on_completed(360),
        )

        observables: list[Observable[int]] = []
        subscription1: list[abc.DisposableBase | None] = [None]
        subscription2: list[abc.DisposableBase | None] = [None]
        results1 = scheduler.create_observer()
        results2 = scheduler.create_observer()

        def action0(scheduler: abc.SchedulerBase, state: Any) -> None:
            observables.extend(xs.pipe(ops.partition(is_even)))

        scheduler.schedule_absolute(ReactiveTest.created, action0)

        def action1(scheduler: abc.SchedulerBase, state: Any) -> None:
            subscription1[0] = observables[0].subscribe(results1)
            subscription2[0] = observables[1].subscribe(results2)

        scheduler.schedule_absolute(ReactiveTest.subscribed, action1)

        def action2(scheduler: abc.SchedulerBase, state: Any) -> None:
            sub1 = subscription1[0]
            assert sub1 is not None
            sub1.dispose()
            sub2 = subscription2[0]
            assert sub2 is not None
            sub2.dispose()

        scheduler.schedule_absolute(ReactiveTest.disposed, action2)

        scheduler.start()

        assert results1.messages == [
            on_next(210, 4),
            on_next(290, 2),
            on_completed(360),
        ]

        assert results2.messages == [
            on_next(240, 3),
            on_next(350, 1),
            on_completed(360),
        ]

        assert xs.subscriptions == [subscribe(200, 360)]

    def test_partition_not_completed(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
        )

        observables: list[Observable[int]] = []
        subscription1: list[abc.DisposableBase | None] = [None]
        subscription2: list[abc.DisposableBase | None] = [None]

        results1 = scheduler.create_observer()
        results2 = scheduler.create_observer()

        def action0(scheduler: abc.SchedulerBase, state: Any) -> None:
            observables.extend(xs.pipe(ops.partition(is_even)))

        scheduler.schedule_absolute(ReactiveTest.created, action0)

        def action1(scheduler: abc.SchedulerBase, state: Any) -> None:
            subscription1[0] = observables[0].subscribe(results1)
            subscription2[0] = observables[1].subscribe(results2)

        scheduler.schedule_absolute(ReactiveTest.subscribed, action1)

        def action2(scheduler: abc.SchedulerBase, state: Any) -> None:
            sub1 = subscription1[0]
            assert sub1 is not None
            sub1.dispose()
            sub2 = subscription2[0]
            assert sub2 is not None
            sub2.dispose()

        scheduler.schedule_absolute(ReactiveTest.disposed, action2)

        scheduler.start()

        assert results1.messages == [on_next(210, 4), on_next(290, 2)]

        assert results2.messages == [on_next(240, 3), on_next(350, 1)]

        assert xs.subscriptions == [subscribe(200, 1000)]

    def test_partition_error(self) -> None:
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

        observables: list[Observable[int]] = []
        subscription1: list[abc.DisposableBase | None] = [None]
        subscription2: list[abc.DisposableBase | None] = [None]
        results1 = scheduler.create_observer()
        results2 = scheduler.create_observer()

        def action0(scheduler: abc.SchedulerBase, state: Any) -> None:
            observables.extend(xs.pipe(ops.partition(is_even)))

        scheduler.schedule_absolute(ReactiveTest.created, action0)

        def action1(scheduler: abc.SchedulerBase, state: Any) -> None:
            subscription1[0] = observables[0].subscribe(results1)
            subscription2[0] = observables[1].subscribe(results2)

        scheduler.schedule_absolute(ReactiveTest.subscribed, action1)

        def action2(scheduler: abc.SchedulerBase, state: Any) -> None:
            sub1 = subscription1[0]
            assert sub1 is not None
            sub1.dispose()
            sub2 = subscription2[0]
            assert sub2 is not None
            sub2.dispose()

        scheduler.schedule_absolute(ReactiveTest.disposed, action2)

        scheduler.start()

        assert results1.messages == [on_next(210, 4), on_error(290, error)]

        assert results2.messages == [on_next(240, 3), on_error(290, error)]

        assert xs.subscriptions == [subscribe(200, 290)]

    def test_partition_disposed(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
            on_completed(360),
        )

        observables: list[Observable[int]] = []
        subscription1: list[abc.DisposableBase | None] = [None]
        subscription2: list[abc.DisposableBase | None] = [None]
        results1 = scheduler.create_observer()
        results2 = scheduler.create_observer()

        def action0(scheduler: abc.SchedulerBase, state: Any) -> None:
            observables.extend(xs.pipe(ops.partition(is_even)))

        scheduler.schedule_absolute(ReactiveTest.created, action0)

        def action1(scheduler: abc.SchedulerBase, state: Any) -> None:
            subscription1[0] = observables[0].subscribe(results1)
            subscription2[0] = observables[1].subscribe(results2)

        scheduler.schedule_absolute(ReactiveTest.subscribed, action1)

        def action2(scheduler: abc.SchedulerBase, state: Any) -> None:
            sub1 = subscription1[0]
            assert sub1 is not None
            sub1.dispose()
            sub2 = subscription2[0]
            assert sub2 is not None
            sub2.dispose()

        scheduler.schedule_absolute(280, action2)

        scheduler.start()

        assert results1.messages == [on_next(210, 4)]

        assert results2.messages == [on_next(240, 3)]

        assert xs.subscriptions == [subscribe(200, 280)]
