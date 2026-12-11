from datetime import datetime, timedelta
from typing import Any, Generic, TypeVar

from reactivex import Notification, Observable, abc, typing
from reactivex import operators as ops
from reactivex.disposable import (
    CompositeDisposable,
    MultipleAssignmentDisposable,
    SerialDisposable,
)
from reactivex.internal import curry_flip
from reactivex.internal.constants import DELTA_ZERO
from reactivex.notification import OnError
from reactivex.scheduler import TimeoutScheduler

from ._timestamp import Timestamp

_T = TypeVar("_T")


class _DelayQueue(Generic[_T]):
    """State and scheduling for one subscription to a time-shifted source."""

    def __init__(
        self,
        source: Observable[_T],
        observer: abc.ObserverBase[_T],
        scheduler: abc.SchedulerBase,
        duetime: timedelta,
    ) -> None:
        self.source = source
        self.observer = observer
        self.scheduler = scheduler
        self.duetime = duetime
        self.cancelable = SerialDisposable()
        self.exception: Exception | None = None
        self.active = False
        self.running = False
        self.queue: list[Timestamp[Notification[_T]]] = []

    def enqueue(self, notification: Timestamp[Notification[_T]]) -> bool:
        """Queue a notification; return whether a drain must be started."""
        if isinstance(notification.value, OnError):
            del self.queue[:]
            self.queue.append(notification)
            self.exception = notification.value.exception
            return not self.running

        self.queue.append(
            Timestamp(
                value=notification.value,
                timestamp=notification.timestamp + self.duetime,
            )
        )
        should_run = not self.active
        self.active = True
        return should_run

    def on_next(self, notification: Timestamp[Notification[_T]]) -> None:
        with self.source.lock:
            should_run = self.enqueue(notification)

        if not should_run:
            return

        if self.exception:
            self.observer.on_error(self.exception)
            return

        mad = MultipleAssignmentDisposable()
        self.cancelable.disposable = mad
        mad.disposable = self.scheduler.schedule_relative(
            self.duetime, self.make_action(mad)
        )

    def make_action(
        self, mad: MultipleAssignmentDisposable
    ) -> typing.ScheduledAction[Any]:
        def action(scheduler: abc.SchedulerBase, state: Any = None) -> None:
            self.action(mad, scheduler)

        return action

    def drain_due(self, scheduler: abc.SchedulerBase) -> None:
        """Deliver every queued notification whose time has come."""
        while self.queue and self.queue[0].timestamp <= scheduler.now:
            result = self.queue.pop(0).value
            if not result:
                break
            result.accept(self.observer)

    def action(
        self, mad: MultipleAssignmentDisposable, scheduler: abc.SchedulerBase
    ) -> None:
        if self.exception:
            return

        with self.source.lock:
            self.running = True
            self.drain_due(scheduler)

            should_continue = False
            recurse_duetime: typing.RelativeTime = 0
            if self.queue:
                should_continue = True
                diff = self.queue[0].timestamp - scheduler.now
                recurse_duetime = max(DELTA_ZERO, diff)
            else:
                self.active = False

            ex = self.exception
            self.running = False

        if ex:
            self.observer.on_error(ex)
        elif should_continue:
            mad.disposable = scheduler.schedule_relative(
                recurse_duetime, self.make_action(mad)
            )


def observable_delay_timespan(
    source: Observable[_T],
    duetime: typing.AbsoluteOrRelativeTime,
    scheduler: abc.SchedulerBase | None = None,
) -> Observable[_T]:
    def subscribe(
        observer: abc.ObserverBase[_T], scheduler_: abc.SchedulerBase | None = None
    ) -> CompositeDisposable:
        _scheduler = scheduler or scheduler_ or TimeoutScheduler.singleton()

        if isinstance(duetime, datetime):
            duetime_ = _scheduler.to_datetime(duetime) - _scheduler.now
        else:
            duetime_ = _scheduler.to_timedelta(duetime)

        delay = _DelayQueue(source, observer, _scheduler, duetime_)
        subscription = source.pipe(
            ops.materialize(),
            ops.timestamp(),
        ).subscribe(delay.on_next, scheduler=_scheduler)

        return CompositeDisposable(subscription, delay.cancelable)

    return Observable(subscribe)


@curry_flip
def delay_(
    source: Observable[_T],
    duetime: typing.AbsoluteOrRelativeTime,
    scheduler: abc.SchedulerBase | None = None,
) -> Observable[_T]:
    """Time shifts the observable sequence.

    Examples:
        >>> res = source.pipe(delay(5.0))
        >>> res = delay(5.0)(source)

    Args:
        source: The observable sequence to delay.
        duetime: Time to shift the sequence by.
        scheduler: Scheduler to use for time operations.

    Returns:
        A time-shifted observable sequence.
    """
    return observable_delay_timespan(source, duetime, scheduler)


__all__ = ["delay_"]
