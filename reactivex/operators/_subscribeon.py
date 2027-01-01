from threading import current_thread
from typing import Any, TypeVar

from reactivex import Observable, abc
from reactivex.disposable import (
    ScheduledDisposable,
    SerialDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal import curry_flip

_T = TypeVar("_T")


@curry_flip
def subscribe_on_(
    source: Observable[_T],
    scheduler: abc.SchedulerBase,
) -> Observable[_T]:
    """Subscribe on the specified scheduler.

    Wrap the source sequence in order to run its subscription and
    unsubscription logic on the specified scheduler. This operation
    is not commonly used; see the remarks section for more
    information on the distinction between subscribe_on and
    observe_on.

    This only performs the side-effects of subscription and
    unsubscription on the specified scheduler. In order to invoke
    observer callbacks on a scheduler, use observe_on.

    Examples:
        >>> res = source.pipe(subscribe_on(scheduler))
        >>> res = subscribe_on(scheduler)(source)

    Args:
        source: The source observable.
        scheduler: Scheduler to use for subscription/unsubscription.

    Returns:
        The source sequence whose subscriptions and
        un-subscriptions happen on the specified scheduler.
    """

    def subscribe(
        observer: abc.ObserverBase[_T], _: abc.SchedulerBase | None = None
    ) -> SerialDisposable:
        m = SingleAssignmentDisposable()
        d = SerialDisposable()
        d.disposable = m

        def action(scheduler: abc.SchedulerBase, state: Any | None = None) -> None:
            subscription = SingleAssignmentDisposable()
            thread = current_thread()

            def on_next(value: _T) -> None:
                observer.on_next(value)

                # A source that emits all its values in one action, such as
                # from_iterable, blocks the thread that the disposal waits for.
                if d.is_disposed and current_thread() is thread:
                    subscription.dispose()

            subscription.disposable = source.subscribe(
                on_next, observer.on_error, observer.on_completed, scheduler=scheduler
            )
            d.disposable = ScheduledDisposable(scheduler, subscription)

        m.disposable = scheduler.schedule(action)
        return d

    return Observable(subscribe)


__all__ = ["subscribe_on_"]
