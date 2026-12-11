import unittest
from datetime import timedelta
from typing import Any, cast

import reactivex
from reactivex import Observable
from reactivex import operators as ops
from reactivex.operators._timeinterval import TimeInterval as TimeIntervalValue
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TimeInterval:
    def __init__(self, value: int, interval: int | timedelta) -> None:
        if isinstance(interval, timedelta):
            interval = int(
                interval.seconds
            )  # FIXME: Must fix when tests run at fraction of seconds.

        self.value = value
        self.interval = interval

    def __str__(self) -> str:
        return f"{self.value}@{self.interval}"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, TimeInterval):
            return False
        return other.interval == self.interval and other.value == self.value


class TestTimeInterval(unittest.TestCase):
    def test_time_interval_regular(self) -> None:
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

        def create() -> Observable[TimeInterval]:
            def mapper(x: TimeIntervalValue[int]) -> TimeInterval:
                return TimeInterval(x.value, x.interval)

            return xs.pipe(
                ops.time_interval(),
                ops.map(mapper),
            )

        results = scheduler.start(create)
        assert results.messages == [
            on_next(210, TimeInterval(2, 10)),
            on_next(230, TimeInterval(3, 20)),
            on_next(260, TimeInterval(4, 30)),
            on_next(300, TimeInterval(5, 40)),
            on_next(350, TimeInterval(6, 50)),
            on_completed(400),
        ]

    def test_time_interval_empty(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.empty().pipe(ops.time_interval())

        results = scheduler.start(create)
        assert results.messages == [on_completed(200)]

    def test_time_interval_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.throw(ex).pipe(ops.time_interval())

        results = scheduler.start(create)
        assert results.messages == [on_error(200, ex)]

    def test_time_interval_never(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.never().pipe(ops.time_interval())

        results = scheduler.start(create)
        assert results.messages == []

    def test_time_interval_default_scheduler(self) -> None:
        import datetime
        import time

        xs = cast(
            Observable[timedelta],
            reactivex.of(1, 2).pipe(
                ops.time_interval(),
                ops.pluck_attr("interval"),
            ),
        )

        items: list[timedelta] = []
        xs.subscribe(items.append)
        time.sleep(0.1)
        self.assertEqual(len(items), 2)
        [self.assertIsInstance(el, datetime.timedelta) for el in items]
