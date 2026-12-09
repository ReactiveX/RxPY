from collections.abc import Callable
from typing import Any, Generic, TypeVar

import reactivex
from reactivex import Observable, abc
from reactivex.disposable import (
    CompositeDisposable,
    SerialDisposable,
    SingleAssignmentDisposable,
)

_T = TypeVar("_T")


class _TimeoutSubscription(Generic[_T]):
    """Per-subscription state racing the source against its timeouts."""

    def __init__(
        self,
        observer: abc.ObserverBase[_T],
        scheduler: abc.SchedulerBase | None,
        other: Observable[_T],
        timeout_duration_mapper: Callable[[Any], Observable[Any]] | None,
    ) -> None:
        self.observer = observer
        self.scheduler = scheduler
        self.other = other
        self.timeout_duration_mapper = timeout_duration_mapper
        self.subscription = SerialDisposable()
        self.timer = SerialDisposable()
        self.original = SingleAssignmentDisposable()
        self.subscription.disposable = self.original
        self.switched = False
        self.current_id = 0

    def _switch_to_other(self) -> None:
        self.subscription.disposable = self.other.subscribe(
            self.observer, scheduler=self.scheduler
        )

    def set_timer(self, timeout: Observable[Any]) -> None:
        my_id = self.current_id

        def timer_wins() -> bool:
            if not self.switched and self.current_id == my_id:
                self.switched = True
                return True
            return False

        d = SingleAssignmentDisposable()
        self.timer.disposable = d

        def on_next(x: Any) -> None:
            if timer_wins():
                self._switch_to_other()

            d.dispose()

        def on_error(e: Exception) -> None:
            if timer_wins():
                self.observer.on_error(e)

        def on_completed() -> None:
            if timer_wins():
                self._switch_to_other()

        d.disposable = timeout.subscribe(
            on_next, on_error, on_completed, scheduler=self.scheduler
        )

    def _observer_wins(self) -> bool:
        res = not self.switched
        if res:
            self.current_id += 1

        return res

    def _next_timeout(self, x: _T) -> Observable[Any]:
        if self.timeout_duration_mapper:
            return self.timeout_duration_mapper(x)
        return reactivex.never()

    def on_next(self, x: _T) -> None:
        if not self._observer_wins():
            return

        self.observer.on_next(x)
        try:
            timeout = self._next_timeout(x)
        except Exception as e:
            self.observer.on_error(e)
            return

        self.set_timer(timeout)

    def on_error(self, error: Exception) -> None:
        if self._observer_wins():
            self.observer.on_error(error)

    def on_completed(self) -> None:
        if self._observer_wins():
            self.observer.on_completed()


def timeout_with_mapper_(
    first_timeout: Observable[_T] | None = None,
    timeout_duration_mapper: Callable[[Any], Observable[Any]] | None = None,
    other: Observable[_T] | None = None,
) -> Callable[[Observable[_T]], Observable[_T]]:
    """Returns the source observable sequence, switching to the other
    observable sequence if a timeout is signaled.

        res = timeout_with_mapper(reactivex.timer(500))
        res = timeout_with_mapper(reactivex.timer(500), lambda x: reactivex.timer(200))
        res = timeout_with_mapper(
            reactivex.timer(500),
            lambda x: reactivex.timer(200)),
            reactivex.return_value(42)
        )

    Args:
        first_timeout -- [Optional] Observable sequence that represents the
            timeout for the first element. If not provided, this defaults to
            reactivex.never().
        timeout_duration_mapper -- [Optional] Selector to retrieve an
            observable sequence that represents the timeout between the
            current element and the next element.
        other -- [Optional] Sequence to return in case of a timeout. If not
            provided, this is set to reactivex.throw().

    Returns:
        The source sequence switching to the other sequence in case
    of a timeout.
    """

    first_timeout_ = first_timeout or reactivex.never()
    other_ = other or reactivex.throw(Exception("Timeout"))

    def timeout_with_mapper(source: Observable[_T]) -> Observable[_T]:
        def subscribe(
            observer: abc.ObserverBase[_T],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            state = _TimeoutSubscription(
                observer, scheduler, other_, timeout_duration_mapper
            )
            state.set_timer(first_timeout_)
            state.original.disposable = source.subscribe(
                state.on_next,
                state.on_error,
                state.on_completed,
                scheduler=scheduler,
            )
            return CompositeDisposable(state.subscription, state.timer)

        return Observable(subscribe)

    return timeout_with_mapper


__all__ = ["timeout_with_mapper_"]
