import unittest
from typing import Any

import reactivex
from reactivex import Observable, abc
from reactivex import operators as ops
from reactivex.disposable import Disposable
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestWhile(unittest.TestCase):
    def test_while_always_false(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(50, 1),
            on_next(100, 2),
            on_next(150, 3),
            on_next(200, 4),
            on_completed(250),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.while_do(lambda _: False))

        results = scheduler.start(create)

        assert results.messages == [on_completed(200)]
        assert xs.subscriptions == []

    def test_while_rechecks_condition_on_each_subscription(self) -> None:
        decisions = iter([False, True, False])
        source = reactivex.just(42).pipe(ops.while_do(lambda _: next(decisions)))
        first: list[int | str] = []
        second: list[int | str] = []

        source.subscribe(first.append, on_completed=lambda: first.append("done"))
        source.subscribe(second.append, on_completed=lambda: second.append("done"))

        assert first == ["done"]
        assert second == [42, "done"]

    def test_while_always_true(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(50, 1),
            on_next(100, 2),
            on_next(150, 3),
            on_next(200, 4),
            on_completed(250),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.while_do(lambda _: True))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(250, 1),
            on_next(300, 2),
            on_next(350, 3),
            on_next(400, 4),
            on_next(500, 1),
            on_next(550, 2),
            on_next(600, 3),
            on_next(650, 4),
            on_next(750, 1),
            on_next(800, 2),
            on_next(850, 3),
            on_next(900, 4),
        ]
        assert xs.subscriptions == [
            subscribe(200, 450),
            subscribe(450, 700),
            subscribe(700, 950),
            subscribe(950, 1000),
        ]

    def test_while_always_true_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(on_error(50, ex))

        def create() -> Observable[Any]:
            return xs.pipe(ops.while_do(lambda _: True))

        results = scheduler.start(create)

        assert results.messages == [on_error(250, ex)]
        assert xs.subscriptions == [subscribe(200, 250)]

    def test_while_always_true_infinite(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(on_next(50, 1))

        def create() -> Observable[int]:
            return xs.pipe(ops.while_do(lambda _: True))

        results = scheduler.start(create)

        assert results.messages == [on_next(250, 1)]
        assert xs.subscriptions == [subscribe(200, 1000)]

    def test_dowhile_always_true_infinite_with_create(self) -> None:
        scheduler = TestScheduler()
        n = [0]

        def create() -> Observable[Any]:
            def predicate(x: Any) -> bool:
                n[0] += 1
                return n[0] < 100

            def subscribe(
                o: abc.ObserverBase[int],
                scheduler: abc.SchedulerBase | None = None,
            ) -> abc.DisposableBase:
                o.on_next(1)
                o.on_completed()
                return Disposable()

            return reactivex.create(subscribe).pipe(ops.while_do(predicate))

        results = scheduler.start(create=create)

        assert results.messages == [on_next(200, 1) for _ in range(99)] + [
            on_completed(200)
        ]

    def test_while_sometimes_true(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(50, 1),
            on_next(100, 2),
            on_next(150, 3),
            on_next(200, 4),
            on_completed(250),
        )
        n = [0]

        def create() -> Observable[Any]:
            def predicate(x: Any) -> bool:
                n[0] += 1
                return n[0] < 3

            return xs.pipe(ops.while_do(predicate))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(250, 1),
            on_next(300, 2),
            on_next(350, 3),
            on_next(400, 4),
            on_next(500, 1),
            on_next(550, 2),
            on_next(600, 3),
            on_next(650, 4),
            on_completed(700),
        ]
        assert xs.subscriptions == [subscribe(200, 450), subscribe(450, 700)]

    def test_while_sometimes_throws(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(50, 1),
            on_next(100, 2),
            on_next(150, 3),
            on_next(200, 4),
            on_completed(250),
        )
        n = [0]
        ex = "ex"

        def create() -> Observable[Any]:
            def predicate(x: Any) -> bool:
                n[0] += 1
                if n[0] < 3:
                    return True
                raise Exception(ex)

            return xs.pipe(ops.while_do(predicate))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(250, 1),
            on_next(300, 2),
            on_next(350, 3),
            on_next(400, 4),
            on_next(500, 1),
            on_next(550, 2),
            on_next(600, 3),
            on_next(650, 4),
            on_error(700, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 450), subscribe(450, 700)]
