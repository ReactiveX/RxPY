from typing import Any, Generic, TypeVar

from reactivex import Observable, abc, typing
from reactivex.disposable import (
    CompositeDisposable,
    SerialDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal import curry_flip
from reactivex.scheduler import ImmediateScheduler

_T = TypeVar("_T")


class _Expansion(Generic[_T]):
    """State and scheduling for one subscription to ``expand``."""

    def __init__(
        self,
        observer: abc.ObserverBase[_T],
        mapper: typing.Mapper[_T, Observable[_T]],
        scheduler: abc.SchedulerBase,
    ) -> None:
        self.observer = observer
        self.mapper = mapper
        self.scheduler = scheduler
        self.queue: list[Observable[_T]] = []
        self.serial = SerialDisposable()
        self.disposables = CompositeDisposable(self.serial)
        self.active_count = 0
        self.is_acquired = False

    def start(self, source: Observable[_T]) -> None:
        self.queue.append(source)
        self.active_count += 1
        self.ensure_active()

    def ensure_active(self) -> None:
        is_owner = False
        if self.queue:
            is_owner = not self.is_acquired
            self.is_acquired = True

        if is_owner:
            self.serial.disposable = self.scheduler.schedule(self.action)

    def action(self, scheduler: abc.SchedulerBase, state: Any = None) -> None:
        if not self.queue:
            self.is_acquired = False
            return

        work = self.queue.pop(0)
        sad = SingleAssignmentDisposable()
        self.disposables.add(sad)

        def on_complete() -> None:
            self.disposables.remove(sad)
            self.active_count -= 1
            if self.active_count == 0:
                self.observer.on_completed()

        sad.disposable = work.subscribe(
            self.on_next, self.observer.on_error, on_complete, scheduler=scheduler
        )
        self.serial.disposable = scheduler.schedule(self.action)

    def on_next(self, value: _T) -> None:
        self.observer.on_next(value)
        result = None
        try:
            result = self.mapper(value)
        except Exception as ex:
            self.observer.on_error(ex)
            return

        self.queue.append(result)
        self.active_count += 1
        self.ensure_active()


@curry_flip
def expand_(
    source: Observable[_T],
    mapper: typing.Mapper[_T, Observable[_T]],
) -> Observable[_T]:
    """Expands an observable sequence by recursively invoking
    mapper.

    Examples:
        >>> source.pipe(expand(lambda x: of(x * 2)))
        >>> expand(lambda x: of(x * 2))(source)

    Args:
        source: Source observable to expand.
        mapper: Function to recursively map elements.

    Returns:
        An observable sequence containing all the elements produced
        by the recursive expansion.
    """

    def subscribe(
        observer: abc.ObserverBase[_T],
        scheduler: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        scheduler = scheduler or ImmediateScheduler.singleton()
        expansion = _Expansion(observer, mapper, scheduler)
        expansion.start(source)
        return expansion.disposables

    return Observable(subscribe)


__all__ = ["expand_"]
