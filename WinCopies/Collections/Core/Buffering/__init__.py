from __future__ import annotations

from abc import abstractmethod

from WinCopies import IInterface
from WinCopies.Collections.Core import ITuple as _ITuple, IList as _IList
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable
from WinCopies.Collections.Linked.Singly import IReadOnlyCountableEnumerableQueue, IReadOnlyCountableEnumerableStack, ICountableEnumerableQueue, ICountableEnumerableStack

class ITuple[T](_ITuple[T], ICountableEnumerable[T]):
    def __init__(self) -> None: super().__init__()
class IList[T](ITuple[T], _IList[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsReversed(self) -> IList[T]:
        ...

class IReadOnlyLinkedCursorProvider[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsQueuedCursor(self) -> IReadOnlyCountableEnumerableQueue[T]:
        ...
    @abstractmethod
    def AsStackedCursor(self) -> IReadOnlyCountableEnumerableStack[T]:
        ...
class ILinkedCursorProvider[T](IReadOnlyLinkedCursorProvider[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsQueuedCursor(self) -> ICountableEnumerableQueue[T]:
        ...
    @abstractmethod
    def AsStackedCursor(self) -> ICountableEnumerableStack[T]:
        ...