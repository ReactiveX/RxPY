"""Values sent back into the source while a window or buffer is closing."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Event, get_ident
from typing import Any

import pytest

import reactivex
from reactivex import Observable, abc, typing
from reactivex import operators as ops
from reactivex.subject import Subject
from reactivex.testing import TestScheduler

BufferOperator = Callable[[Observable[int]], Observable[list[int]]]
# Returns a buffer operator and an action that closes its current buffer.
Setup = Callable[[], tuple[BufferOperator, Callable[[], None]]]


def closed_by_value() -> tuple[BufferOperator, Callable[[], None]]:
    closings: Subject[None] = Subject()
    return ops.buffer_when(lambda: closings), lambda: closings.on_next(None)


def closed_by_completion() -> tuple[BufferOperator, Callable[[], None]]:
    closings: list[Subject[None]] = []

    def closing_mapper() -> Observable[None]:
        closings.append(Subject())
        return closings[-1]

    return ops.buffer_when(closing_mapper), lambda: closings[-1].on_completed()


def closed_by_time() -> tuple[BufferOperator, Callable[[], None]]:
    scheduler = TestScheduler()
    return (
        ops.buffer_with_time_or_count(10, 100, scheduler),
        lambda: scheduler.advance_by(10),
    )


setups = pytest.mark.parametrize(
    "setup", [closed_by_value, closed_by_completion, closed_by_time]
)


@setups
def test_feedback_while_closing_goes_into_the_next_buffer(setup: Setup) -> None:
    operator, close = setup()
    source: Subject[int] = Subject()
    buffers: list[list[int]] = []
    completed: list[bool] = []

    def receive(batch: list[int]) -> None:
        buffers.append(batch)
        if batch == [1]:
            source.on_next(2)
            source.on_completed()

    source.pipe(operator).subscribe(
        receive, on_completed=lambda: completed.append(True)
    )
    source.on_next(1)
    close()

    assert buffers == [[1], [2]]
    assert completed == [True]


@setups
def test_buffers_continue_after_a_subscriber_raises(setup: Setup) -> None:
    operator, close = setup()
    source: Subject[int] = Subject()
    buffers: list[list[int]] = []

    def receive(batch: list[int]) -> None:
        buffers.append(batch)
        if batch == [1]:
            source.on_next(2)
            raise ValueError("boom")

    source.pipe(operator).subscribe(receive)
    source.on_next(1)
    with pytest.raises(ValueError, match="boom"):
        close()
    source.on_next(3)
    source.on_completed()

    assert buffers == [[1], [2, 3]]


@setups
def test_value_from_another_thread_while_closing(setup: Setup) -> None:
    operator, close = setup()
    source: Subject[int] = Subject()
    buffers: list[list[int]] = []
    closing = Event()
    sent = Event()

    def receive(batch: list[int]) -> None:
        buffers.append(batch)
        if batch == [1]:
            closing.set()
            assert sent.wait(timeout=2)

    source.pipe(operator).subscribe(receive)
    source.on_next(1)
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(close)
        assert closing.wait(timeout=2)
        source.on_next(2)
        sent.set()
        result.result(timeout=5)
    source.on_completed()

    assert buffers == [[1], [2]]


def test_feedback_while_count_closes_a_buffer() -> None:
    source: Subject[int] = Subject()
    buffers: list[list[int]] = []

    def receive(batch: list[int]) -> None:
        buffers.append(batch)
        if batch == [1]:
            source.on_next(2)

    operator = ops.buffer_with_time_or_count(10, 1, TestScheduler())
    source.pipe(operator).subscribe(receive)
    source.on_next(1)

    assert buffers == [[1], [2]]


def test_timer_does_not_close_the_window_after_the_one_it_was_started_for() -> None:
    scheduler = TestScheduler()
    source: Subject[int] = Subject()
    events: list[str] = []

    def receive(value: int) -> None:
        # The timer fires while the value that fills the window is delivered.
        scheduler.advance_by(10)
        events.append(f"received {value}")

    def opened(window: Observable[int]) -> None:
        events.append("open")
        window.subscribe(receive, on_completed=lambda: events.append("close"))

    source.pipe(ops.window_with_time_or_count(10, 1, scheduler)).subscribe(opened)
    source.on_next(1)

    assert events == ["open", "received 1", "close", "open"]

    scheduler.advance_by(10)
    assert events[4:] == ["close", "open"]


def test_closing_mapper_error_follows_queued_values() -> None:
    source: Subject[int] = Subject()
    closings: Subject[None] = Subject()
    error = ValueError("mapper")
    events: list[int | Exception] = []
    calls = 0

    def closing_mapper() -> Observable[None]:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise error
        return closings

    def opened(window: Observable[int]) -> None:
        window.subscribe(
            events.append,
            on_error=events.append,
            on_completed=lambda: source.on_next(1),
        )

    source.pipe(ops.window_when(closing_mapper)).subscribe(
        opened, on_error=events.append
    )
    closings.on_next(None)

    assert events == [1, error, error]


def test_closings_sent_while_a_value_is_delivered_are_all_kept() -> None:
    source: Subject[int] = Subject()
    closings: Subject[None] = Subject()
    buffers: list[list[int]] = []

    def feed_back(value: int) -> None:
        if value == 1:
            closings.on_next(None)
            source.on_next(2)
            closings.on_next(None)
            source.on_next(3)

    def to_buffer(window: Observable[int]) -> Observable[list[int]]:
        return window.pipe(ops.do_action(feed_back), ops.to_list())

    source.pipe(ops.window_when(lambda: closings), ops.flat_map(to_buffer)).subscribe(
        buffers.append
    )
    source.on_next(1)
    source.on_completed()

    assert buffers == [[1], [2], [3]]


def test_closing_is_not_observed_before_the_next_window_opens() -> None:
    source: Subject[int] = Subject()
    closings: Subject[None] = Subject()
    buffers: list[list[int]] = []

    def receive(batch: list[int]) -> None:
        buffers.append(batch)
        if batch == [1]:
            source.on_next(2)
            closings.on_next(None)
            source.on_next(3)

    source.pipe(ops.buffer_when(lambda: closings)).subscribe(receive)
    source.on_next(1)
    closings.on_next(None)
    source.on_completed()

    assert buffers == [[1], [2, 3]]


def test_windows_keep_closing_after_a_signal_during_a_queued_close() -> None:
    source: Subject[int] = Subject()
    closings: Subject[None] = Subject()
    buffers: list[list[int]] = []

    def close_on_first(value: int) -> None:
        if value == 1:
            closings.on_next(None)

    def to_buffer(window: Observable[int]) -> Observable[list[int]]:
        return window.pipe(ops.do_action(close_on_first), ops.to_list())

    def receive(batch: list[int]) -> None:
        buffers.append(batch)
        if batch == [1]:
            # The first window has stopped, but the next is not open yet.
            closings.on_next(None)

    source.pipe(ops.window_when(lambda: closings), ops.flat_map(to_buffer)).subscribe(
        receive
    )
    source.on_next(1)
    for value in (2, 3):
        source.on_next(value)
        closings.on_next(None)
    source.on_completed()

    assert buffers == [[1], [], [2], [3], []]


def test_windows_keep_closing_after_a_signal_from_another_thread() -> None:
    source: Subject[int] = Subject()
    closings: Subject[None] = Subject()
    buffers: list[list[int]] = []
    delivering = Event()
    close_queued = Event()
    closing = Event()
    signalled = Event()

    def wait_on_first(value: int) -> None:
        if value == 1:
            delivering.set()
            assert close_queued.wait(timeout=2)

    def to_buffer(window: Observable[int]) -> Observable[list[int]]:
        return window.pipe(ops.do_action(wait_on_first), ops.to_list())

    def receive(batch: list[int]) -> None:
        buffers.append(batch)
        if batch == [1]:
            closing.set()
            assert signalled.wait(timeout=2)

    source.pipe(ops.window_when(lambda: closings), ops.flat_map(to_buffer)).subscribe(
        receive
    )
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(source.on_next, 1)
        assert delivering.wait(timeout=2)
        closings.on_next(None)
        close_queued.set()
        assert closing.wait(timeout=2)
        closings.on_next(None)
        signalled.set()
        result.result(timeout=5)
    for value in (2, 3):
        source.on_next(value)
        closings.on_next(None)
    source.on_completed()

    assert buffers == [[1], [], [2], [3], []]


class TooManyCalls(BaseException):
    """Aborts an endless loop; not an `Exception`, so nothing handles it."""


def test_synchronous_closings_do_not_hang_the_initial_subscribe() -> None:
    source: Subject[int] = Subject()
    windows: list[Observable[int]] = []
    calls = 0

    def closing_mapper() -> Observable[None]:
        nonlocal calls
        calls += 1
        if calls > 5000:
            raise TooManyCalls
        return reactivex.empty()

    source.pipe(ops.window_when(closing_mapper), ops.take(3)).subscribe(windows.append)

    assert len(windows) == 3


@pytest.mark.parametrize("closing", [reactivex.empty(), reactivex.just(None)])
def test_synchronous_closings_stop_when_disposed(closing: Observable[None]) -> None:
    source: Subject[int] = Subject()
    first: Subject[None] = Subject()
    windows: list[Observable[int]] = []
    calls = 0

    def closing_mapper() -> Observable[None]:
        nonlocal calls
        calls += 1
        if calls > 5000:
            raise TooManyCalls
        return first if calls == 1 else closing

    source.pipe(ops.window_when(closing_mapper), ops.take(3)).subscribe(windows.append)
    first.on_next(None)

    assert len(windows) == 3
    assert calls == 2


def test_next_closing_is_subscribed_on_the_thread_that_closed() -> None:
    source: Subject[int] = Subject()
    closings: Subject[None] = Subject()
    threads: list[int] = []
    delivering = Event()
    release = Event()

    def closing_mapper() -> Observable[None]:
        threads.append(get_ident())
        return closings

    def receive(_: int) -> None:
        delivering.set()
        assert release.wait(timeout=2)

    source.pipe(ops.window_when(closing_mapper), ops.merge_all()).subscribe(receive)
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(source.on_next, 1)
        assert delivering.wait(timeout=2)
        closings.on_next(None)
        release.set()
        result.result(timeout=5)

    assert threads == [get_ident()] * 2


class RecordingScheduler(TestScheduler):
    """Records which thread starts each timer."""

    def __init__(self) -> None:
        super().__init__()
        self.threads: list[int] = []

    def schedule_relative(
        self,
        duetime: typing.RelativeTime,
        action: typing.ScheduledAction[Any],
        state: Any = None,
    ) -> abc.DisposableBase:
        self.threads.append(get_ident())
        return super().schedule_relative(duetime, action, state)


def test_next_timer_is_started_on_the_thread_that_closed() -> None:
    scheduler = RecordingScheduler()
    source: Subject[int] = Subject()
    opened: list[Observable[int]] = []
    delivering = Event()
    release = Event()

    def receive(_: int) -> None:
        delivering.set()
        assert release.wait(timeout=2)

    source.pipe(
        ops.window_with_time_or_count(10, 100, scheduler),
        ops.do_action(opened.append),
        ops.merge_all(),
    ).subscribe(receive)
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(source.on_next, 1)
        assert delivering.wait(timeout=2)
        # Two spans pass before the first tick is delivered, but only one
        # window is waiting to be closed.
        scheduler.advance_by(20)
        release.set()
        result.result(timeout=5)

    assert set(scheduler.threads) == {get_ident()}
    assert len(opened) == 2

    scheduler.advance_by(10)
    assert len(opened) == 3


def test_timer_firing_while_count_closes_does_not_close_the_next_window() -> None:
    scheduler = TestScheduler()
    source: Subject[int] = Subject()
    buffers: list[list[int]] = []

    def receive(batch: list[int]) -> None:
        buffers.append(batch)
        if batch == [1]:
            scheduler.advance_by(10)

    operator = ops.buffer_with_time_or_count(10, 1, scheduler)
    source.pipe(operator).subscribe(receive)
    source.on_next(1)
    assert buffers == [[1]]

    scheduler.advance_by(10)
    assert buffers == [[1], []]
