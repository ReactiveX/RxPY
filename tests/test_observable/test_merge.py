import unittest
from typing import Any, cast

import reactivex
from reactivex import Observable, abc
from reactivex import operators as ops
from reactivex.notification import OnCompleted, OnNext
from reactivex.subject import Subject
from reactivex.testing import ReactiveTest, TestScheduler
from reactivex.typing import Subscription

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestMerge(unittest.TestCase):
    def test_merge_never2(self) -> None:
        scheduler = TestScheduler()
        n1 = reactivex.never()
        n2 = reactivex.never()

        def create() -> Observable[Any]:
            return reactivex.merge(n1, n2)

        results = scheduler.start(create)
        assert results.messages == []

    def test_merge_never3(self) -> None:
        scheduler = TestScheduler()
        n1 = reactivex.never()
        n2 = reactivex.never()
        n3 = reactivex.never()

        def create() -> Observable[Any]:
            return reactivex.merge(n1, n2, n3)

        results = scheduler.start(create)
        assert results.messages == []

    def test_merge_empty2(self) -> None:
        scheduler = TestScheduler()
        e1 = reactivex.empty()
        e2 = reactivex.empty()

        def create() -> Observable[Any]:
            return reactivex.merge(e1, e2)

        results = scheduler.start(create)
        assert results.messages == [on_completed(200)]

    def test_merge_empty3(self) -> None:
        scheduler = TestScheduler()
        e1 = reactivex.empty()
        e2 = reactivex.empty()
        e3 = reactivex.empty()

        def create() -> Observable[Any]:
            return reactivex.merge(e1, e2, e3)

        results = scheduler.start(create)
        assert results.messages == [on_completed(200)]

    def test_merge_empty_delayed2_right_last(self) -> None:
        scheduler = TestScheduler()
        l_msgs = [on_next(150, 1), on_completed(240)]
        r_msgs = [on_next(150, 1), on_completed(250)]
        e1 = scheduler.create_hot_observable(l_msgs)
        e2 = scheduler.create_hot_observable(r_msgs)

        def create() -> Observable[Any]:
            return reactivex.merge(e1, e2)

        results = scheduler.start(create)
        assert results.messages == [on_completed(250)]

    def test_merge_empty_delayed2_left_last(self) -> None:
        scheduler = TestScheduler()
        l_msgs = [on_next(150, 1), on_completed(250)]
        r_msgs = [on_next(150, 1), on_completed(240)]
        e1 = scheduler.create_hot_observable(l_msgs)
        e2 = scheduler.create_hot_observable(r_msgs)

        def create() -> Observable[Any]:
            return reactivex.merge(e1, e2)

        results = scheduler.start(create)
        assert results.messages == [on_completed(250)]

    def test_merge_empty_delayed3_middle_last(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(245)]
        msgs2 = [on_next(150, 1), on_completed(250)]
        msgs3 = [on_next(150, 1), on_completed(240)]
        e1 = scheduler.create_hot_observable(msgs1)
        e2 = scheduler.create_hot_observable(msgs2)
        e3 = scheduler.create_hot_observable(msgs3)

        def create() -> Observable[Any]:
            return reactivex.merge(e1, e2, e3)

        results = scheduler.start(create)
        assert results.messages == [on_completed(250)]

    def test_merge_empty_never(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(245)]
        e1 = scheduler.create_hot_observable(msgs1)
        n1 = reactivex.never()

        def create() -> Observable[Any]:
            return reactivex.merge(e1, n1)

        results = scheduler.start(create)
        assert results.messages == []

    def test_merge_never_empty(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(245)]
        e1 = scheduler.create_hot_observable(msgs1)
        n1 = reactivex.never()

        def create() -> Observable[Any]:
            return reactivex.merge(n1, e1)

        results = scheduler.start(create)
        assert results.messages == []

    def test_merge_return_never(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_completed(245)]
        r1 = scheduler.create_hot_observable(msgs1)
        n1 = reactivex.never()

        def create() -> Observable[Any]:
            return reactivex.merge(r1, n1)

        results = scheduler.start(create)
        assert results.messages == [on_next(210, 2)]

    def test_merge_never_return(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_completed(245)]
        r1 = scheduler.create_hot_observable(msgs1)
        n1 = reactivex.never()

        def create() -> Observable[Any]:
            return reactivex.merge(n1, r1)

        results = scheduler.start(create)
        assert results.messages == [on_next(210, 2)]

    def test_merge_error_never(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_error(245, ex)]
        e1 = scheduler.create_hot_observable(msgs1)
        n1 = reactivex.never()

        def create() -> Observable[Any]:
            return reactivex.merge(e1, n1)

        results = scheduler.start(create)
        assert results.messages == [on_next(210, 2), on_error(245, ex)]

    def test_merge_never_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_error(245, ex)]
        e1 = scheduler.create_hot_observable(msgs1)
        n1 = reactivex.never()

        def create() -> Observable[Any]:
            return reactivex.merge(n1, e1)

        results = scheduler.start(create)
        assert results.messages == [on_next(210, 2), on_error(245, ex)]

    def test_merge_empty_return(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(245)]
        msgs2 = [on_next(150, 1), on_next(210, 2), on_completed(250)]
        e1 = scheduler.create_hot_observable(msgs1)
        r1 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[Any]:
            return reactivex.merge(e1, r1)

        results = scheduler.start(create)
        assert results.messages == [on_next(210, 2), on_completed(250)]

    def test_merge_return_empty(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_completed(245)]
        msgs2 = [on_next(150, 1), on_next(210, 2), on_completed(250)]
        e1 = scheduler.create_hot_observable(msgs1)
        r1 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[Any]:
            return reactivex.merge(r1, e1)

        results = scheduler.start(create)
        assert results.messages == [on_next(210, 2), on_completed(250)]

    def test_merge_lots2(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [
            on_next(150, 1),
            on_next(210, 2),
            on_next(220, 4),
            on_next(230, 6),
            on_next(240, 8),
            on_completed(245),
        ]
        msgs2 = [
            on_next(150, 1),
            on_next(215, 3),
            on_next(225, 5),
            on_next(235, 7),
            on_next(245, 9),
            on_completed(250),
        ]
        o1 = scheduler.create_hot_observable(msgs1)
        o2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[Any]:
            return reactivex.merge(o1, o2)

        results = scheduler.start(create).messages
        assert len(results) == 9
        for i, result in enumerate(results[:-1]):
            assert isinstance(result.value, OnNext) and result.value.kind == "N"
            assert result.time == 210 + i * 5
            assert result.value.value == i + 2

        assert (
            isinstance(results[8].value, OnCompleted)
            and results[8].value.kind == "C"
            and results[8].time == 250
        )

    def test_merge_lots3(self) -> None:
        scheduler = TestScheduler()
        msgs1 = [
            on_next(150, 1),
            on_next(210, 2),
            on_next(225, 5),
            on_next(240, 8),
            on_completed(245),
        ]
        msgs2 = [
            on_next(150, 1),
            on_next(215, 3),
            on_next(230, 6),
            on_next(245, 9),
            on_completed(250),
        ]
        msgs3 = [on_next(150, 1), on_next(220, 4), on_next(235, 7), on_completed(240)]
        o1 = scheduler.create_hot_observable(msgs1)
        o2 = scheduler.create_hot_observable(msgs2)
        o3 = scheduler.create_hot_observable(msgs3)

        def create() -> Observable[Any]:
            return reactivex.merge(o1, o2, o3)

        results = scheduler.start(create).messages
        assert len(results) == 9
        for i, result in enumerate(results[:-1]):
            assert (
                isinstance(result.value, OnNext)
                and result.value.kind == "N"
                and result.time == 210 + i * 5
                and result.value.value == i + 2
            )

        assert (
            isinstance(results[8].value, OnCompleted)
            and results[8].value.kind == "C"
            and results[8].time == 250
        )

    def test_merge_error_left(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_next(210, 2), on_error(245, ex)]
        msgs2 = [on_next(150, 1), on_next(215, 3), on_completed(250)]
        o1 = scheduler.create_hot_observable(msgs1)
        o2 = scheduler.create_hot_observable(msgs2)

        def create() -> Observable[Any]:
            return reactivex.merge(o1, o2)

        results = scheduler.start(create)
        assert results.messages == [on_next(210, 2), on_next(215, 3), on_error(245, ex)]

    def test_merge_error_causes_disposal(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs1 = [on_next(150, 1), on_error(210, ex)]
        msgs2 = [on_next(150, 1), on_next(220, 1), on_completed(250)]
        source_not_disposed = [False]
        o1 = scheduler.create_hot_observable(msgs1)

        def action(_: object) -> None:
            source_not_disposed[0] = True

        o2 = scheduler.create_hot_observable(msgs2).pipe(ops.do_action(on_next=action))

        def create() -> Observable[Any]:
            return reactivex.merge(o1, o2)

        results = scheduler.start(create)

        assert results.messages == [on_error(210, ex)]
        assert not source_not_disposed[0]

    def test_merge_observable_of_observable_data(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 101),
                    on_next(20, 102),
                    on_next(110, 103),
                    on_next(120, 104),
                    on_next(210, 105),
                    on_next(220, 106),
                    on_completed(230),
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(10, 201),
                    on_next(20, 202),
                    on_next(30, 203),
                    on_next(40, 200),
                    on_completed(50),
                ),
            ),
            on_next(
                500,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(20, 302),
                    on_next(30, 303),
                    on_next(40, 304),
                    on_next(120, 305),
                    on_completed(150),
                ),
            ),
            on_completed(600),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.merge_all())

        results = scheduler.start(create)
        assert results.messages == [
            on_next(310, 101),
            on_next(320, 102),
            on_next(410, 103),
            on_next(410, 201),
            on_next(420, 104),
            on_next(420, 202),
            on_next(430, 203),
            on_next(440, 200),
            on_next(510, 105),
            on_next(510, 301),
            on_next(520, 106),
            on_next(520, 302),
            on_next(530, 303),
            on_next(540, 304),
            on_next(620, 305),
            on_completed(650),
        ]

    def test_merge_observable_of_observable_data_non_overlapped(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 101), on_next(20, 102), on_completed(230)
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(10, 201),
                    on_next(20, 202),
                    on_next(30, 203),
                    on_next(40, 200),
                    on_completed(50),
                ),
            ),
            on_next(
                500,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(20, 302),
                    on_next(30, 303),
                    on_next(40, 304),
                    on_completed(50),
                ),
            ),
            on_completed(600),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.merge_all())

        results = scheduler.start(create)
        assert results.messages == [
            on_next(310, 101),
            on_next(320, 102),
            on_next(410, 201),
            on_next(420, 202),
            on_next(430, 203),
            on_next(440, 200),
            on_next(510, 301),
            on_next(520, 302),
            on_next(530, 303),
            on_next(540, 304),
            on_completed(600),
        ]

    def test_merge_observable_of_observable_inner_throws(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 101), on_next(20, 102), on_completed(230)
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(10, 201),
                    on_next(20, 202),
                    on_next(30, 203),
                    on_next(40, 200),
                    on_error(50, ex),
                ),
            ),
            on_next(
                500,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(20, 302),
                    on_next(30, 303),
                    on_next(40, 304),
                    on_completed(50),
                ),
            ),
            on_completed(600),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.merge_all())

        results = scheduler.start(create)
        assert results.messages == [
            on_next(310, 101),
            on_next(320, 102),
            on_next(410, 201),
            on_next(420, 202),
            on_next(430, 203),
            on_next(440, 200),
            on_error(450, ex),
        ]

    def test_merge_observable_of_observable_outer_throws(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 101), on_next(20, 102), on_completed(230)
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(10, 201),
                    on_next(20, 202),
                    on_next(30, 203),
                    on_next(40, 200),
                    on_completed(50),
                ),
            ),
            on_error(500, ex),
        )

        def create() -> Observable[int]:
            return xs.pipe(ops.merge_all())

        results = scheduler.start(create)
        assert results.messages == [
            on_next(310, 101),
            on_next(320, 102),
            on_next(410, 201),
            on_next(420, 202),
            on_next(430, 203),
            on_next(440, 200),
            on_error(500, ex),
        ]

    def test_mergeconcat_basic(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                210,
                scheduler.create_cold_observable(
                    on_next(50, 1), on_next(100, 2), on_next(120, 3), on_completed(140)
                ),
            ),
            on_next(
                260,
                scheduler.create_cold_observable(
                    on_next(20, 4), on_next(70, 5), on_completed(200)
                ),
            ),
            on_next(
                270,
                scheduler.create_cold_observable(
                    on_next(10, 6), on_next(90, 7), on_next(110, 8), on_completed(130)
                ),
            ),
            on_next(
                320,
                scheduler.create_cold_observable(
                    on_next(210, 9), on_next(240, 10), on_completed(300)
                ),
            ),
            on_completed(400),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.merge(max_concurrent=2))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(260, 1),
            on_next(280, 4),
            on_next(310, 2),
            on_next(330, 3),
            on_next(330, 5),
            on_next(360, 6),
            on_next(440, 7),
            on_next(460, 8),
            on_next(670, 9),
            on_next(700, 10),
            on_completed(760),
        ]
        assert xs.subscriptions == [subscribe(200, 400)]

    def test_mergeconcat_basic_long(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                210,
                scheduler.create_cold_observable(
                    on_next(50, 1), on_next(100, 2), on_next(120, 3), on_completed(140)
                ),
            ),
            on_next(
                260,
                scheduler.create_cold_observable(
                    on_next(20, 4), on_next(70, 5), on_completed(300)
                ),
            ),
            on_next(
                270,
                scheduler.create_cold_observable(
                    on_next(10, 6), on_next(90, 7), on_next(110, 8), on_completed(130)
                ),
            ),
            on_next(
                320,
                scheduler.create_cold_observable(
                    on_next(210, 9), on_next(240, 10), on_completed(300)
                ),
            ),
            on_completed(400),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.merge(max_concurrent=2))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(260, 1),
            on_next(280, 4),
            on_next(310, 2),
            on_next(330, 3),
            on_next(330, 5),
            on_next(360, 6),
            on_next(440, 7),
            on_next(460, 8),
            on_next(690, 9),
            on_next(720, 10),
            on_completed(780),
        ]
        assert xs.subscriptions == [subscribe(200, 400)]

    def test_mergeconcat_basic_wide(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                210,
                scheduler.create_cold_observable(
                    on_next(50, 1), on_next(100, 2), on_next(120, 3), on_completed(140)
                ),
            ),
            on_next(
                260,
                scheduler.create_cold_observable(
                    on_next(20, 4), on_next(70, 5), on_completed(300)
                ),
            ),
            on_next(
                270,
                scheduler.create_cold_observable(
                    on_next(10, 6), on_next(90, 7), on_next(110, 8), on_completed(130)
                ),
            ),
            on_next(
                420,
                scheduler.create_cold_observable(
                    on_next(210, 9), on_next(240, 10), on_completed(300)
                ),
            ),
            on_completed(450),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.merge(max_concurrent=3))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(260, 1),
            on_next(280, 4),
            on_next(280, 6),
            on_next(310, 2),
            on_next(330, 3),
            on_next(330, 5),
            on_next(360, 7),
            on_next(380, 8),
            on_next(630, 9),
            on_next(660, 10),
            on_completed(720),
        ]
        assert xs.subscriptions == [subscribe(200, 450)]

    def test_mergeconcat_basic_late(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                210,
                scheduler.create_cold_observable(
                    on_next(50, 1), on_next(100, 2), on_next(120, 3), on_completed(140)
                ),
            ),
            on_next(
                260,
                scheduler.create_cold_observable(
                    on_next(20, 4), on_next(70, 5), on_completed(300)
                ),
            ),
            on_next(
                270,
                scheduler.create_cold_observable(
                    on_next(10, 6), on_next(90, 7), on_next(110, 8), on_completed(130)
                ),
            ),
            on_next(
                420,
                scheduler.create_cold_observable(
                    on_next(210, 9), on_next(240, 10), on_completed(300)
                ),
            ),
            on_completed(750),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.merge(max_concurrent=3))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(260, 1),
            on_next(280, 4),
            on_next(280, 6),
            on_next(310, 2),
            on_next(330, 3),
            on_next(330, 5),
            on_next(360, 7),
            on_next(380, 8),
            on_next(630, 9),
            on_next(660, 10),
            on_completed(750),
        ]
        assert xs.subscriptions == [subscribe(200, 750)]

    def test_mergeconcat_disposed(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                210,
                scheduler.create_cold_observable(
                    on_next(50, 1), on_next(100, 2), on_next(120, 3), on_completed(140)
                ),
            ),
            on_next(
                260,
                scheduler.create_cold_observable(
                    on_next(20, 4), on_next(70, 5), on_completed(200)
                ),
            ),
            on_next(
                270,
                scheduler.create_cold_observable(
                    on_next(10, 6), on_next(90, 7), on_next(110, 8), on_completed(130)
                ),
            ),
            on_next(
                320,
                scheduler.create_cold_observable(
                    on_next(210, 9), on_next(240, 10), on_completed(300)
                ),
            ),
            on_completed(400),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.merge(max_concurrent=2))

        results = scheduler.start(create, disposed=450)
        assert results.messages == [
            on_next(260, 1),
            on_next(280, 4),
            on_next(310, 2),
            on_next(330, 3),
            on_next(330, 5),
            on_next(360, 6),
            on_next(440, 7),
        ]
        assert xs.subscriptions == [subscribe(200, 400)]

    def test_mergeconcat_outererror(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                210,
                scheduler.create_cold_observable(
                    on_next(50, 1), on_next(100, 2), on_next(120, 3), on_completed(140)
                ),
            ),
            on_next(
                260,
                scheduler.create_cold_observable(
                    on_next(20, 4), on_next(70, 5), on_completed(200)
                ),
            ),
            on_next(
                270,
                scheduler.create_cold_observable(
                    on_next(10, 6), on_next(90, 7), on_next(110, 8), on_completed(130)
                ),
            ),
            on_next(
                320,
                scheduler.create_cold_observable(
                    on_next(210, 9), on_next(240, 10), on_completed(300)
                ),
            ),
            on_error(400, ex),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.merge(max_concurrent=2))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(260, 1),
            on_next(280, 4),
            on_next(310, 2),
            on_next(330, 3),
            on_next(330, 5),
            on_next(360, 6),
            on_error(400, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 400)]

    def test_mergeconcat_innererror(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(
                210,
                scheduler.create_cold_observable(
                    on_next(50, 1), on_next(100, 2), on_next(120, 3), on_completed(140)
                ),
            ),
            on_next(
                260,
                scheduler.create_cold_observable(
                    on_next(20, 4), on_next(70, 5), on_completed(200)
                ),
            ),
            on_next(
                270,
                scheduler.create_cold_observable(
                    on_next(10, 6), on_next(90, 7), on_next(110, 8), on_error(140, ex)
                ),
            ),
            on_next(
                320,
                scheduler.create_cold_observable(
                    on_next(210, 9), on_next(240, 10), on_completed(300)
                ),
            ),
            on_completed(400),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.merge(max_concurrent=2))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(260, 1),
            on_next(280, 4),
            on_next(310, 2),
            on_next(330, 3),
            on_next(330, 5),
            on_next(360, 6),
            on_next(440, 7),
            on_next(460, 8),
            on_error(490, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 400)]

    def test_merge_112233(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(250, 1), on_next(300, 2), on_next(350, 3), on_completed(360)
        )
        ys = scheduler.create_hot_observable(
            on_next(250, 1), on_next(300, 2), on_next(320, 3), on_completed(340)
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.merge(ys))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(250, 1),
            on_next(250, 1),
            on_next(300, 2),
            on_next(300, 2),
            on_next(320, 3),
            on_next(350, 3),
            on_completed(360),
        ]
        assert xs.subscriptions == [subscribe(200, 360)]


def test_merge_many_synchronous_queued_sources() -> None:
    source: Subject[Observable[int]] = Subject()
    first: Subject[int] = Subject()
    results: list[int] = []
    errors: list[Exception] = []
    completed: list[bool] = []
    source.pipe(ops.merge(max_concurrent=1)).subscribe(
        results.append, errors.append, lambda: completed.append(True)
    )
    source.on_next(first)
    for _ in range(2000):
        source.on_next(reactivex.empty())
    source.on_next(reactivex.just(42))
    source.on_completed()

    first.on_completed()

    assert results == [42]
    assert errors == []
    assert completed == [True]


def test_merge_synchronous_queued_error_stops_drain() -> None:
    source: Subject[Observable[int]] = Subject()
    first: Subject[int] = Subject()
    error = RuntimeError("queued failure")
    errors: list[Exception] = []
    completed: list[bool] = []
    subscriptions: list[bool] = []
    source.pipe(ops.merge(max_concurrent=1)).subscribe(
        on_error=errors.append, on_completed=lambda: completed.append(True)
    )

    def record_subscription(*_: Any) -> None:
        subscriptions.append(True)

    source.on_next(first)
    for _ in range(2000):
        source.on_next(reactivex.empty())
    source.on_next(reactivex.throw(error))
    source.on_next(reactivex.create(cast(Subscription[int], record_subscription)))
    source.on_completed()

    first.on_completed()

    assert errors == [error]
    assert completed == []
    assert subscriptions == []


def test_merge_synchronous_queued_disposal_stops_drain() -> None:
    source: Subject[Observable[int]] = Subject()
    first: Subject[int] = Subject()
    results: list[int] = []
    subscriptions: list[bool] = []

    def on_next(value: int) -> None:
        results.append(value)
        subscription.dispose()

    def record_subscription(*_: Any) -> None:
        subscriptions.append(True)

    subscription = source.pipe(ops.merge(max_concurrent=1)).subscribe(on_next)
    source.on_next(first)
    for _ in range(2000):
        source.on_next(reactivex.empty())
    source.on_next(reactivex.just(42))
    source.on_next(reactivex.create(cast(Subscription[int], record_subscription)))
    source.on_completed()

    first.on_completed()

    assert results == [42]
    assert subscriptions == []


def test_merge_reentrant_source_uses_free_slot_immediately() -> None:
    source: Subject[Observable[int]] = Subject()
    results: list[int] = []

    def emit(
        observer: abc.ObserverBase[int], scheduler: abc.SchedulerBase | None = None
    ) -> None:
        observer.on_next(1)
        observer.on_next(3)
        observer.on_completed()

    def emit_reentrant(
        observer: abc.ObserverBase[int], scheduler: abc.SchedulerBase | None = None
    ) -> None:
        observer.on_next(2)
        observer.on_completed()

    def on_next(value: int) -> None:
        results.append(value)
        if value == 1:
            source.on_next(reactivex.create(cast(Subscription[int], emit_reentrant)))

    source.pipe(ops.merge(max_concurrent=2)).subscribe(on_next)
    source.on_next(reactivex.create(cast(Subscription[int], emit)))
    source.on_completed()

    assert results == [1, 2, 3]
