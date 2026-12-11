import unittest
from typing import Any, NoReturn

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
def _raise(ex: Any) -> NoReturn:
    raise RxException(ex)


_INITIAL: int = 0


class TestGenerate(unittest.TestCase):
    def test_generate_finite(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            return reactivex.generate(
                _INITIAL,
                lambda x: x <= 3,
                lambda x: x + 1,
            )

        results = scheduler.start(create)

        assert results.messages == [
            on_next(200, 0),
            on_next(200, 1),
            on_next(200, 2),
            on_next(200, 3),
            on_completed(200),
        ]

    def test_generate_throw_condition(self) -> None:
        scheduler = TestScheduler()
        ex = "ex"

        def create() -> Observable[int]:
            return reactivex.generate(
                _INITIAL,
                lambda x: _raise("ex"),
                lambda x: x + 1,
            )

        results = scheduler.start(create)

        assert results.messages == [on_error(200, ex)]

    def test_generate_throw_iterate(self) -> None:
        scheduler = TestScheduler()
        ex = "ex"

        def create() -> Observable[int]:
            return reactivex.generate(
                0,
                lambda x: True,
                lambda x: _raise(ex),
            )

        results = scheduler.start(create)

        assert results.messages == [on_next(200, 0), on_error(200, ex)]

    def test_generate_dispose(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            return reactivex.generate(
                _INITIAL,
                lambda x: True,
                lambda x: x + 1,
            )

        results = scheduler.start(create, disposed=200)
        assert results.messages == []

    def test_generate_repeat(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            return reactivex.generate(
                _INITIAL,
                lambda x: x <= 3,
                lambda x: x + 1,
            ).pipe(ops.repeat(2))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(200, 0),
            on_next(200, 1),
            on_next(200, 2),
            on_next(200, 3),
            on_next(200, 0),
            on_next(200, 1),
            on_next(200, 2),
            on_next(200, 3),
            on_completed(200),
        ]
