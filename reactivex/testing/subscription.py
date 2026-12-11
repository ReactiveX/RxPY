import sys
from typing import Any


class Subscription:
    def __init__(self, start: float, end: float | None = None) -> None:
        self.subscribe = start
        self.unsubscribe = end or sys.maxsize

    def equals(self, other: Any) -> bool:
        return (
            self.subscribe == other.subscribe and self.unsubscribe == other.unsubscribe
        )

    def __eq__(self, other: Any) -> bool:
        return self.equals(other)

    def __repr__(self) -> str:
        return str(self)

    def __str__(self) -> str:
        unsubscribe = (
            "Infinite" if self.unsubscribe == sys.maxsize else self.unsubscribe
        )
        return f"({self.subscribe}, {unsubscribe})"
