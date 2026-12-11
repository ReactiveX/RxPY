import unittest
from datetime import UTC, datetime
from typing import Any

import reactivex
from reactivex import Observable
from reactivex import operators as ops
from reactivex.operators._timestamp import Timestamp as TimestampValue
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class Timestamp:
    def __init__(self, value: int, timestamp: int | datetime) -> None:
        if isinstance(timestamp, datetime):
            delta = timestamp - datetime.fromtimestamp(0, tz=UTC)
            timestamp = int(
                delta.seconds
            )  # FIXME: Must fix when tests run at fraction of seconds.

        self.value = value
        self.timestamp = timestamp

    def __str__(self) -> str:
        return f"{self.value}@{self.timestamp}"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Timestamp):
            return False
        return other.timestamp == self.timestamp and other.value == self.value


class TestTimeInterval(unittest.TestCase):
    def test_timestamp_regular(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(230, 3),
            on_next(260, 4),
            on_next(300, 5),
            on_next(350, 6),
            on_completed(400),
        )

        def create() -> Observable[Timestamp]:
            def mapper(x: TimestampValue[int]) -> Timestamp:
                return Timestamp(x.value, x.timestamp)

            return xs.pipe(
                ops.timestamp(),
                ops.map(mapper),
            )

        results = scheduler.start(create)
        assert results.messages == [
            on_next(210, Timestamp(2, 210)),
            on_next(230, Timestamp(3, 230)),
            on_next(260, Timestamp(4, 260)),
            on_next(300, Timestamp(5, 300)),
            on_next(350, Timestamp(6, 350)),
            on_completed(400),
        ]

    def test_timestamp_empty(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.empty().pipe(ops.timestamp())

        results = scheduler.start(create)
        assert results.messages == [on_completed(200)]

    def test_timestamp_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.throw(ex).pipe(ops.timestamp())

        results = scheduler.start(create)
        assert results.messages == [on_error(200, ex)]

    def test_timestamp_never(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.never().pipe(ops.timestamp())

        results = scheduler.start(create)
        assert results.messages == []
