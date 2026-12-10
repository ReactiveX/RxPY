from collections.abc import Callable
from threading import RLock
from typing import Any

from reactivex import Observable, abc, from_future
from reactivex.disposable import CompositeDisposable, SingleAssignmentDisposable
from reactivex.internal import is_future


def zip_latest_(*sources: Observable[Any]) -> Observable[tuple[Any, ...]]:
    """Pair the latest pending value from every source in each round.

    A faster source replaces its pending value instead of building a queue.
    A completed source may contribute its final pending value to one last tuple.
    """
    if not sources:
        raise ValueError("zip_latest() requires at least one source.")

    def subscribe(
        observer: abc.ObserverBase[tuple[Any, ...]],
        scheduler: abc.SchedulerBase | None = None,
    ) -> CompositeDisposable:
        return _ZipLatestSubscription(sources, observer).subscribe(scheduler)

    return Observable(subscribe)


class _ZipLatestSubscription:
    """State and callbacks for one subscription to a zip-latest sequence."""

    def __init__(
        self,
        sources: tuple[Observable[Any], ...],
        observer: abc.ObserverBase[tuple[Any, ...]],
    ) -> None:
        self.sources = sources
        self.observer = observer
        self.lock = RLock()
        self.values: list[Any] = [None] * len(sources)
        self.completed = [False] * len(sources)
        self.pending = 0
        self.full_mask = (1 << len(sources)) - 1
        self.stopped = False
        self.subscriptions = [SingleAssignmentDisposable() for _ in sources]
        self.group = CompositeDisposable(self.subscriptions)

    def subscribe(self, scheduler: abc.SchedulerBase | None) -> CompositeDisposable:
        for index, source in enumerate(self.sources):
            if self.stopped:
                break
            if is_future(source):
                source = from_future(source)
            self.subscriptions[index].disposable = source.subscribe(
                self._create_on_next(index),
                self._on_error,
                self._create_on_completed(index),
                scheduler=scheduler,
            )
        return self.group

    def _complete(self) -> None:
        self.stopped = True
        self.group.dispose()
        self.observer.on_completed()

    def _on_error(self, error: Exception) -> None:
        with self.lock:
            if self.stopped:
                return
            self.stopped = True
            self.group.dispose()
            self.observer.on_error(error)

    def _create_on_next(self, index: int) -> Callable[[Any], None]:
        def on_next(value: Any) -> None:
            with self.lock:
                if self.stopped:
                    return
                self.values[index] = value
                self.pending |= 1 << index
                if self.pending != self.full_mask:
                    return
                self.pending = 0
                self.observer.on_next(tuple(self.values))
                if not self.stopped and any(self.completed):
                    self._complete()

        return on_next

    def _create_on_completed(self, index: int) -> Callable[[], None]:
        def on_completed() -> None:
            with self.lock:
                if self.stopped:
                    return
                self.completed[index] = True
                if not self.pending & (1 << index):
                    self._complete()

        return on_completed


__all__ = ["zip_latest_"]
