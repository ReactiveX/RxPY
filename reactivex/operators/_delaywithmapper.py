from collections.abc import Callable
from typing import Any, TypeVar

from reactivex import Observable, abc, typing
from reactivex import operators as ops
from reactivex.disposable import (
    CompositeDisposable,
    SerialDisposable,
    SingleAssignmentDisposable,
)

_T = TypeVar("_T")


def _delayed_on_next(
    mapper: typing.Mapper[_T, Observable[Any]] | None,
    observer: abc.ObserverBase[_T],
    delays: CompositeDisposable,
    done: Callable[[], None],
    scheduler: abc.SchedulerBase | None,
) -> Callable[[_T], None]:
    """Create the on_next handler that emits each element after its delay."""

    def on_next(x: _T) -> None:
        try:
            assert mapper
            delay = mapper(x)
        except Exception as error:
            observer.on_error(error)
            return

        d = SingleAssignmentDisposable()
        delays.add(d)

        def on_completed() -> None:
            observer.on_next(x)
            delays.remove(d)
            done()

        d.disposable = delay.pipe(ops.take(1)).subscribe(
            on_error=observer.on_error,
            on_completed=on_completed,
            scheduler=scheduler,
        )

    return on_next


def delay_with_mapper_(
    subscription_delay: Observable[Any]
    | typing.Mapper[Any, Observable[Any]]
    | None = None,
    delay_duration_mapper: typing.Mapper[_T, Observable[Any]] | None = None,
) -> Callable[[Observable[_T]], Observable[_T]]:
    def delay_with_mapper(source: Observable[_T]) -> Observable[_T]:
        """Time shifts the observable sequence based on a subscription
        delay and a delay mapper function for each element.

        Examples:
            >>> obs = delay_with_selector(source)

        Args:
            subscription_delay: [Optional] Sequence indicating the
                delay for the subscription to the source.
            delay_duration_mapper: [Optional] Selector function to
                retrieve a sequence indicating the delay for each given
                element.

        Returns:
            Time-shifted observable sequence.
        """
        sub_delay: Observable[Any] | None = None
        mapper: typing.Mapper[Any, Observable[Any]] | None = None

        if isinstance(subscription_delay, abc.ObservableBase):
            mapper = delay_duration_mapper
            sub_delay = subscription_delay
        else:
            mapper = subscription_delay

        def subscribe(
            observer: abc.ObserverBase[_T],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            delays = CompositeDisposable()
            at_end = [False]

            def done() -> None:
                if at_end[0] and delays.length == 0:
                    observer.on_completed()

            subscription = SerialDisposable()

            def start() -> None:
                on_next = _delayed_on_next(mapper, observer, delays, done, scheduler)

                def on_completed() -> None:
                    at_end[0] = True
                    subscription.dispose()
                    done()

                subscription.disposable = source.subscribe(
                    on_next, observer.on_error, on_completed, scheduler=scheduler
                )

            if not sub_delay:
                start()
            else:
                # The delay can open synchronously. Reserve its slot before
                # subscribing so its return value cannot replace the source.
                gate = SingleAssignmentDisposable()
                subscription.disposable = gate
                gate.disposable = sub_delay.pipe(ops.take(1)).subscribe(
                    on_error=observer.on_error, on_completed=start, scheduler=scheduler
                )

            return CompositeDisposable(subscription, delays)

        return Observable(subscribe)

    return delay_with_mapper


__all__ = ["delay_with_mapper_"]
