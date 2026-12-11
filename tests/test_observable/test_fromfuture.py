import asyncio
import unittest
from asyncio import Future

import reactivex


class TestFromFuture(unittest.TestCase):
    def test_future_success(self) -> None:
        loop = asyncio.new_event_loop()
        success = [False, True, False]

        async def go() -> None:
            future: Future[int] = Future()
            future.set_result(42)

            source = reactivex.from_future(future)

            def on_next(x: int) -> None:
                success[0] = x == 42

            def on_error(err: Exception) -> None:
                success[1] = False

            def on_completed() -> None:
                success[2] = True

            source.subscribe(on_next, on_error, on_completed)

        loop.run_until_complete(go())
        assert all(success)

    def test_future_failure(self) -> None:
        loop = asyncio.new_event_loop()
        success = [True, False, True]

        async def go() -> None:
            error = Exception("woops")

            future: Future[int] = Future()
            future.set_exception(error)

            source = reactivex.from_future(future)

            def on_next(x: int) -> None:
                success[0] = False

            def on_error(err: Exception) -> None:
                success[1] = str(err) == str(error)

            def on_completed() -> None:
                success[2] = False

            source.subscribe(on_next, on_error, on_completed)

        loop.run_until_complete(go())
        assert all(success)

    def test_future_cancel(self) -> None:
        loop = asyncio.new_event_loop()
        success = [True, False, True]

        async def go() -> None:
            future: Future[int] = Future()
            source = reactivex.from_future(future)

            def on_next(x: int) -> None:
                success[0] = False

            def on_error(err: Exception) -> None:
                success[1] = isinstance(err, asyncio.CancelledError)

            def on_completed() -> None:
                success[2] = False

            source.subscribe(on_next, on_error, on_completed)
            future.cancel()

        loop.run_until_complete(go())
        assert all(success)

    def test_future_dispose(self) -> None:
        loop = asyncio.new_event_loop()
        success = [True, True, True]

        async def go() -> None:
            future: Future[int] = Future()
            future.set_result(42)

            source = reactivex.from_future(future)

            def on_next(x: int) -> None:
                success[0] = False

            def on_error(err: Exception) -> None:
                success[1] = False

            def on_completed() -> None:
                success[2] = False

            subscription = source.subscribe(on_next, on_error, on_completed)
            subscription.dispose()

        loop.run_until_complete(go())
        assert all(success)
