from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Iterator, Sequence as _Sequence
from typing import final, Callable, SupportsIndex

from WinCopies import Abstract

from WinCopies.Collections import ReadOnlyArray
from WinCopies.Collections.Core import Mutability
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider
from WinCopies.Collections.Core.Enumeration import TupleEnumerator, ResumableTupleEnumerator
from WinCopies.Collections.Enumeration.Core import IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions.Kernel import ICollectionSource, ITuple, IEquatableTuple, SequenceAbstract, AreTuplesEqual
from WinCopies.Collections.Extensions.Sorted import ISortOrder, ISortedTupleCollectionBase
from WinCopies.Collections.Util import CreateTuple, FindIndex, FindLastIndex, TryBisect, TryBisectWithKey

from WinCopies.Typing import INullable, GetNullable, GetNullValue
from WinCopies.Typing.Comparison import EquatableProtocol
from WinCopies.Typing.Delegate import EqualityComparison, Method, Function, Converter, IFunction, ValueFunction, ValueFunctionUpdater
from WinCopies.Typing.Pairing import DualValueBool, CreateDualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class _SequenceAbstract[T](SequenceAbstract[T], ITuple[T]):
    def __init__(self) -> None: super().__init__()

@final
class _ImmutableTupleUpdater[T](ValueFunctionUpdater[T]):
    def __init__(self, factory: Function[T], updater: Method[IFunction[T]]) -> None:
        super().__init__(updater)

        self.__factory: Function[T] = factory

    def _GetValue(self) -> T: return self.__factory()

class ImmutableTupleBase[TItem, TCollection](_SequenceAbstract[TItem], IReadOnlyCursorProvider[TItem], ICollectionSource):
    """
    Holds the items of an immutable tuple in a Python tuple, and reads them.

    Its reversed form, of type TCollection, is created when it is first asked for, then kept.

    Args:
        items: The items, shared if they are a Python tuple, and copied otherwise.
        reversed: The reversed form of this tuple, or None to create it once needed.
    """
    def __init__(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem], reversed: TCollection|None = None) -> None:
        def updateReversed(func: IFunction[TCollection]) -> None: self.__reversed = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func

        super().__init__()

        self.__items: ReadOnlyArray[TItem] = CreateTuple(items)
        self.__reversed: IFunction[TCollection] = _ImmutableTupleUpdater[TCollection](lambda: self._ToReversed(self._GetItems()[::-1]), updateReversed) if reversed is None else ValueFunction[TCollection](reversed) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[TItem]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    @final
    def _GetItems(self) -> ReadOnlyArray[TItem]:
        return self.__items

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[TItem]]: return self.__cursorProvider

    @final
    def _GetItem(self, index: SupportsIndex|slice) -> TItem|_Sequence[TItem]: return self._GetItems()[index]

    @abstractmethod
    def _AsCollection(self) -> TCollection:
        """Returns this tuple, as a TCollection."""
        ...

    @final
    def IsTracked(self) -> bool: return True

    @final
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    @final
    def TryGetSourceMutability(self) -> Mutability|None: return None

    @final
    def GetCount(self) -> int: return len(self._GetItems())

    @final
    def Contains(self, value: TItem|object) -> bool: return value in self._GetItems()

    @final
    def TryGetValue(self, key: int) -> INullable[TItem]: return GetNullable(self._GetItems()[key]) if self.ValidateIndex(key) else GetNullValue()

    # Nothing can change the items during a loop, so that Python iterates them directly, without an enumerator, which is there to detect such a change.
    @final
    def _TryGetIterator(self) -> Iterator[TItem]: return iter(self._GetItems())

    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]: return TupleEnumerator[TItem](self)
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[TItem]: return ResumableTupleEnumerator[TItem](self)

    @final
    def ToString(self) -> str: return str(self._GetItems())

    @final
    def _FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None) -> int: return FindIndex(self._GetItems(), item, predicate)
    @final
    def _FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None) -> int: return FindLastIndex(self._GetItems(), item, predicate)

    @abstractmethod
    def _ToReversed(self, items: ReadOnlyArray[TItem]) -> TCollection:
        """
        Creates the reversed form of this tuple, which holds its items in its own order and whose reversed form is this tuple.

        Args:
            items: The items of this tuple, in reverse order.

        Returns:
            The reversed form of this tuple."""
        ...
    @final
    def _AsReversed(self) -> TCollection: return self.__reversed.GetValue()

    @final
    def AsSequence(self) -> _Sequence[TItem]: return self._GetItems()

class ImmutableTuple[TItem, TCollection](ImmutableTupleBase[TItem, TCollection]):
    """An immutable tuple whose searches read its items one after the other, and whose slices and reversed form are created by _CreateImmutableTuple."""

    def __init__(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem], reversed: TCollection|None = None) -> None: super().__init__(items, reversed)

    @abstractmethod
    def _CreateImmutableTuple(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem], reversed: TCollection|None = None) -> TCollection:
        """
        Creates an immutable tuple of the type of this one.

        Args:
            items: The items of the tuple.
            reversed: The reversed form of the tuple, or None to have the tuple create it once needed.

        Returns:
            The immutable tuple created."""
        ...
    
    @final
    def _SliceAt(self, key: slice) -> TCollection: return self._CreateImmutableTuple(self._GetItems()[key])

    @final
    def _ToReversed(self, items: ReadOnlyArray[TItem]) -> TCollection: return self._CreateImmutableTuple(items, self._AsCollection())

    @final
    def FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._FindFirstIndex(item, predicate)
    @final
    def FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._FindLastIndex(item, predicate)
class ImmutableEquatableTuple[TItem: EquatableProtocol, TCollection, TTuple](ImmutableTuple[TItem, TCollection], IEquatableTuple[TItem]):
    """An immutable tuple that compares by its items, and whose plain form, of type TTuple, is created when it is first asked for, then kept."""

    def __init__(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem], reversed: TCollection|None = None) -> None:
        def update(func: IFunction[TTuple]) -> None: self.__immutable = func

        super().__init__(items, reversed)

        self.__immutable: IFunction[TTuple] = _ImmutableTupleUpdater[TTuple](lambda: self._CreateTuple(self._GetItems()), update) # type: ignore[no-redef]

    @abstractmethod
    def _CreateTuple(self, items: ReadOnlyArray[TItem]) -> TTuple:
        """
        Creates the plain form of this tuple.

        Args:
            items: The items of this tuple.

        Returns:
            The plain immutable tuple created."""
        ...

    @final
    def Equals(self, item: object) -> bool: return (self is item or self._GetItems() == item._GetItems()) if isinstance(item, ImmutableEquatableTuple) else (self._GetItems() is item or AreTuplesEqual(self, item))
    
    @final
    def _ToImmutable(self) -> TTuple: return self.__immutable.GetValue()

@final
class __AscendingOrder(Abstract, ISortOrder):
    def __init__(self) -> None: super().__init__()

    def TryBisect[T](self, items: ITuple[T], bisect: Callable[[_Sequence[T], bool], DualValueBool[int]|None], right: bool) -> DualValueBool[int]|None: return bisect(items.AsSequence(), right)

    def Reverse(self) -> ISortOrder: return _GetDescendingOrder()
@final
class __DescendingOrder(Abstract, ISortOrder):
    def __init__(self) -> None: super().__init__()

    # A descending tuple bisects its ascending reversed form, and answers in its own positions: its left
    # bound is the count minus the right bound of the ascending form, and the reverse.
    def TryBisect[T](self, items: ITuple[T], bisect: Callable[[_Sequence[T], bool], DualValueBool[int]|None], right: bool) -> DualValueBool[int]|None:
        result: DualValueBool[int]|None = bisect(items.AsReversed().AsSequence(), not right)

        return None if result is None else CreateDualValueBool(items.GetCount() - result.GetKey(), result.GetValue())

    def Reverse(self) -> ISortOrder: return _GetAscendingOrder()

__ascendingOrder: ISortOrder = __AscendingOrder()
__descendingOrder: ISortOrder = __DescendingOrder()

def _GetAscendingOrder() -> ISortOrder: return __ascendingOrder
def _GetDescendingOrder() -> ISortOrder: return __descendingOrder

class ImmutableSortedTuple[TItem: SupportsEqualityAndRichComparison, TCollection, TTuple](ImmutableTupleBase[TItem, TCollection], ISortedTupleCollectionBase[TItem]):
    """
    An immutable tuple whose items stand in a sort order, and which is searched by bisection. Its plain form, of type TTuple, is created when it is first asked for, then kept.

    Args:
        items: The items, already in the given order, which is not checked.
        reversed: The reversed form of this tuple, or None to create it once needed.
        order: The order in which the items stand, or None for the ascending order.
    """
    def __init__(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem], reversed: TCollection|None = None, order: ISortOrder|None = None) -> None:
        def update(func: IFunction[TTuple]) -> None: self.__immutable = func

        super().__init__(items, reversed)

        self.__order: ISortOrder = _GetAscendingOrder() if order is None else order
        self.__immutable: IFunction[TTuple] = _ImmutableTupleUpdater[TTuple](lambda: self._CreateTuple(self._GetItems()), update) # type: ignore[no-redef]

    @final
    def __TryBisect(self, bisect: Callable[[_Sequence[TItem], bool], DualValueBool[int]|None], right: bool) -> DualValueBool[int]: return self._Bisect(self.__order.TryBisect(self, bisect, right))
    
    @abstractmethod
    def _CreateTuple(self, items: ReadOnlyArray[TItem]) -> TTuple:
        """
        Creates the plain form of this tuple.

        Args:
            items: The items of this tuple.

        Returns:
            The plain immutable tuple created."""
        ...
    @abstractmethod
    def _CreateImmutableSortedTuple(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem], reversed: TCollection|None = None, order: ISortOrder|None = None) -> TCollection:
        """
        Creates an immutable sorted tuple of the type of this one.

        Args:
            items: The items of the tuple, already in the given order.
            reversed: The reversed form of the tuple, or None to have the tuple create it once needed.
            order: The order in which the items stand, or None for the ascending order.

        Returns:
            The immutable sorted tuple created."""
        ...
    
    @final
    def _SliceAt(self, key: slice) -> TCollection: return self._CreateImmutableSortedTuple(self._GetItems()[key], None, self.__order.Reverse() if key.step is not None and key.step < 0 else self.__order)

    @final
    def _ToReversed(self, items: ReadOnlyArray[TItem]) -> TCollection: return self._CreateImmutableSortedTuple(items, self._AsCollection(), self.__order.Reverse())

    @final
    def FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._FindIndex(self.TryBisect(item), False) if predicate is None else self._FindFirstIndex(item, predicate)
    @final
    def FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._FindIndex(self.TryBisect(item, True), True) if predicate is None else self._FindLastIndex(item, predicate)

    @final
    def TryBisect(self, item: TItem, right: bool = False) -> DualValueBool[int]: return self.__TryBisect(lambda items, right: TryBisect(items, item, right), right)
    @final
    def TryBisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[TItem, U], right: bool = False) -> DualValueBool[int]: return self.__TryBisect(lambda items, right: TryBisectWithKey(items, item, converter, right), right)
    
    @final
    def _ToImmutable(self) -> TTuple: return self.__immutable.GetValue()