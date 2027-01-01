import unittest
from datetime import timedelta
from typing import NoReturn, cast

import reactivex
from reactivex import Observable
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


class TestGenerateWithRelativeTime(unittest.TestCase):
    def test_generate_timespan_finite(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial, lambda x: x <= 3, lambda x: x + 1, lambda x: x + 1
            )

        results = scheduler.start(create)
        assert results.messages == [
            on_next(201, 0),
            on_next(203, 1),
            on_next(206, 2),
            on_next(210, 3),
            on_completed(210),
        ]

    def test_generate_timespan_throw_condition(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial,
                lambda x: _raise(Exception(ex)),
                lambda x: x + 1,
                lambda x: x + 1,
            )

        results = scheduler.start(create)
        assert results.messages == [on_error(200, ex)]

    def test_generate_timespan_throw_iterate(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial,
                lambda x: True,
                lambda x: _raise(Exception(ex)),
                lambda x: x + 1,
            )

        results = scheduler.start(create)
        assert results.messages == [on_next(201, 0), on_error(201, ex)]

    def test_generate_timespan_throw_timemapper(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial,
                lambda x: True,
                lambda x: x + 1,
                lambda x: _raise(Exception(ex)),
            )

        results = scheduler.start(create)
        assert results.messages == [on_error(200, ex)]

    def test_generate_timespan_dispose(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial, lambda x: True, lambda x: x + 1, lambda x: x + 1
            )

        results = scheduler.start(create, disposed=210)
        assert results.messages == [on_next(201, 0), on_next(203, 1), on_next(206, 2)]

    def test_generate_datetime_offset_finite(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial, lambda x: x <= 3, lambda x: x + 1, lambda x: x + 1
            )

        results = scheduler.start(create)
        assert results.messages == [
            on_next(201, 0),
            on_next(203, 1),
            on_next(206, 2),
            on_next(210, 3),
            on_completed(210),
        ]

    def test_generate_datetime_offset_throw_condition(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial,
                lambda x: _raise(Exception(ex)),
                lambda x: x + 1,
                lambda x: x + 1,
            )

        results = scheduler.start(create)
        assert results.messages == [on_error(200, ex)]

    def test_generate_datetime_offset_throw_iterate(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial,
                lambda x: True,
                lambda x: _raise(Exception(ex)),
                lambda x: x + 1,
            )

        results = scheduler.start(create)
        assert results.messages == [on_next(201, 0), on_error(201, ex)]

    def test_generate_datetime_offset_throw_time_mapper(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial,
                lambda x: True,
                lambda x: x + 1,
                lambda x: _raise(Exception(ex)),
            )

        results = scheduler.start(create)
        assert results.messages == [on_error(200, ex)]

    def test_generate_datetime_offset_dispose(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial, lambda x: True, lambda x: x + 1, lambda x: x + 1
            )

        results = scheduler.start(create, disposed=210)
        assert results.messages == [on_next(201, 0), on_next(203, 1), on_next(206, 2)]

    def test_generate_timespan_zero(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial, lambda x: x <= 2, lambda x: x + 1, lambda x: x
            )

        results = scheduler.start(create)
        assert results.messages == [
            on_next(200, 0),
            on_next(201, 1),
            on_next(203, 2),
            on_completed(203),
        ]

    def test_generate_timespan_zero_timedelta(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            initial = cast(int, 0)
            return reactivex.generate_with_relative_time(
                initial, lambda x: x <= 1, lambda x: x + 1, lambda x: timedelta(0)
            )

        results = scheduler.start(create)
        assert results.messages == [
            on_next(200, 0),
            on_next(200, 1),
            on_completed(200),
        ]
