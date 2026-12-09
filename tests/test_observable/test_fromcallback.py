# The annotations pyright strict requires make the typed test callbacks look like
# interchangeable primitives; their (value, index) / (acc, value) shapes are dictated
# by the library's callback types, so a wrapper type would add nothing.
# esa-ignore-file: primitive-obsession
import unittest
from collections.abc import Callable
from typing import Any, NoReturn, cast

import pytest

import reactivex
from reactivex.testing import ReactiveTest

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


def _as_callback_func(
    func: Callable[..., None],
) -> Callable[..., Callable[..., None]]:
    # from_callback is annotated as taking a function that *returns* a callable,
    # while the functions under test return None (library typing issue).
    return cast(Callable[..., Callable[..., None]], func)


class TestFromCallback(unittest.TestCase):
    def test_from_callback(self):
        def func(cb: Callable[[bool], None]) -> None:
            cb(True)

        res = reactivex.from_callback(_as_callback_func(func))()

        def on_next(r: Any) -> None:
            self.assertEqual(r, True)

        def on_error(err: Exception) -> None:
            assert False

        def on_completed() -> None:
            assert True

        res.subscribe(on_next, on_error, on_completed)

    def test_from_callback_single(self):
        def func(file: str, cb: Callable[[str], None]) -> None:
            cb(file)

        res = reactivex.from_callback(_as_callback_func(func))("file.txt")

        def on_next(r: Any) -> None:
            self.assertEqual(r, "file.txt")

        def on_error(err: Exception) -> None:
            assert False

        def on_completed() -> None:
            assert True

        res.subscribe(on_next, on_error, on_completed)

    def test_from_node_callback_mapper(self):
        def func(f: int, s: int, t: int, cb: Callable[[int, int, int], None]) -> None:
            cb(f, s, t)

        res = reactivex.from_callback(_as_callback_func(func), lambda r: r[0])(1, 2, 3)

        def on_next(r: Any) -> None:
            self.assertEqual(r, 1)

        def on_error(err: Exception) -> None:
            assert False

        def on_completed() -> None:
            assert True

        res.subscribe(on_next, on_error, on_completed)


def test_from_callback_repeated_subscriptions() -> None:
    calls: list[int] = []

    def invoke(value: int, callback: Callable[[int], None]) -> None:
        calls.append(value)
        callback(value)

    source = reactivex.from_callback(_as_callback_func(invoke))(42)
    for _ in range(2):
        values: list[int] = []
        completed: list[bool] = []
        source.subscribe(values.append, on_completed=lambda: completed.append(True))
        assert values == [42]
        assert completed == [True]
    assert calls == [42, 42]


def test_from_callback_overlapping_subscriptions() -> None:
    callbacks: list[Callable[[int], None]] = []

    def invoke(value: int, callback: Callable[[int], None]) -> None:
        callbacks.append(callback)

    source = reactivex.from_callback(_as_callback_func(invoke))(42)
    first: list[int] = []
    second: list[int] = []
    source.subscribe(first.append)
    source.subscribe(second.append)
    callbacks[1](2)
    callbacks[0](1)
    assert first == [1]
    assert second == [2]


def test_from_callback_disposed_subscription_does_not_affect_next() -> None:
    callbacks: list[Callable[[int], None]] = []

    def invoke(callback: Callable[[int], None]) -> None:
        callbacks.append(callback)

    source = reactivex.from_callback(_as_callback_func(invoke))()
    first: list[int] = []
    second: list[int] = []
    subscription = source.subscribe(first.append)
    subscription.dispose()
    source.subscribe(second.append)
    callbacks[0](1)
    callbacks[1](2)
    assert first == []
    assert second == [2]


def test_from_callback_mapper_completes_after_one_result() -> None:
    callbacks: list[Callable[..., None]] = []
    values: list[int] = []
    completed: list[bool] = []

    def invoke(callback: Callable[..., None]) -> None:
        callbacks.append(callback)

    source = reactivex.from_callback(
        _as_callback_func(invoke), lambda args: sum(args)
    )()
    source.subscribe(values.append, on_completed=lambda: completed.append(True))
    callbacks[0](1, 2)
    callbacks[0](3, 4)
    assert values == [3]
    assert completed == [True]


def test_from_callback_mapper_repeat() -> None:
    from reactivex import operators as ops

    values: list[int] = []
    completed: list[bool] = []

    def invoke(callback: Callable[[int], None]) -> None:
        callback(2)

    reactivex.from_callback(_as_callback_func(invoke), lambda args: args[0])().pipe(
        ops.repeat(2)
    ).subscribe(values.append, on_completed=lambda: completed.append(True))
    assert values == [2, 2]
    assert completed == [True]


def test_from_callback_mapper_failure() -> None:
    error = RuntimeError("mapper failed")
    values: list[int] = []
    errors: list[Exception] = []
    completed: list[bool] = []

    def mapper(args: Any) -> NoReturn:
        raise error

    def invoke(callback: Callable[[int], None]) -> None:
        callback(1)

    reactivex.from_callback(_as_callback_func(invoke), mapper)().subscribe(
        values.append, errors.append, lambda: completed.append(True)
    )
    assert values == []
    assert errors == [error]
    assert completed == []


def test_from_callback_async_observer_error_propagates() -> None:
    callbacks: list[Callable[[int], None]] = []
    errors: list[Exception] = []
    error = RuntimeError("observer failed")

    def invoke(callback: Callable[[int], None]) -> None:
        callbacks.append(callback)

    def on_next(value: int) -> NoReturn:
        raise error

    reactivex.from_callback(
        _as_callback_func(invoke), lambda args: args[0]
    )().subscribe(on_next, errors.append)
    with pytest.raises(RuntimeError) as raised:
        callbacks[0](1)
    assert raised.value is error
    assert errors == []
