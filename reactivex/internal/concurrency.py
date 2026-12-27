from collections import deque
from collections.abc import Callable
from threading import Lock, RLock, Thread
from typing import Any, TypeVar

from typing_extensions import ParamSpec

from reactivex.typing import Action, StartableTarget

_T = TypeVar("_T")
_P = ParamSpec("_P")


def default_thread_factory(target: StartableTarget) -> Thread:
    return Thread(target=target, daemon=True)


def synchronized(lock: RLock) -> Callable[[Callable[_P, _T]], Callable[_P, _T]]:
    """A decorator for synchronizing access to a given function."""

    def wrapper(fn: Callable[_P, _T]) -> Callable[_P, _T]:
        def inner(*args: _P.args, **kw: _P.kwargs) -> Any:
            with lock:
                return fn(*args, **kw)

        return inner

    return wrapper


def _deliver_pending(first: Action, take_next: Callable[[], Action | None]) -> None:
    """Finish delivering pending notifications before re-raising the first error."""
    first_error: BaseException | None = None
    current: Action | None = first
    while current is not None:
        try:
            current()
        except BaseException as error:
            if first_error is None:
                first_error = error
        current = take_next()

    if first_error is not None:
        raise first_error


def serialize_callbacks() -> Callable[[Action], None]:
    """Run callbacks in arrival order, without holding the lock during delivery."""
    pending: deque[Action] = deque()
    lock = Lock()
    draining = False

    def take_next() -> Action | None:
        nonlocal draining
        with lock:
            if pending:
                return pending.popleft()

            # Leave the drain under the same lock as the empty check. Otherwise
            # a concurrent callback can be queued without anyone to run it.
            draining = False
            return None

    def enqueue(callback: Action) -> None:
        nonlocal draining
        with lock:
            if draining:
                pending.append(callback)
                return
            draining = True

        _deliver_pending(callback, take_next)

    return enqueue
