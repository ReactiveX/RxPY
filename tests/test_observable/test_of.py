import unittest
from typing import Any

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


class TestOf(unittest.TestCase):
    def test_of(self) -> None:
        results: list[int] = []

        reactivex.of(1, 2, 3, 4, 5).subscribe(results.append)

        assert str([1, 2, 3, 4, 5]) == str(results)

    def test_of_empty(self) -> None:
        results: list[Any] = []

        obs: Observable[Any] = reactivex.of()
        obs.subscribe(results.append)

        assert len(results) == 0

    def teest_of_with_scheduler(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.of(1, 2, 3, 4, 5)

        results = scheduler.start(create=create)

        assert results.messages == [
            on_next(201, 1),
            on_next(202, 2),
            on_next(203, 3),
            on_next(204, 4),
            on_next(205, 5),
            on_completed(206),
        ]

    def teest_of_with_scheduler_empty(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.of(scheduler=scheduler)  # type: ignore[call-arg]

        results = scheduler.start(create=create)

        assert results.messages == [on_completed(201)]
