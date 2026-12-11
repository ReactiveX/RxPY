import unittest

import reactivex
from reactivex import Observable
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestToAsync(unittest.TestCase):
    def test_to_async_context(self) -> None:
        class Context:
            def __init__(self) -> None:
                self.value = 42

            def func(self, x: int) -> int:
                return self.value + x

        scheduler = TestScheduler()

        def create() -> Observable[int]:
            context = Context()
            return reactivex.to_async(context.func, scheduler)(42)

        res = scheduler.start(create)

        assert res.messages == [on_next(200, 84), on_completed(200)]

    def test_to_async0(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func() -> int:
                return 0

            return reactivex.to_async(func, scheduler)()

        res = scheduler.start(create)

        assert res.messages == [on_next(200, 0), on_completed(200)]

    def test_to_async1(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func(x: int) -> int:
                return x

            return reactivex.to_async(func, scheduler)(1)

        res = scheduler.start(create)

        assert res.messages == [on_next(200, 1), on_completed(200)]

    def test_to_async2(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func(x: int, y: int) -> int:
                return x + y

            return reactivex.to_async(func, scheduler)(1, 2)

        res = scheduler.start(create)

        assert res.messages == [on_next(200, 3), on_completed(200)]

    def test_to_async3(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func(x: int, y: int, z: int) -> int:
                return x + y + z

            return reactivex.to_async(func, scheduler)(1, 2, 3)

        res = scheduler.start(create)

        assert res.messages == [on_next(200, 6), on_completed(200)]

    def test_to_async4(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func(a: int, b: int, c: int, d: int) -> int:
                return a + b + c + d

            return reactivex.to_async(func, scheduler)(1, 2, 3, 4)

        res = scheduler.start(create)

        assert res.messages == [on_next(200, 10), on_completed(200)]

    def test_to_async_error0(self) -> None:
        ex = Exception()

        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func() -> int:
                raise ex

            return reactivex.to_async(func, scheduler)()

        res = scheduler.start(create)

        assert res.messages == [on_error(200, ex)]

    def test_to_async_error1(self) -> None:
        ex = Exception()

        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func(a: int) -> int:
                raise ex

            return reactivex.to_async(func, scheduler)(1)

        res = scheduler.start(create)

        assert res.messages == [on_error(200, ex)]

    def test_to_async_error2(self) -> None:
        ex = Exception()

        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func(a: int, b: int) -> int:
                raise ex

            return reactivex.to_async(func, scheduler)(1, 2)

        res = scheduler.start(create)

        assert res.messages == [on_error(200, ex)]

    def test_to_async_error3(self) -> None:
        ex = Exception()

        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func(a: int, b: int, c: int) -> int:
                raise ex

            return reactivex.to_async(func, scheduler)(1, 2, 3)

        res = scheduler.start(create)

        assert res.messages == [on_error(200, ex)]

    def test_to_async_error4(self) -> None:
        ex = Exception()

        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func(a: int, b: int, c: int, d: int) -> int:
                raise ex

            return reactivex.to_async(func, scheduler)(1, 2, 3, 4)

        res = scheduler.start(create)

        assert res.messages == [on_error(200, ex)]
