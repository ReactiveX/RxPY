from collections import deque
from threading import Lock
from typing import Any, TypeVar

import reactivex
from reactivex import Observable, abc, typing
from reactivex.disposable import CompositeDisposable
from reactivex.internal import curry_flip

_T = TypeVar("_T")


def sample_observable(
    source: Observable[_T], sampler: Observable[Any]
) -> Observable[_T]:
    def subscribe(
        observer: abc.ObserverBase[_T], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        gate = Lock()
        source_done = False
        sampler_done = False
        # Detach a whole sample before calling downstream. A concurrent
        # or reentrant source update then belongs to the next tick.
        pending = deque[_T](maxlen=1)

        def sample_subscribe(_: Any = None, *, final: bool = False) -> None:
            nonlocal sampler_done
            try:
                value = pending.pop()
            except IndexError:
                pass
            else:
                observer.on_next(value)

            # Deliver the last sample before the source can complete the result.
            with gate:
                if final:
                    sampler_done = True
                # A callback can push a new value and complete the source.
                # Only a final tick has no further opportunity to sample it.
                complete = source_done and (final or not pending)
            if complete:
                observer.on_completed()

        def on_completed() -> None:
            nonlocal source_done
            with gate:
                source_done = True
                complete = sampler_done
            if complete:
                observer.on_completed()

        return CompositeDisposable(
            source.subscribe(
                pending.append, observer.on_error, on_completed, scheduler=scheduler
            ),
            sampler.subscribe(
                sample_subscribe,
                observer.on_error,
                lambda: sample_subscribe(final=True),
                scheduler=scheduler,
            ),
        )

    return Observable(subscribe)


@curry_flip
def sample_(
    source: Observable[_T],
    sampler: typing.RelativeTime | Observable[Any],
    scheduler: abc.SchedulerBase | None = None,
) -> Observable[_T]:
    """Samples the observable sequence at each interval.

    Examples:
        >>> res = source.pipe(sample(1.0))
        >>> res = sample(1.0)(source)
        >>> res = source.pipe(sample(other_observable))

    Args:
        source: Source sequence to sample.
        sampler: Interval or observable to sample at.
        scheduler: Scheduler to use.

    Returns:
        Sampled observable sequence.
    """

    if isinstance(sampler, abc.ObservableBase):
        return sample_observable(source, sampler)
    return sample_observable(source, reactivex.interval(sampler, scheduler=scheduler))


__all__ = ["sample_"]
