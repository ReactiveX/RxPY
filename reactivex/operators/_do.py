from collections.abc import Callable
from typing import Any, TypeVar

from reactivex import Observable, abc, typing
from reactivex.disposable import Disposable
from reactivex.internal import curry_flip

_T = TypeVar("_T")


def _tap(
    action: Callable[..., Any] | None,
    observer: abc.ObserverBase[Any],
    forward: Callable[..., None],
) -> Callable[..., None]:
    """Run ``action`` before ``forward``; failures are reported to the observer
    (and the notification is still forwarded)."""
    if not action:
        return forward

    def tapped(*args: Any) -> None:
        try:
            action(*args)
        except Exception as e:
            observer.on_error(e)

        forward(*args)

    return tapped


@curry_flip
def do_action_(
    source: Observable[_T],
    on_next: typing.OnNext[_T] | None = None,
    on_error: typing.OnError | None = None,
    on_completed: typing.OnCompleted | None = None,
) -> Observable[_T]:
    """Invokes an action for each element in the observable
    sequence and invokes an action on graceful or exceptional
    termination of the observable sequence. This method can be used
    for debugging, logging, etc. of query behavior by intercepting
    the message stream to run arbitrary actions for messages on the
    pipeline.

    Examples:
        >>> res = source.pipe(do_action(send))
        >>> res = source.pipe(do_action(on_next, on_error))
        >>> res = source.pipe(do_action(on_next, on_error, on_completed))

    Args:
        source: Source observable.
        on_next: [Optional] Action to invoke for each element in
            the observable sequence.
        on_error: [Optional] Action to invoke on exceptional
            termination of the observable sequence.
        on_completed: [Optional] Action to invoke on graceful
            termination of the observable sequence.

    Returns:
        An observable source sequence with the side-effecting
        behavior applied.
    """

    def subscribe(
        observer: abc.ObserverBase[_T],
        scheduler: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        return source.subscribe(
            _tap(on_next, observer, observer.on_next),
            _tap(on_error, observer, observer.on_error),
            _tap(on_completed, observer, observer.on_completed),
            scheduler=scheduler,
        )

    return Observable(subscribe)


def do_(observer: abc.ObserverBase[_T]) -> Callable[[Observable[_T]], Observable[_T]]:
    """Invokes an action for each element in the observable sequence and
    invokes an action on graceful or exceptional termination of the
    observable sequence. This method can be used for debugging, logging,
    etc. of query behavior by intercepting the message stream to run
    arbitrary actions for messages on the pipeline.

    >>> do(observer)

    Args:
        observer: Observer

    Returns:
        An operator function that takes the source observable and
        returns the source sequence with the side-effecting behavior
        applied.
    """

    return do_action_(observer.on_next, observer.on_error, observer.on_completed)


@curry_flip
def do_after_next_(
    source: Observable[_T], after_next: typing.OnNext[_T]
) -> Observable[_T]:
    """Invokes an action with each element after it has been emitted
    downstream.

    Examples:
        >>> res = source.pipe(do_after_next(print))

    Args:
        source: Source observable.
        after_next: Action to invoke with each element after it has
            been emitted.

    Returns:
        The source sequence with the side-effecting behavior applied.
    """

    def subscribe(
        observer: abc.ObserverBase[_T], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        def on_next(value: _T) -> None:
            observer.on_next(value)
            try:
                after_next(value)
            except Exception as error:
                observer.on_error(error)

        return source.subscribe(
            on_next, observer.on_error, observer.on_completed, scheduler=scheduler
        )

    return Observable(subscribe)


@curry_flip
def do_on_subscribe_(
    source: Observable[_T], on_subscribe: typing.Action
) -> Observable[_T]:
    """Invokes an action on each subscription, before subscribing to the
    source.

    Examples:
        >>> res = source.pipe(do_on_subscribe(lambda: print("subscribed")))

    Args:
        source: Source observable.
        on_subscribe: Action to invoke on subscription.

    Returns:
        The source sequence with the side-effecting behavior applied.
    """

    def subscribe(
        observer: abc.ObserverBase[_T], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        on_subscribe()
        return source.subscribe(observer, scheduler=scheduler)

    return Observable(subscribe)


@curry_flip
def do_on_dispose_(source: Observable[_T], on_dispose: typing.Action) -> Observable[_T]:
    """Invokes an action when the subscription is disposed before the
    source has terminated.

    Examples:
        >>> res = source.pipe(do_on_dispose(lambda: print("disposed")))

    Args:
        source: Source observable.
        on_dispose: Action to invoke on disposal.

    Returns:
        The source sequence with the side-effecting behavior applied.
    """

    def subscribe(
        observer: abc.ObserverBase[_T], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        terminated = False

        # Termination disposes the subscription too, so it is recorded first.
        def on_error(error: Exception) -> None:
            nonlocal terminated
            terminated = True
            observer.on_error(error)

        def on_completed() -> None:
            nonlocal terminated
            terminated = True
            observer.on_completed()

        subscription = source.subscribe(
            observer.on_next, on_error, on_completed, scheduler=scheduler
        )

        def dispose() -> None:
            try:
                if not terminated:
                    on_dispose()
            finally:
                subscription.dispose()

        return Disposable(dispose)

    return Observable(subscribe)


@curry_flip
def do_on_terminate_(
    source: Observable[_T], on_terminate: typing.Action
) -> Observable[_T]:
    """Invokes an action when the source completes or fails, before the
    notification is emitted downstream.

    Examples:
        >>> res = source.pipe(do_on_terminate(lambda: print("terminating")))

    Args:
        source: Source observable.
        on_terminate: Action to invoke before the source's completion
            or error is emitted. If it raises, its exception is emitted
            instead.

    Returns:
        The source sequence with the side-effecting behavior applied.
    """

    def subscribe(
        observer: abc.ObserverBase[_T], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        def on_completed() -> None:
            try:
                on_terminate()
            except Exception as err:
                observer.on_error(err)
            else:
                observer.on_completed()

        def on_error(error: Exception) -> None:
            try:
                on_terminate()
            except Exception as err:
                observer.on_error(err)
            else:
                observer.on_error(error)

        return source.subscribe(
            observer.on_next, on_error, on_completed, scheduler=scheduler
        )

    return Observable(subscribe)


@curry_flip
def do_after_terminate_(
    source: Observable[_T], after_terminate: typing.Action
) -> Observable[_T]:
    """Invokes an action when the source completes or fails, after the
    notification has been emitted downstream.

    Examples:
        >>> res = source.pipe(do_after_terminate(lambda: print("terminated")))

    Args:
        source: Source observable.
        after_terminate: Action to invoke after the source's completion
            or error has been emitted. The sequence is over by then, so
            an exception it raises is not sent to the observer.

    Returns:
        The source sequence with the side-effecting behavior applied.
    """

    def subscribe(
        observer: abc.ObserverBase[_T], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        def on_completed() -> None:
            observer.on_completed()
            after_terminate()

        def on_error(error: Exception) -> None:
            observer.on_error(error)
            after_terminate()

        return source.subscribe(
            observer.on_next, on_error, on_completed, scheduler=scheduler
        )

    return Observable(subscribe)


@curry_flip
def do_finally_(source: Observable[_T], on_finally: typing.Action) -> Observable[_T]:
    """Invokes an action once per subscription, after the source completes
    or fails, or when the subscription is disposed.

    Examples:
        >>> res = source.pipe(do_finally(lambda: print("done")))

    Args:
        source: Source observable.
        on_finally: Action to invoke after termination or disposal.

    Returns:
        The source sequence with the side-effecting behavior applied.
    """

    def subscribe(
        observer: abc.ObserverBase[_T], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        # A Disposable runs its action at most once, also across threads.
        finalizer = Disposable(on_finally)

        def on_completed() -> None:
            try:
                observer.on_completed()
            finally:
                finalizer.dispose()

        def on_error(error: Exception) -> None:
            try:
                observer.on_error(error)
            finally:
                finalizer.dispose()

        try:
            subscription = source.subscribe(
                observer.on_next, on_error, on_completed, scheduler=scheduler
            )
        except Exception:
            finalizer.dispose()
            raise

        def dispose() -> None:
            try:
                subscription.dispose()
            finally:
                finalizer.dispose()

        return Disposable(dispose)

    return Observable(subscribe)


__all__ = [
    "do_",
    "do_action_",
    "do_after_next_",
    "do_after_terminate_",
    "do_finally_",
    "do_on_dispose_",
    "do_on_subscribe_",
    "do_on_terminate_",
]
