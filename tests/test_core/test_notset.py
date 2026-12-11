from reactivex.internal.utils import NotSet


def test_notset_compares_by_identity() -> None:
    a = NotSet()
    b = NotSet()
    assert a == a
    assert a != b
    assert a != "NotSet"


def test_notset_is_hashable() -> None:
    a = NotSet()
    b = NotSet()
    assert len({a, b, a}) == 2
    assert {a: 1}[a] == 1
