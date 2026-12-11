import unittest
from collections.abc import Iterator
from typing import NoReturn

import reactivex
from reactivex import Observable
from reactivex import operators as ops
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class RxException(Exception):
    pass


# Helper function for raising exceptions within lambdas
def _raise(ex: Exception) -> NoReturn:
    raise RxException(ex)


class TestFromIterable(unittest.TestCase):
    def test_subscribe_to_iterable_finite(self) -> None:
        iterable_finite = [1, 2, 3, 4, 5]
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            return reactivex.from_(iterable_finite)

        results = scheduler.start(create)

        assert results.messages == [
            on_next(200, 1),
            on_next(200, 2),
            on_next(200, 3),
            on_next(200, 4),
            on_next(200, 5),
            on_completed(200),
        ]

    def test_subscribe_to_iterable_empty(self) -> None:
        iterable_finite: list[int] = []

        scheduler = TestScheduler()

        def create() -> Observable[int]:
            return reactivex.from_(iterable_finite)

        results = scheduler.start(create)

        assert results.messages == [on_completed(200)]

    def test_double_subscribe_to_iterable(self) -> None:
        iterable_finite = [1, 2, 3]
        scheduler = TestScheduler()
        obs = reactivex.from_(iterable_finite)

        results = scheduler.start(lambda: reactivex.concat(obs, obs))

        assert results.messages == [
            on_next(200, 1),
            on_next(200, 2),
            on_next(200, 3),
            on_next(200, 1),
            on_next(200, 2),
            on_next(200, 3),
            on_completed(200),
        ]

    def test_observer_throws(self) -> None:
        with self.assertRaises(RxException):
            reactivex.from_iterable([1, 2, 3]).subscribe(
                lambda x: _raise(Exception("ex"))
            )

    def test_operator_throws_without_on_error(self) -> None:
        with self.assertRaises(RxException):
            reactivex.from_iterable([1, 2, 3]).pipe(
                ops.map(lambda x: _raise(Exception("ex")))
            ).subscribe(lambda x: None)

    def test_iterator_throws(self) -> None:
        def failing_gen() -> Iterator[int]:
            yield 1
            raise RxException("iter error")

        received: list[int] = []
        errors: list[Exception] = []
        reactivex.from_iterable(failing_gen()).subscribe(
            on_next=received.append,
            on_error=errors.append,
        )
        assert received == [1]
        assert len(errors) == 1
        assert isinstance(errors[0], RxException)
