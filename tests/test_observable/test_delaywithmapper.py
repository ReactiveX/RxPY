import unittest
from typing import Any, cast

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


class TestDelayWithMapper(unittest.TestCase):
    # Delay with mapper
    def test_delay_duration_simple1(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 10),
            on_next(220, 30),
            on_next(230, 50),
            on_next(240, 35),
            on_next(250, 20),
            on_completed(260),
        )

        def create() -> Observable[int]:
            def mapper(x: int) -> Observable[Any]:
                return scheduler.create_cold_observable(on_next(x, "!"))

            return xs.pipe(ops.delay_with_mapper(mapper))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210 + 10, 10),
            on_next(220 + 30, 30),
            on_next(250 + 20, 20),
            on_next(240 + 35, 35),
            on_next(230 + 50, 50),
            on_completed(280),
        ]
        assert xs.subscriptions == [subscribe(200, 260)]

    def test_delay_duration_simple2(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(220, 3),
            on_next(230, 4),
            on_next(240, 5),
            on_next(250, 6),
            on_completed(300),
        )
        ys = scheduler.create_cold_observable(on_next(10, "!"))

        def create() -> Observable[int]:
            return xs.pipe(ops.delay_with_mapper(lambda _: ys))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210 + 10, 2),
            on_next(220 + 10, 3),
            on_next(230 + 10, 4),
            on_next(240 + 10, 5),
            on_next(250 + 10, 6),
            on_completed(300),
        ]
        assert xs.subscriptions == [subscribe(200, 300)]
        assert ys.subscriptions == [
            subscribe(210, 220),
            subscribe(220, 230),
            subscribe(230, 240),
            subscribe(240, 250),
            subscribe(250, 260),
        ]

    def test_delay_duration_simple3(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(220, 3),
            on_next(230, 4),
            on_next(240, 5),
            on_next(250, 6),
            on_completed(300),
        )
        ys = scheduler.create_cold_observable(on_next(100, "!"))

        def create() -> Observable[int]:
            return xs.pipe(ops.delay_with_mapper(lambda _: ys))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210 + 100, 2),
            on_next(220 + 100, 3),
            on_next(230 + 100, 4),
            on_next(240 + 100, 5),
            on_next(250 + 100, 6),
            on_completed(350),
        ]
        assert xs.subscriptions == [subscribe(200, 300)]
        assert ys.subscriptions == [
            subscribe(210, 310),
            subscribe(220, 320),
            subscribe(230, 330),
            subscribe(240, 340),
            subscribe(250, 350),
        ]

    def test_delay_duration_simple4_inner_empty(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(220, 3),
            on_next(230, 4),
            on_next(240, 5),
            on_next(250, 6),
            on_completed(300),
        )
        ys = scheduler.create_cold_observable(on_completed(100))

        def create() -> Observable[int]:
            return xs.pipe(ops.delay_with_mapper(lambda _: ys))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210 + 100, 2),
            on_next(220 + 100, 3),
            on_next(230 + 100, 4),
            on_next(240 + 100, 5),
            on_next(250 + 100, 6),
            on_completed(350),
        ]
        assert xs.subscriptions == [subscribe(200, 300)]
        assert ys.subscriptions == [
            subscribe(210, 310),
            subscribe(220, 320),
            subscribe(230, 330),
            subscribe(240, 340),
            subscribe(250, 350),
        ]

    def test_delay_duration_dispose1(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(220, 3),
            on_next(230, 4),
            on_next(240, 5),
            on_next(250, 6),
            on_completed(300),
        )
        ys = scheduler.create_cold_observable(on_next(200, "!"))

        def create() -> Observable[int]:
            return xs.pipe(ops.delay_with_mapper(lambda _: ys))

        results = scheduler.start(create, disposed=425)
        assert results.messages == [on_next(210 + 200, 2), on_next(220 + 200, 3)]
        assert xs.subscriptions == [subscribe(200, 300)]
        assert ys.subscriptions == [
            subscribe(210, 410),
            subscribe(220, 420),
            subscribe(230, 425),
            subscribe(240, 425),
            subscribe(250, 425),
        ]

    def test_delay_duration_dispose2(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1), on_next(210, 2), on_next(400, 3), on_completed(500)
        )
        ys = scheduler.create_cold_observable(on_next(50, "!"))

        def create() -> Observable[int]:
            return xs.pipe(ops.delay_with_mapper(lambda _: ys))

        results = scheduler.start(create, disposed=300)
        assert results.messages == [on_next(210 + 50, 2)]
        assert xs.subscriptions == [subscribe(200, 300)]
        assert ys.subscriptions == [subscribe(210, 260)]

    def test_delay_with_mapper_forwards_scheduler_to_subscription_delay(
        self,
    ) -> None:
        captured: dict[str, abc.SchedulerBase | None] = {}
        expected: abc.SchedulerBase = ImmediateScheduler()

        def sub_delay_subscribe(
            observer: abc.ObserverBase[int],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            captured["scheduler"] = scheduler
            observer.on_completed()
            return Disposable()

        sub_delay: Observable[int] = Observable(sub_delay_subscribe)

        def source_subscribe(
            observer: abc.ObserverBase[int],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            observer.on_completed()
            return Disposable()

        source: Observable[int] = Observable(source_subscribe)

        def mapper(_: int) -> Observable[int]:
            return source

        source.pipe(ops.delay_with_mapper(sub_delay, mapper)).subscribe(
            scheduler=expected
        )

        assert captured["scheduler"] is expected

    def test_synchronous_subscription_delay_starts_source_once(self) -> None:
        from reactivex import empty, from_iterable

        scheduler = TestScheduler()
        source = scheduler.create_hot_observable(on_next(210, 42), on_completed(220))
        gate = from_iterable([True], scheduler=ImmediateScheduler())

        result = scheduler.start(
            lambda: source.pipe(ops.delay_with_mapper(gate, lambda _: empty()))
        )

        assert source.subscriptions == [subscribe(200, 220)]
        assert result.messages == [on_next(210, 42), on_completed(220)]

    def test_delay_with_mapper_synchronous_value_and_completion(self) -> None:
        self.check_synchronous_duration([0])

    def test_delay_with_mapper_synchronous_multiple_values(self) -> None:
        self.check_synchronous_duration([0, 1, 2])

    def test_delay_with_mapper_synchronous_empty_duration(self) -> None:
        self.check_synchronous_duration([])

    def check_synchronous_duration(self, signals: list[int]) -> None:
        from reactivex import from_iterable

        scheduler = TestScheduler()
        source = scheduler.create_hot_observable(
            on_next(210, cast(str | None, None)),
            on_next(220, cast(str | None, "second")),
            on_completed(230),
        )
        result = scheduler.start(
            lambda: source.pipe(
                ops.delay_with_mapper(
                    lambda _: from_iterable(signals, scheduler=ImmediateScheduler())
                )
            )
        )

        assert result.messages == [
            on_next(210, None),
            on_next(220, cast(str | None, "second")),
            on_completed(230),
        ]
        assert source.subscriptions == [subscribe(200, 230)]

    def test_delay_with_mapper_ignores_error_after_synchronous_signal(self) -> None:
        scheduler = TestScheduler()
        source = scheduler.create_hot_observable(on_next(210, 1), on_completed(220))

        def duration_subscribe(
            observer: abc.ObserverBase[int],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            observer.on_next(0)
            observer.on_error(RuntimeError("after release"))
            return Disposable()

        result = scheduler.start(
            lambda: source.pipe(
                ops.delay_with_mapper(lambda _: Observable(duration_subscribe))
            )
        )

        assert result.messages == [on_next(210, 1), on_completed(220)]
        assert source.subscriptions == [subscribe(200, 220)]
