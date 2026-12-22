from collections.abc import Callable
from typing import TypeVar, Union

import reactivex
from reactivex import Observable, abc
from reactivex.disposable import (
    CompositeDisposable,
    SerialDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal import is_future
from reactivex.scheduler import CurrentThreadScheduler
from reactivex.typing import AnyFuture

_T = TypeVar("_T")


def on_error_resume_next_(
    *sources: Union[
        Observable[_T], "AnyFuture[_T]", Callable[[Exception | None], Observable[_T]]
    ],
) -> Observable[_T]:
    """Continues an observable sequence that is terminated normally or
    by an exception with the next observable sequence.

    Examples:
        >>> res = reactivex.on_error_resume_next(xs, ys, zs)

    Returns:
        An observable sequence that concatenates the source sequences,
        even if a sequence terminates exceptionally.
    """

    def subscribe(
        observer: abc.ObserverBase[_T], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        sources_ = iter(sources)

        scheduler = scheduler or CurrentThreadScheduler.singleton()

        subscription = SerialDisposable()
        cancelable = SerialDisposable()

        def schedule_next(
            scheduler: abc.SchedulerBase, state: Exception | None = None
        ) -> None:
            # The action may schedule its successor before schedule() returns.
            pending = SingleAssignmentDisposable()
            cancelable.disposable = pending
            pending.disposable = scheduler.schedule(action, state)

        def action(
            scheduler: abc.SchedulerBase, state: Exception | None = None
        ) -> None:
            if cancelable.is_disposed:
                return

            try:
                source = next(sources_)
            except StopIteration:
                observer.on_completed()
                return

            # Allow source to be a factory method taking an error
            source = source(state) if callable(source) else source
            current = reactivex.from_future(source) if is_future(source) else source

            d = SingleAssignmentDisposable()
            subscription.disposable = d

            def on_resume(state: Exception | None = None) -> None:
                schedule_next(scheduler, state)

            d.disposable = current.subscribe(
                observer.on_next, on_resume, on_resume, scheduler=scheduler
            )

        schedule_next(scheduler)
        return CompositeDisposable(subscription, cancelable)

    return Observable(subscribe)


__all__ = ["on_error_resume_next_"]
