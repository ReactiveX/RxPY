from collections import OrderedDict
from collections.abc import Callable
from typing import Any, Generic, NamedTuple, TypeVar

from reactivex import Observable, abc
from reactivex.disposable import CompositeDisposable, SingleAssignmentDisposable
from reactivex.internal import noop
from reactivex.operators import take

_T1 = TypeVar("_T1")
_T2 = TypeVar("_T2")
_TOwn = TypeVar("_TOwn")
_TOther = TypeVar("_TOther")


class _JoinContext(NamedTuple):
    """Collaborators shared by both sides of a join."""

    observer: abc.ObserverBase[Any]
    group: CompositeDisposable
    scheduler: abc.SchedulerBase | None


class _JoinSide(Generic[_TOwn, _TOther]):
    """State and behavior for one side of a join."""

    def __init__(
        self,
        context: _JoinContext,
        duration_mapper: Callable[[Any], Observable[Any]],
        pair: Callable[[_TOwn, _TOther], Any],
    ) -> None:
        self.observer = context.observer
        self.group = context.group
        self.scheduler = context.scheduler
        self.duration_mapper = duration_mapper
        self.pair = pair
        self.done = False
        self.values: OrderedDict[int, _TOwn] = OrderedDict()
        self.next_id = 0
        self.other: _JoinSide[_TOther, _TOwn]

    def _expire(self, current_id: int, md: SingleAssignmentDisposable) -> None:
        if current_id in self.values:
            del self.values[current_id]
        if not len(self.values) and self.done:
            self.observer.on_completed()

        self.group.remove(md)

    def on_next(self, value: _TOwn) -> None:
        current_id = self.next_id
        self.next_id += 1
        md = SingleAssignmentDisposable()

        self.values[current_id] = value
        self.group.add(md)

        try:
            duration = self.duration_mapper(value)
        except Exception as exception:
            self.observer.on_error(exception)
            return

        md.disposable = duration.pipe(take(1)).subscribe(
            noop,
            self.observer.on_error,
            lambda: self._expire(current_id, md),
            scheduler=self.scheduler,
        )

        for val in list(self.other.values.values()):
            self.observer.on_next(self.pair(value, val))

    def on_completed(self) -> None:
        self.done = True
        if self.other.done or not len(self.values):
            self.observer.on_completed()


def join_(
    right: Observable[_T2],
    left_duration_mapper: Callable[[Any], Observable[Any]],
    right_duration_mapper: Callable[[Any], Observable[Any]],
) -> Callable[[Observable[_T1]], Observable[tuple[_T1, _T2]]]:
    def join(source: Observable[_T1]) -> Observable[tuple[_T1, _T2]]:
        """Correlates the elements of two sequences based on
        overlapping durations.

        Args:
            source: Source observable.

        Return:
            An observable sequence that contains elements
            combined into a tuple from source elements that have an overlapping
            duration.
        """

        left = source

        def subscribe(
            observer: abc.ObserverBase[tuple[_T1, _T2]],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            group = CompositeDisposable()
            context = _JoinContext(observer, group, scheduler)
            left_side: _JoinSide[_T1, _T2] = _JoinSide(
                context, left_duration_mapper, lambda v, o: (v, o)
            )
            right_side: _JoinSide[_T2, _T1] = _JoinSide(
                context, right_duration_mapper, lambda v, o: (o, v)
            )
            left_side.other = right_side
            right_side.other = left_side

            group.add(
                left.subscribe(
                    left_side.on_next,
                    observer.on_error,
                    left_side.on_completed,
                    scheduler=scheduler,
                )
            )
            group.add(
                right.subscribe(
                    right_side.on_next,
                    observer.on_error,
                    right_side.on_completed,
                    scheduler=scheduler,
                )
            )
            return group

        return Observable(subscribe)

    return join


__all__ = ["join_"]
