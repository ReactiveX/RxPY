from datetime import timedelta
from typing import Any, NamedTuple, TypeVar

from reactivex import Observable, abc, typing
from reactivex.disposable import (
    CompositeDisposable,
    RefCountDisposable,
    SerialDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal import DELTA_ZERO, add_ref, curry_flip, synchronized
from reactivex.scheduler import TimeoutScheduler
from reactivex.subject import Subject

_T = TypeVar("_T")


class _TimerPlan(NamedTuple):
    """Delay until the next tick and which window boundaries it hits."""

    delay: timedelta
    ends_window: bool
    opens_window: bool


def _next_timer_plan(
    next_span: list[timedelta],
    next_shift: list[timedelta],
    total_time: list[timedelta],
    timeshift: timedelta,
) -> _TimerPlan:
    """Compute the next timer delay and whether it ends and/or opens a window."""
    is_span = next_span[0] <= next_shift[0]
    is_shift = next_span[0] >= next_shift[0]

    new_total_time = next_span[0] if is_span else next_shift[0]

    ts = new_total_time - total_time[0]
    total_time[0] = new_total_time
    if is_span:
        next_span[0] += timeshift

    if is_shift:
        next_shift[0] += timeshift
    return _TimerPlan(ts, is_span, is_shift)


def _rotate_windows(
    plan: _TimerPlan,
    queue: list[Subject[_T]],
    observer: abc.ObserverBase[Observable[_T]],
    ref_count_disposable: RefCountDisposable,
) -> None:
    """Open a new window and/or close the oldest one."""
    if plan.opens_window:
        s: Subject[_T] = Subject()
        queue.append(s)
        observer.on_next(add_ref(s, ref_count_disposable))

    if plan.ends_window:
        queue.pop(0).on_completed()


@curry_flip
def window_with_time_(
    source: Observable[_T],
    timespan: typing.RelativeTime,
    timeshift: typing.RelativeTime | None = None,
    scheduler: abc.SchedulerBase | None = None,
) -> Observable[Observable[_T]]:
    """Projects each element of an observable sequence into zero or more
    windows which are produced based on timing information.

    Examples:
        >>> res = source.pipe(window_with_time(1.0))
        >>> res = source.pipe(window_with_time(1.0, 0.5))
        >>> res = window_with_time(1.0)(source)

    Args:
        source: Source observable to window.
        timespan: Length of each window.
        timeshift: Interval between creation of consecutive windows.
        scheduler: Scheduler to use for timing.

    Returns:
        An observable sequence of windows.
    """
    if timeshift is None:
        timeshift = timespan

    if not isinstance(timespan, timedelta):
        timespan = timedelta(seconds=timespan)
    if not isinstance(timeshift, timedelta):
        timeshift = timedelta(seconds=timeshift)

    def subscribe(
        observer: abc.ObserverBase[Observable[_T]],
        scheduler_: abc.SchedulerBase | None = None,
    ) -> RefCountDisposable:
        _scheduler = scheduler or scheduler_ or TimeoutScheduler.singleton()

        timer_d = SerialDisposable()
        next_shift = [timeshift]
        next_span = [timespan]
        total_time = [DELTA_ZERO]
        queue: list[Subject[_T]] = []

        group_disposable = CompositeDisposable(timer_d)
        ref_count_disposable = RefCountDisposable(group_disposable)

        def create_timer() -> None:
            m = SingleAssignmentDisposable()
            timer_d.disposable = m
            plan = _next_timer_plan(next_span, next_shift, total_time, timeshift)

            @synchronized(source.lock)
            def action(scheduler: abc.SchedulerBase, state: Any = None) -> None:
                _rotate_windows(plan, queue, observer, ref_count_disposable)
                create_timer()

            m.disposable = _scheduler.schedule_relative(plan.delay, action)

        queue.append(Subject())
        observer.on_next(add_ref(queue[0], ref_count_disposable))
        create_timer()

        def on_next(x: _T) -> None:
            with source.lock:
                for s in queue:
                    s.on_next(x)

        @synchronized(source.lock)
        def on_error(e: Exception) -> None:
            for s in queue:
                s.on_error(e)

            observer.on_error(e)

        @synchronized(source.lock)
        def on_completed() -> None:
            for s in queue:
                s.on_completed()

            observer.on_completed()

        group_disposable.add(
            source.subscribe(on_next, on_error, on_completed, scheduler=scheduler_)
        )
        return ref_count_disposable

    return Observable(subscribe)


__all__ = ["window_with_time_"]
