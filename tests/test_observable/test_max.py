# The annotations pyright strict requires make the typed test callbacks look like
# interchangeable primitives; their (value, index) / (acc, value) shapes are dictated
# by the library's callback types, so a wrapper type would add nothing.
# esa-ignore-file: primitive-obsession
import unittest
from typing import cast

from reactivex import Observable
from reactivex import operators as ops
from reactivex.notification import OnError
from reactivex.testing import ReactiveTest, TestScheduler
from reactivex.typing import Comparer

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestMax(unittest.TestCase):
    def test_max_int32_empty(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, 1), on_completed(250)]
        xs = scheduler.create_hot_observable(msgs)

        def create():
            return xs.pipe(ops.max())

        res = scheduler.start(create=create).messages
        self.assertEqual(1, len(res))
        assert (
            isinstance(res[0].value, OnError)
            and res[0].value.kind == "E"
            and res[0].value.exception is not None
        )
        assert res[0].time == 250

    def test_max_int32_return(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, 1), on_next(210, 2), on_completed(250)]
        xs = scheduler.create_hot_observable(msgs)

        def create():
            return xs.pipe(ops.max())

        res = scheduler.start(create=create).messages
        assert res == [on_next(250, 2), on_completed(250)]

    def test_max_int32_some(self) -> None:
        scheduler = TestScheduler()
        msgs = [
            on_next(150, 1),
            on_next(210, 3),
            on_next(220, 4),
            on_next(230, 2),
            on_completed(250),
        ]
        xs = scheduler.create_hot_observable(msgs)

        def create():
            return xs.pipe(ops.max())

        res = scheduler.start(create=create).messages
        assert res == [on_next(250, 4), on_completed(250)]

    def test_max_int32_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs = [on_next(150, 1), on_error(210, ex)]
        xs = scheduler.create_hot_observable(msgs)

        def create():
            return xs.pipe(ops.max())

        res = scheduler.start(create=create).messages
        assert res == [on_error(210, ex)]

    def test_max_int32_never(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, 1)]
        xs = scheduler.create_hot_observable(msgs)

        def create():
            return xs.pipe(ops.max())

        res = scheduler.start(create=create).messages
        assert res == []

    def test_max_of_t_comparer_empty(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, 1), on_completed(250)]

        def reverse_comparer(a: int, b: int) -> int:
            if a > b:
                return -1

            if a < b:
                return 1

            return 0

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[int]:
            return xs.pipe(ops.max(cast(Comparer[int], reverse_comparer)))

        res = scheduler.start(create=create).messages
        self.assertEqual(1, len(res))
        assert (
            isinstance(res[0].value, OnError)
            and res[0].value.kind == "E"
            and res[0].value.exception is not None
        )
        assert res[0].time == 250

    def test_max_of_t_comparer_return(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, "z"), on_next(210, "a"), on_completed(250)]

        def reverse_comparer(a: str, b: str) -> int:
            if a > b:
                return -1

            if a < b:
                return 1

            return 0

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[str]:
            return xs.pipe(ops.max(cast(Comparer[str], reverse_comparer)))

        res = scheduler.start(create=create).messages
        assert res == [on_next(250, "a"), on_completed(250)]

    def test_max_of_t_comparer_some(self) -> None:
        scheduler = TestScheduler()
        msgs = [
            on_next(150, "z"),
            on_next(210, "b"),
            on_next(220, "c"),
            on_next(230, "a"),
            on_completed(250),
        ]

        def reverse_comparer(a: str, b: str) -> int:
            if a > b:
                return -1

            if a < b:
                return 1

            return 0

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[str]:
            return xs.pipe(ops.max(cast(Comparer[str], reverse_comparer)))

        res = scheduler.start(create=create).messages
        assert res == [on_next(250, "a"), on_completed(250)]

    def test_max_of_t_comparer_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs = [on_next(150, "z"), on_error(210, ex)]

        def reverse_comparer(a: str, b: str) -> int:
            if a > b:
                return -1

            if a < b:
                return 1

            return 0

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[str]:
            return xs.pipe(ops.max(cast(Comparer[str], reverse_comparer)))

        res = scheduler.start(create=create).messages
        assert res == [on_error(210, ex)]

    def test_max_of_t_comparer_never(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, "z")]

        def reverse_comparer(a: str, b: str) -> int:
            if a > b:
                return -1

            if a < b:
                return 1

            return 0

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[str]:
            return xs.pipe(ops.max(cast(Comparer[str], reverse_comparer)))

        res = scheduler.start(create=create).messages
        assert res == []

    def test_max_of_t_comparer_throws(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs = [
            on_next(150, "z"),
            on_next(210, "b"),
            on_next(220, "c"),
            on_next(230, "a"),
            on_completed(250),
        ]

        def reverse_comparer(a: str, b: str) -> int:
            raise Exception(ex)

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[str]:
            return xs.pipe(ops.max(cast(Comparer[str], reverse_comparer)))

        res = scheduler.start(create=create).messages

        assert res == [on_error(220, ex)]
