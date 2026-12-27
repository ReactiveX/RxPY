import unittest
from typing import Any, NoReturn

import reactivex
from reactivex import operators as ops
from reactivex.observable.observable import Observable
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestForIn(unittest.TestCase):
    def test_for_basic(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            def mapper(x: int) -> Observable[int]:
                return scheduler.create_cold_observable(
                    on_next(x * 100 + 10, x * 10 + 1),
                    on_next(x * 100 + 20, x * 10 + 2),
                    on_next(x * 100 + 30, x * 10 + 3),
                    on_completed(x * 100 + 40),
                )

            return reactivex.for_in([1, 2, 3], mapper)

        results = scheduler.start(create=create)
        assert results.messages == [
            on_next(310, 11),
            on_next(320, 12),
            on_next(330, 13),
            on_next(550, 21),
            on_next(560, 22),
            on_next(570, 23),
            on_next(890, 31),
            on_next(900, 32),
            on_next(910, 33),
            on_completed(920),
        ]

    def test_for_throws(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            def mapper(x: int) -> NoReturn:
                raise Exception(ex)

            return reactivex.for_in([1, 2, 3], mapper)

        results = scheduler.start(create=create)
        assert results.messages == [on_error(200, ex)]

    def test_for_in_repeats_values_for_each_subscription(self) -> None:
        source = reactivex.for_in([1, 2], lambda x: reactivex.just(x * 10))
        first: list[int | str] = []
        second: list[int | str] = []

        source.subscribe(first.append, on_completed=lambda: first.append("done"))
        source.subscribe(second.append, on_completed=lambda: second.append("done"))

        assert first == [10, 20, "done"]
        assert second == [10, 20, "done"]

    def test_for_in_maps_each_value_when_it_is_reached(self) -> None:
        scheduler = TestScheduler()
        values = [1]
        mapped: list[tuple[float, int]] = []

        def mapper(value: int) -> Observable[int]:
            mapped.append((scheduler.clock, value))
            if value == 1:
                values.append(2)
            return scheduler.create_cold_observable(
                on_next(10, value), on_completed(20)
            )

        source = reactivex.for_in(values, mapper)
        assert mapped == []
        results = scheduler.start(lambda: source)

        assert mapped == [(200, 1), (220, 2)]
        assert results.messages == [on_next(210, 1), on_next(230, 2), on_completed(240)]

    def test_for_in_continues_a_one_shot_iterator(self) -> None:
        source = reactivex.for_in(iter([1, 2, 3]), reactivex.just)
        first: list[int] = []
        second: list[int] = []

        source.pipe(ops.take(1)).subscribe(first.append)
        source.subscribe(second.append)

        assert first == [1]
        assert second == [2, 3]
