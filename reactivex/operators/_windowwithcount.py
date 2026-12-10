import logging
from collections import deque
from collections.abc import Callable
from typing import NamedTuple, TypeVar

from reactivex import Observable, abc
from reactivex.disposable import RefCountDisposable, SingleAssignmentDisposable
from reactivex.internal import ArgumentOutOfRangeException, add_ref, curry_flip
from reactivex.notification import Notification, OnCompleted, OnError, OnNext
from reactivex.subject import Subject

log = logging.getLogger("Rx")

_T = TypeVar("_T")


def _drain(q: list[Subject[_T]], notify: Callable[[Subject[_T]], None]) -> None:
    while q:
        notify(q.pop(0))


def _serialize_notifications(
    deliver: Callable[[Notification[_T]], None],
) -> Callable[[Notification[_T]], None]:
    """Queue reentrant notifications until the current delivery finishes."""
    pending: deque[Notification[_T]] = deque()
    draining = False

    def enqueue(notification: Notification[_T]) -> None:
        nonlocal draining
        pending.append(notification)
        if draining:
            return

        draining = True
        try:
            while pending:
                deliver(pending.popleft())
        finally:
            draining = False

    return enqueue


class _WindowSpec(NamedTuple):
    size: int
    skip: int

    def closes_window(self, n: int) -> bool:
        c = n - self.size + 1
        return c >= 0 and c % self.skip == 0


@curry_flip
def window_with_count_(
    source: Observable[_T],
    count: int,
    skip: int | None = None,
) -> Observable[Observable[_T]]:
    """Projects each element of an observable sequence into zero or more
    windows which are produced based on element count information.

    Examples:
        >>> source.pipe(window_with_count(10))
        >>> source.pipe(window_with_count(10, 1))
        >>> window_with_count(10)(source)

    Args:
        source: Source observable to window.
        count: Length of each window.
        skip: [Optional] Number of elements to skip between creation of
            consecutive windows. If not specified, defaults to the
            count.

    Returns:
        An observable sequence of windows.
    """

    if count <= 0:
        raise ArgumentOutOfRangeException()

    skip_ = skip if skip is not None else count

    if skip_ <= 0:
        raise ArgumentOutOfRangeException()

    def subscribe(
        observer: abc.ObserverBase[Observable[_T]],
        scheduler: abc.SchedulerBase | None = None,
    ):
        m = SingleAssignmentDisposable()
        refCountDisposable = RefCountDisposable(m)
        spec = _WindowSpec(count, skip_)
        n = [0]
        q: list[Subject[_T]] = []

        def create_window():
            s: Subject[_T] = Subject()
            q.append(s)
            observer.on_next(add_ref(s, refCountDisposable))

        create_window()

        def on_next(x: _T) -> None:
            for item in q:
                item.on_next(x)

            if spec.closes_window(n[0]):
                q.pop(0).on_completed()

            n[0] += 1
            if (n[0] % skip_) == 0:
                create_window()

        def on_error(exception: Exception) -> None:
            _drain(q, lambda window: window.on_error(exception))
            observer.on_error(exception)

        def on_completed() -> None:
            _drain(q, lambda window: window.on_completed())
            observer.on_completed()

        enqueue = _serialize_notifications(
            lambda notification: notification.accept(on_next, on_error, on_completed)
        )
        m.disposable = source.subscribe(
            lambda value: enqueue(OnNext(value)),
            lambda error: enqueue(OnError(error)),
            lambda: enqueue(OnCompleted()),
            scheduler=scheduler,
        )
        return refCountDisposable

    return Observable(subscribe)


__all__ = ["window_with_count_"]
