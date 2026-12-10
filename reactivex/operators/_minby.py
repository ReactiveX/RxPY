from collections.abc import Callable
from typing import Generic, TypeVar, cast

from reactivex import Observable, abc, typing
from reactivex.internal.basic import default_sub_comparer

_T = TypeVar("_T")
_TKey = TypeVar("_TKey")


class _Extrema(Generic[_T, _TKey]):
    """Tracks the elements sharing the extreme key seen so far."""

    def __init__(
        self,
        observer: abc.ObserverBase[list[_T]],
        key_mapper: typing.Mapper[_T, _TKey],
        comparer: typing.SubComparer[_TKey],
    ) -> None:
        self.observer = observer
        self.key_mapper = key_mapper
        self.comparer = comparer
        self.has_value = False
        self.last_key: _TKey = cast(_TKey, None)
        self.items: list[_T] = []

    def compare(self, key: _TKey) -> int:
        if not self.has_value:
            self.has_value = True
            self.last_key = key
            return 0
        return self.comparer(key, self.last_key)

    def on_next(self, x: _T) -> None:
        try:
            key = self.key_mapper(x)
        except Exception as ex:
            self.observer.on_error(ex)
            return

        try:
            comparison = self.compare(key)
        except Exception as ex1:
            self.observer.on_error(ex1)
            return

        if comparison > 0:
            self.last_key = key
            self.items[:] = []

        if comparison >= 0:
            self.items.append(x)

    def on_completed(self) -> None:
        self.observer.on_next(self.items)
        self.observer.on_completed()


def extrema_by(
    source: Observable[_T],
    key_mapper: typing.Mapper[_T, _TKey],
    comparer: typing.SubComparer[_TKey],
) -> Observable[list[_T]]:
    def subscribe(
        observer: abc.ObserverBase[list[_T]],
        scheduler: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        extrema = _Extrema(observer, key_mapper, comparer)
        return source.subscribe(
            extrema.on_next,
            observer.on_error,
            extrema.on_completed,
            scheduler=scheduler,
        )

    return Observable(subscribe)


def min_by_(
    key_mapper: typing.Mapper[_T, _TKey],
    comparer: typing.SubComparer[_TKey] | None = None,
) -> Callable[[Observable[_T]], Observable[list[_T]]]:
    """The `min_by` operator.

    Returns the elements in an observable sequence with the minimum key
    value according to the specified comparer.

    Examples:
        >>> res = min_by(lambda x: x.value)
        >>> res = min_by(lambda x: x.value, lambda x, y: x - y)

    Args:
        key_mapper: Key mapper function.
        comparer: [Optional] Comparer used to compare key values.

    Returns:
        An observable sequence containing a list of zero or more
        elements that have a minimum key value.
    """

    cmp = comparer or default_sub_comparer

    def min_by(source: Observable[_T]) -> Observable[list[_T]]:
        return extrema_by(source, key_mapper, lambda x, y: -cmp(x, y))

    return min_by


__all__ = ["min_by_"]
