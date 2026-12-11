import unittest
from typing import Any

import reactivex
from reactivex import Observable
from reactivex import operators as ops
from reactivex.notification import OnNext
from reactivex.testing import ReactiveTest, Recorded, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


def _next_value(recorded: Recorded[int]) -> int:
    value = recorded.value
    assert isinstance(value, OnNext)
    return value.value


class TestZip(unittest.TestCase):
    def test_zip_never_never(self) -> None:
        scheduler = TestScheduler()
        o1 = reactivex.never()
        o2 = reactivex.never()

        def create() -> Observable[Any]:
            return o1.pipe(ops.zip(o2))

        results = scheduler.start(create)
        assert results.messages == []

    def test_zip_never_empty(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, 1), on_completed(210)]
        o1 = reactivex.never()
        o2 = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return o1.pipe(ops.zip(o2))

        results = scheduler.start(create)
        assert results.messages == [on_completed(210)]

    def test_zip_empty_empty(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(210)]
        msgs2 = [on_next(150, 1), on_completed(210)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_completed(210)]

    def test_zip_empty_non_empty(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(210)]
        msgs2 = [on_next(150, 1), on_next(215, 2), on_completed(220)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_completed(210)]

    def test_zip_non_empty_empty(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(210)]
        msgs2 = [on_next(150, 1), on_next(215, 2), on_completed(220)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e2.pipe(ops.zip(e1), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_completed(210)]

    def test_zip_never_non_empty(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, 1), on_next(215, 2), on_completed(220)]
        e1 = scheduler.create_hot_observable(msgs)
        e2 = reactivex.never()

        def create() -> Observable[int]:
            return e2.pipe(ops.zip(e1), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == []

    def test_zip_non_empty_never(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, 1), on_next(215, 2), on_completed(220)]
        e1 = scheduler.create_hot_observable(msgs)
        e2 = reactivex.never()

        def create() -> Observable[Any]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == []

    def test_zip_non_empty_non_empty(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(215, 2), on_completed(230)]
        msgs2 = [on_next(150, 1), on_next(220, 3), on_completed(240)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_next(220, 2 + 3), on_completed(230)]

    def test_zip_non_empty_non_empty_sequential(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(210, 1), on_next(215, 2), on_completed(230)]
        msgs2 = [on_next(240, 1), on_next(245, 3), on_completed(250)]
        e1 = scheduler.create_cold_observable(msgs1)
        e2 = scheduler.create_cold_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [
            on_next(200 + 240, 1 + 1),
            on_next(200 + 245, 2 + 3),
            on_completed(200 + 245),
        ]

    def test_zip_non_empty_partial_sequential(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(210, 1), on_next(215, 2), on_completed(230)]
        msgs2 = [on_next(240, 1), on_completed(250)]
        e1 = scheduler.create_cold_observable(msgs1)
        e2 = scheduler.create_cold_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_next(200 + 240, 1 + 1), on_completed(200 + 250)]

    def test_zip_empty_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(230)]
        msgs2 = [on_next(150, 1), on_error(220, ex)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_error(220, ex)]

    def test_zip_error_empty(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(230)]
        msgs2 = [on_next(150, 1), on_error(220, ex)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e2.pipe(ops.zip(e1), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_error(220, ex)]

    def test_zip_never_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs2 = [on_next(150, 1), on_error(220, ex)]
        e1 = reactivex.never()
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_error(220, ex)]

    def test_zip_error_never(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs2 = [on_next(150, 1), on_error(220, ex)]
        e1 = reactivex.never()
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[Any]:
            return e2.pipe(ops.zip(e1), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_error(220, ex)]

    def test_zip_error_error(self) -> None:
        ex1 = "ex1"
        ex2 = "ex2"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_error(230, ex1)]
        msgs2 = [on_next(150, 1), on_error(220, ex2)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e2.pipe(ops.zip(e1), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_error(220, ex2)]

    def test_zip_some_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(215, 2), on_completed(230)]
        msgs2 = [on_next(150, 1), on_error(220, ex)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_error(220, ex)]

    def test_zip_error_some(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(215, 2), on_completed(230)]
        msgs2 = [on_next(150, 1), on_error(220, ex)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e2.pipe(ops.zip(e1), ops.map(sum))

        results = scheduler.start(create)
        assert results.messages == [on_error(220, ex)]

    def test_zip_some_data_asymmetric1(self) -> None:
        scheduler = TestScheduler()

        def msgs1_factory() -> list[Recorded[int]]:
            results: list[Recorded[int]] = []
            for i in range(5):
                results.append(on_next(205 + i * 5, i))
            return results

        msgs1 = msgs1_factory()

        def msgs2_factory() -> list[Recorded[int]]:
            results: list[Recorded[int]] = []
            for i in range(10):
                results.append(on_next(205 + i * 8, i))
            return results

        msgs2 = msgs2_factory()

        length = min(len(msgs1), len(msgs2))
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create).messages
        assert length == len(results)
        for i in range(length):
            _sum = _next_value(msgs1[i]) + _next_value(msgs2[i])
            time = max(msgs1[i].time, msgs2[i].time)
            assert (
                isinstance(results[i].value, OnNext)
                and results[i].time == time
                and _next_value(results[i]) == _sum
            )

    def test_zip_some_data_asymmetric2(self) -> None:
        scheduler = TestScheduler()

        def msgs1_factory() -> list[Recorded[int]]:
            results: list[Recorded[int]] = []
            for i in range(10):
                results.append(on_next(205 + i * 5, i))

            return results

        msgs1 = msgs1_factory()

        def msgs2_factory() -> list[Recorded[int]]:
            results: list[Recorded[int]] = []
            for i in range(5):
                results.append(on_next(205 + i * 8, i))
            return results

        msgs2 = msgs2_factory()

        length = min(len(msgs1), len(msgs2))
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create).messages
        assert length == len(results)
        for i in range(length):
            _sum = _next_value(msgs1[i]) + _next_value(msgs2[i])
            time = max(msgs1[i].time, msgs2[i].time)
            assert (
                isinstance(results[i].value, OnNext)
                and results[i].time == time
                and _next_value(results[i]) == _sum
            )

    def test_zip_some_data_symmetric(self) -> None:
        scheduler = TestScheduler()

        def msgs1_factory() -> list[Recorded[int]]:
            results: list[Recorded[int]] = []
            for i in range(10):
                results.append(on_next(205 + i * 5, i))
            return results

        msgs1 = msgs1_factory()

        def msgs2_factory() -> list[Recorded[int]]:
            results: list[Recorded[int]] = []
            for i in range(10):
                results.append(on_next(205 + i * 8, i))
            return results

        msgs2 = msgs2_factory()

        length = min(len(msgs1), len(msgs2))
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return e1.pipe(ops.zip(e2), ops.map(sum))

        results = scheduler.start(create).messages
        assert length == len(results)
        for i in range(length):
            _sum = _next_value(msgs1[i]) + _next_value(msgs2[i])
            time = max(msgs1[i].time, msgs2[i].time)
            assert (
                isinstance(results[i].value, OnNext)
                and results[i].time == time
                and _next_value(results[i]) == _sum
            )

    def test_zip_with_iterable_never_empty(self) -> None:
        scheduler = TestScheduler()
        n1 = scheduler.create_hot_observable(on_next(150, 1))
        n2: list[int] = []

        def create() -> Observable[int]:
            return n1.pipe(ops.zip_with_iterable(n2), ops.map(sum))

        results = scheduler.start(create)

        assert results.messages == []
        assert n1.subscriptions == [subscribe(200, 1000)]

    def test_zip_with_iterable_empty_empty(self) -> None:
        scheduler = TestScheduler()
        n1 = scheduler.create_hot_observable(on_next(150, 1), on_completed(210))
        n2: list[int] = []

        def create() -> Observable[int]:
            return n1.pipe(ops.zip_with_iterable(n2), ops.map(sum))

        results = scheduler.start(create)

        assert results.messages == [on_completed(210)]
        assert n1.subscriptions == [subscribe(200, 210)]

    def test_zip_with_iterable_empty_non_empty(self) -> None:
        scheduler = TestScheduler()
        n1 = scheduler.create_hot_observable(on_next(150, 1), on_completed(210))
        n2 = [2]

        def create() -> Observable[int]:
            return n1.pipe(ops.zip_with_iterable(n2), ops.map(sum))

        results = scheduler.start(create)

        assert results.messages == [on_completed(210)]
        assert n1.subscriptions == [subscribe(200, 210)]

    def test_zip_with_iterable_non_empty_empty(self) -> None:
        scheduler = TestScheduler()
        n1 = scheduler.create_hot_observable(
            on_next(150, 1), on_next(215, 2), on_completed(220)
        )
        n2: list[int] = []

        def create() -> Observable[int]:
            return n1.pipe(ops.zip_with_iterable(n2), ops.map(sum))

        results = scheduler.start(create)

        assert results.messages == [on_completed(215)]
        assert n1.subscriptions == [subscribe(200, 215)]

    def test_zip_with_iterable_never_non_empty(self) -> None:
        scheduler = TestScheduler()
        n1 = scheduler.create_hot_observable(on_next(150, 1))
        n2 = [2]

        def create() -> Observable[int]:
            return n1.pipe(ops.zip_with_iterable(n2), ops.map(sum))

        results = scheduler.start(create)

        assert results.messages == []
        assert n1.subscriptions == [subscribe(200, 1000)]

    def test_zip_with_iterable_non_empty_non_empty(self) -> None:
        scheduler = TestScheduler()
        n1 = scheduler.create_hot_observable(
            on_next(150, 1), on_next(215, 2), on_completed(230)
        )
        n2 = [3]

        def create() -> Observable[int]:
            return n1.pipe(ops.zip_with_iterable(n2), ops.map(sum))

        results = scheduler.start(create)

        assert results.messages == [on_next(215, 2 + 3), on_completed(230)]
        assert n1.subscriptions == [subscribe(200, 230)]

    def test_zip_with_iterable_error_empty(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        n1 = scheduler.create_hot_observable(on_next(150, 1), on_error(220, ex))
        n2: list[int] = []

        def create() -> Observable[int]:
            return n1.pipe(ops.zip_with_iterable(n2), ops.map(sum))

        results = scheduler.start(create)

        assert results.messages == [on_error(220, ex)]
        assert n1.subscriptions == [subscribe(200, 220)]

    def test_zip_with_iterable_error_some(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        n1 = scheduler.create_hot_observable(on_next(150, 1), on_error(220, ex))
        n2 = [2]

        def create() -> Observable[int]:
            return n1.pipe(ops.zip_with_iterable(n2), ops.map(sum))

        results = scheduler.start(create)

        assert results.messages == [on_error(220, ex)]
        assert n1.subscriptions == [subscribe(200, 220)]

    def test_zip_with_iterable_some_data_both_sides(self) -> None:
        scheduler = TestScheduler()
        n1 = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(220, 3),
            on_next(230, 4),
            on_next(240, 5),
        )
        n2 = [5, 4, 3, 2]

        def create() -> Observable[int]:
            return n1.pipe(ops.zip_with_iterable(n2), ops.map(sum))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210, 7),
            on_next(220, 7),
            on_next(230, 7),
            on_next(240, 7),
        ]
        assert n1.subscriptions == [subscribe(200, 1000)]
