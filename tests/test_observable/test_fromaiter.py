import asyncio
import gc
import weakref
from collections.abc import AsyncGenerator, AsyncIterator

import pytest

import reactivex as rx
from reactivex import operators as ops
from reactivex.scheduler import ImmediateScheduler
from reactivex.scheduler.eventloop import AsyncIOScheduler


async def numbers() -> AsyncGenerator[int, None]:
    yield 1
    yield 2


@pytest.mark.asyncio
async def test_repeated_subscriptions() -> None:
    class Source:
        async def __aiter__(self) -> AsyncIterator[int]:
            yield 1
            yield 2

    scheduler = AsyncIOScheduler(asyncio.get_running_loop())
    stream = rx.from_aiter(Source(), scheduler).pipe(ops.to_list())
    assert await stream == [1, 2]
    assert await stream == [1, 2]


@pytest.mark.asyncio
@pytest.mark.parametrize("error_type", [ValueError, asyncio.CancelledError])
async def test_error_after_value(error_type: type[BaseException]) -> None:
    async def failing() -> AsyncIterator[int]:
        yield 1
        raise error_type("source failed")

    values: list[int] = []
    error = asyncio.get_running_loop().create_future()
    rx.from_aiter(failing()).subscribe(
        values.append,
        error.set_result,
        scheduler=AsyncIOScheduler(asyncio.get_running_loop()),
    )
    assert isinstance(await asyncio.wait_for(error, 2), error_type)
    assert values == [1]


def test_requires_asyncio_scheduler() -> None:
    for scheduler in (None, ImmediateScheduler.singleton()):
        with pytest.raises(TypeError, match="AsyncIOScheduler"):
            rx.from_aiter(numbers()).subscribe(scheduler=scheduler)


@pytest.mark.asyncio
async def test_falsy_factory_scheduler_takes_precedence() -> None:
    class FalsyScheduler(AsyncIOScheduler):
        def __bool__(self) -> bool:
            return False

    loop = asyncio.get_running_loop()
    other = asyncio.new_event_loop()
    try:
        done = loop.create_future()
        rx.from_aiter(numbers(), FalsyScheduler(loop)).subscribe(
            on_completed=lambda: done.set_result(asyncio.get_running_loop()),
            scheduler=AsyncIOScheduler(other),
        )
        assert await asyncio.wait_for(done, 2) is loop
    finally:
        other.close()


@pytest.mark.asyncio
async def test_falsy_unsupported_factory_scheduler_is_rejected() -> None:
    class FalsyScheduler(ImmediateScheduler):
        def __bool__(self) -> bool:
            return False

    errors: list[Exception] = []
    subscription = rx.from_aiter(numbers(), FalsyScheduler()).subscribe(
        on_error=errors.append,
        scheduler=AsyncIOScheduler(asyncio.get_running_loop()),
    )
    subscription.dispose()
    assert len(errors) == 1 and isinstance(errors[0], TypeError)


@pytest.mark.asyncio
@pytest.mark.parametrize("queued", [False, True])
async def test_dispose_before_first_pull(queued: bool) -> None:
    started = False

    async def source() -> AsyncIterator[int]:
        nonlocal started
        started = True
        yield 1

    scheduler = AsyncIOScheduler(asyncio.get_running_loop())
    sub = rx.from_aiter(source(), scheduler).subscribe()
    if queued:
        # The scheduler has created the task, but it has not run yet.
        await asyncio.sleep(0)
    sub.dispose()
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    assert not started


@pytest.mark.asyncio
async def test_dispose_during_pull() -> None:
    started = asyncio.Event()
    closed = asyncio.Event()

    async def source() -> AsyncIterator[int]:
        try:
            started.set()
            await asyncio.Event().wait()
            yield 1
        finally:
            closed.set()

    scheduler = AsyncIOScheduler(asyncio.get_running_loop())
    events: list[object] = []
    sub = rx.from_aiter(source(), scheduler).subscribe(
        events.append, events.append, lambda: events.append("done")
    )
    await asyncio.wait_for(started.wait(), 2)
    sub.dispose()
    await asyncio.wait_for(closed.wait(), 2)
    assert events == []


@pytest.mark.asyncio
async def test_take_closes_created_generator() -> None:
    closed = asyncio.Event()
    pulled: list[int] = []

    class Source:
        async def __aiter__(self) -> AsyncIterator[int]:
            try:
                for n in range(2):
                    pulled.append(n)
                    yield n
            finally:
                await asyncio.sleep(0)
                closed.set()

    scheduler = AsyncIOScheduler(asyncio.get_running_loop())
    assert await rx.from_aiter(Source(), scheduler).pipe(ops.take(1)) == 0
    await asyncio.wait_for(closed.wait(), 2)
    assert pulled == [0]


@pytest.mark.asyncio
async def test_take_leaves_caller_generator_open() -> None:
    source = numbers()
    scheduler = AsyncIOScheduler(asyncio.get_running_loop())
    assert await rx.from_aiter(source, scheduler).pipe(ops.take(1)) == 1
    assert await anext(source) == 2
    await source.aclose()


@pytest.mark.asyncio
async def test_ready_iterator_allows_queued_disposal() -> None:
    loop = asyncio.get_running_loop()
    values: list[int] = []
    disposed = asyncio.Event()

    def stop() -> None:
        sub.dispose()
        disposed.set()

    def on_next(value: int) -> None:
        values.append(value)
        if value == 1:
            loop.call_soon(stop)

    sub = rx.from_aiter(numbers(), AsyncIOScheduler(loop)).subscribe(on_next)
    await asyncio.wait_for(disposed.wait(), 2)
    assert values == [1]


@pytest.mark.asyncio
async def test_discarded_subscription_stays_alive_until_completion() -> None:
    loop = asyncio.get_running_loop()
    ready: asyncio.Future[weakref.ReferenceType[asyncio.Event]] = loop.create_future()
    completed = asyncio.Event()

    async def source() -> AsyncIterator[int]:
        gate = asyncio.Event()
        ready.set_result(weakref.ref(gate))
        await gate.wait()
        yield 1

    rx.from_aiter(source(), AsyncIOScheduler(loop)).subscribe(
        on_completed=completed.set
    )
    ref = await asyncio.wait_for(ready, 2)
    gc.collect()
    gate = ref()
    assert gate is not None
    gate.set()
    await asyncio.wait_for(completed.wait(), 2)
