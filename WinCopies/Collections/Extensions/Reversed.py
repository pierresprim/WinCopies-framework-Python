from abc import abstractmethod
from typing import final

from WinCopies.Collections.Core import ISortedTupleBase
from WinCopies.Collections.Extensions.Kernel import ITuple
from WinCopies.Collections.Util import ReverseFoundIndex
from WinCopies.Typing import INullable
from WinCopies.Typing.Delegate import Converter, EqualityComparison
from WinCopies.Typing.Pairing import DualValueBool, CreateDualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class IReversedTuple[T](ITuple[T]):
    """A tuple that reads another one backwards."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetInnerTuple(self) -> ITuple[T]:
        """Returns the tuple that this one reads backwards."""
        ...

    @final
    def IsTracked(self) -> bool: return self._GetInnerTuple().IsTracked()
    
    @final
    def GetCount(self) -> int: return self._GetInnerTuple().GetCount()
    
    @final
    def TryGetValue(self, key: int) -> INullable[T]: return self._GetInnerTuple().TryGetValue(self.ReverseIndex(key))
    
    @final
    def Contains(self, value: T|object) -> bool: return self._GetInnerTuple().Contains(value)
    
    @final
    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return ReverseFoundIndex(self._GetInnerTuple().FindLastIndex(item, predicate), self.GetCount())
    @final
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return ReverseFoundIndex(self._GetInnerTuple().FindFirstIndex(item, predicate), self.GetCount())

class IReversedSortedTuple[T: SupportsEqualityAndRichComparison](ISortedTupleBase[T]):
    """A sorted tuple that reads another one backwards, and bisects through it."""

    def __init__(self) -> None: super().__init__()

    @final
    def __TryBisect(self, result: DualValueBool[int]) -> DualValueBool[int]:
        return CreateDualValueBool(self.GetCount() - result.GetKey(), result.GetValue())

    @abstractmethod
    def _GetInnerSequence(self) -> ISortedTupleBase[T]:
        """Returns the sorted tuple that this one reads backwards."""
        ...

    @final
    def TryBisect(self, item: T, right: bool = False) -> DualValueBool[int]: return self.__TryBisect(self._GetInnerSequence().TryBisect(item, not right))
    @final
    def TryBisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[T, U], right: bool = False) -> DualValueBool[int]: return self.__TryBisect(self._GetInnerSequence().TryBisectWithKey(item, converter, not right))