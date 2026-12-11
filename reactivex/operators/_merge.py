from collections import deque
from typing import Generic, TypeVar, Union

import reactivex
from reactivex import Observable, abc, from_future, typing
from reactivex.disposable import CompositeDisposable, SingleAssignmentDisposable
from reactivex.internal import curry_flip, is_future, synchronized

_T = TypeVar("_T")


class _BoundedMerge(Generic[_T]):
    """State for a merge limited to ``max_concurrent`` inner subscriptions."""

    def __init__(
        self,
        source: Observable[Observable[_T]],
        observer: abc.ObserverBase[_T],
        max_concurrent: int,
        scheduler: abc.SchedulerBase | None,
    ) -> None:
        self.source = source
        self.observer = observer
        self.max_concurrent = max_concurrent
        self.scheduler = scheduler
        self.active_count = 0
        self.group = CompositeDisposable()
        self.is_stopped = False
        self.queue: list[Observable[_T]] = []
        self.pending_subscriptions: deque[Observable[_T]] = deque()
        self.is_subscribing = False

    def subscribe(self, xs: Observable[_T]) -> None:
        self.pending_subscriptions.append(xs)
        if self.is_subscribing:
            return

        self.is_subscribing = True
        try:
            while self.pending_subscriptions and not self.group.is_disposed:
                self.subscribe_inner(self.pending_subscriptions.popleft())
        finally:
            self.is_subscribing = False

    def subscribe_inner(self, xs: Observable[_T]) -> None:
        subscription = SingleAssignmentDisposable()
        self.group.add(subscription)

        @synchronized(self.source.lock)
        def on_completed() -> None:
            self.group.remove(subscription)
            if self.queue:
                self.subscribe(self.queue.pop(0))
            else:
                self.active_count -= 1
                if self.is_stopped and self.active_count == 0:
                    self.observer.on_completed()

        on_next = synchronized(self.source.lock)(self.observer.on_next)
        on_error = synchronized(self.source.lock)(self.observer.on_error)
        subscription.disposable = xs.subscribe(
            on_next, on_error, on_completed, scheduler=self.scheduler
        )

    def on_next(self, inner_source: Observable[_T]) -> None:
        if self.active_count < self.max_concurrent:
            self.active_count += 1
            self.subscribe_inner(inner_source)
        else:
            self.queue.append(inner_source)

    def on_completed(self) -> None:
        self.is_stopped = True
        if self.active_count == 0:
            self.observer.on_completed()


@curry_flip
def merge_(
    source: Observable[Observable[_T]],
    *sources: Observable[_T],
    max_concurrent: int | None = None,
) -> Observable[_T]:
    """Merges an observable sequence of observable sequences into
    an observable sequence, limiting the number of concurrent
    subscriptions to inner sequences. Or merges two observable
    sequences into a single observable sequence.

    Examples:
        >>> res = source.pipe(merge(max_concurrent=2))
        >>> res = merge()(source)

    Args:
        source: Source observable.
        *sources: Additional observables to merge.
        max_concurrent: Maximum number of concurrent subscriptions.

    Returns:
        The observable sequence that merges the elements of the
        inner sequences.
    """

    if max_concurrent is None:
        sources_ = tuple([source]) + sources
        return reactivex.merge(*sources_)

    def subscribe(
        observer: abc.ObserverBase[_T],
        scheduler: abc.SchedulerBase | None = None,
    ) -> CompositeDisposable:
        merge = _BoundedMerge(source, observer, max_concurrent, scheduler)
        merge.group.add(
            source.subscribe(
                merge.on_next,
                observer.on_error,
                merge.on_completed,
                scheduler=scheduler,
            )
        )
        return merge.group

    return Observable(subscribe)


@curry_flip
def merge_all_(
    source: Observable[Union[Observable[_T], "typing.AnyFuture[_T]"]],
) -> Observable[_T]:
    """Merges an observable sequence of observable sequences into an
    observable sequence.

    Examples:
        >>> res = source.pipe(merge_all())
        >>> res = merge_all()(source)

    Args:
        source: Source observable to merge.

    Returns:
        The observable sequence that merges the elements of the inner
        sequences.
    """

    def subscribe(
        observer: abc.ObserverBase[_T],
        scheduler: abc.SchedulerBase | None = None,
    ) -> CompositeDisposable:
        group = CompositeDisposable()
        is_stopped = [False]
        m = SingleAssignmentDisposable()
        group.add(m)

        def on_next(
            inner_source: Union[Observable[_T], "typing.AnyFuture[_T]"],
        ) -> None:
            inner_subscription = SingleAssignmentDisposable()
            group.add(inner_subscription)

            inner_source = (
                from_future(inner_source) if is_future(inner_source) else inner_source
            )

            @synchronized(source.lock)
            def on_completed() -> None:
                group.remove(inner_subscription)
                if is_stopped[0] and len(group) == 1:
                    observer.on_completed()

            on_next: typing.OnNext[_T] = synchronized(source.lock)(observer.on_next)
            on_error = synchronized(source.lock)(observer.on_error)
            inner_subscription.disposable = inner_source.subscribe(
                on_next, on_error, on_completed, scheduler=scheduler
            )

        def on_completed() -> None:
            is_stopped[0] = True
            if len(group) == 1:
                observer.on_completed()

        m.disposable = source.subscribe(
            on_next, observer.on_error, on_completed, scheduler=scheduler
        )
        return group

    return Observable(subscribe)


__all__ = ["merge_", "merge_all_"]
