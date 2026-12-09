from collections.abc import Callable
from typing import Any, TypeVar

from reactivex import Observable, abc, typing
from reactivex.scheduler import TimeoutScheduler

_T = TypeVar("_T")
_INTERVAL = "interval"
_VALUE = "value"


def skip_last_with_time_(
    duration: typing.RelativeTime, scheduler: abc.SchedulerBase | None = None
) -> Callable[[Observable[_T]], Observable[_T]]:
    """Skips elements for the specified duration from the end of the
    observable source sequence.

    Example:
        >>> res = skip_last_with_time(5.0)

    This operator accumulates a queue with a length enough to store
    elements received during the initial duration window. As more
    elements are received, elements older than the specified duration
    are taken from the queue and produced on the result sequence. This
    causes elements to be delayed with duration.

    Args:
        duration: Duration for skipping elements from the end of the
            sequence.
        scheduler: Scheduler to use for time handling.

    Returns:
        An observable sequence with the elements skipped during the
    specified duration from the end of the source sequence.
    """

    def skip_last_with_time(source: Observable[_T]) -> Observable[_T]:
        def subscribe(
            observer: abc.ObserverBase[_T],
            scheduler_: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            nonlocal duration

            _scheduler: abc.SchedulerBase = (
                scheduler or scheduler_ or TimeoutScheduler.singleton()
            )
            duration = _scheduler.to_timedelta(duration)
            q: list[dict[str, Any]] = []

            def on_next(x: _T) -> None:
                now = _scheduler.now
                q.append({_INTERVAL: now, _VALUE: x})
                while q and now - q[0][_INTERVAL] >= duration:
                    observer.on_next(q.pop(0)[_VALUE])

            def on_completed() -> None:
                now = _scheduler.now
                while q and now - q[0][_INTERVAL] >= duration:
                    observer.on_next(q.pop(0)[_VALUE])

                observer.on_completed()

            return source.subscribe(
                on_next, observer.on_error, on_completed, scheduler=_scheduler
            )

        return Observable(subscribe)

    return skip_last_with_time


__all__ = ["skip_last_with_time_"]
