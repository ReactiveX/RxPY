import logging
from collections import OrderedDict
from collections.abc import Callable
from typing import Any, Generic, NamedTuple, TypeVar

from reactivex import Observable, abc
from reactivex import operators as ops
from reactivex.disposable import (
    CompositeDisposable,
    RefCountDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal import add_ref
from reactivex.subject import Subject

_TLeft = TypeVar("_TLeft")
_TRight = TypeVar("_TRight")

log = logging.getLogger("Rx")


class _Durations(NamedTuple, Generic[_TLeft, _TRight]):
    """Duration mappers for the left and right sequences."""

    left: Callable[[_TLeft], Observable[Any]]
    right: Callable[[_TRight], Observable[Any]]


class _GroupJoin(Generic[_TLeft, _TRight]):
    """Per-subscription state and handlers for a group join."""

    def __init__(
        self,
        left: Observable[_TLeft],
        observer: abc.ObserverBase[tuple[_TLeft, Observable[_TRight]]],
        scheduler: abc.SchedulerBase | None,
        durations: _Durations[_TLeft, _TRight],
    ) -> None:
        self.lock = left.lock
        self.observer = observer
        self.scheduler = scheduler
        self.durations = durations
        self.group = CompositeDisposable()
        self.rcd = RefCountDisposable(self.group)
        self.left_map: OrderedDict[int, Subject[_TRight]] = OrderedDict()
        self.right_map: OrderedDict[int, _TRight] = OrderedDict()
        self.left_id = 0
        self.right_id = 0

    def fail(self, error: Exception) -> None:
        for left_value in list(self.left_map.values()):
            left_value.on_error(error)

        self.observer.on_error(error)

    def _fail_locked(self, error: Exception) -> None:
        with self.lock:
            self.fail(error)

    def on_next_left(self, value: _TLeft) -> None:
        subject: Subject[_TRight] = Subject()

        with self.lock:
            _id = self.left_id
            self.left_id += 1
            self.left_map[_id] = subject

        try:
            result = (value, add_ref(subject, self.rcd))
        except Exception as e:
            log.error("*** Exception: %s", e)
            self.fail(e)
            return

        self.observer.on_next(result)

        for right_value in list(self.right_map.values()):
            subject.on_next(right_value)

        md = SingleAssignmentDisposable()
        self.group.add(md)

        def expire() -> None:
            if _id in self.left_map:
                del self.left_map[_id]
                subject.on_completed()

            self.group.remove(md)

        try:
            duration = self.durations.left(value)
        except Exception as e:
            self.fail(e)
            return

        md.disposable = duration.pipe(ops.take(1)).subscribe(
            _nothing, self.fail, expire, scheduler=self.scheduler
        )

    def on_next_right(self, value: _TRight) -> None:
        with self.lock:
            _id = self.right_id
            self.right_id += 1
            self.right_map[_id] = value

        md = SingleAssignmentDisposable()
        self.group.add(md)

        def expire() -> None:
            del self.right_map[_id]
            self.group.remove(md)

        try:
            duration = self.durations.right(value)
        except Exception as e:
            self.fail(e)
            return

        md.disposable = duration.pipe(ops.take(1)).subscribe(
            _nothing, self._fail_locked, expire, scheduler=self.scheduler
        )

        with self.lock:
            for left_value in list(self.left_map.values()):
                left_value.on_next(value)


def _nothing(_: Any) -> None:
    return None


def group_join_(
    right: Observable[_TRight],
    left_duration_mapper: Callable[[_TLeft], Observable[Any]],
    right_duration_mapper: Callable[[_TRight], Observable[Any]],
) -> Callable[[Observable[_TLeft]], Observable[tuple[_TLeft, Observable[_TRight]]]]:
    """Correlates the elements of two sequences based on overlapping
    durations, and groups the results.

    Args:
        right: The right observable sequence to join elements for.
        left_duration_mapper: A function to select the duration (expressed
            as an observable sequence) of each element of the left observable
            sequence, used to determine overlap.
        right_duration_mapper: A function to select the duration (expressed
            as an observable sequence) of each element of the right observable
            sequence, used to determine overlap.

    Returns:
        An observable sequence that contains elements combined into a tuple
    from source elements that have an overlapping duration.
    """

    def group_join(
        left: Observable[_TLeft],
    ) -> Observable[tuple[_TLeft, Observable[_TRight]]]:
        def subscribe(
            observer: abc.ObserverBase[tuple[_TLeft, Observable[_TRight]]],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            state: _GroupJoin[_TLeft, _TRight] = _GroupJoin(
                left,
                observer,
                scheduler,
                _Durations[_TLeft, _TRight](
                    left_duration_mapper, right_duration_mapper
                ),
            )
            state.group.add(
                left.subscribe(
                    state.on_next_left,
                    state.fail,
                    observer.on_completed,
                    scheduler=scheduler,
                )
            )
            state.group.add(
                right.subscribe(state.on_next_right, state.fail, scheduler=scheduler)
            )
            return state.rcd

        return Observable(subscribe)

    return group_join


__all__ = ["group_join_"]
