import unittest
from typing import Any

import reactivex
from reactivex import Observable
from reactivex import operators as ops
from reactivex.testing import ReactiveTest, TestScheduler
from reactivex.testing.hotobservable import HotObservable

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestOnErrorResumeNext(unittest.TestCase):
    def test_on_error_resume_next_no_errors(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_next(220, 3), on_completed(230)]

        msgs2 = [on_next(240, 4), on_completed(250)]

        o1 = scheduler.create_hot_observable(msgs1)
        o2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return o1.pipe(ops.on_error_resume_next(o2))

        results = scheduler.start(create)
        assert results.messages == [
            on_next(210, 2),
            on_next(220, 3),
            on_next(240, 4),
            on_completed(250),
        ]

    def test_on_error_resume_next_error(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_next(220, 3), on_error(230, "ex")]

        msgs2 = [on_next(240, 4), on_completed(250)]

        o1 = scheduler.create_hot_observable(msgs1)
        o2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return o1.pipe(ops.on_error_resume_next(o2))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210, 2),
            on_next(220, 3),
            on_next(240, 4),
            on_completed(250),
        ]

    def test_on_error_resume_next_error_multiple(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_error(220, "ex")]

        msgs2 = [on_next(230, 4), on_error(240, "ex")]

        msgs3 = [on_completed(250)]

        o1 = scheduler.create_hot_observable(msgs1)
        o2 = scheduler.create_hot_observable(msgs2)
        o3 = scheduler.create_hot_observable(msgs3)

        def create() -> Observable[int]:
            return reactivex.on_error_resume_next(o1, o2, o3)

        results = scheduler.start(create)

        assert results.messages == [on_next(210, 2), on_next(230, 4), on_completed(250)]

    def test_on_error_resume_next_empty_return_throw_and_more(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(205)]
        msgs2 = [on_next(215, 2), on_completed(220)]
        msgs3 = [on_next(225, 3), on_next(230, 4), on_completed(235)]
        msgs4 = [on_error(240, "ex")]
        msgs5 = [on_next(245, 5), on_completed(250)]

        o1 = scheduler.create_hot_observable(msgs1)
        o2 = scheduler.create_hot_observable(msgs2)
        o3 = scheduler.create_hot_observable(msgs3)
        o4 = scheduler.create_hot_observable(msgs4)
        o5 = scheduler.create_hot_observable(msgs5)

        def create() -> Observable[int]:
            return reactivex.on_error_resume_next(o1, o2, o3, o4, o5)

        results = scheduler.start(create)

        assert results.messages == [
            on_next(215, 2),
            on_next(225, 3),
            on_next(230, 4),
            on_next(245, 5),
            on_completed(250),
        ]

    def test_on_error_resume_next_empty_return_throw_and_more_ii(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_completed(220)]
        msgs2 = [on_error(230, ex)]
        o1 = scheduler.create_hot_observable(msgs1)
        o2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[Any]:
            return o1.pipe(ops.on_error_resume_next(o2))

        results = scheduler.start(create)

        assert results.messages == [on_next(210, 2), on_completed(230)]

    def test_dispose_cancels_pending_resume(self) -> None:
        for terminal in (on_error(220, "ex"), on_completed(220)):
            scheduler = TestScheduler()
            source = scheduler.create_hot_observable(on_next(210, 1), terminal)
            fallback = scheduler.create_cold_observable(on_next(10, 2))

            # At 220 the source terminates, then disposal runs before the queued resume.
            results = scheduler.start(
                lambda: reactivex.on_error_resume_next(source, fallback), disposed=220
            )

            assert results.messages == [on_next(210, 1)]
            assert fallback.subscriptions == []

    def test_on_error_resume_next_single_source_throws(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_error(230, ex)]
        o1 = scheduler.create_hot_observable(msgs1)

        def create() -> Observable[Any]:
            return reactivex.on_error_resume_next(o1)

        results = scheduler.start(create)

        assert results.messages == [on_completed(230)]

    def test_on_error_resume_next_end_with_never(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_completed(220)]
        o1 = scheduler.create_hot_observable(msgs1)
        o2 = reactivex.never()

        def create() -> Observable[int]:
            return reactivex.on_error_resume_next(o1, o2)

        results = scheduler.start(create)

        assert results.messages == [on_next(210, 2)]

    def test_on_error_resume_next_start_with_never(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_completed(220)]
        o1 = reactivex.never()
        o2 = scheduler.create_hot_observable(msgs1)

        def create() -> Observable[int]:
            return reactivex.on_error_resume_next(o1, o2)

        results = scheduler.start(create)

        assert results.messages == []

    def test_on_error_resume_next_start_with_factory(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_next(220, 3), on_error(230, "ex")]
        o1 = scheduler.create_hot_observable(msgs1)

        def factory(ex: Exception | None) -> HotObservable[int]:
            assert str(ex) == "ex"
            msgs2 = [on_next(240, 4), on_completed(250)]
            return scheduler.create_hot_observable(msgs2)

        def create() -> Observable[int]:
            return reactivex.on_error_resume_next(o1, factory)

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210, 2),
            on_next(220, 3),
            on_next(240, 4),
            on_completed(250),
        ]
