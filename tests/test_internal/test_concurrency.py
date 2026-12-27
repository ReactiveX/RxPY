import importlib
from collections import deque
from unittest import mock

import pytest

from reactivex import operators as ops
from reactivex.internal.concurrency import serialize_callbacks
from reactivex.subject import Subject
from reactivex.typing import Action


def test_interrupt_stops_the_drain_and_keeps_queued_callbacks() -> None:
    enqueue = serialize_callbacks()
    delivered: list[int] = []

    def interrupted() -> None:
        enqueue(lambda: delivered.append(1))
        enqueue(lambda: delivered.append(2))
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        enqueue(interrupted)
    assert delivered == []

    enqueue(lambda: delivered.append(3))
    assert delivered == [1, 2, 3]


def test_interrupt_between_callbacks_does_not_block_later_callbacks() -> None:
    delivered: list[int] = []
    interrupted = False

    class InterruptingDeque(deque[Action]):
        def __bool__(self) -> bool:
            nonlocal interrupted
            if delivered and not interrupted:
                interrupted = True
                raise KeyboardInterrupt
            return len(self) > 0

    module = importlib.import_module("reactivex.internal.concurrency")
    with mock.patch.object(module, "deque", InterruptingDeque):
        enqueue = serialize_callbacks()

    with pytest.raises(KeyboardInterrupt):
        enqueue(lambda: delivered.append(1))
    enqueue(lambda: delivered.append(2))

    assert delivered == [1, 2]


def test_first_error_is_raised_and_later_errors_are_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    enqueue = serialize_callbacks()
    second = ValueError("second")

    def fail_second() -> None:
        raise second

    def fail_first() -> None:
        enqueue(fail_second)
        raise ValueError("first")

    with pytest.raises(ValueError, match="first"):
        enqueue(fail_first)

    logged = [record.exc_info[1] for record in caplog.records if record.exc_info]
    assert logged == [second]


def test_interrupt_logs_the_error_it_replaces(
    caplog: pytest.LogCaptureFixture,
) -> None:
    enqueue = serialize_callbacks()
    error = ValueError("boom")

    def interrupt() -> None:
        raise KeyboardInterrupt

    def fail() -> None:
        enqueue(interrupt)
        raise error

    with pytest.raises(KeyboardInterrupt):
        enqueue(fail)

    logged = [record.exc_info[1] for record in caplog.records if record.exc_info]
    assert logged == [error]


def test_interrupt_stops_a_buffer_that_feeds_itself() -> None:
    source: Subject[int] = Subject()
    boundaries: Subject[None] = Subject()
    buffers: list[list[int]] = []

    def receive(batch: list[int]) -> None:
        buffers.append(batch)
        if len(buffers) < 5:
            source.on_next(len(buffers) + 1)
            boundaries.on_next(None)
        if len(buffers) == 2:
            raise KeyboardInterrupt

    source.pipe(ops.buffer(boundaries)).subscribe(receive)
    source.on_next(1)
    with pytest.raises(KeyboardInterrupt):
        boundaries.on_next(None)

    assert buffers == [[1], [2]]
