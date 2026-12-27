from collections.abc import Callable
from typing import Any

import pytest

import reactivex
from reactivex import Observable, abc
from reactivex import operators as ops
from reactivex.disposable import Disposable
from reactivex.subject import Subject
from reactivex.testing import ReactiveTest, TestScheduler

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe

ActionOperator = Callable[
    [Callable[[], None]], Callable[[Observable[Any]], Observable[Any]]
]


class ActionError(Exception):
    pass


class SourceError(Exception):
    pass


def fail(*_: object) -> None:
    raise ActionError


def record(source: Observable[Any], log: list[Any]) -> abc.DisposableBase:
    """Subscribe and log every notification that reaches the observer."""
    return source.subscribe(
        log.append,
        lambda error: log.append(type(error)),
        lambda: log.append("completed"),
    )


def logger(log: list[Any]) -> Callable[[], None]:
    return lambda: log.append("action")


def test_do_after_next_runs_after_each_element() -> None:
    log: list[Any] = []
    source = reactivex.of(1, 2).pipe(
        ops.do_after_next(lambda x: log.append(f"after {x}"))
    )
    record(source, log)
    assert log == [1, "after 1", 2, "after 2", "completed"]


def test_do_after_next_action_error_ends_the_sequence() -> None:
    log: list[Any] = []
    record(reactivex.of(1, 2).pipe(ops.do_after_next(fail)), log)
    assert log == [1, ActionError]


def test_do_after_next_leaves_observer_errors_alone() -> None:
    errors: list[Exception] = []
    source: Subject[int] = Subject()
    source.pipe(ops.do_after_next(lambda _: None)).subscribe(fail, errors.append)
    with pytest.raises(ActionError):
        source.on_next(1)
    assert errors == []


@pytest.mark.parametrize(
    "operator",
    [
        ops.do_after_next(lambda _: None),
        ops.do_after_terminate(lambda: None),
        ops.do_finally(lambda: None),
        ops.do_on_dispose(lambda: None),
        ops.do_on_subscribe(lambda: None),
        ops.do_on_terminate(lambda: None),
    ],
)
def test_forwards_notifications_scheduler_and_disposal(
    operator: Callable[[Observable[int]], Observable[int]],
) -> None:
    scheduler = TestScheduler()
    seen: list[abc.SchedulerBase | None] = []
    xs = scheduler.create_hot_observable(on_next(210, 1), on_next(1100, 2))

    def subscribe_(
        observer: abc.ObserverBase[int], scheduler_: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        seen.append(scheduler_)
        return xs.subscribe(observer, scheduler=scheduler_)

    results = scheduler.start(lambda: Observable(subscribe_).pipe(operator))

    assert results.messages == [on_next(210, 1)]
    assert xs.subscriptions == [subscribe(200, 1000)]
    assert seen == [scheduler]


def test_do_on_subscribe_runs_before_each_subscription() -> None:
    log: list[Any] = []
    source = reactivex.of(1).pipe(ops.do_on_subscribe(logger(log)))
    assert log == []
    record(source, log)
    record(source, log)
    assert log == ["action", 1, "completed"] * 2


def test_do_on_subscribe_action_error_is_emitted() -> None:
    log: list[Any] = []
    record(reactivex.of(1).pipe(ops.do_on_subscribe(fail)), log)
    assert log == [ActionError]


@pytest.mark.parametrize(
    ("operator", "expected"),
    [
        (ops.do_on_terminate, ["action", "end"]),
        (ops.do_after_terminate, ["end", "action"]),
        (ops.do_finally, ["end", "action"]),
        (ops.do_on_dispose, ["end"]),
    ],
)
@pytest.mark.parametrize("fails", [False, True])
def test_order_on_termination(
    operator: ActionOperator, expected: list[str], fails: bool
) -> None:
    log: list[Any] = []
    source: Observable[Any] = (
        reactivex.throw(SourceError()) if fails else reactivex.empty()
    )
    subscription = record(source.pipe(operator(logger(log))), log)
    subscription.dispose()
    end = SourceError if fails else "completed"
    assert log == [end if step == "end" else step for step in expected]


@pytest.mark.parametrize(
    ("operator", "expected"),
    [
        (ops.do_on_terminate, []),
        (ops.do_after_terminate, []),
        (ops.do_finally, ["action"]),
        (ops.do_on_dispose, ["action"]),
    ],
)
def test_disposal_before_termination(
    operator: ActionOperator, expected: list[str]
) -> None:
    log: list[Any] = []
    subscription = record(reactivex.never().pipe(operator(logger(log))), log)
    assert log == []
    subscription.dispose()
    subscription.dispose()
    assert log == expected


def test_do_on_dispose_runs_when_downstream_stops_early() -> None:
    log: list[Any] = []
    record(reactivex.of(1, 2).pipe(ops.do_on_dispose(logger(log)), ops.take(1)), log)
    assert sorted(map(str, log)) == ["1", "action", "completed"]


@pytest.mark.parametrize("source", [reactivex.empty(), reactivex.throw(SourceError())])
def test_do_on_terminate_action_error_replaces_the_notification(
    source: Observable[Any],
) -> None:
    log: list[Any] = []
    record(source.pipe(ops.do_on_terminate(fail)), log)
    assert log == [ActionError]


@pytest.mark.parametrize("operator", [ops.do_after_terminate, ops.do_finally])
def test_action_error_after_termination_is_raised(operator: ActionOperator) -> None:
    log: list[Any] = []
    calls: list[Any] = []

    def action() -> None:
        calls.append("action")
        raise ActionError

    source: Subject[int] = Subject()
    record(source.pipe(operator(action)), log)
    with pytest.raises(ActionError):
        source.on_completed()
    assert log == ["completed"]
    assert calls == ["action"]


@pytest.mark.parametrize("operator", [ops.do_finally, ops.do_on_dispose])
def test_action_error_on_disposal_still_disposes_the_source(
    operator: ActionOperator,
) -> None:
    disposed: list[bool] = []

    def subscribe_(
        observer: abc.ObserverBase[int], scheduler: abc.SchedulerBase | None = None
    ) -> abc.DisposableBase:
        return Disposable(lambda: disposed.append(True))

    subscription = Observable(subscribe_).pipe(operator(fail)).subscribe()
    with pytest.raises(ActionError):
        subscription.dispose()
    assert disposed == [True]


def test_fluent_methods_match_the_operators() -> None:
    log: list[Any] = []
    source = (
        reactivex.of(1)
        .do_on_subscribe(lambda: log.append("subscribe"))
        .do_after_next(lambda x: log.append(f"after {x}"))
        .do_on_terminate(lambda: log.append("on terminate"))
        .do_after_terminate(lambda: log.append("after terminate"))
        .do_finally(lambda: log.append("finally"))
        .do_on_dispose(lambda: log.append("dispose"))
    )
    record(source, log)
    assert log[:5] == ["subscribe", 1, "after 1", "on terminate", "completed"]
    assert sorted(log[5:]) == ["after terminate", "finally"]
