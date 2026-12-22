import threading
import unittest
from datetime import datetime
from typing import Any

import pytest

from reactivex import abc
from reactivex import typing as rx_typing
from reactivex.internal import ArgumentOutOfRangeException
from reactivex.internal.constants import DELTA_ZERO, UTC_ZERO
from reactivex.scheduler import VirtualTimeScheduler
from reactivex.scheduler.virtualtimescheduler import MAX_SPINNING


class VirtualSchedulerTestScheduler(VirtualTimeScheduler):
    @classmethod
    def add(
        cls, absolute: rx_typing.AbsoluteTime, relative: rx_typing.RelativeTime
    ) -> rx_typing.AbsoluteTime:
        return absolute + relative  # type: ignore[operator]


class TestVirtualTimeScheduler(unittest.TestCase):
    def test_virtual_now_noarg(self) -> None:
        scheduler = VirtualSchedulerTestScheduler()
        assert scheduler.clock == 0.0
        assert scheduler.now == UTC_ZERO

    def test_virtual_now_float(self) -> None:
        scheduler = VirtualSchedulerTestScheduler(0.0)
        assert scheduler.clock == 0.0
        assert scheduler.now == UTC_ZERO

    def test_virtual_now_timedelta(self) -> None:
        scheduler = VirtualSchedulerTestScheduler(DELTA_ZERO)  # type: ignore[arg-type]
        assert scheduler.clock == DELTA_ZERO
        assert scheduler.now == UTC_ZERO

    def test_virtual_now_datetime(self) -> None:
        scheduler = VirtualSchedulerTestScheduler(UTC_ZERO)
        assert scheduler.clock == UTC_ZERO
        assert scheduler.now == UTC_ZERO

    def test_virtual_schedule_action(self) -> None:
        scheduler = VirtualSchedulerTestScheduler()
        ran = False

        def action(scheduler: abc.SchedulerBase, state: Any) -> None:
            nonlocal ran
            ran = True

        scheduler.schedule(action)

        scheduler.start()
        assert ran is True

    def test_virtual_schedule_action_error(self) -> None:
        scheduler = VirtualSchedulerTestScheduler()

        class MyException(Exception):
            pass

        def action(scheduler: abc.SchedulerBase, state: Any) -> None:
            raise MyException()

        with pytest.raises(MyException):
            scheduler.schedule(action)
            scheduler.start()

    def test_virtual_schedule_sleep_error(self) -> None:
        scheduler = VirtualSchedulerTestScheduler()

        with pytest.raises(ArgumentOutOfRangeException):
            scheduler.sleep(-1)

    def test_virtual_schedule_advance_clock_error(self) -> None:
        scheduler = VirtualSchedulerTestScheduler()

        with pytest.raises(ArgumentOutOfRangeException):
            scheduler.advance_to(scheduler._clock - 1)  # type: ignore[operator]


@pytest.mark.parametrize("method", ["start", "advance_to", "advance_by"])
def test_virtual_scheduler_can_resume_after_action_raises(method: str) -> None:
    scheduler = VirtualTimeScheduler()
    completed: list[int] = []
    error = RuntimeError("scheduled action failed")

    def fail(_: abc.SchedulerBase, __: Any) -> None:
        raise error

    def record(_: abc.SchedulerBase, __: Any) -> None:
        completed.append(2)

    scheduler.schedule_absolute(1, fail)
    scheduler.schedule_absolute(2, record)

    with pytest.raises(RuntimeError) as exc_info:
        if method == "start":
            scheduler.start()
        else:
            getattr(scheduler, method)(10)
    assert exc_info.value is error
    assert scheduler.clock == 1
    assert completed == []

    scheduler.start()
    assert completed == [2]
    assert scheduler.clock == 2


def test_datetime_clock_advances_when_spinning() -> None:
    """More than MAX_SPINNING items at one instant must not hang on a datetime clock."""
    start = datetime(2000, 1, 1)
    scheduler = VirtualTimeScheduler(start)
    ran: list[int] = []

    def action(_: abc.SchedulerBase, state: Any) -> None:
        ran.append(state)

    for i in range(MAX_SPINNING + 2):
        scheduler.schedule_absolute(start, action, state=i)

    worker = threading.Thread(target=scheduler.start, daemon=True)
    worker.start()
    worker.join(timeout=10)

    assert not worker.is_alive(), "scheduler deadlocked while spinning"
    assert ran == list(range(MAX_SPINNING + 2))
    assert scheduler.now > start
