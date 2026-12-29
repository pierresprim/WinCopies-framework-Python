from abc import abstractmethod
from collections.abc import Sequence

from WinCopies import IInterface
from WinCopies.Collections.Extensions.Kernel import ISortedTuple, ISortedList
from WinCopies.Typing.Pairing import DualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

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