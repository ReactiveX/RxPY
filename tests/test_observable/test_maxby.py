import unittest
from typing import Any, cast

from reactivex import Observable
from reactivex import operators as ops
from reactivex.notification import OnCompleted, OnNext
from reactivex.testing import ReactiveTest, TestScheduler
from reactivex.typing import Comparer

on_next = ReactiveTest.on_next
on_completed = ReactiveTest.on_completed
on_error = ReactiveTest.on_error
subscribe = ReactiveTest.subscribe
subscribed = ReactiveTest.subscribed
disposed = ReactiveTest.disposed
created = ReactiveTest.created


class TestMaxBy(unittest.TestCase):
    def test_maxby_empty(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, {"key": 1, "value": "z"}), on_completed(250)]
        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            def mapper(x: dict[str, int | str]) -> int | str:
                return x["key"]

            return xs.pipe(ops.max_by(mapper))

        res = scheduler.start(create=create).messages
        self.assertEqual(2, len(res))
        first = res[0].value
        assert isinstance(first, OnNext)
        self.assertEqual(0, len(first.value))
        assert isinstance(res[1].value, OnCompleted) and res[1].time == 250

    def test_maxby_return(self) -> None:
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 2, "value": "a"}),
            on_completed(250),
        ]
        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            def mapper(x: dict[str, int | str]) -> int | str:
                return x["key"]

            return xs.pipe(ops.max_by(mapper))

        res = scheduler.start(create=create).messages
        self.assertEqual(2, len(res))
        first = res[0].value
        assert isinstance(first, OnNext)
        self.assertEqual(1, len(first.value))
        self.assertEqual(2, first.value[0]["key"])
        self.assertEqual("a", first.value[0]["value"])
        assert isinstance(res[1].value, OnCompleted) and res[1].time == 250

    def test_maxby_some(self) -> None:
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 3, "value": "b"}),
            on_next(220, {"key": 4, "value": "c"}),
            on_next(230, {"key": 2, "value": "a"}),
            on_completed(250),
        ]
        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            def mapper(x: dict[str, int | str]) -> int | str:
                return x["key"]

            return xs.pipe(ops.max_by(mapper))

        res = scheduler.start(create=create).messages
        self.assertEqual(2, len(res))
        first = res[0].value
        assert isinstance(first, OnNext)
        self.assertEqual(1, len(cast("str", first.value[0]["value"])))
        self.assertEqual(4, first.value[0]["key"])
        self.assertEqual("c", first.value[0]["value"])
        assert isinstance(res[1].value, OnCompleted) and res[1].time == 250

    def test_maxby_multiple(self) -> None:
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 3, "value": "b"}),
            on_next(215, {"key": 2, "value": "d"}),
            on_next(220, {"key": 3, "value": "c"}),
            on_next(225, {"key": 2, "value": "y"}),
            on_next(230, {"key": 4, "value": "a"}),
            on_next(235, {"key": 4, "value": "r"}),
            on_completed(250),
        ]
        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(ops.max_by(lambda x: x["key"]))

        res = scheduler.start(create=create).messages

        self.assertEqual(2, len(res))
        first = res[0].value
        assert isinstance(first, OnNext)
        self.assertEqual(2, len(first.value))
        self.assertEqual(4, first.value[0]["key"])
        self.assertEqual("a", first.value[0]["value"])
        self.assertEqual(4, first.value[1]["key"])
        self.assertEqual("r", first.value[1]["value"])
        assert isinstance(res[1].value, OnCompleted) and res[1].time == 250

    def test_maxby_on_error(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs = [on_next(150, {"key": 1, "value": "z"}), on_error(210, ex)]
        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(ops.max_by(lambda x: x["key"]))

        res = scheduler.start(create=create).messages

        assert res == [on_error(210, ex)]

    def test_maxby_never(self) -> None:
        scheduler = TestScheduler()
        msgs = [on_next(150, {"key": 1, "value": "z"})]
        xs = scheduler.create_hot_observable(msgs)

        def create() -> Observable[Any]:
            return xs.pipe(ops.max_by(lambda x: x["key"]))

        res = scheduler.start(create=create).messages
        assert res == []

    # def test_MaxBy_Comparer_Empty():
    #     var msgs, res, reverseComparer, scheduler, xs
    #     scheduler = TestScheduler()
    #     msgs = [
    #         on_next(150, {
    #             key: 1,
    #             value: 'z'
    #         }),
    #         on_completed(250)
    #     ]
    #     reverseComparer = function (a, b) {
    #         if (a > b) {
    #             return -1
    #         }
    #         if (a < b) {
    #             return 1
    #         }
    #         return 0
    #     }
    #     xs = scheduler.create_hot_observable(msgs)
    #     res = scheduler.start(create=create)
    #         return xs.max_by(function (x) {
    #             return x.key
    #         }, reverseComparer)
    #     }).messages
    #     self.assertEqual(2, res.length)
    #     self.assertEqual(0, res[0].value.value.length)
    #     assert(res[1].value.kind == 'C' and res[1].time == 250)

    # def test_MaxBy_Comparer_Return():
    #     var msgs, res, reverseComparer, scheduler, xs
    #     scheduler = TestScheduler()
    #     msgs = [
    #         on_next(150, {
    #             key: 1,
    #             value: 'z'
    #         }), on_next(210, {
    #             key: 2,
    #             value: 'a'
    #         }), on_completed(250)
    #     ]
    #     reverseComparer = function (a, b) {
    #         if (a > b) {
    #             return -1
    #         }
    #         if (a < b) {
    #             return 1
    #         }
    #         return 0
    #     }
    #     xs = scheduler.create_hot_observable(msgs)
    #     res = scheduler.start(create=create)
    #         return xs.max_by(function (x) {
    #             return x.key
    #         }, reverseComparer)
    #     }).messages
    #     self.assertEqual(2, res.length)
    #     assert(res[0].value.kind == 'N')
    #     self.assertEqual(1, res[0].value.value.length)
    #     self.assertEqual(2, res[0].value.value[0].key)
    #     self.assertEqual('a', res[0].value.value[0].value)
    #     assert(res[1].value.kind == 'C' and res[1].time == 250)

    # def test_MaxBy_Comparer_Some():
    #     var msgs, res, reverseComparer, scheduler, xs
    #     scheduler = TestScheduler()
    #     msgs = [
    #         on_next(150, {
    #             key: 1,
    #             value: 'z'
    #         }), on_next(210, {
    #             key: 3,
    #             value: 'b'
    #         }), on_next(220, {
    #             key: 4,
    #             value: 'c'
    #         }), on_next(230, {
    #             key: 2,
    #             value: 'a'
    #         }), on_completed(250)
    #     ]
    #     reverseComparer = function (a, b) {
    #         if (a > b) {
    #             return -1
    #         }
    #         if (a < b) {
    #             return 1
    #         }
    #         return 0
    #     }
    #     xs = scheduler.create_hot_observable(msgs)
    #     res = scheduler.start(create=create)
    #         return xs.max_by(function (x) {
    #             return x.key
    #         }, reverseComparer)
    #     }).messages
    #     self.assertEqual(2, res.length)
    #     assert(res[0].value.kind == 'N')
    #     self.assertEqual(1, res[0].value.value.length)
    #     equal(2, res[0].value.value[0].key)
    #     self.assertEqual('a', res[0].value.value[0].value)
    #     assert(res[1].value.kind == 'C' and res[1].time == 250)

    # def test_MaxBy_Comparer_Throw():
    #     var ex, msgs, res, reverseComparer, scheduler, xs
    #     ex = 'ex'
    #     scheduler = TestScheduler()
    #     msgs = [
    #         on_next(150, {
    #             key: 1,
    #             value: 'z'
    #         }), on_error(210, ex)
    #     ]
    #     reverseComparer = function (a, b) {
    #         if (a > b) {
    #             return -1
    #         }
    #         if (a < b) {
    #             return 1
    #         }
    #         return 0
    #     }
    #     xs = scheduler.create_hot_observable(msgs)
    #     res = scheduler.start(create=create)
    #         return xs.max_by(function (x) {
    #             return x.key
    #         }, reverseComparer)
    #     }).messages
    #     assert res == [on_error(210, ex)]

    # def test_MaxBy_Comparer_Never():
    #     var msgs, res, reverseComparer, scheduler, xs
    #     scheduler = TestScheduler()
    #     msgs = [
    #         on_next(150, {
    #             key: 1,
    #             value: 'z'
    #         })
    #     ]
    #     reverseComparer = function (a, b) {
    #         if (a > b) {
    #             return -1
    #         }
    #         if (a < b) {
    #             return 1
    #         }
    #         return 0
    #     }
    #     xs = scheduler.create_hot_observable(msgs)
    #     res = scheduler.start(create=create)
    #         return xs.max_by(function (x) {
    #             return x.key
    #         }, reverseComparer)
    #     }).messages
    #     assert res == []

    # def test_MaxBy_SelectorThrows():
    #     var ex, msgs, res, reverseComparer, scheduler, xs
    #     ex = 'ex'
    #     scheduler = TestScheduler()
    #     msgs = [
    #         on_next(150, {
    #             key: 1,
    #             value: 'z'
    #         }), on_next(210, {
    #             key: 3,
    #             value: 'b'
    #         }), on_next(220, {
    #             key: 2,
    #             value: 'c'
    #         }), on_next(230, {
    #             key: 4,
    #             value: 'a'
    #         }), on_completed(250)
    #     ]
    #     reverseComparer = function (a, b) {
    #         if (a > b) {
    #             return -1
    #         }
    #         if (a < b) {
    #             return 1
    #         }
    #         return 0
    #     }
    #     xs = scheduler.create_hot_observable(msgs)
    #     res = scheduler.start(create=create)
    #         return xs.max_by(function (x) {
    #             throw ex
    #         }, reverseComparer)
    #     }).messages
    #     assert res == [on_error(210, ex)]

    def test_maxby_comparerthrows(self) -> None:
        ex = "ex"
        scheduler = TestScheduler()
        msgs = [
            on_next(150, {"key": 1, "value": "z"}),
            on_next(210, {"key": 3, "value": "b"}),
            on_next(220, {"key": 2, "value": "c"}),
            on_next(230, {"key": 4, "value": "a"}),
            on_completed(250),
        ]

        def reverse_comparer(a: int | str, b: int | str) -> int:
            raise Exception(ex)

        xs = scheduler.create_hot_observable(msgs)

        def key_mapper(x: dict[str, int | str]) -> int | str:
            return x["key"]

        def create() -> Observable[Any]:
            return xs.pipe(
                ops.max_by(key_mapper, cast("Comparer[int | str]", reverse_comparer))
            )

        res = scheduler.start(create=create).messages
        assert res == [on_error(220, ex)]
