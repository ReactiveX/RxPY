import unittest

import reactivex
from reactivex import operators as ops
from reactivex.notification import OnCompleted, OnError, OnNext
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestFinally(unittest.TestCase):
    def test_finally_only_called_once_empty(self) -> None:
        invasserte_count = [0]

        def action() -> None:
            invasserte_count[0] += 1

        some_observable = reactivex.empty().pipe(ops.finally_action(action))

        d = some_observable.subscribe()
        d.dispose()
        d.dispose()
        self.assertEqual(1, invasserte_count[0])

    def test_finally_empty(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(on_next(150, 1), on_completed(250))
        invasserted = [False]

        def create() -> reactivex.Observable[int]:
            def action() -> None:
                invasserted[0] = True

            return xs.pipe(ops.finally_action(action))

        results = scheduler.start(create).messages
        self.assertEqual(1, len(results))
        assert isinstance(results[0].value, OnCompleted) and results[0].time == 250
        assert invasserted[0]

    def test_finally_return(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1), on_next(210, 2), on_completed(250)
        )
        invasserted = [False]

        def create() -> reactivex.Observable[int]:
            def action() -> None:
                invasserted[0] = True

            return xs.pipe(ops.finally_action(action))

        results = scheduler.start(create).messages
        self.assertEqual(2, len(results))
        assert (
            isinstance(results[0].value, OnNext)
            and results[0].time == 210
            and results[0].value.value == 2
        )
        assert isinstance(results[1].value, OnCompleted) and results[1].time == 250
        assert invasserted[0]

    def test_finally_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(on_next(150, 1), on_error(250, ex))
        invasserted = [False]

        def create() -> reactivex.Observable[int]:
            def action() -> None:
                invasserted[0] = True

            return xs.pipe(ops.finally_action(action))

        results = scheduler.start(create).messages
        self.assertEqual(1, len(results))
        assert (
            isinstance(results[0].value, OnError)
            and results[0].time == 250
            and str(results[0].value.exception) == ex
        )
        assert invasserted[0]
