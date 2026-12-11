import asyncio
import unittest
from asyncio import Future
from typing import Any, Never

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


class TestStart(unittest.TestCase):
    def test_start_async(self) -> None:
        loop = asyncio.new_event_loop()
        success = [False]

        async def go() -> None:
            def func() -> Future[int]:
                future: Future[int] = Future()
                future.set_result(42)
                return future

            source = reactivex.start_async(func)

            def on_next(x: int) -> None:
                success[0] = x == 42

            source.subscribe(on_next)

        loop.run_until_complete(go())
        assert all(success)

    def test_start_async_error(self) -> None:
        loop = asyncio.new_event_loop()
        success = [False]

        async def go() -> None:
            def func() -> Future[int]:
                future: Future[int] = Future()
                future.set_exception(Exception(str(42)))
                return future

            source = reactivex.start_async(func)

            def on_error(ex: Exception) -> None:
                success[0] = str(42) == str(ex)

            source.subscribe(on_error=on_error)

        loop.run_until_complete(go())
        assert all(success)

    def test_start_action2(self) -> None:
        scheduler = TestScheduler()

        done = [False]

        def create() -> Observable[None]:
            def func() -> None:
                done[0] = True

            return reactivex.start(func, scheduler)

        res = scheduler.start(create)

        assert res.messages == [on_next(200, None), on_completed(200)]

        assert done

    def test_start_func2(self) -> None:
        scheduler = TestScheduler()

        def create() -> Observable[int]:
            def func() -> int:
                return 1

            return reactivex.start(func, scheduler)

        res = scheduler.start(create)

        assert res.messages == [on_next(200, 1), on_completed(200)]

    def test_start_funcerror(self) -> None:
        ex = Exception()

        scheduler = TestScheduler()

        def create() -> Observable[Any]:
            def func() -> Never:
                raise ex

            return reactivex.start(func, scheduler)

        res = scheduler.start(create)

        assert res.messages == [on_error(200, ex)]
