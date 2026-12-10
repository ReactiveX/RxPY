from collections.abc import Callable
from typing import TypeVar, Union

from reactivex import Observable, abc, from_future
from reactivex.disposable import CompositeDisposable, SingleAssignmentDisposable
from reactivex.internal import curry_flip, is_future
from reactivex.typing import AnyFuture

_T = TypeVar("_T")


_LEFT = "L"
_RIGHT = "R"


def _side_handlers(
    lock_source: Observable[_T],
    observer: abc.ObserverBase[_T],
    choice: list[str | None],
    side: str,
    other_subscription: SingleAssignmentDisposable,
) -> tuple[Callable[[_T], None], Callable[[Exception], None], Callable[[], None]]:
    """Build observer callbacks for one side of an amb race."""

    def claim() -> None:
        with lock_source.lock:
            if not choice[0]:
                choice[0] = side
                other_subscription.dispose()

    def on_next(value: _T) -> None:
        claim()
        if choice[0] == side:
            observer.on_next(value)

    def on_error(err: Exception) -> None:
        claim()
        if choice[0] == side:
            observer.on_error(err)

    def on_completed() -> None:
        claim()
        if choice[0] == side:
            observer.on_completed()

    return on_next, on_error, on_completed


@curry_flip
def amb_(
    left_source: Observable[_T],
    right_source: Union[Observable[_T], "AnyFuture[_T]"],
) -> Observable[_T]:
    """Propagates the observable sequence that reacts first.

    Examples:
        >>> result = source.pipe(amb(other_source))
        >>> result = amb(other_source)(source)

    Args:
        left_source: The left source observable.
        right_source: The right source observable or future.

    Returns:
        An observable sequence that surfaces either of the given sequences,
        whichever reacted first.
    """
    if is_future(right_source):
        obs: Observable[_T] = from_future(right_source)
    else:
        obs = right_source

    def subscribe(
        observer: abc.ObserverBase[_T],
        scheduler: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        choice: list[str | None] = [None]
        left_subscription = SingleAssignmentDisposable()
        right_subscription = SingleAssignmentDisposable()

        left_handlers = _side_handlers(
            left_source, observer, choice, _LEFT, right_subscription
        )
        left_subscription.disposable = left_source.subscribe(
            *left_handlers, scheduler=scheduler
        )

        right_handlers = _side_handlers(
            left_source, observer, choice, _RIGHT, left_subscription
        )
        right_subscription.disposable = obs.subscribe(
            *right_handlers, scheduler=scheduler
        )
        return CompositeDisposable(left_subscription, right_subscription)

    return Observable(subscribe)


__all__ = ["amb_"]
