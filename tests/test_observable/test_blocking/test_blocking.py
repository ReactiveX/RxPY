import unittest

import pytest

import reactivex
from reactivex import operators as ops
from reactivex.internal.exceptions import SequenceContainsNoElementsError
from reactivex.testing import ReactiveTest

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class RxException(Exception):
    pass


class TestBlocking(unittest.TestCase):
    def test_run_empty(self) -> None:
        with pytest.raises(SequenceContainsNoElementsError):
            reactivex.empty().run()

    def test_run_error(self) -> None:
        with pytest.raises(RxException):
            reactivex.throw(RxException()).run()

    def test_run_just(self) -> None:
        result = reactivex.just(42).run()
        assert result == 42

    def test_run_range(self) -> None:
        result = reactivex.range(42).run()
        assert result == 41

    def test_run_range_to_iterable(self) -> None:
        result = reactivex.range(42).pipe(ops.to_iterable()).run()
        assert list(result) == list(range(42))

    def test_run_from(self) -> None:
        result = reactivex.from_([1, 2, 3]).run()
        assert result == 3

    def test_run_from_first(self) -> None:
        result = reactivex.from_([1, 2, 3]).pipe(ops.first()).run()
        assert result == 1

    def test_run_of(self) -> None:
        result = reactivex.of(1, 2, 3).run()
        assert result == 3
