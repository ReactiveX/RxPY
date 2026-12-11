from datetime import datetime
from typing import Any, Generic, TypeVar, Union

from reactivex import Observable, abc, from_future, throw, typing
from reactivex.disposable import (
    CompositeDisposable,
    SerialDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal import curry_flip, is_future
from reactivex.scheduler import TimeoutScheduler

_T = TypeVar("_T")


class _TimeoutState(Generic[_T]):
    """State of one subscription guarded by a timeout."""

    def __init__(
        self,
        observer: abc.ObserverBase[_T],
        other: Observable[_T],
        duetime: typing.AbsoluteOrRelativeTime,
        scheduler: abc.SchedulerBase,
    ) -> None:
        self.observer = observer
        self.other = other
        self.duetime = duetime
        self.scheduler = scheduler
        self.switched = False
        self.id = 0
        self.original = SingleAssignmentDisposable()
        self.subscription = SerialDisposable()
        self.timer = SerialDisposable()
        self.subscription.disposable = self.original

    def create_timer(self) -> None:
        my_id = self.id

        def action(scheduler: abc.SchedulerBase, state: Any = None) -> None:
            self.switched = self.id == my_id
            if self.switched:
                self.subscription.disposable = self.other.subscribe(
                    self.observer, scheduler=scheduler
                )

        if isinstance(self.duetime, datetime):
            self.timer.disposable = self.scheduler.schedule_absolute(
                self.duetime, action
            )
        else:
            self.timer.disposable = self.scheduler.schedule_relative(
                self.duetime, action
            )

    def on_next(self, value: _T) -> None:
        if self.switched:
            return
        self.id += 1
        self.observer.on_next(value)
        self.create_timer()

    def on_error(self, error: Exception) -> None:
        if self.switched:
            return
        self.id += 1
        self.observer.on_error(error)

    def on_completed(self) -> None:
        if self.switched:
            return
        self.id += 1
        self.observer.on_completed()


@curry_flip
def timeout_(
    source: Observable[_T],
    duetime: typing.AbsoluteOrRelativeTime,
    other: Union[Observable[_T], "typing.AnyFuture[_T]"] | None = None,
    scheduler: abc.SchedulerBase | None = None,
) -> Observable[_T]:
    """Returns the source observable sequence or the other observable
    sequence if duetime elapses.

    Examples:
        >>> source.pipe(timeout(5.0))
        >>> timeout(5.0)(source)

    Args:
        source: Source observable to timeout.
        duetime: Timeout duration.
        other: Observable to switch to on timeout.
        scheduler: Scheduler to use for timing.

    Returns:
        An observable sequence switching to the other sequence in
        case of a timeout.
    """
    other = other or throw(Exception("Timeout"))
    if is_future(other):
        obs = from_future(other)
    else:
        obs = other

    def subscribe(
        observer: abc.ObserverBase[_T],
        scheduler_: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        _scheduler = scheduler or scheduler_ or TimeoutScheduler.singleton()

        state = _TimeoutState(observer, obs, duetime, _scheduler)
        state.create_timer()
        state.original.disposable = source.subscribe(
            state.on_next, state.on_error, state.on_completed, scheduler=scheduler_
        )
        return CompositeDisposable(state.subscription, state.timer)

    return Observable(subscribe)
