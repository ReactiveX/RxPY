from collections.abc import Callable
from typing import TypeVar, cast

from reactivex import Observable, abc
from reactivex.internal import curry_flip
from reactivex.internal.basic import default_comparer, identity
from reactivex.typing import Comparer, Mapper

_T = TypeVar("_T")
_TKey = TypeVar("_TKey")


@curry_flip
def distinct_until_changed_(
    source: Observable[_T],
    key_mapper: Mapper[_T, _TKey] | None = None,
    comparer: Comparer[_TKey] | None = None,
) -> Observable[_T]:
    """Returns an observable sequence that contains only distinct
    contiguous elements according to the key_mapper and the
    comparer.

    Examples:
        >>> res = source.pipe(distinct_until_changed())
        >>> res = distinct_until_changed()(source)
        >>> res = source.pipe(distinct_until_changed(lambda x: x.id))
        >>> res = source.pipe(
        ...     distinct_until_changed(lambda x: x.id, lambda x, y: x == y)
        ... )

    Args:
        source: The source observable sequence.
        key_mapper: [Optional] A function to compute the comparison
            key for each element. If not provided, it projects the
            value.
        comparer: [Optional] Equality comparer for computed key
            values. If not provided, defaults to an equality
            comparer function.

    Returns:
        An observable sequence only containing the distinct
        contiguous elements, based on a computed key value, from
        the source sequence.
    """
    key_mapper_ = key_mapper or cast(Callable[[_T], _TKey], identity)
    comparer_ = comparer or default_comparer

    def subscribe(
        observer: abc.ObserverBase[_T],
        scheduler: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        has_current_key = False
        current_key: _TKey = cast(_TKey, None)

        def is_equal_to_current(key: _TKey) -> bool:
            return has_current_key and comparer_(current_key, key)

        def on_next(value: _T) -> None:
            nonlocal has_current_key, current_key
            try:
                key = key_mapper_(value)
            except Exception as exception:  # pylint: disable=broad-except
                observer.on_error(exception)
                return

            try:
                comparer_equals = is_equal_to_current(key)
            except Exception as exception:  # pylint: disable=broad-except
                observer.on_error(exception)
                return

            if not comparer_equals:
                has_current_key = True
                current_key = key
                observer.on_next(value)

        return source.subscribe(
            on_next, observer.on_error, observer.on_completed, scheduler=scheduler
        )

    return Observable(subscribe)


__all__ = ["distinct_until_changed_"]
