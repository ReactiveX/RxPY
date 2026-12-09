from threading import RLock
from typing import Any

from reactivex import Observable, abc, from_future
from reactivex.disposable import CompositeDisposable, SingleAssignmentDisposable
from reactivex.internal import is_future


def zip_(*args: Observable[Any]) -> Observable[tuple[Any, ...]]:
    """Merges the specified observable sequences into one observable
    sequence by creating a tuple whenever all of the
    observable sequences have produced an element at a corresponding
    index.

    Example:
        >>> res = zip(obs1, obs2)

    Args:
        args: Observable sources to zip.

    Returns:
        An observable sequence containing the result of combining
        elements of the sources as tuple.
    """

    sources = list(args)

    def subscribe(
        observer: abc.ObserverBase[Any], scheduler: abc.SchedulerBase | None = None
    ) -> CompositeDisposable:
        return _ZipSubscription(sources, observer).subscribe(scheduler)

    return Observable(subscribe)


class _ZipSubscription:
    """State and callbacks for one subscription to a zipped sequence."""

    def __init__(
        self, sources: list[Observable[Any]], observer: abc.ObserverBase[Any]
    ) -> None:
        count = len(sources)
        self.sources = sources
        self.observer = observer
        self.queues: list[list[Any]] = [[] for _ in range(count)]
        self.lock = RLock()
        self.is_completed = [False] * count
        self.subscriptions: list[abc.DisposableBase | None] = [None] * count

    def subscribe(self, scheduler: abc.SchedulerBase | None) -> CompositeDisposable:
        for idx in range(len(self.sources)):
            self._subscribe_source(idx, scheduler)
        return CompositeDisposable(self.subscriptions)

    def _next(self) -> None:
        with self.lock:
            if not all(len(q) for q in self.queues):
                return
            try:
                res = tuple(x.pop(0) for x in self.queues)
            except Exception as ex:  # pylint: disable=broad-except
                self.observer.on_error(ex)
                return

            self.observer.on_next(res)

            # after sending the zipped values, complete the observer if at least one
            # upstream observable is completed and its queue has length zero
            if any(
                done
                for queue, done in zip(self.queues, self.is_completed)
                if len(queue) == 0
            ):
                self.observer.on_completed()

    def _completed(self, i: int) -> None:
        self.is_completed[i] = True
        if len(self.queues[i]) == 0:
            self.observer.on_completed()

    def _subscribe_source(self, i: int, scheduler: abc.SchedulerBase | None) -> None:
        source: Observable[Any] = self.sources[i]
        if is_future(source):
            source = from_future(source)

        sad = SingleAssignmentDisposable()

        def on_next(x: Any) -> None:
            self.queues[i].append(x)
            self._next()

        sad.disposable = source.subscribe(
            on_next,
            self.observer.on_error,
            lambda: self._completed(i),
            scheduler=scheduler,
        )
        self.subscriptions[i] = sad


__all__ = ["zip_"]
