import logging
from collections.abc import Callable
from typing import Any, TypeVar

from reactivex import Observable, abc, empty
from reactivex import operators as ops
from reactivex.disposable import (
    CompositeDisposable,
    RefCountDisposable,
    SerialDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal import add_ref, curry_flip, noop
from reactivex.internal.concurrency import serialize_callbacks
from reactivex.subject import Subject

log = logging.getLogger("Rx")

_T = TypeVar("_T")


@curry_flip
def window_toggle_(
    source: Observable[_T],
    openings: Observable[Any],
    closing_mapper: Callable[[Any], Observable[Any]],
) -> Observable[Observable[_T]]:
    """Projects each element of an observable sequence into zero or
    more windows.

    Args:
        source: Source observable to project into windows.
        openings: Observable that triggers window opening.
        closing_mapper: Function to create closing observable.

    Returns:
        An observable sequence of windows.
    """

    def mapper(args: tuple[Any, Observable[_T]]) -> Observable[_T]:
        _, window = args
        return window

    return openings.pipe(
        ops.group_join(
            source,
            closing_mapper,
            lambda _: empty(),
        ),
        ops.map(mapper),
    )


@curry_flip
def window_(
    source: Observable[_T],
    boundaries: Observable[Any],
) -> Observable[Observable[_T]]:
    """Projects each element of an observable sequence into zero or
    more windows.

    Args:
        source: Source observable to project into windows.
        boundaries: Observable that triggers window boundaries.

    Returns:
        An observable sequence of windows.
    """

    def subscribe(
        observer: abc.ObserverBase[Observable[_T]],
        scheduler: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        window_subject: Subject[_T] = Subject()
        d = CompositeDisposable()
        r = RefCountDisposable(d)

        observer.on_next(add_ref(window_subject, r))

        enqueue = serialize_callbacks()

        def on_next(x: _T) -> None:
            # Look up the window when the value is delivered. A boundary may
            # still be closing the old window and publishing the next one.
            enqueue(lambda: window_subject.on_next(x))

        def on_error(err: Exception) -> None:
            def fail() -> None:
                window_subject.on_error(err)
                observer.on_error(err)

            enqueue(fail)

        def on_completed() -> None:
            def complete() -> None:
                window_subject.on_completed()
                observer.on_completed()

            enqueue(complete)

        def close_window() -> None:
            nonlocal window_subject
            if window_subject.is_stopped:
                return
            try:
                window_subject.on_completed()
            finally:
                window_subject = Subject()
                observer.on_next(add_ref(window_subject, r))

        d.add(source.subscribe(on_next, on_error, on_completed, scheduler=scheduler))
        d.add(
            boundaries.subscribe(
                lambda _: enqueue(close_window),
                on_error,
                on_completed,
                scheduler=scheduler,
            )
        )
        return r

    return Observable(subscribe)


@curry_flip
def window_when_(
    source: Observable[_T],
    closing_mapper: Callable[[], Observable[Any]],
) -> Observable[Observable[_T]]:
    """Projects each element of an observable sequence into zero or
    more windows.

    Args:
        source: Source observable to project into windows.
        closing_mapper: Function that returns an observable signaling window close.

    Returns:
        An observable sequence of windows.
    """

    def subscribe(
        observer: abc.ObserverBase[Observable[_T]],
        scheduler: abc.SchedulerBase | None = None,
    ) -> RefCountDisposable:
        m = SerialDisposable()
        d = CompositeDisposable(m)
        r = RefCountDisposable(d)
        window: Subject[_T] = Subject()

        observer.on_next(add_ref(window, r))

        enqueue = serialize_callbacks()
        ended = False

        def on_next(value: _T) -> None:
            # Look up the window when the value is delivered, since the current
            # one may still be closing.
            enqueue(lambda: window.on_next(value))

        def on_error(error: Exception) -> None:
            def fail() -> None:
                nonlocal ended
                ended = True
                window.on_error(error)
                observer.on_error(error)

            enqueue(fail)

        def on_completed() -> None:
            def complete() -> None:
                nonlocal ended
                ended = True
                window.on_completed()
                observer.on_completed()

            enqueue(complete)

        d.add(source.subscribe(on_next, on_error, on_completed, scheduler=scheduler))

        def close_window() -> None:
            nonlocal window
            if ended:
                return
            try:
                window.on_completed()
            finally:
                window = Subject()
                observer.on_next(add_ref(window, r))

        def on_closing() -> None:
            try:
                enqueue(close_window)
            finally:
                # Subscribe now, even if the close is still queued. Otherwise a
                # hot closing could signal unnoticed, and the subscription could
                # be made on the thread that happens to deliver the queue.
                subscribe_to_closing()

        def subscribe_to_closing() -> None:
            # Closings that signal synchronously would otherwise never end.
            if m.is_disposed or ended:
                return
            try:
                window_close = closing_mapper()
            except Exception as exception:
                on_error(exception)
                return

            m1 = SingleAssignmentDisposable()
            m.disposable = m1
            m1.disposable = window_close.pipe(ops.take(1)).subscribe(
                noop, on_error, on_closing, scheduler=scheduler
            )

        subscribe_to_closing()
        return r

    return Observable(subscribe)


__all__ = ["window_", "window_toggle_", "window_when_"]
