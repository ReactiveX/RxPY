import unittest
from typing import Any, NoReturn

import pytest

from reactivex import Observable
from reactivex import operators as ops
from reactivex.subject import Subject
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestFind(unittest.TestCase):
    def test_find_never(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(on_next(150, 1))

        def create() -> Observable[Any]:
            return xs.pipe(ops.find(lambda x, i, s: True))

        res = scheduler.start(create)

        assert res.messages == []

    def test_find_empty(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(on_next(150, 1), on_completed(210))

        def create() -> Observable[Any]:
            return xs.pipe(ops.find(lambda x, i, s: True))

        res = scheduler.start(create)

        assert res.messages == [on_next(210, None), on_completed(210)]

    def test_find_single(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1), on_next(210, 2), on_completed(220)
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.find(lambda x, i, s: x == 2))

        res = scheduler.start(create)

        assert res.messages == [on_next(210, 2), on_completed(210)]

    def test_find_notfound(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1), on_next(210, 2), on_completed(220)
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.find(lambda x, i, s: x == 3))

        res = scheduler.start(create)

        assert res.messages == [on_next(220, None), on_completed(220)]

    def test_find_Error(self) -> None:
        ex = Exception("error")
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1), on_next(210, 2), on_error(220, ex)
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.find(lambda x, i, s: x == 3))

        res = scheduler.start(create)

        assert res.messages == [on_error(220, ex)]

    def test_find_throws(self) -> None:
        ex = "error"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1), on_next(210, 2), on_completed(220)
        )

        def create() -> Observable[int | None]:
            def predicate(x: int, i: int, source: Observable[int]) -> NoReturn:
                raise Exception(ex)

            return xs.pipe(ops.find(predicate))

        res = scheduler.start(create)

        assert res.messages == [on_error(210, ex)]


@pytest.mark.parametrize("yield_index", [False, True])
@pytest.mark.parametrize("notification", ["next", "completed", "error"])
def test_find_ignores_reentrant_notifications_after_match(
    yield_index: bool, notification: str
) -> None:
    source = Subject[int]()
    predicate_calls: list[tuple[int, int]] = []
    events: list[tuple[str, int | Exception | None]] = []

    def predicate(value: int, index: int, _: Observable[int]) -> bool:
        predicate_calls.append((value, index))
        return value > 0

    def on_result(value: int | None) -> None:
        events.append(("next", value))
        if len(events) != 1:
            return
        if notification == "next":
            source.on_next(20)
        elif notification == "completed":
            source.on_completed()
        else:
            source.on_error(ValueError("reentrant error"))

    operator = ops.find_index if yield_index else ops.find
    source.pipe(operator(predicate)).subscribe(
        on_result,
        lambda error: events.append(("error", error)),
        lambda: events.append(("completed", None)),
    )
    source.on_next(0)
    source.on_next(10)

    assert events == [("next", 1 if yield_index else 10), ("completed", None)]
    assert predicate_calls == [(0, 0), (10, 1)]
