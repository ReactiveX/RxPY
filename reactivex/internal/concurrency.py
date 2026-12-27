import logging
from collections import deque
from collections.abc import Callable
from threading import Lock, RLock, Thread
from typing import Any, TypeVar

from typing_extensions import ParamSpec

from reactivex.typing import Action, StartableTarget

log = logging.getLogger("Rx")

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


def _log_suppressed(error: Exception) -> None:
    log.error("Suppressed an error raised by a queued callback", exc_info=error)


def _deliver_pending(take_next: Callable[[], Action | None]) -> None:
    """Finish delivering pending callbacks before re-raising the first error.

    Later errors are logged. Exceptions that are not an `Exception`, such as
    `KeyboardInterrupt`, stop the delivery immediately.
    """
    first_error: Exception | None = None
    try:
        while (current := take_next()) is not None:
            try:
                current()
            except Exception as error:
                if first_error is None:
                    first_error = error
                else:
                    _log_suppressed(error)
    except BaseException:
        if first_error is not None:
            _log_suppressed(first_error)
        raise

    if first_error is not None:
        raise first_error


def serialize_callbacks() -> Callable[[Action], None]:
    """Run callbacks in arrival order, without holding the lock during delivery.

    If an interrupt stops the delivery, the callbacks still in the queue are run
    before the next one that arrives.
    """
    pending: deque[Action] = deque()
    lock = Lock()
    # Identifies the call that is draining the queue, so that an interrupted
    # call never releases a drain that another thread has since taken over.
    drainer: object | None = None

    def take_next() -> Action | None:
        nonlocal drainer
        with lock:
            if pending:
                return pending.popleft()

            # Leave the drain under the same lock as the empty check. Otherwise
            # a concurrent callback can be queued without anyone to run it.
            drainer = None
            return None

    def enqueue(callback: Action) -> None:
        nonlocal drainer
        token = object()
        try:
            with lock:
                pending.append(callback)
                if drainer is not None:
                    return
                drainer = token

            _deliver_pending(take_next)
        except BaseException:
            with lock:
                if drainer is token:
                    drainer = None
            raise

    return enqueue
