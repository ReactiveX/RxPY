import io
import threading
import unittest
from collections.abc import Callable, Generator, Iterator
from typing import NoReturn

import reactivex
from reactivex import Observable
from reactivex import operators as ops
from reactivex.scheduler import NewThreadScheduler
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


class _Numbers:
    """An iterable that creates a new generator each time."""

    def __init__(self, log: list[str]) -> None:
        self.log = log
        # Keeps the generators alive, so that only close() can end them early.
        self.generators: list[Generator[int, None, None]] = []

    def _generate(self) -> Generator[int, None, None]:
        try:
            yield from range(4)
        finally:
            self.log.append("closed")

    def __iter__(self) -> Iterator[int]:
        generator = self._generate()
        self.generators.append(generator)
        return generator


def _fail_once_on(value: int) -> Callable[[int], int]:
    failed = False

    def mapper(x: int) -> int:
        nonlocal failed
        if x == value and not failed:
            failed = True
            raise ValueError(x)
        return x

    return mapper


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

    def test_created_generator_is_closed_when_disposed_early(self) -> None:
        log: list[str] = []
        reactivex.from_iterable(_Numbers(log)).pipe(ops.take(2)).subscribe(
            lambda x: log.append(str(x))
        )
        assert log == ["0", "1", "closed"]

    def test_created_generator_is_closed_when_observer_throws(self) -> None:
        log: list[str] = []
        with self.assertRaises(RxException):
            reactivex.from_iterable(_Numbers(log)).subscribe(
                lambda x: _raise(Exception("ex"))
            )
        assert log == ["closed"]

    def test_created_generator_restarts_on_retry(self) -> None:
        log: list[str] = []
        reactivex.from_iterable(_Numbers(log)).pipe(
            ops.map(_fail_once_on(2)), ops.retry(2)
        ).subscribe(lambda x: log.append(str(x)))
        assert log == ["0", "1", "closed", "0", "1", "2", "3", "closed"]

    def test_created_generator_is_closed_when_disposed_from_another_thread(
        self,
    ) -> None:
        running = threading.Event()
        disposed_ = threading.Event()
        closed = threading.Event()

        class Blocking:
            def __iter__(self) -> Iterator[int]:
                try:
                    yield 0
                    running.set()
                    # Dispose while the generator runs, when it cannot be closed.
                    disposed_.wait(5)
                    yield 1
                finally:
                    closed.set()

        subscription = reactivex.from_iterable(
            Blocking(), NewThreadScheduler()
        ).subscribe()
        assert running.wait(5)
        subscription.dispose()
        assert not closed.is_set()
        disposed_.set()
        assert closed.wait(5)

    def test_generator_passed_in_is_not_closed(self) -> None:
        log: list[str] = []
        generator = iter(_Numbers(log))
        reactivex.from_iterable(generator).pipe(ops.take(2)).subscribe(
            lambda x: log.append(str(x))
        )
        assert log == ["0", "1"]
        assert next(generator) == 2

    def test_generator_passed_in_continues_on_retry(self) -> None:
        received: list[int] = []
        reactivex.from_iterable(iter(_Numbers([]))).pipe(
            ops.map(_fail_once_on(2)), ops.retry(2)
        ).subscribe(received.append)
        assert received == [0, 1, 3]

    def test_other_iterators_are_not_closed(self) -> None:
        file = io.StringIO("a\nb\nc\n")
        received: list[str] = []
        reactivex.from_iterable(file).pipe(ops.take(1)).subscribe(received.append)
        assert received == ["a\n"]
        assert not file.closed
