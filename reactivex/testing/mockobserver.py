from typing import TypeVar

from reactivex import abc
from reactivex.notification import OnCompleted, OnError, OnNext
from reactivex.scheduler import VirtualTimeScheduler

from .recorded import Recorded

_T = TypeVar("_T")


class MockObserver(abc.ObserverBase[_T]):
    def __init__(self, scheduler: VirtualTimeScheduler) -> None:
        self.scheduler = scheduler
        self.messages: list[Recorded[_T]] = []

    def on_next(self, value: _T) -> None:
        self.messages.append(Recorded(self.scheduler.clock, OnNext(value)))  # pyrefly: ignore[bad-argument-type]

    def on_error(self, error: Exception) -> None:
        self.messages.append(Recorded(self.scheduler.clock, OnError(error)))  # pyrefly: ignore[bad-argument-type]

    def on_completed(self) -> None:
        self.messages.append(Recorded(self.scheduler.clock, OnCompleted()))  # pyrefly: ignore[bad-argument-type]
