import unittest
from typing import Any

import reactivex
from reactivex import Observable
from reactivex import operators as ops
from reactivex.notification import OnNext
from reactivex.testing import ReactiveTest, TestScheduler
from reactivex.testing.coldobservable import ColdObservable
from reactivex.testing.hotobservable import HotObservable

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


def inner(xs: HotObservable[ColdObservable[int]], index: int) -> ColdObservable[int]:
    value = xs.messages[index].value
    assert isinstance(value, OnNext)
    return value.value


class TestFlatMap(unittest.TestCase):
    def test_flat_map_then_complete_complete(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(100, 4),
            on_next(200, 2),
            on_next(300, 3),
            on_next(400, 1),
            on_completed(500),
        )
        ys = scheduler.create_cold_observable(
            on_next(50, "foo"),
            on_next(100, "bar"),
            on_next(150, "baz"),
            on_next(200, "qux"),
            on_completed(250),
        )

        def factory() -> Observable[Any]:
            return xs.pipe(ops.flat_map(ys))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(350, "foo"),
            on_next(400, "bar"),
            on_next(450, "baz"),
            on_next(450, "foo"),
            on_next(500, "qux"),
            on_next(500, "bar"),
            on_next(550, "baz"),
            on_next(550, "foo"),
            on_next(600, "qux"),
            on_next(600, "bar"),
            on_next(650, "baz"),
            on_next(650, "foo"),
            on_next(700, "qux"),
            on_next(700, "bar"),
            on_next(750, "baz"),
            on_next(800, "qux"),
            on_completed(850),
        ]
        assert xs.subscriptions == [subscribe(200, 700)]
        assert ys.subscriptions == [
            subscribe(300, 550),
            subscribe(400, 650),
            subscribe(500, 750),
            subscribe(600, 850),
        ]

    def test_flat_map_then_complete_complete_2(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(100, 4),
            on_next(200, 2),
            on_next(300, 3),
            on_next(400, 1),
            on_completed(700),
        )
        ys = scheduler.create_cold_observable(
            on_next(50, "foo"),
            on_next(100, "bar"),
            on_next(150, "baz"),
            on_next(200, "qux"),
            on_completed(250),
        )

        def factory() -> Observable[Any]:
            return xs.pipe(ops.flat_map(ys))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(350, "foo"),
            on_next(400, "bar"),
            on_next(450, "baz"),
            on_next(450, "foo"),
            on_next(500, "qux"),
            on_next(500, "bar"),
            on_next(550, "baz"),
            on_next(550, "foo"),
            on_next(600, "qux"),
            on_next(600, "bar"),
            on_next(650, "baz"),
            on_next(650, "foo"),
            on_next(700, "qux"),
            on_next(700, "bar"),
            on_next(750, "baz"),
            on_next(800, "qux"),
            on_completed(900),
        ]
        assert xs.subscriptions == [subscribe(200, 900)]
        assert ys.subscriptions == [
            subscribe(300, 550),
            subscribe(400, 650),
            subscribe(500, 750),
            subscribe(600, 850),
        ]

    def test_flat_map_then_never_complete(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(100, 4),
            on_next(200, 2),
            on_next(300, 3),
            on_next(400, 1),
            on_next(500, 5),
            on_next(700, 0),
        )
        ys = scheduler.create_cold_observable(
            on_next(50, "foo"),
            on_next(100, "bar"),
            on_next(150, "baz"),
            on_next(200, "qux"),
            on_completed(250),
        )
        results = scheduler.start(lambda: xs.pipe(ops.flat_map(ys)))

        assert results.messages == [
            on_next(350, "foo"),
            on_next(400, "bar"),
            on_next(450, "baz"),
            on_next(450, "foo"),
            on_next(500, "qux"),
            on_next(500, "bar"),
            on_next(550, "baz"),
            on_next(550, "foo"),
            on_next(600, "qux"),
            on_next(600, "bar"),
            on_next(650, "baz"),
            on_next(650, "foo"),
            on_next(700, "qux"),
            on_next(700, "bar"),
            on_next(750, "baz"),
            on_next(750, "foo"),
            on_next(800, "qux"),
            on_next(800, "bar"),
            on_next(850, "baz"),
            on_next(900, "qux"),
            on_next(950, "foo"),
        ]
        assert xs.subscriptions == [subscribe(200, 1000)]
        assert ys.subscriptions == [
            subscribe(300, 550),
            subscribe(400, 650),
            subscribe(500, 750),
            subscribe(600, 850),
            subscribe(700, 950),
            subscribe(900, 1000),
        ]

    def test_flat_map_then_complete_never(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(100, 4),
            on_next(200, 2),
            on_next(300, 3),
            on_next(400, 1),
            on_completed(500),
        )
        ys = scheduler.create_cold_observable(
            on_next(50, "foo"),
            on_next(100, "bar"),
            on_next(150, "baz"),
            on_next(200, "qux"),
        )
        results = scheduler.start(lambda: xs.pipe(ops.flat_map(ys)))

        assert results.messages == [
            on_next(350, "foo"),
            on_next(400, "bar"),
            on_next(450, "baz"),
            on_next(450, "foo"),
            on_next(500, "qux"),
            on_next(500, "bar"),
            on_next(550, "baz"),
            on_next(550, "foo"),
            on_next(600, "qux"),
            on_next(600, "bar"),
            on_next(650, "baz"),
            on_next(650, "foo"),
            on_next(700, "qux"),
            on_next(700, "bar"),
            on_next(750, "baz"),
            on_next(800, "qux"),
        ]
        assert xs.subscriptions == [subscribe(200, 700)]
        assert ys.subscriptions == [
            subscribe(300, 1000),
            subscribe(400, 1000),
            subscribe(500, 1000),
            subscribe(600, 1000),
        ]

    def test_flat_map_then_complete_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(100, 4),
            on_next(200, 2),
            on_next(300, 3),
            on_next(400, 1),
            on_completed(500),
        )
        ys = scheduler.create_cold_observable(
            on_next(50, "foo"),
            on_next(100, "bar"),
            on_next(150, "baz"),
            on_next(200, "qux"),
            on_error(300, ex),
        )
        results = scheduler.start(lambda: xs.pipe(ops.flat_map(ys)))

        assert results.messages == [
            on_next(350, "foo"),
            on_next(400, "bar"),
            on_next(450, "baz"),
            on_next(450, "foo"),
            on_next(500, "qux"),
            on_next(500, "bar"),
            on_next(550, "baz"),
            on_next(550, "foo"),
            on_error(600, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 600)]
        assert ys.subscriptions == [
            subscribe(300, 600),
            subscribe(400, 600),
            subscribe(500, 600),
            subscribe(600, 600),
        ]

    def test_flat_map_then_error_complete(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(100, 4),
            on_next(200, 2),
            on_next(300, 3),
            on_next(400, 1),
            on_error(500, ex),
        )
        ys = scheduler.create_cold_observable(
            on_next(50, "foo"),
            on_next(100, "bar"),
            on_next(150, "baz"),
            on_next(200, "qux"),
            on_completed(250),
        )
        results = scheduler.start(lambda: xs.pipe(ops.flat_map(ys)))

        assert results.messages == [
            on_next(350, "foo"),
            on_next(400, "bar"),
            on_next(450, "baz"),
            on_next(450, "foo"),
            on_next(500, "qux"),
            on_next(500, "bar"),
            on_next(550, "baz"),
            on_next(550, "foo"),
            on_next(600, "qux"),
            on_next(600, "bar"),
            on_next(650, "baz"),
            on_next(650, "foo"),
            on_error(700, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 700)]
        assert ys.subscriptions == [
            subscribe(300, 550),
            subscribe(400, 650),
            subscribe(500, 700),
            subscribe(600, 700),
        ]

    def test_flat_map_then_error_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_cold_observable(
            on_next(100, 4),
            on_next(200, 2),
            on_next(300, 3),
            on_next(400, 1),
            on_error(500, ex),
        )
        ys = scheduler.create_cold_observable(
            on_next(50, "foo"),
            on_next(100, "bar"),
            on_next(150, "baz"),
            on_next(200, "qux"),
            on_error(250, ex),
        )
        results = scheduler.start(lambda: xs.pipe(ops.flat_map(ys)))

        assert results.messages == [
            on_next(350, "foo"),
            on_next(400, "bar"),
            on_next(450, "baz"),
            on_next(450, "foo"),
            on_next(500, "qux"),
            on_next(500, "bar"),
            on_error(550, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 550)]
        assert ys.subscriptions == [
            subscribe(300, 550),
            subscribe(400, 550),
            subscribe(500, 550),
        ]

    def test_flat_map_complete(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(5, scheduler.create_cold_observable(on_error(1, "ex1"))),
            on_next(105, scheduler.create_cold_observable(on_error(1, "ex2"))),
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 102),
                    on_next(90, 103),
                    on_next(110, 104),
                    on_next(190, 105),
                    on_next(440, 106),
                    on_completed(460),
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(180, 202), on_next(190, 203), on_completed(205)
                ),
            ),
            on_next(
                550,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(50, 302),
                    on_next(70, 303),
                    on_next(260, 304),
                    on_next(310, 305),
                    on_completed(410),
                ),
            ),
            on_next(750, scheduler.create_cold_observable(on_completed(40))),
            on_next(
                850,
                scheduler.create_cold_observable(
                    on_next(80, 401), on_next(90, 402), on_completed(100)
                ),
            ),
            on_completed(900),
        )

        def factory() -> Observable[Any]:
            return xs.pipe(ops.flat_map(lambda x: x))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(310, 102),
            on_next(390, 103),
            on_next(410, 104),
            on_next(490, 105),
            on_next(560, 301),
            on_next(580, 202),
            on_next(590, 203),
            on_next(600, 302),
            on_next(620, 303),
            on_next(740, 106),
            on_next(810, 304),
            on_next(860, 305),
            on_next(930, 401),
            on_next(940, 402),
            on_completed(960),
        ]
        assert xs.subscriptions == [subscribe(200, 900)]
        assert inner(xs, 2).subscriptions == [subscribe(300, 760)]
        assert inner(xs, 3).subscriptions == [subscribe(400, 605)]
        assert inner(xs, 4).subscriptions == [subscribe(550, 960)]
        assert inner(xs, 5).subscriptions == [subscribe(750, 790)]
        assert inner(xs, 6).subscriptions == [subscribe(850, 950)]

    def test_flat_map_complete_inner_not_complete(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(5, scheduler.create_cold_observable(on_error(1, "ex1"))),
            on_next(105, scheduler.create_cold_observable(on_error(1, "ex2"))),
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 102),
                    on_next(90, 103),
                    on_next(110, 104),
                    on_next(190, 105),
                    on_next(440, 106),
                    on_completed(460),
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(on_next(180, 202), on_next(190, 203)),
            ),
            on_next(
                550,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(50, 302),
                    on_next(70, 303),
                    on_next(260, 304),
                    on_next(310, 305),
                    on_completed(410),
                ),
            ),
            on_next(750, scheduler.create_cold_observable(on_completed(40))),
            on_next(
                850,
                scheduler.create_cold_observable(
                    on_next(80, 401), on_next(90, 402), on_completed(100)
                ),
            ),
            on_completed(900),
        )

        def factory() -> Observable[Any]:
            return xs.pipe(ops.flat_map(lambda x: x))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(310, 102),
            on_next(390, 103),
            on_next(410, 104),
            on_next(490, 105),
            on_next(560, 301),
            on_next(580, 202),
            on_next(590, 203),
            on_next(600, 302),
            on_next(620, 303),
            on_next(740, 106),
            on_next(810, 304),
            on_next(860, 305),
            on_next(930, 401),
            on_next(940, 402),
        ]
        assert xs.subscriptions == [subscribe(200, 900)]
        assert inner(xs, 2).subscriptions == [subscribe(300, 760)]
        assert inner(xs, 3).subscriptions == [subscribe(400, 1000)]
        assert inner(xs, 4).subscriptions == [subscribe(550, 960)]
        assert inner(xs, 5).subscriptions == [subscribe(750, 790)]
        assert inner(xs, 6).subscriptions == [subscribe(850, 950)]

    def test_flat_map_complete_outer_not_complete(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(5, scheduler.create_cold_observable(on_error(1, "ex1"))),
            on_next(105, scheduler.create_cold_observable(on_error(1, "ex2"))),
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 102),
                    on_next(90, 103),
                    on_next(110, 104),
                    on_next(190, 105),
                    on_next(440, 106),
                    on_completed(460),
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(180, 202), on_next(190, 203), on_completed(205)
                ),
            ),
            on_next(
                550,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(50, 302),
                    on_next(70, 303),
                    on_next(260, 304),
                    on_next(310, 305),
                    on_completed(410),
                ),
            ),
            on_next(750, scheduler.create_cold_observable(on_completed(40))),
            on_next(
                850,
                scheduler.create_cold_observable(
                    on_next(80, 401), on_next(90, 402), on_completed(100)
                ),
            ),
        )

        def factory() -> Observable[Any]:
            return xs.pipe(ops.flat_map(lambda x: x))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(310, 102),
            on_next(390, 103),
            on_next(410, 104),
            on_next(490, 105),
            on_next(560, 301),
            on_next(580, 202),
            on_next(590, 203),
            on_next(600, 302),
            on_next(620, 303),
            on_next(740, 106),
            on_next(810, 304),
            on_next(860, 305),
            on_next(930, 401),
            on_next(940, 402),
        ]
        assert xs.subscriptions == [subscribe(200, 1000)]
        assert inner(xs, 2).subscriptions == [subscribe(300, 760)]
        assert inner(xs, 3).subscriptions == [subscribe(400, 605)]
        assert inner(xs, 4).subscriptions == [subscribe(550, 960)]
        assert inner(xs, 5).subscriptions == [subscribe(750, 790)]
        assert inner(xs, 6).subscriptions == [subscribe(850, 950)]

    def test_flat_map_error_outer(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(5, scheduler.create_cold_observable(on_error(1, "ex1"))),
            on_next(105, scheduler.create_cold_observable(on_error(1, "ex2"))),
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 102),
                    on_next(90, 103),
                    on_next(110, 104),
                    on_next(190, 105),
                    on_next(440, 106),
                    on_completed(460),
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(180, 202), on_next(190, 203), on_completed(205)
                ),
            ),
            on_next(
                550,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(50, 302),
                    on_next(70, 303),
                    on_next(260, 304),
                    on_next(310, 305),
                    on_completed(410),
                ),
            ),
            on_next(750, scheduler.create_cold_observable(on_completed(40))),
            on_next(
                850,
                scheduler.create_cold_observable(
                    on_next(80, 401), on_next(90, 402), on_completed(100)
                ),
            ),
            on_error(900, ex),
        )

        def factory() -> Observable[Any]:
            return xs.pipe(ops.flat_map(lambda x: x))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(310, 102),
            on_next(390, 103),
            on_next(410, 104),
            on_next(490, 105),
            on_next(560, 301),
            on_next(580, 202),
            on_next(590, 203),
            on_next(600, 302),
            on_next(620, 303),
            on_next(740, 106),
            on_next(810, 304),
            on_next(860, 305),
            on_error(900, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 900)]
        assert inner(xs, 2).subscriptions == [subscribe(300, 760)]
        assert inner(xs, 3).subscriptions == [subscribe(400, 605)]
        assert inner(xs, 4).subscriptions == [subscribe(550, 900)]
        assert inner(xs, 5).subscriptions == [subscribe(750, 790)]
        assert inner(xs, 6).subscriptions == [subscribe(850, 900)]

    def test_flat_map_error_inner(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(5, scheduler.create_cold_observable(on_error(1, "ex1"))),
            on_next(105, scheduler.create_cold_observable(on_error(1, "ex2"))),
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 102),
                    on_next(90, 103),
                    on_next(110, 104),
                    on_next(190, 105),
                    on_next(440, 106),
                    on_error(460, ex),
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(180, 202), on_next(190, 203), on_completed(205)
                ),
            ),
            on_next(
                550,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(50, 302),
                    on_next(70, 303),
                    on_next(260, 304),
                    on_next(310, 305),
                    on_completed(410),
                ),
            ),
            on_next(750, scheduler.create_cold_observable(on_completed(40))),
            on_next(
                850,
                scheduler.create_cold_observable(
                    on_next(80, 401), on_next(90, 402), on_completed(100)
                ),
            ),
            on_completed(900),
        )

        def factory() -> Observable[Any]:
            return xs.pipe(ops.flat_map(lambda x: x))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(310, 102),
            on_next(390, 103),
            on_next(410, 104),
            on_next(490, 105),
            on_next(560, 301),
            on_next(580, 202),
            on_next(590, 203),
            on_next(600, 302),
            on_next(620, 303),
            on_next(740, 106),
            on_error(760, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 760)]
        assert inner(xs, 2).subscriptions == [subscribe(300, 760)]
        assert inner(xs, 3).subscriptions == [subscribe(400, 605)]
        assert inner(xs, 4).subscriptions == [subscribe(550, 760)]
        assert inner(xs, 5).subscriptions == [subscribe(750, 760)]
        assert inner(xs, 6).subscriptions == []

    def test_flat_map_dispose(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(5, scheduler.create_cold_observable(on_error(1, "ex1"))),
            on_next(105, scheduler.create_cold_observable(on_error(1, "ex2"))),
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 102),
                    on_next(90, 103),
                    on_next(110, 104),
                    on_next(190, 105),
                    on_next(440, 106),
                    on_completed(460),
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(180, 202), on_next(190, 203), on_completed(205)
                ),
            ),
            on_next(
                550,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(50, 302),
                    on_next(70, 303),
                    on_next(260, 304),
                    on_next(310, 305),
                    on_completed(410),
                ),
            ),
            on_next(750, scheduler.create_cold_observable(on_completed(40))),
            on_next(
                850,
                scheduler.create_cold_observable(
                    on_next(80, 401), on_next(90, 402), on_completed(100)
                ),
            ),
            on_completed(900),
        )

        def create() -> Observable[Any]:
            return xs.pipe(ops.flat_map(lambda x: x))

        results = scheduler.start(create, disposed=700)

        assert results.messages == [
            on_next(310, 102),
            on_next(390, 103),
            on_next(410, 104),
            on_next(490, 105),
            on_next(560, 301),
            on_next(580, 202),
            on_next(590, 203),
            on_next(600, 302),
            on_next(620, 303),
        ]
        assert xs.subscriptions == [subscribe(200, 700)]
        assert inner(xs, 2).subscriptions == [subscribe(300, 700)]
        assert inner(xs, 3).subscriptions == [subscribe(400, 605)]
        assert inner(xs, 4).subscriptions == [subscribe(550, 700)]
        assert inner(xs, 5).subscriptions == []
        assert inner(xs, 6).subscriptions == []

    def test_flat_map_on_error(self) -> None:
        invoked = [0]
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(5, scheduler.create_cold_observable(on_error(1, "ex1"))),
            on_next(105, scheduler.create_cold_observable(on_error(1, "ex2"))),
            on_next(
                300,
                scheduler.create_cold_observable(
                    on_next(10, 102),
                    on_next(90, 103),
                    on_next(110, 104),
                    on_next(190, 105),
                    on_next(440, 106),
                    on_completed(460),
                ),
            ),
            on_next(
                400,
                scheduler.create_cold_observable(
                    on_next(180, 202), on_next(190, 203), on_completed(205)
                ),
            ),
            on_next(
                550,
                scheduler.create_cold_observable(
                    on_next(10, 301),
                    on_next(50, 302),
                    on_next(70, 303),
                    on_next(260, 304),
                    on_next(310, 305),
                    on_completed(410),
                ),
            ),
            on_next(750, scheduler.create_cold_observable(on_completed(40))),
            on_next(
                850,
                scheduler.create_cold_observable(
                    on_next(80, 401), on_next(90, 402), on_completed(100)
                ),
            ),
            on_completed(900),
        )

        def factory() -> Observable[Any]:
            def projection(x: ColdObservable[int]) -> ColdObservable[int]:
                invoked[0] += 1
                if invoked[0] == 3:
                    raise Exception(ex)
                return x

            return xs.pipe(ops.flat_map(projection))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(310, 102),
            on_next(390, 103),
            on_next(410, 104),
            on_next(490, 105),
            on_error(550, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 550)]
        assert inner(xs, 2).subscriptions == [subscribe(300, 550)]
        assert inner(xs, 3).subscriptions == [subscribe(400, 550)]
        assert inner(xs, 4).subscriptions == []
        assert inner(xs, 5).subscriptions == []
        assert inner(xs, 6).subscriptions == []

    def test_flat_map_use_function(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(210, 4),
            on_next(220, 3),
            on_next(250, 5),
            on_next(270, 1),
            on_completed(290),
        )

        def factory() -> Observable[Any]:
            def projection(x: int) -> Observable[int]:
                return reactivex.interval(10).pipe(
                    ops.map_indexed(lambda a, b: x), ops.take(x)
                )

            return xs.pipe(ops.flat_map(projection))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(220, 4),
            on_next(230, 3),
            on_next(230, 4),
            on_next(240, 3),
            on_next(240, 4),
            on_next(250, 3),
            on_next(250, 4),
            on_next(260, 5),
            on_next(270, 5),
            on_next(280, 1),
            on_next(280, 5),
            on_next(290, 5),
            on_next(300, 5),
            on_completed(300),
        ]
        assert xs.subscriptions == [subscribe(200, 290)]

    def test_flat_map_iterable_complete(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(210, 2),
            on_next(340, 4),
            on_next(420, 3),
            on_next(510, 2),
            on_completed(600),
        )
        inners: list[list[int]] = []

        def create() -> Observable[Any]:
            def mapper(x: int) -> list[int]:
                ys = [x] * x
                inners.append(ys)
                return ys

            return xs.pipe(ops.flat_map(mapper))

        res = scheduler.start(create)

        assert res.messages == [
            on_next(210, 2),
            on_next(210, 2),
            on_next(340, 4),
            on_next(340, 4),
            on_next(340, 4),
            on_next(340, 4),
            on_next(420, 3),
            on_next(420, 3),
            on_next(420, 3),
            on_next(510, 2),
            on_next(510, 2),
            on_completed(600),
        ]

        assert xs.subscriptions == [subscribe(200, 600)]
        assert len(inners) == 4


if __name__ == "__main__":
    unittest.main()
