"""Values sent back into the source while a window or buffer is closing."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from reactivex import Observable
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
