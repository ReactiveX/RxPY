from typing import TypeVar, Union

import reactivex
from reactivex import Observable, abc
from reactivex.disposable import CompositeDisposable, SingleAssignmentDisposable
from reactivex.internal import curry_flip, is_future
from reactivex.typing import AnyFuture

_T = TypeVar("_T")


def _as_observable(
    inner_source: Union[Observable[_T], "AnyFuture[_T]"],
) -> Observable[_T]:
    if is_future(inner_source):
        return reactivex.from_future(inner_source)
    return inner_source


@curry_flip
def exclusive_(source: Observable[Observable[_T]]) -> Observable[_T]:
    """Performs a exclusive waiting for the first to finish before
    subscribing to another observable. Observables that come in between
    subscriptions will be dropped on the floor.

    Examples:
        >>> res = source.pipe(exclusive())
        >>> res = exclusive()(source)

    Args:
        source: Source observable of observables.

    Returns:
        An exclusive observable with only the results that
        happen when subscribed.
    """

    def subscribe(
        observer: abc.ObserverBase[_T],
        scheduler: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        has_current = [False]
        is_stopped = [False]
        m = SingleAssignmentDisposable()
        g = CompositeDisposable()

        g.add(m)

        def on_next(inner_source: Union[Observable[_T], "AnyFuture[_T]"]) -> None:
            if has_current[0]:
                return
            has_current[0] = True

            inner_subscription = SingleAssignmentDisposable()
            g.add(inner_subscription)

            def on_completed_inner() -> None:
                g.remove(inner_subscription)
                has_current[0] = False
                if is_stopped[0] and len(g) == 1:
                    observer.on_completed()

            inner_subscription.disposable = _as_observable(inner_source).subscribe(
                observer.on_next,
                observer.on_error,
                on_completed_inner,
                scheduler=scheduler,
            )

        def on_completed() -> None:
            is_stopped[0] = True
            if not has_current[0] and len(g) == 1:
                observer.on_completed()

        m.disposable = source.subscribe(
            on_next, observer.on_error, on_completed, scheduler=scheduler
        )
        return g

    return Observable(subscribe)


__all__ = ["exclusive_"]
