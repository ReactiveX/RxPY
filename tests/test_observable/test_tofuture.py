import asyncio
import unittest
from typing import cast

import reactivex
import reactivex.operators as ops
from reactivex import Observable
from reactivex.internal.exceptions import SequenceContainsNoElementsError
from reactivex.subject import Subject
from reactivex.testing import ReactiveTest

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestToFuture(unittest.TestCase):
    def test_await_success(self) -> None:
        loop = asyncio.new_event_loop()
        result = None

        async def go() -> None:
            nonlocal result
            source = reactivex.return_value(42)
            result = await source

        loop.run_until_complete(go())
        assert result == 42

    def test_await_success_on_sequence(self) -> None:
        loop = asyncio.new_event_loop()
        result = None

        async def go() -> None:
            nonlocal result
            source = reactivex.from_([40, 41, 42])
            result = await source

        loop.run_until_complete(go())
        assert result == 42

    def test_await_error(self) -> None:
        loop = asyncio.new_event_loop()
        error = Exception("error")
        result = None

        async def go() -> None:
            nonlocal result
            source = reactivex.throw(error)
            try:
                result = await source
            except Exception as ex:
                result = ex

        loop.run_until_complete(go())
        assert result == error

    def test_await_empty_observable(self) -> None:
        loop = asyncio.new_event_loop()
        result = None

        async def go() -> None:
            nonlocal result
            source = reactivex.empty()
            result = await source

        self.assertRaises(
            SequenceContainsNoElementsError, loop.run_until_complete, go()
        )

    def test_await_with_delay(self) -> None:
        loop = asyncio.new_event_loop()
        result = None

        async def go() -> None:
            nonlocal result
            source = reactivex.return_value(42).pipe(ops.delay(0.1))
            result = await source

        loop.run_until_complete(go())
        assert result == 42

    def test_cancel(self) -> None:
        loop = asyncio.new_event_loop()

        async def go() -> None:
            source = reactivex.return_value(42)
            fut = next(source.__await__())
            # This used to raise an InvalidStateError before we got
            # support for cancellation.
            fut.cancel()
            await fut

        self.assertRaises(asyncio.CancelledError, loop.run_until_complete, go())

    def test_dispose_on_cancel(self) -> None:
        loop = asyncio.new_event_loop()
        sub: Subject[int] = Subject()

        async def using_sub() -> None:
            # Since the subject never completes, this await statement
            # will never be complete either. We wait forever.
            await reactivex.using(lambda: sub, lambda s: cast(Observable[int], s))

        async def go() -> None:
            await asyncio.wait_for(using_sub(), 0.1)

        self.assertRaises(asyncio.TimeoutError, loop.run_until_complete, go())
        # When we cancel the future (due to the time-out), the future
        # automatically disposes the underlying subject.
        self.assertTrue(sub.is_disposed)
