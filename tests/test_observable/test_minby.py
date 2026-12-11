import unittest
from collections.abc import Callable
from typing import Any, NoReturn, cast

from reactivex import Notification, Observable
from reactivex import operators as ops
from reactivex.testing import ReactiveTest, TestScheduler
from reactivex.typing import Comparer

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


def _as_comparer(func: Callable[[Any, Any], int]) -> Comparer[Any]:
    # min_by is annotated with a bool-returning Comparer, but the implementation
    # uses sub-comparer semantics (negative/zero/positive int). Library typing issue.
    return cast(Comparer[Any], func)


class RxException(Exception):
    pass


# Helper function for raising exceptions within lambdas
def _raise(ex: Exception) -> NoReturn:
    raise RxException(ex)


class TestMinBy(unittest.TestCase):
    def test_min_by_empty(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, {"key": 1, "value": "z"}), on_completed(250)
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.min_by(lambda x: x["key"]))

        res = scheduler.start(create=create).messages
        assert 2 == len(res)
        assert isinstance(res[0].value, Notification)
        assert 0 == len(res[0].value.value)
        assert isinstance(res[1].value, Notification)
        assert res[1].value.kind == "C" and res[1].time == 250

    def test_min_by_return(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 2, "value": "a"}),
            on_completed(250),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.min_by(lambda x: x["key"]))

        res = scheduler.start(create=create).messages
        self.assertEqual(2, len(res))
        assert isinstance(res[0].value, Notification)
        assert res[0].value.kind == "N"
        self.assertEqual(1, len(res[0].value.value))
        self.assertEqual(2, res[0].value.value[0]["key"])
        self.assertEqual("a", res[0].value.value[0]["value"])
        assert isinstance(res[1].value, Notification)
        assert res[1].value.kind == "C" and res[1].time == 250

    def test_min_by_some(self) -> None:
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 3, "value": "b"}),
            on_next(220, {"key": 2, "value": "c"}),
            on_next(230, {"key": 4, "value": "a"}),
            on_completed(250),
        ]

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(ops.min_by(lambda x: x["key"]))

        res = scheduler.start(create=create).messages

        self.assertEqual(2, len(res))
        assert isinstance(res[0].value, Notification)
        assert res[0].value.kind == "N"
        self.assertEqual(1, len(res[0].value.value))
        self.assertEqual(2, res[0].value.value[0]["key"])
        self.assertEqual("c", res[0].value.value[0]["value"])
        assert isinstance(res[1].value, Notification)
        assert res[1].value.kind == "C" and res[1].time == 250

    def test_min_by_multiple(self) -> None:
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 3, "value": "b"}),
            on_next(215, {"key": 2, "value": "d"}),
            on_next(220, {"key": 3, "value": "c"}),
            on_next(225, {"key": 2, "value": "y"}),
            on_next(230, {"key": 4, "value": "a"}),
            on_next(235, {"key": 4, "value": "r"}),
            on_completed(250),
        ]
        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(ops.min_by(lambda x: x["key"]))

        res = scheduler.start(create=create).messages

        self.assertEqual(2, len(res))
        assert isinstance(res[0].value, Notification)
        assert res[0].value.kind == "N"
        self.assertEqual(2, len(res[0].value.value))
        self.assertEqual(2, res[0].value.value[0]["key"])
        self.assertEqual("d", res[0].value.value[0]["value"])
        self.assertEqual(2, res[0].value.value[1]["key"])
        self.assertEqual("y", res[0].value.value[1]["value"])
        assert isinstance(res[1].value, Notification)
        assert res[1].value.kind == "C" and res[1].time == 250

    def test_min_by_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs = [on_next(150, {"key": 1, "value": "z"}), on_error(210, ex)]
        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(ops.min_by(lambda x: x["key"]))

        res = scheduler.start(create=create).messages
        assert res == [on_error(210, ex)]

    def test_min_by_never(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, {"key": 1, "value": "z"})]
        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(ops.min_by(lambda x: x["key"]))

        res = scheduler.start(create=create).messages

        assert res == []

    def test_min_by_comparer_empty(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, {"key": 1, "value": "z"}), on_completed(250)]

        def reverse_comparer(a: Any, b: Any) -> int:
            if a > b:
                return -1

            if a == b:
                return 0
            return 1

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(
                ops.min_by(lambda x: x["key"], _as_comparer(reverse_comparer))
            )

        res = scheduler.start(create=create).messages
        self.assertEqual(2, len(res))
        assert isinstance(res[0].value, Notification)
        self.assertEqual(0, len(res[0].value.value))
        assert isinstance(res[1].value, Notification)
        assert res[1].value.kind == "C" and res[1].time == 250

    def test_min_by_comparer_return(self) -> None:
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 2, "value": "a"}),
            on_completed(250),
        ]

        def reverse_comparer(a: Any, b: Any) -> int:
            if a > b:
                return -1

            if a == b:
                return 0
            return 1

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(
                ops.min_by(lambda x: x["key"], _as_comparer(reverse_comparer))
            )

        res = scheduler.start(create=create).messages
        self.assertEqual(2, len(res))
        assert isinstance(res[0].value, Notification)
        assert res[0].value.kind == "N"
        self.assertEqual(1, len(res[0].value.value))
        self.assertEqual(2, res[0].value.value[0]["key"])
        self.assertEqual("a", res[0].value.value[0]["value"])
        assert isinstance(res[1].value, Notification)
        assert res[1].value.kind == "C" and res[1].time == 250

    def test_min_by_comparer_some(self) -> None:
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 3, "value": "b"}),
            on_next(220, {"key": 20, "value": "c"}),
            on_next(230, {"key": 4, "value": "a"}),
            on_completed(250),
        ]

        def reverse_comparer(a: Any, b: Any) -> int:
            if a > b:
                return -1

            if a == b:
                return 0
            return 1

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(
                ops.min_by(lambda x: x["key"], _as_comparer(reverse_comparer))
            )

        res = scheduler.start(create=create).messages
        self.assertEqual(2, len(res))
        assert isinstance(res[0].value, Notification)
        assert res[0].value.kind == "N"
        self.assertEqual(1, len(res[0].value.value))
        self.assertEqual(20, res[0].value.value[0]["key"])
        self.assertEqual("c", res[0].value.value[0]["value"])
        assert isinstance(res[1].value, Notification)
        assert res[1].value.kind == "C" and res[1].time == 250

    def test_min_by_comparer_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs = [on_next(150, {"key": 1, "value": "z"}), on_error(210, ex)]

        def reverse_comparer(a: Any, b: Any) -> int:
            if a > b:
                return -1

            if a == b:
                return 0

            return 1

        def create() -> Observable[Any]:
            return xs.pipe(
                ops.min_by(lambda x: x["key"], _as_comparer(reverse_comparer))
            )

        xs = scheduler.create_hot_observable(msgs)
        res = scheduler.start(create=create).messages
        assert res == [on_error(210, ex)]

    def test_min_by_comparer_never(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, {"key": 1, "value": "z"})]

        def reverse_comparer(a: Any, b: Any) -> int:
            if a > b:
                return -1

            if a == b:
                return 0

            return 1

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(
                ops.min_by(lambda x: x["key"], _as_comparer(reverse_comparer))
            )

        res = scheduler.start(create=create).messages
        assert res == []

    def test_min_by_mapper_throws(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 3, "value": "b"}),
            on_next(220, {"key": 2, "value": "c"}),
            on_next(230, {"key": 4, "value": "a"}),
            on_completed(250),
        ]

        def reverse_comparer(a: Any, b: Any) -> int:
            if a > b:
                return -1

            if a == b:
                return 0

            return 1

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(
                ops.min_by(
                    lambda x: _raise(Exception(ex)), _as_comparer(reverse_comparer)
                )
            )

        res = scheduler.start(create=create).messages
        assert res == [on_error(210, ex)]

    def test_min_by_comparer_throws(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 3, "value": "b"}),
            on_next(220, {"key": 2, "value": "c"}),
            on_next(230, {"key": 4, "value": "a"}),
            on_completed(250),
        ]

        def reverse_comparer(a: Any, b: Any) -> int:
            _raise(Exception(ex))

        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(
                ops.min_by(lambda x: x["key"], _as_comparer(reverse_comparer))
            )

        res = scheduler.start(create=create).messages
        assert res == [on_error(220, ex)]
