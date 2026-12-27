from typing import Any, TypeVar

from reactivex import Observable, abc, typing
from reactivex.disposable import (
    CompositeDisposable,
    RefCountDisposable,
    SerialDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal import add_ref, curry_flip
from reactivex.internal.concurrency import serialize_callbacks
from reactivex.scheduler import TimeoutScheduler
from reactivex.subject import Subject

_T = TypeVar("_T")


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
        timer_d = SerialDisposable()
        group_disposable = CompositeDisposable(timer_d)
        ref_count_disposable = RefCountDisposable(group_disposable)
        enqueue = serialize_callbacks()

        def create_timer() -> None:
            window = s
            m = SingleAssignmentDisposable()
            timer_d.disposable = m

            def close_if_current() -> None:
                # The window may have been filled or stopped after the timer
                # fired, but before this callback was delivered.
                if window is s and not window.is_stopped:
                    close_window()

            def action(scheduler: abc.SchedulerBase, state: Any = None) -> None:
                enqueue(close_if_current)

            m.disposable = _scheduler.schedule_relative(timespan, action)

        def open_window() -> None:
            nonlocal n, s
            n = 0
            s = Subject()
            try:
                observer.on_next(add_ref(s, ref_count_disposable))
            finally:
                create_timer()

        def close_window() -> None:
            try:
                s.on_completed()
            finally:
                open_window()

        observer.on_next(add_ref(s, ref_count_disposable))
        create_timer()

        def on_next(x: _T) -> None:
            def deliver() -> None:
                nonlocal n
                s.on_next(x)
                n += 1
                if n == count:
                    close_window()

            enqueue(deliver)

        def on_error(e: Exception) -> None:
            def fail() -> None:
                s.on_error(e)
                observer.on_error(e)

            enqueue(fail)

        def on_completed() -> None:
            def complete() -> None:
                s.on_completed()
                observer.on_completed()

            enqueue(complete)

        group_disposable.add(
            source.subscribe(on_next, on_error, on_completed, scheduler=scheduler_)
        )
        return ref_count_disposable

    return Observable(subscribe)


__all__ = ["window_with_time_or_count_"]
