from collections.abc import Generator, Iterable, Iterator
from typing import Any, TypeVar

from reactivex import Observable, abc
from reactivex.disposable import CompositeDisposable, Disposable
from reactivex.scheduler import CurrentThreadScheduler

_T = TypeVar("_T")


def _close_created_generator(iterable: Iterable[_T], iterator: Iterator[_T]) -> None:
    """Close the iterator if it is a generator created by the iterable.

    A generator passed in is its own iterator, and belongs to the caller.
    """
    if iterator is not iterable and isinstance(iterator, Generator):
        iterator.close()


def from_iterable_(
    iterable: Iterable[_T], scheduler: abc.SchedulerBase | None = None
) -> Observable[_T]:
    """Converts an iterable to an observable sequence.

    Each subscription iterates over the iterable anew. If its ``__iter__``
    is a generator function, the generator is closed when the subscription
    ends, also when it is disposed early, so that its cleanup code runs.

    A generator object passed in directly is not closed, since it belongs to
    the caller. It is its own iterator, so a new subscription continues where
    the previous one stopped.

    Example:
        >>> from_iterable([1,2,3])

    Args:
        iterable: A Python iterable
        scheduler: An optional scheduler to schedule the values on.

    Returns:
        The observable sequence whose elements are pulled from the
        given iterable sequence.
    """

    def subscribe(
        observer: abc.ObserverBase[_T], scheduler_: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        _scheduler = scheduler or scheduler_ or CurrentThreadScheduler.singleton()
        iterator = iter(iterable)
        disposed = False

        def action(_: abc.SchedulerBase, __: Any = None) -> None:
            nonlocal disposed

            try:
                while not disposed:
                    try:
                        value = next(iterator)
                    except StopIteration:
                        observer.on_completed()
                        break
                    except Exception as error:
                        observer.on_error(error)
                        break

                    observer.on_next(value)
            finally:
                # Closed here, not in dispose(): a generator cannot be closed
                # while it runs, and dispose() may come from another thread.
                _close_created_generator(iterable, iterator)

        def dispose() -> None:
            nonlocal disposed
            disposed = True

        disp = Disposable(dispose)
        return CompositeDisposable(_scheduler.schedule(action), disp)

    return Observable(subscribe)


__all__ = ["from_iterable_"]
