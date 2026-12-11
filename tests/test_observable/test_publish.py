import unittest
from collections.abc import Callable
from typing import Any, Generic, TypeVar, cast

import reactivex
from reactivex import ConnectableObservable, Observable
from reactivex import operators as ops
from reactivex.abc import DisposableBase, ObserverBase, SchedulerBase, SubjectBase
from reactivex.testing import ReactiveTest, TestScheduler
from reactivex.typing import Subscription

_T = TypeVar("_T")

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class MySubject(Observable[_T], SubjectBase[_T], Generic[_T]):
    def __init__(self) -> None:
        super().__init__()

        self.dispose_on_map: dict[_T, DisposableBase] = {}
        self.subscribe_count = 0
        self.disposed = False
        self.observer: ObserverBase[_T]

    def _subscribe_core(
        self,
        observer: ObserverBase[_T],
        scheduler: SchedulerBase | None = None,
    ) -> DisposableBase:
        self.subscribe_count += 1
        self.observer = observer

        class Duck(DisposableBase):
            def __init__(self, this: MySubject[Any]) -> None:
                self.this = this

            def dispose(self) -> None:
                self.this.disposed = True

        return Duck(self)

    def dispose_on(self, value: _T, disposable: DisposableBase) -> None:
        self.dispose_on_map[value] = disposable

    def on_next(self, value: _T) -> None:
        self.observer.on_next(value)
        if value in self.dispose_on_map:
            self.dispose_on_map[value].dispose()

    def on_error(self, error: Exception) -> None:
        self.observer.on_error(error)

    def on_completed(self) -> None:
        self.observer.on_completed()


class TestPublish(unittest.TestCase):
    def test_publish_cold_zip(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(40, 0),
            on_next(90, 1),
            on_next(150, 2),
            on_next(210, 3),
            on_next(240, 4),
            on_next(270, 5),
            on_next(330, 6),
            on_next(340, 7),
            on_completed(390),
        )

        def create() -> Observable[int]:
            def mapper(ys: Observable[int]) -> Observable[int]:
                return ys.pipe(
                    ops.zip(ys),
                    ops.map(sum),
                )

            return xs.pipe(ops.publish(mapper=mapper))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(210, 6),
            on_next(240, 8),
            on_next(270, 10),
            on_next(330, 12),
            on_next(340, 14),
            on_completed(390),
        ]
        assert xs.subscriptions == [subscribe(200, 390)]

    def test_ref_count_connects_on_first(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(210, 1),
            on_next(220, 2),
            on_next(230, 3),
            on_next(240, 4),
            on_completed(250),
        )
        subject = MySubject[int]()
        conn = ConnectableObservable(xs, subject)

        def create() -> Observable[int]:
            return ops.ref_count()(conn)

        res = scheduler.start(create)

        assert res.messages == [
            on_next(210, 1),
            on_next(220, 2),
            on_next(230, 3),
            on_next(240, 4),
            on_completed(250),
        ]
        assert subject.disposed

    def test_ref_count_notconnected(self) -> None:
        disconnected = [False]
        count = [0]

        def factory(scheduler: SchedulerBase | None) -> Observable[int]:
            count[0] += 1

            def create(
                obs: ObserverBase[int], scheduler: SchedulerBase | None = None
            ) -> Callable[[], None]:
                def func() -> None:
                    disconnected[0] = True

                return func

            # create() accepts plain callables at runtime but is annotated as
            # returning DisposableBase only (library typing issue).
            return reactivex.create(cast(Subscription[int], create))

        xs = reactivex.defer(factory)

        subject = MySubject[int]()
        conn = ConnectableObservable(xs, subject)
        refd = ops.ref_count()(conn)
        dis1 = refd.subscribe()
        self.assertEqual(1, count[0])
        self.assertEqual(1, subject.subscribe_count)
        assert not disconnected[0]
        dis2 = refd.subscribe()
        self.assertEqual(1, count[0])
        self.assertEqual(2, subject.subscribe_count)
        assert not disconnected[0]
        dis1.dispose()
        assert not disconnected[0]
        dis2.dispose()
        assert disconnected[0]
        disconnected[0] = False
        dis3 = refd.subscribe()
        self.assertEqual(2, count[0])
        self.assertEqual(3, subject.subscribe_count)
        assert not disconnected[0]
        dis3.dispose()
        assert disconnected[0]

    def test_publish_basic(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(110, 7),
            on_next(220, 3),
            on_next(280, 4),
            on_next(290, 1),
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(410, 13),
            on_next(430, 2),
            on_next(450, 9),
            on_next(520, 11),
            on_next(560, 20),
            on_completed(600),
        )
        ys: list[ConnectableObservable[int] | None] = [None]
        subscription: list[DisposableBase | None] = [None]
        connection: list[DisposableBase | None] = [None]
        results = scheduler.create_observer()

        def action0(scheduler: SchedulerBase, state: object = None) -> None:
            ys[0] = xs.pipe(ops.publish())

        scheduler.schedule_absolute(created, action0)

        def action1(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            subscription[0] = ys[0].subscribe(results)

        scheduler.schedule_absolute(subscribed, action1)

        def action2(scheduler: SchedulerBase, state: object = None) -> None:
            assert subscription[0] is not None
            subscription[0].dispose()

        scheduler.schedule_absolute(disposed, action2)

        def action3(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(300, action3)

        def action4(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(400, action4)

        def action5(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(500, action5)

        def action6(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(550, action6)

        def action7(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(650, action7)

        def action8(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(800, action8)

        scheduler.start()
        assert results.messages == [
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(520, 11),
        ]
        assert xs.subscriptions == [
            subscribe(300, 400),
            subscribe(500, 550),
            subscribe(650, 800),
        ]

    def test_publish_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(110, 7),
            on_next(220, 3),
            on_next(280, 4),
            on_next(290, 1),
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(410, 13),
            on_next(430, 2),
            on_next(450, 9),
            on_next(520, 11),
            on_next(560, 20),
            on_error(600, ex),
        )

        ys: list[ConnectableObservable[int] | None] = [None]
        subscription: list[DisposableBase | None] = [None]
        connection: list[DisposableBase | None] = [None]
        results = scheduler.create_observer()

        def action0(scheduler: SchedulerBase, state: object = None) -> None:
            ys[0] = xs.pipe(ops.publish())

        scheduler.schedule_absolute(created, action0)

        def action1(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            subscription[0] = ys[0].subscribe(results)

        scheduler.schedule_absolute(subscribed, action1)

        def action2(scheduler: SchedulerBase, state: object = None) -> None:
            assert subscription[0] is not None
            subscription[0].dispose()

        scheduler.schedule_absolute(disposed, action2)

        def action3(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(300, action3)

        def action4(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(400, action4)

        def action5(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(500, action5)

        def action6(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(800, action6)

        scheduler.start()
        assert results.messages == [
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(520, 11),
            on_next(560, 20),
            on_error(600, ex),
        ]
        assert xs.subscriptions == [subscribe(300, 400), subscribe(500, 600)]

    def test_publish_complete(self) -> None:
        connection: list[DisposableBase | None] = [None]
        subscription: list[DisposableBase | None] = [None]
        ys: list[ConnectableObservable[int] | None] = [None]

        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(110, 7),
            on_next(220, 3),
            on_next(280, 4),
            on_next(290, 1),
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(410, 13),
            on_next(430, 2),
            on_next(450, 9),
            on_next(520, 11),
            on_next(560, 20),
            on_completed(600),
        )
        results = scheduler.create_observer()

        def action0(scheduler: SchedulerBase, state: object = None) -> None:
            ys[0] = xs.pipe(ops.publish())

        scheduler.schedule_absolute(created, action0)

        def action1(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            subscription[0] = ys[0].subscribe(results)

        scheduler.schedule_absolute(subscribed, action1)

        def action2(scheduler: SchedulerBase, state: object = None) -> None:
            assert subscription[0] is not None
            subscription[0].dispose()

        scheduler.schedule_absolute(disposed, action2)

        def action3(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(300, action3)

        def action4(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(400, action4)

        def action5(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(500, action5)

        def action6(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(800, action6)

        scheduler.start()
        assert results.messages == [
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(520, 11),
            on_next(560, 20),
            on_completed(600),
        ]
        assert xs.subscriptions == [subscribe(300, 400), subscribe(500, 600)]

    def test_publish_dispose(self) -> None:
        connection: list[DisposableBase | None] = [None]
        subscription: list[DisposableBase | None] = [None]
        ys: list[ConnectableObservable[int] | None] = [None]
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(110, 7),
            on_next(220, 3),
            on_next(280, 4),
            on_next(290, 1),
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(410, 13),
            on_next(430, 2),
            on_next(450, 9),
            on_next(520, 11),
            on_next(560, 20),
            on_completed(600),
        )

        results = scheduler.create_observer()

        def action0(scheduler: SchedulerBase, state: object = None) -> None:
            ys[0] = xs.pipe(ops.publish())

        scheduler.schedule_absolute(created, action0)

        def action1(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            subscription[0] = ys[0].subscribe(results)

        scheduler.schedule_absolute(subscribed, action1)

        def action2(scheduler: SchedulerBase, state: object = None) -> None:
            assert subscription[0] is not None
            subscription[0].dispose()

        scheduler.schedule_absolute(350, action2)

        def action3(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(300, action3)

        def action4(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(400, action4)

        def action5(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(500, action5)

        def action6(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(550, action6)

        def action7(scheduler: SchedulerBase, state: object = None) -> None:
            assert ys[0] is not None
            connection[0] = ys[0].connect()

        scheduler.schedule_absolute(650, action7)

        def action8(scheduler: SchedulerBase, state: object = None) -> None:
            assert connection[0] is not None
            connection[0].dispose()

        scheduler.schedule_absolute(800, action8)

        scheduler.start()
        assert results.messages == [on_next(340, 8)]
        assert xs.subscriptions == [
            subscribe(300, 400),
            subscribe(500, 550),
            subscribe(650, 800),
        ]

    def test_publish_multipleconnections(self) -> None:
        xs = reactivex.never()
        ys = xs.pipe(ops.publish())
        connection1 = ys.connect()
        connection2 = ys.connect()
        assert connection1 is not None
        assert connection2 is not None
        assert connection1 == connection2
        connection1.dispose()
        connection2.dispose()
        connection3 = ys.connect()
        assert connection3 is not None
        assert connection1 != connection3
        connection3.dispose()

    def test_publish_lambda_zip_complete(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(110, 7),
            on_next(220, 3),
            on_next(280, 4),
            on_next(290, 1),
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(410, 13),
            on_next(430, 2),
            on_next(450, 9),
            on_next(520, 11),
            on_next(560, 20),
            on_completed(600),
        )

        def create() -> Observable[int]:
            def mapper(_xs: Observable[int]) -> Observable[int]:
                return _xs.pipe(
                    ops.zip(_xs.pipe(ops.skip(1))),
                    ops.map(sum),
                )

            return xs.pipe(ops.publish(mapper))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(280, 7),
            on_next(290, 5),
            on_next(340, 9),
            on_next(360, 13),
            on_next(370, 11),
            on_next(390, 13),
            on_next(410, 20),
            on_next(430, 15),
            on_next(450, 11),
            on_next(520, 20),
            on_next(560, 31),
            on_completed(600),
        ]
        assert xs.subscriptions == [subscribe(200, 600)]

    def test_publish_lambda_zip_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(110, 7),
            on_next(220, 3),
            on_next(280, 4),
            on_next(290, 1),
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(410, 13),
            on_next(430, 2),
            on_next(450, 9),
            on_next(520, 11),
            on_next(560, 20),
            on_error(600, ex),
        )

        def create() -> Observable[int]:
            def mapper(_xs: Observable[int]) -> Observable[int]:
                return _xs.pipe(
                    ops.zip(_xs.pipe(ops.skip(1))),
                    ops.map(sum),
                )

            return xs.pipe(ops.publish(mapper))

        results = scheduler.start(create)

        assert results.messages == [
            on_next(280, 7),
            on_next(290, 5),
            on_next(340, 9),
            on_next(360, 13),
            on_next(370, 11),
            on_next(390, 13),
            on_next(410, 20),
            on_next(430, 15),
            on_next(450, 11),
            on_next(520, 20),
            on_next(560, 31),
            on_error(600, ex),
        ]
        assert xs.subscriptions == [subscribe(200, 600)]

    def test_publish_lambda_zip_dispose(self) -> None:
        scheduler = TestScheduler()
        xs = scheduler.create_hot_observable(
            on_next(110, 7),
            on_next(220, 3),
            on_next(280, 4),
            on_next(290, 1),
            on_next(340, 8),
            on_next(360, 5),
            on_next(370, 6),
            on_next(390, 7),
            on_next(410, 13),
            on_next(430, 2),
            on_next(450, 9),
            on_next(520, 11),
            on_next(560, 20),
            on_completed(600),
        )

        def create() -> Observable[int]:
            def mapper(_xs: Observable[int]) -> Observable[int]:
                return _xs.pipe(ops.zip(_xs.pipe(ops.skip(1))), ops.map(sum))

            return xs.pipe(ops.publish(mapper))

        results = scheduler.start(create, disposed=470)
        assert results.messages == [
            on_next(280, 7),
            on_next(290, 5),
            on_next(340, 9),
            on_next(360, 13),
            on_next(370, 11),
            on_next(390, 13),
            on_next(410, 20),
            on_next(430, 15),
            on_next(450, 11),
        ]
        assert xs.subscriptions == [subscribe(200, 470)]
