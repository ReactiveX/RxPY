import asyncio
from collections.abc import AsyncGenerator, AsyncIterable
from typing import Generic, TypeVar, cast

from reactivex import Observable, abc
from reactivex.disposable import CompositeDisposable, Disposable
from reactivex.scheduler.eventloop import AsyncIOScheduler

_T = TypeVar("_T")

# asyncio keeps only weak references to tasks. A subscriber need not retain
# the disposable for its subscription to keep running.
_active_tasks: set[asyncio.Task[None]] = set()


class _Subscription(Generic[_T]):
    def __init__(
        self, iterable: AsyncIterable[_T], observer: abc.ObserverBase[_T]
    ) -> None:
        self.iterable = iterable
        self.observer = observer
        self.stopped = Disposable()
        self.pulling = False

    def start(self, _: abc.SchedulerBase, __: object = None) -> Disposable:
        loop = asyncio.get_running_loop()
        task = loop.create_task(self.consume())
        _active_tasks.add(task)
        task.add_done_callback(self.done)

        def cancel_pending_read() -> None:
            # Reentrant disposal (e.g. take(1)) must not interrupt aclose().
            if self.pulling:
                task.cancel()

        def dispose() -> None:
            if not task.done():
                loop.call_soon_threadsafe(cancel_pending_read)

        return Disposable(dispose)

    async def consume(self) -> None:
        if self.stopped.is_disposed:
            return
        iterator = aiter(self.iterable)
        try:
            while not self.stopped.is_disposed:
                self.pulling = True
                try:
                    value = await anext(iterator)
                except StopAsyncIteration:
                    break
                finally:
                    self.pulling = False
                if not self.stopped.is_disposed:
                    self.observer.on_next(value)
                    # anext() may always be ready. Let queued disposal run.
                    await asyncio.sleep(0)
        finally:
            if iterator is not self.iterable and isinstance(iterator, AsyncGenerator):
                await iterator.aclose()

    def done(self, task: asyncio.Task[None]) -> None:
        _active_tasks.discard(task)
        try:
            task.result()
        except asyncio.CancelledError as exc:
            if not self.stopped.is_disposed:
                self.observer.on_error(cast(Exception, exc))
        except Exception as exc:
            self.observer.on_error(exc)
        else:
            self.observer.on_completed()


def from_aiter_(
    iterable: AsyncIterable[_T], scheduler: abc.SchedulerBase | None = None
) -> Observable[_T]:
    def subscribe(
        observer: abc.ObserverBase[_T], scheduler_: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        target = scheduler if scheduler is not None else scheduler_
        if not isinstance(target, AsyncIOScheduler):
            raise TypeError("from_aiter requires an AsyncIOScheduler")

        subscription = _Subscription(iterable, observer)
        return CompositeDisposable(
            subscription.stopped, target.schedule(subscription.start)
        )

    return Observable(subscribe)


__all__ = ["from_aiter_"]
