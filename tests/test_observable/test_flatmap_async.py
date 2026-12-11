import asyncio
import unittest
from asyncio import Task

from reactivex import operators as ops
from reactivex.scheduler.eventloop import AsyncIOScheduler
from reactivex.subject import Subject


class TestFlatMapAsync(unittest.TestCase):
    def test_flat_map_async(self) -> None:
        actual_next = None
        loop = asyncio.new_event_loop()
        scheduler = AsyncIOScheduler(loop=loop)

        def mapper(i: int) -> Task[int]:
            async def _mapper(i: int) -> int:
                return i + 1

            return asyncio.ensure_future(_mapper(i))

        def on_next(i: int) -> None:
            nonlocal actual_next
            actual_next = i

        def on_error(ex: Exception) -> None:
            print("Error", ex)

        async def test_flat_map() -> None:
            x: Subject[int] = Subject()
            x.pipe(ops.flat_map(mapper)).subscribe(
                on_next, on_error, scheduler=scheduler
            )
            x.on_next(10)
            await asyncio.sleep(0.1)

        loop.run_until_complete(test_flat_map())
        assert actual_next == 11
