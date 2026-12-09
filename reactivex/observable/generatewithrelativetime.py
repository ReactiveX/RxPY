from collections.abc import Callable
from typing import Any, Generic, NamedTuple, TypeVar, cast

from reactivex import Observable, abc
from reactivex.disposable import MultipleAssignmentDisposable
from reactivex.scheduler import TimeoutScheduler
from reactivex.typing import Mapper, Predicate, RelativeTime

_TState = TypeVar("_TState")


class _Steps(NamedTuple, Generic[_TState]):
    """The callbacks that drive one generated sequence."""

    condition: Predicate[_TState]
    iterate: Mapper[_TState, _TState]
    time_mapper: Callable[[_TState], RelativeTime]


def generate_with_relative_time_(
    initial_state: _TState,
    condition: Predicate[_TState],
    iterate: Mapper[_TState, _TState],
    time_mapper: Callable[[_TState], RelativeTime],
) -> Observable[_TState]:
    """Generates an observable sequence by iterating a state from an
    initial state until the condition fails.

    Example:
        res = source.generate_with_relative_time(
            0, lambda x: True, lambda x: x + 1, lambda x: 0.5
        )

    Args:
        initial_state: Initial state.
        condition: Condition to terminate generation (upon returning
            false).
        iterate: Iteration step function.
        time_mapper: Time mapper function to control the speed of
            values being produced each iteration, returning relative
            times, i.e. either floats denoting seconds or instances of
            timedelta.

    Returns:
        The generated sequence.
    """

    def subscribe(
        observer: abc.ObserverBase[_TState],
        scheduler: abc.SchedulerBase | None = None,
    ) -> abc.DisposableBase:
        steps = _Steps(condition, iterate, time_mapper)
        generator = _Generator(initial_state, steps, observer)
        return generator.start(scheduler or TimeoutScheduler.singleton())

    return Observable(subscribe)


class _Generator(Generic[_TState]):
    """Mutable state of one subscription to a generated sequence."""

    def __init__(
        self,
        initial_state: _TState,
        steps: _Steps[_TState],
        observer: abc.ObserverBase[_TState],
    ) -> None:
        self.condition = steps.condition
        self.iterate = steps.iterate
        self.time_mapper = steps.time_mapper
        self.observer = observer
        self.mad = MultipleAssignmentDisposable()
        self.state = initial_state
        self.has_result = False
        self.result: _TState = cast(_TState, None)
        self.first = True
        self.time: RelativeTime | None = None

    def start(self, scheduler: abc.SchedulerBase) -> abc.DisposableBase:
        self.mad.disposable = scheduler.schedule_relative(0, self.action)
        return self.mad

    def advance(self) -> None:
        if self.first:
            self.first = False
        else:
            self.state = self.iterate(self.state)

        self.has_result = self.condition(self.state)

        if self.has_result:
            self.result = self.state
            self.time = self.time_mapper(self.state)

    def action(self, scheduler: abc.SchedulerBase, _: Any) -> None:
        if self.has_result:
            self.observer.on_next(self.result)

        try:
            self.advance()
        except Exception as e:  # pylint: disable=broad-except
            self.observer.on_error(e)
            return

        if self.has_result:
            assert self.time
            self.mad.disposable = scheduler.schedule_relative(self.time, self.action)
        else:
            self.observer.on_completed()


__all__ = ["generate_with_relative_time_"]
