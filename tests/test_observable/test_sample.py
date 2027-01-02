import unittest
from typing import Any

import reactivex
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


class RxException(Exception):
    pass


class TestSample(unittest.TestCase):
    def test_sample_reentrant_last_value(self) -> None:
        source = Subject[int]()
        sampler = Subject[None]()
        events: list[int | str] = []

        def receive(value: int) -> None:
            events.append(value)
            if value == 1:
                source.on_next(2)
                source.on_next(3)
                source.on_completed()

        source.pipe(ops.sample(sampler)).subscribe(
            receive, on_completed=lambda: events.append("done")
        )
        source.on_next(1)
        sampler.on_next(None)
        assert events == [1]
        sampler.on_next(None)
        assert events == [1, 3, "done"]

    def test_sample_reentrant_source_during_final_tick(self) -> None:
        source = Subject[int]()
        sampler = Subject[None]()
        events: list[int | str] = []

        def receive(value: int) -> None:
            events.append(value)
            source.on_next(2)
            source.on_completed()

        source.pipe(ops.sample(sampler)).subscribe(
            receive, on_completed=lambda: events.append("done")
        )
        source.on_next(1)
        sampler.on_completed()
        assert events == [1, "done"]

    def test_sample_regular(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(230, 3),
            on_next(260, 4),
            on_next(300, 5),
            on_next(350, 6),
            on_next(380, 7),
            on_completed(390),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.sample(50))

        results = scheduler.start(create)
        assert results.messages == [
            on_next(250, 3),
            on_next(300, 5),
            on_next(350, 6),
            on_next(400, 7),
            on_completed(400),
        ]

    def test_sample_sampler_completes_first(self) -> None:
        scheduler = TestScheduler()
        source = scheduler.create_hot_observable(
            on_next(210, 1), on_next(230, 2), on_completed(240)
        )
        sampler = scheduler.create_hot_observable(on_completed(220))

        results = scheduler.start(lambda: source.pipe(ops.sample(sampler)))

        assert results.messages == [on_next(220, 1), on_completed(240)]
        assert source.subscriptions == [subscribe(200, 240)]
        assert sampler.subscriptions == [subscribe(200, 220)]

    def test_sample_source_completes_first(self) -> None:
        scheduler = TestScheduler()
        source = scheduler.create_hot_observable(on_next(210, 1), on_completed(220))
        sampler = scheduler.create_hot_observable(on_completed(230))

        results = scheduler.start(lambda: source.pipe(ops.sample(sampler)))

        assert results.messages == [on_next(230, 1), on_completed(230)]

    def test_sample_source_error_after_sampler_completes(self) -> None:
        scheduler = TestScheduler()
        error = RxException()
        source = scheduler.create_hot_observable(on_error(230, error))
        sampler = scheduler.create_hot_observable(on_completed(220))

        results = scheduler.start(lambda: source.pipe(ops.sample(sampler)))

        assert results.messages == [on_error(230, error)]

    def test_sample_error_in_flight(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(150, 1),
            on_next(210, 2),
            on_next(230, 3),
            on_next(260, 4),
            on_next(300, 5),
            on_next(310, 6),
            on_error(330, ex),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.sample(50))

        results = scheduler.start(create)
        assert results.messages == [on_next(250, 3), on_next(300, 5), on_error(330, ex)]

    def test_sample_empty(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.empty().pipe(ops.sample(0))

        results = scheduler.start(create)
        assert results.messages == [on_completed(200)]

    def test_sample_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.throw(ex).pipe(ops.sample(0))

        results = scheduler.start(create)

        assert results.messages == [on_error(200, ex)]

    def test_sample_never(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            return reactivex.never().pipe(ops.sample(1))

        results = scheduler.start(create)
        assert results.messages == []
