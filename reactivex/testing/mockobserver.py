from typing import TYPE_CHECKING, TypeVar

from reactivex import abc
from reactivex.notification import OnCompleted, OnError, OnNext

from .recorded import Recorded

if TYPE_CHECKING:
    from .testscheduler import TestScheduler

_T = TypeVar("_T")


class MockObserver(abc.ObserverBase[_T]):
    def __init__(self, scheduler: "TestScheduler") -> None:
        self.scheduler = scheduler
        self.messages: list[Recorded[_T]] = []

    def on_next(self, value: _T) -> None:
        self.messages.append(Recorded(self.scheduler.clock, OnNext(value)))

    def on_error(self, error: Exception) -> None:
        self.messages.append(Recorded(self.scheduler.clock, OnError(error)))

    def on_completed(self) -> None:
        self.messages.append(Recorded(self.scheduler.clock, OnCompleted()))
