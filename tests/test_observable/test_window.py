import unittest

import reactivex
from reactivex import Observable
from reactivex import operators as ops
from reactivex.subject import Subject
from reactivex.testing import ReactiveTest, TestScheduler
from reactivex.testing.mockobserver import MockObserver

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestWindow(unittest.TestCase):
    def test_window_boundary_waits_for_value_delivery(self) -> None:
        source: Subject[int] = Subject()
        boundaries: Subject[None] = Subject()
        events: list[str] = []

        def receive(value: int) -> None:
            boundaries.on_next(None)
            events.append(f"received {value}")

        def opened(window: Observable[int]) -> None:
            events.append("open")
            window.subscribe(receive, on_completed=lambda: events.append("close"))

        source.pipe(ops.window(boundaries)).subscribe(opened)
        source.on_next(1)
        source.on_completed()

        assert events == ["open", "received 1", "close", "open", "close"]

    def test_window_when_basic(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )
        window = [1]

        def create() -> Observable[str]:
            def closing() -> Observable[int]:
                curr = window[0]
                window[0] += 1
                return reactivex.timer(curr * 100)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_when(closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create)
        assert results.messages == [
            on_next(250, "0 3"),
            on_next(260, "0 4"),
            on_next(310, "1 5"),
            on_next(340, "1 6"),
            on_next(410, "1 7"),
            on_next(420, "1 8"),
            on_next(470, "1 9"),
            on_next(550, "2 10"),
            on_completed(590),
        ]
        assert xs.subscriptions == [subscribe(200, 590)]

    def test_window_when_dispose(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )
        window = [1]

        def create() -> Observable[str]:
            def closing() -> Observable[int]:
                curr = window[0]
                window[0] += 1
                return reactivex.timer(curr * 100)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_when(closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create, disposed=400)

        assert results.messages == [
            on_next(250, "0 3"),
            on_next(260, "0 4"),
            on_next(310, "1 5"),
            on_next(340, "1 6"),
        ]
        assert xs.subscriptions == [subscribe(200, 400)]

    def test_window_when_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_error(590, ex),
        )
        window = [1]

        def create() -> Observable[str]:
            def closing() -> Observable[int]:
                curr = window[0]
                window[0] += 1
                return reactivex.timer(curr * 100)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_when(closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create)

        assert results.messages == [
            on_next(250, "0 3"),
            on_next(260, "0 4"),
            on_next(310, "1 5"),
            on_next(340, "1 6"),
            on_next(410, "1 7"),
            on_next(420, "1 8"),
            on_next(470, "1 9"),
            on_next(550, "2 10"),
            on_error(590, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 590)]

    def test_window_when_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )

        def create() -> Observable[str]:
            def closing() -> Observable[int]:
                raise Exception(ex)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_when(closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create)

        assert results.messages == [on_error(200, ex)]
        assert xs.subscriptions == [subscribe(200, 200)]

    def test_window_when_window_close_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )

        def create() -> Observable[str]:
            def closing() -> Observable[int]:
                return reactivex.throw(ex)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_when(closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create)

        assert results.messages == [on_error(200, ex)]
        assert xs.subscriptions == [subscribe(200, 200)]

    def test_window_toggle_basic(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )
        ys = scheduler.create_hot_observable(
            on_next(255, 50),
            on_next(330, 100),
            on_next(350, 50),
            on_next(400, 90),
            on_completed(900),
        )

        def create() -> Observable[str]:
            def closing(x: int) -> Observable[int]:
                return reactivex.timer(x)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_toggle(ys, closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create)
        assert results.messages == [
            on_next(260, "0 4"),
            on_next(340, "1 6"),
            on_next(410, "1 7"),
            on_next(410, "3 7"),
            on_next(420, "1 8"),
            on_next(420, "3 8"),
            on_next(470, "3 9"),
            on_completed(900),
        ]
        assert xs.subscriptions == [subscribe(200, 590)]
        assert ys.subscriptions == [subscribe(200, 900)]

    def test_window_toggle_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )
        ys = scheduler.create_hot_observable(
            on_next(255, 50),
            on_next(330, 100),
            on_next(350, 50),
            on_next(400, 90),
            on_completed(900),
        )

        def create() -> Observable[str]:
            def closing(x: int) -> Observable[int]:
                raise Exception(ex)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_toggle(ys, closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create)

        assert results.messages == [on_error(255, ex)]
        assert xs.subscriptions == [subscribe(200, 255)]
        assert ys.subscriptions == [subscribe(200, 255)]

    def test_window_toggle_dispose(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )
        ys = scheduler.create_hot_observable(
            on_next(255, 50),
            on_next(330, 100),
            on_next(350, 50),
            on_next(400, 90),
            on_completed(900),
        )

        def create() -> Observable[str]:
            def closing(x: int) -> Observable[int]:
                return reactivex.timer(x)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_toggle(ys, closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create, disposed=415)
        assert results.messages == [
            on_next(260, "0 4"),
            on_next(340, "1 6"),
            on_next(410, "1 7"),
            on_next(410, "3 7"),
        ]
        assert xs.subscriptions == [subscribe(200, 415)]
        assert ys.subscriptions == [subscribe(200, 415)]

    def test_window_toggle_data_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_error(415, ex),
        )
        ys = scheduler.create_hot_observable(
            on_next(255, 50),
            on_next(330, 100),
            on_next(350, 50),
            on_next(400, 90),
            on_completed(900),
        )

        def create() -> Observable[str]:
            def closing(x: int) -> Observable[int]:
                return reactivex.timer(x)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_toggle(ys, closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create)

        assert results.messages == [
            on_next(260, "0 4"),
            on_next(340, "1 6"),
            on_next(410, "1 7"),
            on_next(410, "3 7"),
            on_error(415, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 415)]
        assert ys.subscriptions == [subscribe(200, 415)]

    def test_window_toggle_window_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )
        ys = scheduler.create_hot_observable(
            on_next(255, 50),
            on_next(330, 100),
            on_next(350, 50),
            on_next(400, 90),
            on_error(415, ex),
        )

        def create() -> Observable[str]:
            def closing(x: int) -> Observable[int]:
                return reactivex.timer(x)

            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_toggle(ys, closing),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        results = scheduler.start(create=create)

        assert results.messages == [
            on_next(260, "0 4"),
            on_next(340, "1 6"),
            on_next(410, "1 7"),
            on_next(410, "3 7"),
            on_error(415, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 415)]
        assert ys.subscriptions == [subscribe(200, 415)]

    def test_window_simple(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )

        ys = scheduler.create_hot_observable(
            on_next(255, True),
            on_next(330, True),
            on_next(350, True),
            on_next(400, True),
            on_next(500, True),
            on_completed(900),
        )

        def create() -> Observable[str]:
            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window(ys),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        res = scheduler.start(create=create)

        assert res.messages == [
            on_next(250, "0 3"),
            on_next(260, "1 4"),
            on_next(310, "1 5"),
            on_next(340, "2 6"),
            on_next(410, "4 7"),
            on_next(420, "4 8"),
            on_next(470, "4 9"),
            on_next(550, "5 10"),
            on_completed(590),
        ]

        assert xs.subscriptions == [subscribe(200, 590)]

        assert ys.subscriptions == [subscribe(200, 590)]

    def test_window_close_boundaries(self) -> None:
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )

        ys = scheduler.create_hot_observable(
            on_next(255, True),
            on_next(330, True),
            on_next(350, True),
            on_completed(400),
        )

        def create() -> Observable[str]:
            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window(ys),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        res = scheduler.start(create=create)

        assert res.messages == [
            on_next(250, "0 3"),
            on_next(260, "1 4"),
            on_next(310, "1 5"),
            on_next(340, "2 6"),
            on_completed(400),
        ]

        assert xs.subscriptions == [subscribe(200, 400)]

        assert ys.subscriptions == [subscribe(200, 400)]

    def test_window_throwSource(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(380, 7),
            on_error(400, ex),
        )

        ys = scheduler.create_hot_observable(
            on_next(255, True),
            on_next(330, True),
            on_next(350, True),
            on_completed(500),
        )

        def create() -> Observable[str]:
            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window(ys),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        res = scheduler.start(create=create)

        assert res.messages == [
            on_next(250, "0 3"),
            on_next(260, "1 4"),
            on_next(310, "1 5"),
            on_next(340, "2 6"),
            on_next(380, "3 7"),
            on_error(400, ex),
        ]

        assert xs.subscriptions == [subscribe(200, 400)]

        assert ys.subscriptions == [subscribe(200, 400)]

    def test_window_throw_boundaries(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()

        xs = scheduler.create_hot_observable(
            on_next(90, 1),
            on_next(180, 2),
            on_next(250, 3),
            on_next(260, 4),
            on_next(310, 5),
            on_next(340, 6),
            on_next(410, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_next(550, 10),
            on_completed(590),
        )

        ys = scheduler.create_hot_observable(
            on_next(255, True),
            on_next(330, True),
            on_next(350, True),
            on_error(400, ex),
        )

        def create() -> Observable[str]:
            def mapper(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window(ys),
                ops.map_indexed(mapper),
                ops.merge_all(),
            )

        res = scheduler.start(create=create)

        assert res.messages == [
            on_next(250, "0 3"),
            on_next(260, "1 4"),
            on_next(310, "1 5"),
            on_next(340, "2 6"),
            on_error(400, ex),
        ]

        assert xs.subscriptions == [subscribe(200, 400)]

        assert ys.subscriptions == [subscribe(200, 400)]

    def test_window_when_initial_mapper_error_terminates_inner(self) -> None:
        self.check_window_when_mapper_error(1)

    def test_window_when_later_mapper_error_terminates_inner(self) -> None:
        self.check_window_when_mapper_error(2)

    def check_window_when_mapper_error(self, fail_on: int) -> None:
        scheduler = TestScheduler()
        error = RuntimeError("closing mapper failed")
        source = scheduler.create_hot_observable(
            on_next(210, 1), on_next(230, 2), on_completed(300)
        )
        calls = 0
        windows: list[MockObserver[int]] = []

        def closing_mapper() -> Observable[None]:
            nonlocal calls
            calls += 1
            if calls == fail_on:
                raise error
            return scheduler.create_cold_observable(on_next(20, None))

        def record_window(window: Observable[int]) -> None:
            observer = scheduler.create_observer()
            windows.append(observer)
            window.subscribe(observer, scheduler=scheduler)

        result = scheduler.start(
            lambda: source.pipe(
                ops.window_when(closing_mapper),
                ops.do_action(record_window),
                ops.ignore_elements(),
            )
        )

        time = 200 if fail_on == 1 else 220
        assert result.messages == [on_error(time, error)]
        assert windows[-1].messages == [on_error(time, error)]
        if fail_on == 2:
            assert windows[0].messages == [on_next(210, 1), on_completed(220)]
        assert source.subscriptions == [subscribe(200, time)]


if __name__ == "__main__":
    unittest.main()
