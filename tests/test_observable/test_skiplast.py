import unittest

import pytest

import reactivex
from reactivex import Observable
from reactivex import operators as ops
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestSkipLast(unittest.TestCase):
    def test_skip_last_zero_completed(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
            on_completed(650),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.skip_last(0))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
            on_completed(650),
        ]
        assert xs.subscriptions == [subscribe(200, 650)]

    def test_skip_last_zero_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
            on_error(650, ex),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.skip_last(0))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
            on_error(650, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 650)]

    def test_skip_last_zero_disposed(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.skip_last(0))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
        ]
        assert xs.subscriptions == [subscribe(200, 1000)]

    def test_skip_last_one_completed(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
            on_completed(650),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.skip_last(1))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(250, 2),
            on_next(270, 3),
            on_next(310, 4),
            on_next(360, 5),
            on_next(380, 6),
            on_next(410, 7),
            on_next(590, 8),
            on_completed(650),
        ]
        assert xs.subscriptions == [subscribe(200, 650)]

    def test_skip_last_one_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
            on_error(650, ex),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.skip_last(1))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(250, 2),
            on_next(270, 3),
            on_next(310, 4),
            on_next(360, 5),
            on_next(380, 6),
            on_next(410, 7),
            on_next(590, 8),
            on_error(650, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 650)]

    def test_skip_last_one_disposed(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.skip_last(1))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(250, 2),
            on_next(270, 3),
            on_next(310, 4),
            on_next(360, 5),
            on_next(380, 6),
            on_next(410, 7),
            on_next(590, 8),
        ]
        assert xs.subscriptions == [subscribe(200, 1000)]

    def test_skip_last_three_completed(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
            on_completed(650),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.skip_last(3))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(310, 2),
            on_next(360, 3),
            on_next(380, 4),
            on_next(410, 5),
            on_next(590, 6),
            on_completed(650),
        ]
        assert xs.subscriptions == [subscribe(200, 650)]

    def test_skip_last_three_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
            on_error(650, ex),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.skip_last(3))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(310, 2),
            on_next(360, 3),
            on_next(380, 4),
            on_next(410, 5),
            on_next(590, 6),
            on_error(650, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 650)]

    def test_skip_last_three_disposed(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(250, 3),
            on_next(270, 4),
            on_next(310, 5),
            on_next(360, 6),
            on_next(380, 7),
            on_next(410, 8),
            on_next(590, 9),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.skip_last(3))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(310, 2),
            on_next(360, 3),
            on_next(380, 4),
            on_next(410, 5),
            on_next(590, 6),
        ]
        assert xs.subscriptions == [subscribe(200, 1000)]


@pytest.mark.parametrize("count", [0, 1, 2, 4])
@pytest.mark.parametrize("ends_with_error", [False, True])
def test_skip_last_preserves_none_values(count: int, ends_with_error: bool) -> None:
    scheduler = TestScheduler()
    error = ValueError("source failed")
    values = [None, 1, None, 2]
    terminal = on_error(300, error) if ends_with_error else on_completed(300)
    source = scheduler.create_hot_observable(
        *(on_next(210 + i * 10, value) for i, value in enumerate(values)),
        terminal,
    )

    results = scheduler.start(lambda: source.pipe(ops.skip_last(count)))

    assert results.messages == [
        *(on_next(210 + (i + count) * 10, values[i]) for i in range(4 - count)),
        terminal,
    ]
    assert source.subscriptions == [subscribe(200, 300)]


def test_skip_last_preserves_none_on_each_subscription() -> None:
    result = reactivex.of(None, 1, None, 2).pipe(ops.skip_last(1), ops.to_list())

    assert result.run() == [None, 1, None]
    assert result.run() == [None, 1, None]
