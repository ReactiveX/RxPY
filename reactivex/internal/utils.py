import asyncio
import concurrent.futures
from collections.abc import Callable, Iterable
from functools import wraps
from typing import TYPE_CHECKING, Any, TypeVar

from typing_extensions import ParamSpec, TypeIs

from reactivex import abc
from reactivex.disposable import CompositeDisposable
from reactivex.disposable.refcountdisposable import RefCountDisposable
from reactivex.typing import AnyFuture

if TYPE_CHECKING:
    from reactivex import Observable

_T = TypeVar("_T")
_P = ParamSpec("_P")


def add_ref(xs: "Observable[_T]", r: RefCountDisposable) -> "Observable[_T]":
    from reactivex import Observable

    def subscribe(
        observer: abc.ObserverBase[Any], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        return CompositeDisposable(r.disposable, xs.subscribe(observer))

    return Observable(subscribe)


def is_future(value: Any) -> TypeIs[AnyFuture[Any]]:
    """Tests if the given value is a future.

    Both :class:`asyncio.Future` and :class:`concurrent.futures.Future`
    are considered futures, as are objects that follow the asyncio future
    protocol, e.g. :class:`asyncio.Task`.

    Args:
        value: The value to test.

    Returns:
        True if the value is a future, False otherwise.
    """
    return asyncio.isfuture(value) or isinstance(value, concurrent.futures.Future)


def infinite() -> Iterable[int]:
    n = 0
    while True:
        yield n
        n += 1


def alias(name: str, doc: str, fun: Callable[_P, _T]) -> Callable[_P, _T]:
    """Create a separately named and documented alias of a function."""

    @wraps(fun)
    def alias_(*args: _P.args, **kwargs: _P.kwargs) -> _T:
        return fun(*args, **kwargs)

    alias_.__name__ = alias_.__qualname__ = name
    alias_.__doc__ = doc
    return alias_


class NotSet:
    """Sentinel value.

    Compares and hashes by identity, so instances can be used in sets and as
    dictionary keys.
    """

    def __repr__(self) -> str:
        return "NotSet"


__all__ = ["NotSet", "add_ref", "alias", "infinite", "is_future"]
