"""WxScheduler timer bookkeeping, checked against a stub of the wx module.

The real wx tests live in test_wxscheduler.py and are skipped when wxPython is
not installed.
"""

from collections.abc import Callable
from typing import Any

from reactivex import abc
from reactivex.scheduler.mainloop import WxScheduler


class StubTimer:
    def __init__(self) -> None:
        self.running = False

    def Start(self, msecs: int, oneShot: bool = False) -> None:
        self.running = True

    def Stop(self) -> None:
        self.running = False

    def Notify(self) -> None:
        raise NotImplementedError


class StubWx:
    Timer = StubTimer

    @staticmethod
    def IsMainThread() -> bool:
        return True

    @staticmethod
    def CallAfter(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> None:
        fn(*args, **kwargs)


def noop_action(scheduler: abc.SchedulerBase, state: Any) -> None:
    return None


def periodic_action(state: Any) -> Any:
    return state


def test_one_shot_timer_is_forgotten_after_it_fires() -> None:
    scheduler = WxScheduler(StubWx())
    ran: list[bool] = []

    def action(scheduler: abc.SchedulerBase, state: Any) -> None:
        ran.append(True)

    scheduler.schedule_relative(0.01, action)
    [timer] = scheduler._timers
    timer.Notify()

    assert ran == [True]
    assert not scheduler._timers


def test_disposing_after_a_one_shot_fired_is_safe() -> None:
    scheduler = WxScheduler(StubWx())

    handle = scheduler.schedule_relative(0.01, noop_action)
    [timer] = scheduler._timers
    timer.Notify()
    handle.dispose()
    handle.dispose()

    assert not scheduler._timers


def test_pending_timer_is_removed_on_dispose() -> None:
    scheduler = WxScheduler(StubWx())

    handle = scheduler.schedule_relative(10, noop_action)
    [timer] = scheduler._timers
    assert timer.running

    handle.dispose()

    assert not timer.running
    assert not scheduler._timers


def test_periodic_timer_stays_until_disposed() -> None:
    scheduler = WxScheduler(StubWx())

    handle = scheduler.schedule_periodic(0.01, periodic_action, state=0)
    [timer] = scheduler._timers
    timer.Notify()
    timer.Notify()

    assert scheduler._timers == {timer}
    assert timer.running

    handle.dispose()

    assert not scheduler._timers
