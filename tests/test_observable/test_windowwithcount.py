import unittest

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


class TestWindowWithCount(unittest.TestCase):
    def test_window_with_count_basic(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(100, 1),
            on_next(210, 2),
            on_next(240, 3),
            on_next(280, 4),
            on_next(320, 5),
            on_next(350, 6),
            on_next(380, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_completed(600),
        )

        def create() -> Observable[str]:
            def proj(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_with_count(3, 2), ops.map_indexed(proj), ops.merge_all()
            )

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210, "0 2"),
            on_next(240, "0 3"),
            on_next(280, "0 4"),
            on_next(280, "1 4"),
            on_next(320, "1 5"),
            on_next(350, "1 6"),
            on_next(350, "2 6"),
            on_next(380, "2 7"),
            on_next(420, "2 8"),
            on_next(420, "3 8"),
            on_next(470, "3 9"),
            on_completed(600),
        ]
        assert xs.subscriptions == [subscribe(200, 600)]

    def test_window_with_count_disposed(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(100, 1),
            on_next(210, 2),
            on_next(240, 3),
            on_next(280, 4),
            on_next(320, 5),
            on_next(350, 6),
            on_next(380, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_completed(600),
        )

        def create() -> Observable[str]:
            def proj(w: Observable[int], i: int) -> Observable[str]:
                return w.pipe(ops.map(lambda x: str(i) + " " + str(x)))

            return xs.pipe(
                ops.window_with_count(3, 2), ops.map_indexed(proj), ops.merge_all()
            )

        results = scheduler.start(create, disposed=370)
        assert results.messages == [
            on_next(210, "0 2"),
            on_next(240, "0 3"),
            on_next(280, "0 4"),
            on_next(280, "1 4"),
            on_next(320, "1 5"),
            on_next(350, "1 6"),
            on_next(350, "2 6"),
        ]
        assert xs.subscriptions == [subscribe(200, 370)]

    def test_window_with_count_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(100, 1),
            on_next(210, 2),
            on_next(240, 3),
            on_next(280, 4),
            on_next(320, 5),
            on_next(350, 6),
            on_next(380, 7),
            on_next(420, 8),
            on_next(470, 9),
            on_error(600, ex),
        )

        def create() -> Observable[str]:
            def mapper(w: Observable[int], i: int) -> Observable[str]:
                def mapping(x: int) -> str:
                    return f"{i} {x}"

                return w.pipe(ops.map(mapping))

            return xs.pipe(
                ops.window_with_count(3, 2), ops.map_indexed(mapper), ops.merge_all()
            )

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210, "0 2"),
            on_next(240, "0 3"),
            on_next(280, "0 4"),
            on_next(280, "1 4"),
            on_next(320, "1 5"),
            on_next(350, "1 6"),
            on_next(350, "2 6"),
            on_next(380, "2 7"),
            on_next(420, "2 8"),
            on_next(420, "3 8"),
            on_next(470, "3 9"),
            on_error(600, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 600)]

    def test_window_with_count_subscriber_raises_on_window_close(self) -> None:
        # (count, skip, expected buffers) for the source values 1, 2, 3, 4
        cases = [
            (1, 1, [[1], [2], [3], [4]]),
            (2, 1, [[1, 2], [2, 3], [3, 4]]),
            (1, 2, [[1], [3]]),
        ]
        for count, skip, expected in cases:
            with self.subTest(count=count, skip=skip):
                source: Subject[int] = Subject()
                buffers: list[list[int]] = []

                def receive(buffer: list[int]) -> None:
                    buffers.append(buffer)
                    if len(buffers) == 1:
                        raise ValueError("boom")

                source.pipe(ops.buffer_with_count(count, skip)).subscribe(receive)
                errors: list[Exception] = []
                for value in (1, 2, 3, 4):
                    try:
                        source.on_next(value)
                    except Exception as ex:
                        errors.append(ex)

                self.assertEqual([str(ex) for ex in errors], ["boom"])
                self.assertEqual(buffers, expected)
