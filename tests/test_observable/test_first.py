import unittest
from typing import Any

from reactivex import Observable, abc
from reactivex import operators as ops
from reactivex.disposable import Disposable
from reactivex.notification import OnCompleted, OnError, OnNext
from reactivex.subject import Subject
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestFirst(unittest.TestCase):
    def test_first_reentrant_notifications(self) -> None:
        for notification in (OnNext(2), OnCompleted[int](), OnError[int](ValueError())):
            with self.subTest(notification=notification):
                source: Subject[int] = Subject()
                results: list[int] = []
                completed: list[bool] = []

                def receive(value: int) -> None:
                    results.append(value)
                    if value == 1:
                        notification.accept(source)

                source.pipe(ops.first()).subscribe(
                    receive, on_completed=lambda: completed.append(True)
                )
                source.on_next(1)
                assert results == [1]
                assert completed == [True]

    def test_first_subscription_failure(self) -> None:
        error = ValueError("setup")
        errors: list[Exception] = []

        def subscribe(
            observer: abc.ObserverBase[int], scheduler: abc.SchedulerBase | None
        ) -> Disposable:
            raise error

        Observable[int](subscribe).pipe(ops.first()).subscribe(on_error=errors.append)
        assert errors == [error]

    def test_first_observer_failure_during_subscription(self) -> None:
        error = ValueError("callback")
        errors: list[Exception] = []

        def subscribe(
            observer: abc.ObserverBase[int], scheduler: abc.SchedulerBase | None
        ) -> Disposable:
            observer.on_next(1)
            return Disposable()

        def receive(value: int) -> None:
            raise error

        with self.assertRaises(ValueError) as raised:
            Observable[int](subscribe).pipe(ops.first()).subscribe(
                receive, errors.append
            )

        assert raised.exception is error
        assert errors == []

    def test_first_async_empty(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(on_next(150, 1), on_completed(250))

        def create() -> Observable[int]:
            return xs.pipe(ops.first())

        res = scheduler.start(create=create)

        def error_predicate(e: Exception | None) -> bool:
            return e is not None

        assert [on_error(250, error_predicate)] == res.messages
        assert xs.subscriptions == [subscribe(200, 250)]

    def test_first_async_one(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1), on_next(210, 2), on_completed(250)
        )
        res = scheduler.start(lambda: xs.pipe(ops.first()))

        assert res.messages == [on_next(210, 2), on_completed(210)]
        assert xs.subscriptions == [subscribe(200, 210)]

    def test_first_async_many(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1), on_next(210, 2), on_next(220, 3), on_completed(250)
        )
        res = scheduler.start(lambda: xs.pipe(ops.first()))

        assert res.messages == [on_next(210, 2), on_completed(210)]
        assert xs.subscriptions == [subscribe(200, 210)]

    def test_first_async_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(on_next(150, 1), on_error(210, ex))
        res = scheduler.start(lambda: xs.pipe(ops.first()))

        assert res.messages == [on_error(210, ex)]
        assert xs.subscriptions == [subscribe(200, 210)]

    def test_first_async_predicate(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(220, 3),
            on_next(230, 4),
            on_next(240, 5),
            on_completed(250),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.first(lambda x: x % 2 == 1))

        res = scheduler.start(create=create)

        assert res.messages == [on_next(220, 3), on_completed(220)]
        assert xs.subscriptions == [subscribe(200, 220)]

    def test_first_async_predicate_none(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(220, 3),
            on_next(230, 4),
            on_next(240, 5),
            on_completed(250),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.first(lambda x: x > 10))

        res = scheduler.start(create=create)

        def error_predicate(e: Exception | None) -> bool:
            return e is not None

        assert [on_error(250, error_predicate)] == res.messages
        assert xs.subscriptions == [subscribe(200, 250)]

    def test_first_async_predicate_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1), on_next(210, 2), on_error(220, ex)
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.first(lambda x: x % 2 == 1))

        res = scheduler.start(create=create)

        assert res.messages == [on_error(220, ex)]
        assert xs.subscriptions == [subscribe(200, 220)]

    def test_first_async_predicate_throws(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(220, 3),
            on_next(230, 4),
            on_next(240, 5),
            on_completed(250),
        )

        def create() -> Observable[int]:
            def predicate(x: int) -> bool:
                if x < 4:
                    return False
                raise Exception(ex)

            return xs.pipe(ops.first(predicate))

        res = scheduler.start(create=create)

        assert res.messages == [on_error(230, ex)]
        assert xs.subscriptions == [subscribe(200, 230)]


if __name__ == "__main__":
    unittest.main()
