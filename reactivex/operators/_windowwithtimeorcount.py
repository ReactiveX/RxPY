from collections.abc import Callable
from threading import Lock
from typing import Any, TypeVar

from reactivex import Observable, abc, typing
from reactivex.disposable import (
    CompositeDisposable,
    RefCountDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal import add_ref, curry_flip
from reactivex.internal.concurrency import serialize_callbacks
from reactivex.scheduler import TimeoutScheduler
from reactivex.subject import Subject

_T = TypeVar("_T")


class _WindowTimer(abc.DisposableBase):
    """Asks for the current window to be closed each time a timespan passes.

    A tick starts the next timer on its own thread, since schedulers such as
    `AsyncIOScheduler` are not thread-safe, even if the close it asked for is
    still queued. Until that close is delivered, further ticks ask for no more.
    """

    def __init__(
        self,
        schedule: Callable[[typing.Action], abc.DisposableBase],
        request_close: Callable[[object], None],
    ) -> None:
        self._schedule = schedule
        self._request_close = request_close
        self._lock = Lock()
        self._current: SingleAssignmentDisposable | None = None
        self._requested: object | None = None
        self._is_disposed = False

    def start(self, previous: SingleAssignmentDisposable | None = None) -> None:
        """Start a timer, unless `previous` has been replaced or cancelled."""
        timer = SingleAssignmentDisposable()
        with self._lock:
            if self._is_disposed or self._current is not previous:
                return
            self._current = timer

        timer.disposable = self._schedule(lambda: self._tick(timer))

    def _tick(self, timer: SingleAssignmentDisposable) -> None:
        request: object | None = None
        with self._lock:
            if self._current is not timer:
                return
            if self._requested is None:
                request = self._requested = object()

        try:
            if request is not None:
                self._request_close(request)
        finally:
            self.start(timer)

    def take_request(self, request: object) -> bool:
        """Whether a requested close still applies. Each applies only once."""
        with self._lock:
            if self._requested is not request:
                return False
            self._requested = None
            return True

    def cancel(self) -> None:
        """Stop the timer and withdraw any close it has asked for."""
        with self._lock:
            timer = self._current
            self._current = None
            self._requested = None

        # Not under the lock: some schedulers wait for their own thread here.
        if timer is not None:
            timer.dispose()

    def dispose(self) -> None:
        with self._lock:
            self._is_disposed = True
        self.cancel()


@curry_flip
def window_with_time_or_count_(
    source: Observable[_T],
    timespan: typing.RelativeTime,
    count: int,
    scheduler: abc.SchedulerBase | None = None,
) -> Observable[Observable[_T]]:
    """Projects each element of an observable sequence into zero or more
    windows which are produced based on timing information and element count.

    Examples:
        >>> res = source.pipe(window_with_time_or_count(1.0, 10))
        >>> res = window_with_time_or_count(1.0, 10)(source)

    Args:
        source: Source observable to window.
        timespan: Maximum time length of a window.
        count: Maximum element count of a window.
        scheduler: Scheduler to use for timing.

    Returns:
        An observable sequence of windows.
    """

    def subscribe(
        observer: abc.ObserverBase[Observable[_T]],
        scheduler_: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        _scheduler = scheduler or scheduler_ or TimeoutScheduler.singleton()

        n: int = 0
        s: Subject[_T] = Subject()
        enqueue = serialize_callbacks()

        def close_window() -> None:
            nonlocal n, s
            n = 0
            try:
                s.on_completed()
            finally:
                s = Subject()
                observer.on_next(add_ref(s, ref_count_disposable))

        def close_by_time(request: object) -> None:
            if timer.take_request(request):
                close_window()

        def close_by_count() -> None:
            timer.cancel()
            try:
                close_window()
            finally:
                timer.start()

        def schedule(tick: typing.Action) -> abc.DisposableBase:
            def action(scheduler: abc.SchedulerBase, state: Any = None) -> None:
                tick()

            return _scheduler.schedule_relative(timespan, action)

        timer = _WindowTimer(
            schedule, lambda request: enqueue(lambda: close_by_time(request))
        )
        group_disposable = CompositeDisposable(timer)
        ref_count_disposable = RefCountDisposable(group_disposable)

        observer.on_next(add_ref(s, ref_count_disposable))
        timer.start()

        def on_next(x: _T) -> None:
            def deliver() -> None:
                nonlocal n
                s.on_next(x)
                n += 1
                if n == count:
                    close_by_count()

            enqueue(deliver)

        def on_error(e: Exception) -> None:
            def fail() -> None:
                timer.dispose()
                s.on_error(e)
                observer.on_error(e)

            enqueue(fail)

        def on_completed() -> None:
            def complete() -> None:
                timer.dispose()
                s.on_completed()
                observer.on_completed()

            enqueue(complete)

        group_disposable.add(
            source.subscribe(on_next, on_error, on_completed, scheduler=scheduler_)
        )
        return ref_count_disposable

    return Observable(subscribe)


__all__ = ["window_with_time_or_count_"]
