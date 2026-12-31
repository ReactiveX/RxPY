from collections import deque
from collections.abc import Callable, Iterable
from typing import Any, TypeVar

import reactivex
from reactivex import Observable, abc, typing
from reactivex.disposable import CompositeDisposable
from reactivex.internal import default_comparer

_T = TypeVar("_T")


class _SequenceSide:
    """Pending elements and completion state for one side of the comparison."""

    def __init__(
        self,
        observer: abc.ObserverBase[bool],
        compare: Callable[[Any, Any], bool],
    ) -> None:
        self.observer = observer
        self.compare = compare
        self.queue: deque[Any] = deque()
        self.done = False
        self.other: _SequenceSide

    def _emit(self, result: bool) -> None:
        self.observer.on_next(result)
        self.observer.on_completed()

    def on_next(self, x: Any) -> None:
        if self.other.queue:
            v = self.other.queue.popleft()
            try:
                equal = self.compare(x, v)
            except Exception as e:
                self.observer.on_error(e)
                return

            if not equal:
                self._emit(False)
        elif self.other.done:
            self._emit(False)
        else:
            self.queue.append(x)

    def on_completed(self) -> None:
        self.done = True
        if self.queue:
            return
        if self.other.queue:
            self._emit(False)
        elif self.other.done:
            self._emit(True)


def sequence_equal_(
    second: Observable[_T] | Iterable[_T],
    comparer: typing.Comparer[_T] | None = None,
) -> Callable[[Observable[_T]], Observable[bool]]:
    comparer_ = comparer or default_comparer
    second_ = (
        reactivex.from_iterable(second) if isinstance(second, Iterable) else second
    )

    def sequence_equal(source: Observable[_T]) -> Observable[bool]:
        """Determines whether two sequences are equal by comparing the
        elements pairwise using a specified equality comparer.

        Examples:
            >>> res = sequence_equal([1,2,3])
            >>> res = sequence_equal([{ "value": 42 }], lambda x, y: x.value == y.value)
            >>> res = sequence_equal(reactivex.return_value(42))
            >>> res = sequence_equal(
            ...     reactivex.return_value({ "value": 42 }),
            ...     lambda x, y: x.value == y.value
            ... )

        Args:
            source: Source observable to compare.

        Returns:
            An observable sequence that contains a single element which
        indicates whether both sequences are of equal length and their
        corresponding elements are equal according to the specified
        equality comparer.
        """
        first = source

        def subscribe(
            observer: abc.ObserverBase[bool],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            left = _SequenceSide(observer, comparer_)
            right = _SequenceSide(observer, lambda x, v: comparer_(v, x))
            left.other = right
            right.other = left

            subscription1 = first.subscribe(
                left.on_next, observer.on_error, left.on_completed, scheduler=scheduler
            )
            subscription2 = second_.subscribe(
                right.on_next,
                observer.on_error,
                right.on_completed,
                scheduler=scheduler,
            )
            return CompositeDisposable(subscription1, subscription2)

        return Observable(subscribe)

    return sequence_equal


__all__ = ["sequence_equal_"]
