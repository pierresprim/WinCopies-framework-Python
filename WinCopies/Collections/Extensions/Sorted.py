from __future__ import annotations

from abc import abstractmethod
from collections.abc import Sequence
from typing import Callable

from WinCopies import IInterface
from WinCopies.Collections.Extensions.Kernel import ITuple, ISortedTuple, ISortedList
from WinCopies.Typing.Pairing import DualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class ISortOrder(IInterface):
    """The order in which the items of a sorted tuple stand."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def TryBisect[T](self, items: ITuple[T], bisect: Callable[[Sequence[T], bool], DualValueBool[int]|None], right: bool) -> DualValueBool[int]|None:
        """
        Bisects a tuple sorted in this order.

        Args:
            items: The tuple to bisect.
            bisect: Bisects a sequence in ascending order, on its right bound if its second argument is True, and on its left bound otherwise.
            right: True for the right bound in items, False for the left one.

        Returns:
            - The bound found, as a position in items, and whether the item is there.
            - None: bisect returned None."""
        ...

    @abstractmethod
    def Reverse(self) -> ISortOrder:
        """Returns the reverse order."""
        ...

class IImmutableSortedTupleProvider[TItem, TCollection](IInterface):
    """Creates the immutable sorted tuple, of type TCollection, of a collection that is sorted by construction."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetInnerSequence(self) -> Sequence[TItem]:
        """Returns the sequence that holds the items, in ascending order."""
        ...

    @abstractmethod
    def _CreateImmutableSortedTuple(self) -> TCollection:
        """Creates an immutable sorted tuple of the items that _GetInnerSequence returns."""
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