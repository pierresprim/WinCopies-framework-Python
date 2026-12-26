from __future__ import annotations

from abc import abstractmethod
from collections.abc import Sequence
from typing import Callable

from WinCopies import IInterface
from WinCopies.Collections.Extensions.Kernel import ITuple, ISortedTuple, ISortedList
from WinCopies.Typing.Pairing import DualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class ISortOrder(IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def TryBisect[T](self, items: ITuple[T], bisect: Callable[[Sequence[T], bool], DualValueBool[int]|None], right: bool) -> DualValueBool[int]|None:
        ...

    @abstractmethod
    def Reverse(self) -> ISortOrder:
        ...

class IImmutableSortedTupleProvider[TItem, TCollection](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetInnerSequence(self) -> Sequence[TItem]:
        ...

    @abstractmethod
    def _CreateImmutableSortedTuple(self) -> TCollection:
        ...

class ISortedTupleCollectionAbstract(IInterface):
    def __init__(self) -> None: super().__init__()

    @staticmethod
    def _Bisect(index: DualValueBool[int]|None) -> DualValueBool[int]:
        assert index is not None

        return index

    @staticmethod
    def _FindIndex(index: DualValueBool[int]|None, right: bool) -> int:
        return ((index.GetKey() - 1) if right else index.GetKey()) if (index := ISortedTupleCollectionAbstract._Bisect(index)).GetValue() else -1
class ISortedTupleCollectionBase[T: SupportsEqualityAndRichComparison](ISortedTuple[T], ISortedTupleCollectionAbstract):
    def __init__(self) -> None: super().__init__()
class ISortedTupleCollection[TItem: SupportsEqualityAndRichComparison, TCollection](ISortedTupleCollectionBase[TItem], IImmutableSortedTupleProvider[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()

class ISortedListCollection[TItem: SupportsEqualityAndRichComparison, TCollection](ISortedList[TItem], ISortedTupleCollection[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()