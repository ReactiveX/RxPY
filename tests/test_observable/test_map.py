import unittest
from collections.abc import Callable
from typing import Any, NoReturn

from reactivex import Observable, abc, create, empty, return_value, throw
from reactivex.disposable import SerialDisposable
from reactivex.operators import map, map_indexed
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


# Helper function for raising exceptions within lambdas


def _raise(ex: Any) -> NoReturn:
    raise RxException(ex)


class TestSelect(unittest.TestCase):
    def test_map_throws(self) -> None:
        def identity(x: Any) -> Any:
            return x

        mapper = map(identity)
        with self.assertRaises(RxException):
            return_value(1).pipe(mapper).subscribe(lambda x: _raise(Exception("ex")))

        with self.assertRaises(RxException):
            throw("ex").pipe(mapper).subscribe(on_error=lambda ex: _raise(ex))

        with self.assertRaises(RxException):
            empty().pipe(mapper).subscribe(
                lambda x: x, lambda ex: None, lambda: _raise(Exception("ex"))
            )

        def subscribe(
            observer: abc.ObserverBase[int],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            _raise(Exception("ex"))

        with self.assertRaises(RxException):
            create(subscribe).pipe(map(lambda x: x)).subscribe()

    def test_map_disposeinsidemapper(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(100, 1), on_next(200, 2), on_next(500, 3), on_next(600, 4)
        )
        results = scheduler.create_observer()
        d = SerialDisposable()
        invoked = [0]

        def projection(x: int, *args: Any, **kw: Any) -> int:
            invoked[0] += 1

            if scheduler.clock > 400:
                d.dispose()
            return x

        d.disposable = xs.pipe(map(projection)).subscribe(results, scheduler=scheduler)

        def action(scheduler: abc.SchedulerBase, state: Any) -> None:
            return d.dispose()

        scheduler.schedule_absolute(ReactiveTest.disposed, action)
        scheduler.start()

        assert results.messages == [on_next(100, 1), on_next(200, 2)]
        assert xs.subscriptions == [ReactiveTest.subscribe(0, 500)]

        assert invoked[0] == 3

    def test_map_completed(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(240, 3),
            on_next(290, 4),
            on_next(350, 5),
            on_completed(400),
            on_next(410, -1),
            on_completed(420),
            on_error(430, "ex"),
        )
        invoked = [0]

        def factory() -> Observable[int]:
            def projection(x: int) -> int:
                invoked[0] += 1
                return x + 1

            return xs.pipe(map(projection))

        results = scheduler.start(factory)
        assert results.messages == [
            on_next(210, 3),
            on_next(240, 4),
            on_next(290, 5),
            on_next(350, 6),
            on_completed(400),
        ]
        assert xs.subscriptions == [ReactiveTest.subscribe(200, 400)]
        assert invoked[0] == 4

    def test_map_default_mapper(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(240, 3),
            on_next(290, 4),
            on_next(350, 5),
            on_completed(400),
            on_next(410, -1),
            on_completed(420),
            on_error(430, "ex"),
        )

        def factory() -> Observable[int]:
            default_mapper: Callable[[Observable[int]], Observable[int]] = map()
            return xs.pipe(default_mapper)

        results = scheduler.start(factory)
        assert results.messages == [
            on_next(210, 2),
            on_next(240, 3),
            on_next(290, 4),
            on_next(350, 5),
            on_completed(400),
        ]
        assert xs.subscriptions == [ReactiveTest.subscribe(200, 400)]

    def test_map_completed_two(self) -> None:
        for _ in range(100):
            scheduler = TestScheduler()
            invoked = [0]

            xs = scheduler.create_hot_observable(
                on_next(180, 1),
                on_next(210, 2),
                on_next(240, 3),
                on_next(290, 4),
                on_next(350, 5),
                on_completed(400),
                on_next(410, -1),
                on_completed(420),
                on_error(430, "ex"),
            )

            def factory() -> Observable[int]:
                def projection(x: int) -> int:
                    invoked[0] += 1
                    return x + 1

                return xs.pipe(map(projection))

            results = scheduler.start(factory)
            assert results.messages == [
                on_next(210, 3),
                on_next(240, 4),
                on_next(290, 5),
                on_next(350, 6),
                on_completed(400),
            ]
            assert xs.subscriptions == [subscribe(200, 400)]
            assert invoked[0] == 4

    def test_map_not_completed(self) -> None:
        scheduler = TestScheduler()
        invoked = [0]
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(240, 3),
            on_next(290, 4),
            on_next(350, 5),
        )

        def factory() -> Observable[int]:
            def projection(x: int) -> int:
                invoked[0] += 1
                return x + 1

            return xs.pipe(map(projection))

        results = scheduler.start(factory)
        assert results.messages == [
            on_next(210, 3),
            on_next(240, 4),
            on_next(290, 5),
            on_next(350, 6),
        ]
        assert xs.subscriptions == [subscribe(200, 1000)]
        assert invoked[0] == 4

    def test_map_error(self) -> None:
        scheduler = TestScheduler()
        ex = "ex"
        invoked = [0]
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(240, 3),
            on_next(290, 4),
            on_next(350, 5),
            on_error(400, ex),
            on_next(410, -1),
            on_completed(420),
            on_error(430, "ex"),
        )

        def factory() -> Observable[int]:
            def projection(x: int) -> int:
                invoked[0] += 1
                return x + 1

            return xs.pipe(map(projection))

        results = scheduler.start(factory)
        assert results.messages == [
            on_next(210, 3),
            on_next(240, 4),
            on_next(290, 5),
            on_next(350, 6),
            on_error(400, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 400)]
        assert invoked[0] == 4

    def test_map_mapper_throws(self) -> None:
        scheduler = TestScheduler()
        invoked = [0]
        ex = "ex"
        xs = scheduler.create_hot_observable(
            on_next(180, 1),
            on_next(210, 2),
            on_next(240, 3),
            on_next(290, 4),
            on_next(350, 5),
            on_completed(400),
            on_next(410, -1),
            on_completed(420),
            on_error(430, "ex"),
        )

        def factory() -> Observable[int]:
            def projection(x: int) -> int:
                invoked[0] += 1
                if invoked[0] == 3:
                    raise Exception(ex)

                return x + 1

            return xs.pipe(map(projection))

        results = scheduler.start(factory)
        assert results.messages == [on_next(210, 3), on_next(240, 4), on_error(290, ex)]
        assert xs.subscriptions == [subscribe(200, 290)]
        assert invoked[0] == 3

    def test_map_with_index_throws(self) -> abc.DisposableBase | None:
        def identity(x: Any, index: int) -> Any:
            return x

        mapper = map_indexed(identity)
        with self.assertRaises(RxException):
            return (
                return_value(1)
                .pipe(mapper)
                .subscribe(lambda x: _raise(Exception("ex")))
            )

        with self.assertRaises(RxException):
            return (
                throw("ex").pipe(mapper).subscribe(lambda x: x, lambda ex: _raise(ex))
            )

        with self.assertRaises(RxException):
            return (
                empty()
                .pipe(mapper)
                .subscribe(
                    lambda x: x, lambda ex: None, lambda: _raise(Exception("ex"))
                )
            )

        def failing_subscribe(
            o: abc.ObserverBase[Any], s: abc.SchedulerBase | None = None
        ) -> abc.DisposableBase:
            _raise(Exception("ex"))

        with self.assertRaises(RxException):
            return create(failing_subscribe).pipe(mapper).subscribe()

    def test_map_with_index_dispose_inside_mapper(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(100, 4), on_next(200, 3), on_next(500, 2), on_next(600, 1)
        )
        invoked = [0]
        results = scheduler.create_observer()
        d = SerialDisposable()

        def projection(x: int, index: int) -> int:
            invoked[0] += 1
            if scheduler.clock > 400:
                d.dispose()

            return x + index * 10

        d.disposable = xs.pipe(map_indexed(projection)).subscribe(results)

        def action(scheduler: abc.SchedulerBase, state: Any) -> None:
            return d.dispose()

        scheduler.schedule_absolute(disposed, action)
        scheduler.start()
        assert results.messages == [on_next(100, 4), on_next(200, 13)]
        assert xs.subscriptions == [subscribe(0, 500)]
        assert invoked[0] == 3

    def test_map_with_index_completed(self) -> None:
        scheduler = TestScheduler()
        invoked = [0]
        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
            on_completed(400),
            on_next(410, -1),
            on_completed(420),
            on_error(430, "ex"),
        )

        def factory() -> Observable[int]:
            def projection(x: int, index: int) -> int:
                invoked[0] += 1
                return (x + 1) + (index * 10)

            return xs.pipe(map_indexed(projection))

        results = scheduler.start(factory)
        assert results.messages == [
            on_next(210, 5),
            on_next(240, 14),
            on_next(290, 23),
            on_next(350, 32),
            on_completed(400),
        ]
        assert xs.subscriptions == [subscribe(200, 400)]
        assert invoked[0] == 4

    def test_map_with_index_default_mapper(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
            on_completed(400),
            on_next(410, -1),
            on_completed(420),
            on_error(430, "ex"),
        )

        def factory() -> Observable[int]:
            default_mapper: Callable[[Observable[int]], Observable[int]] = map_indexed()
            return xs.pipe(default_mapper)

        results = scheduler.start(factory)
        assert results.messages == [
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
            on_completed(400),
        ]

        assert xs.subscriptions == [subscribe(200, 400)]

    def test_map_with_index_not_completed(self) -> None:
        scheduler = TestScheduler()
        invoked = [0]
        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
        )

        def factory() -> Observable[int]:
            def projection(x: int, index: int) -> int:
                invoked[0] += 1
                return (x + 1) + (index * 10)

            return xs.pipe(map_indexed(projection))

        results = scheduler.start(factory)
        assert results.messages == [
            on_next(210, 5),
            on_next(240, 14),
            on_next(290, 23),
            on_next(350, 32),
        ]
        assert xs.subscriptions == [subscribe(200, 1000)]
        assert invoked[0] == 4

    def test_map_with_index_error(self) -> None:
        scheduler = TestScheduler()
        ex = "ex"
        invoked = [0]
        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
            on_error(400, ex),
            on_next(410, -1),
            on_completed(420),
            on_error(430, "ex"),
        )

        def factory() -> Observable[int]:
            def projection(x: int, index: int) -> int:
                invoked[0] += 1
                return (x + 1) + (index * 10)

            return xs.pipe(map_indexed(projection))

        results = scheduler.start(factory)

        assert results.messages == [
            on_next(210, 5),
            on_next(240, 14),
            on_next(290, 23),
            on_next(350, 32),
            on_error(400, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 400)]
        assert invoked[0] == 4

    def test_map_with_index_mapper_throws(self) -> None:
        scheduler = TestScheduler()
        invoked = [0]
        ex = "ex"
        xs = scheduler.create_hot_observable(
            on_next(180, 5),
            on_next(210, 4),
            on_next(240, 3),
            on_next(290, 2),
            on_next(350, 1),
            on_completed(400),
            on_next(410, -1),
            on_completed(420),
            on_error(430, "ex"),
        )

        def factory() -> Observable[int]:
            def projection(x: int, index: int) -> int:
                invoked[0] += 1
                if invoked[0] == 3:
                    raise Exception(ex)
                return (x + 1) + (index * 10)

            return xs.pipe(map_indexed(projection))

        results = scheduler.start(factory)
        assert results.messages == [
            on_next(210, 5),
            on_next(240, 14),
            on_error(290, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 290)]
        assert invoked[0] == 3

    def test_map_with_index_restarts_for_each_subscription(self) -> None:
        source: Subject[str] = Subject()
        indexed = source.pipe(map_indexed(lambda x, i: (x, i)))
        first: list[tuple[str, int]] = []
        second: list[tuple[str, int]] = []

        indexed.subscribe(first.append)
        source.on_next("a")
        indexed.subscribe(second.append)
        source.on_next("b")

        assert first == [("a", 0), ("b", 1)]
        assert second == [("b", 0)]


if __name__ == "__main__":
    unittest.main()
