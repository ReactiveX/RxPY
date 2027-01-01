from collections.abc import Callable
from typing import TypeVar, cast

from reactivex import Observable, abc, compose
from reactivex import operators as ops
from reactivex.internal.exceptions import SequenceContainsNoElementsError
from reactivex.observer import AutoDetachObserver
from reactivex.typing import Predicate

_T = TypeVar("_T")


def _subscribe_first(
    source: Observable[_T],
    observer: abc.ObserverBase[_T],
    scheduler: abc.SchedulerBase | None,
    on_empty: Callable[[abc.ObserverBase[_T]], None],
) -> abc.DisposableBase:
    found = False
    callback_failed = False

    def on_next(x: _T) -> None:
        nonlocal found, callback_failed
        if found:
            return

        # The subscriber may synchronously notify the source again.
        found = True
        try:
            observer.on_next(x)
            observer.on_completed()
        except Exception:
            # Both subscribe layers can mistake a callback failure for a
            # setup error. Stop the downstream observer before unwinding.
            callback_failed = True
            if isinstance(observer, AutoDetachObserver):
                observer.dispose()
            raise

    def on_error(error: Exception) -> None:
        if callback_failed:
            raise error
        if not found:
            observer.on_error(error)

    def on_completed() -> None:
        if found:
            return
        on_empty(observer)

    return source.subscribe(on_next, on_error, on_completed, scheduler=scheduler)


def first_or_default_async_(
    has_default: bool = False, default_value: _T | None = None
) -> Callable[[Observable[_T]], Observable[_T]]:
    def on_empty(observer: abc.ObserverBase[_T]) -> None:
        if not has_default:
            observer.on_error(SequenceContainsNoElementsError())
        else:
            observer.on_next(cast(_T, default_value))
            observer.on_completed()

    def first_or_default_async(source: Observable[_T]) -> Observable[_T]:
        def subscribe(
            observer: abc.ObserverBase[_T],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            return _subscribe_first(source, observer, scheduler, on_empty)

        return Observable(subscribe)

    return first_or_default_async


def first_or_default_(
    predicate: Predicate[_T] | None = None, default_value: _T | None = None
) -> Callable[[Observable[_T]], Observable[_T]]:
    """Returns the first element of an observable sequence that
    satisfies the condition in the predicate, or a default value if no
    such element exists.

    Examples:
        >>> res = source.first_or_default()
        >>> res = source.first_or_default(lambda x: x > 3)
        >>> res = source.first_or_default(lambda x: x > 3, 0)
        >>> res = source.first_or_default(None, 0)

    Args:
        source -- Observable sequence.
        predicate -- [optional] A predicate function to evaluate for
            elements in the source sequence.
        default_value -- [Optional] The default value if no such element
            exists.  If not specified, defaults to None.

    Returns:
        A function that takes an observable source and reutrn an
        observable sequence containing the first element in the
        observable sequence that satisfies the condition in the
        predicate, or a default value if no such element exists.
    """

    if predicate:
        return compose(ops.filter(predicate), ops.first_or_default(None, default_value))
    return first_or_default_async_(has_default=True, default_value=default_value)


__all__ = ["first_or_default_", "first_or_default_async_"]
