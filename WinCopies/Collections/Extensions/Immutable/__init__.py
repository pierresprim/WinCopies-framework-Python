from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Iterator, Sequence as _Sequence
from operator import index as _index
from typing import final, cast, SupportsIndex

from WinCopies.Collections.Core import Mutability
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider
from WinCopies.Collections.Core.Enumeration import TupleEnumerator, ResumableTupleEnumerator
from WinCopies.Collections.Enumeration.Core import IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions.Kernel import ICollectionSource, ITuple, IEquatableTuple, SequenceAbstract, AreTuplesEqual, GetTupleString
from WinCopies.Collections.Extensions.Sorted import ISortedTupleCollectionBase
from WinCopies.Collections.Loop import AreEquals
from WinCopies.Collections.Util import CreateTuple, FindIndex, FindLastIndex, TryBisect, TryBisectWithKey

from WinCopies.Typing import INullable, GetNullable, GetNullValue
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Comparison import EquatableProtocol
from WinCopies.Typing.Delegate import EqualityComparison, Method, Function, Converter, IFunction, ValueFunctionUpdater
from WinCopies.Typing.Pairing import DualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class _SequenceAbstract[T](SequenceAbstract[T], ITuple[T]):
    def __init__(self) -> None: super().__init__()

@final
class _ImmutableTupleUpdater[T](ValueFunctionUpdater[T]):
    def __init__(self, factory: Function[T], updater: Method[IFunction[T]]) -> None:
        super().__init__(updater)

        self.__factory: Function[T] = factory

    def _GetValue(self) -> T: return self.__factory()

class ImmutableTupleAbstract[TItem](_SequenceAbstract[TItem], IReadOnlyCursorProvider[TItem], ICollectionSource):
    """What an immutable tuple and its reversed view have in common: neither can change, whatever the order in which it reads its items."""

    def __init__(self) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func

        super().__init__()

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[TItem]] = self._CreateCursorProvider(update) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[TItem]]: return self.__cursorProvider

    @final
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    @final
    def TryGetSourceMutability(self) -> Mutability|None: return None

    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]: return TupleEnumerator(self)
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[TItem]: return ResumableTupleEnumerator(self)

class ImmutableTupleBase[TItem, TCollection](ImmutableTupleAbstract[TItem]):
    """
    Holds the container of the items of an immutable tuple, and reads it.

    Its reversed view, of type TCollection, is created when it is first asked for, then kept.

    Args:
        items: The container of the items, which is held as it is, and which nothing may change any more.
    """
    def __init__(self, items: _Sequence[TItem]) -> None:
        def update(func: IFunction[TCollection]) -> None: self.__reversed = func

        super().__init__()

        self.__items: _Sequence[TItem] = items
        self.__reversed: IFunction[TCollection] = _ImmutableTupleUpdater(self._CreateReversedView, update) # type: ignore[no-redef]

    @abstractmethod
    def _CreateReversedView(self) -> TCollection:
        """Creates the view that reads this tuple backwards, and whose reversed form is this tuple."""
        ...

    @final
    def _GetItems(self) -> _Sequence[TItem]:
        return self.__items

    @final
    def _GetItem(self, index: SupportsIndex|slice) -> TItem|_Sequence[TItem]: return CreateTuple(self._GetItems()[index]) if isinstance(index, slice) else self._GetItems()[_index(index)]

    @final
    def IsTracked(self) -> bool: return True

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
    def _TryGetReversedIterator(self) -> Iterator[TItem]: return reversed(self._GetItems())

    @final
    def ToString(self) -> str: return GetTupleString(self._GetItems(), self.GetMutability())

    @final
    def _FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None) -> int: return FindIndex(self._GetItems(), item, predicate)
    @final
    def _FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None) -> int: return FindLastIndex(self._GetItems(), item, predicate)

    @final
    def _AsReversed(self) -> TCollection: return self.__reversed.GetValue()

    def AsSequence(self) -> _Sequence[TItem]:
        """
        Returns this tuple as a Python sequence.

        Returns:
            This tuple, so that its container is not exposed, unless a derived class holds one that cannot be changed."""
        return self

class ImmutableTupleCollection[TItem, TCollection](ImmutableTupleBase[TItem, TCollection]):
    """An immutable tuple whose searches read its items one after the other, and whose slices are created by _CreateImmutableTuple."""

    def __init__(self, items: _Sequence[TItem]) -> None: super().__init__(items)

    @abstractmethod
    def _CreateImmutableTuple(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem]) -> TCollection:
        """
        Creates an immutable tuple of the given items.

        Args:
            items: The items of the tuple.

        Returns:
            The immutable tuple created."""
        ...
    
    @final
    def _SliceAt(self, key: slice) -> TCollection: return self._CreateImmutableTuple(self._GetItems()[key])

    @final
    def FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._FindFirstIndex(item, predicate)
    @final
    def FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._FindLastIndex(item, predicate)
class ImmutableTuple[TItem, TCollection](ImmutableTupleCollection[TItem, TCollection]):
    """
    An immutable tuple that holds its items in a Python tuple.

    Args:
        items: The items, shared if they are a Python tuple, and copied otherwise.
    """
    def __init__(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem]) -> None: super().__init__(CreateTuple(items))

    @final
    def AsSequence(self) -> _Sequence[TItem]: return self._GetItems()

class ImmutableEquatableTupleCollection[TItem: EquatableProtocol, TCollection, TTuple](ImmutableTupleCollection[TItem, TCollection], IEquatableTuple[TItem]):
    """An immutable tuple that compares by its items, and whose plain form, of type TTuple, is created when it is first asked for, then kept."""

    def __init__(self, items: _Sequence[TItem]) -> None:
        def update(func: IFunction[TTuple]) -> None: self.__immutable = func

        super().__init__(items)

        self.__immutable: IFunction[TTuple] = _ImmutableTupleUpdater(lambda: self._CreateTuple(self._GetItems()), update) # type: ignore[no-redef]

    @abstractmethod
    def _CreateTuple(self, items: _Sequence[TItem]) -> TTuple:
        """
        Creates the plain form of this tuple.

        Args:
            items: The items of this tuple.

        Returns:
            The plain immutable tuple created."""
        ...

    @final
    def Equals(self, item: object) -> bool:
        # Python compares two tuples, or two lists, by their items, but a list never equals a tuple.
        def equals(x: _Sequence[TItem], y: _Sequence[TItem]) -> bool: return x == y if (isinstance(x, tuple) and isinstance(y, tuple)) or (isinstance(x, list) and isinstance(y, list)) else AreEquals(x, y)

        return (self is item or equals(self._GetItems(), cast(_Sequence[TItem], item._GetItems()))) if isinstance(item, ImmutableEquatableTupleCollection) else (self._GetItems() is item or AreTuplesEqual(self, item))
    
    @final
    def _ToImmutable(self) -> TTuple: return self.__immutable.GetValue()
class ImmutableEquatableTuple[TItem: EquatableProtocol, TCollection, TTuple](ImmutableEquatableTupleCollection[TItem, TCollection, TTuple]):
    """
    An immutable tuple that compares by its items, and holds them in a Python tuple.

    Args:
        items: The items, shared if they are a Python tuple, and copied otherwise.
    """
    def __init__(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem]) -> None: super().__init__(CreateTuple(items))

    @final
    def AsSequence(self) -> _Sequence[TItem]: return self._GetItems()

class ImmutableSortedTupleCollection[TItem: SupportsEqualityAndRichComparison, TCollection, TTuple](ImmutableTupleBase[TItem, TCollection], ISortedTupleCollectionBase[TItem]):
    """
    An immutable tuple whose items stand in ascending order, and which is searched by bisection. Its plain form, of type TTuple, is created when it is first asked for, then kept.

    Args:
        items: The container of the items, already in ascending order, which is not checked.
    """
    def __init__(self, items: _Sequence[TItem]) -> None:
        def update(func: IFunction[TTuple]) -> None: self.__immutable = func

        super().__init__(items)

        self.__immutable: IFunction[TTuple] = _ImmutableTupleUpdater(lambda: self._CreateTuple(self._GetItems()), update) # type: ignore[no-redef]

    @abstractmethod
    def _CreateTuple(self, items: _Sequence[TItem]) -> TTuple:
        """
        Creates the plain form of this tuple.

        Args:
            items: The items of this tuple.

        Returns:
            The plain immutable tuple created."""
        ...
    
    @final
    def FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._FindIndex(self.TryBisect(item), False) if predicate is None else self._FindFirstIndex(item, predicate)
    @final
    def FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._FindIndex(self.TryBisect(item, True), True) if predicate is None else self._FindLastIndex(item, predicate)

    @final
    def TryBisect(self, item: TItem, right: bool = False) -> DualValueBool[int]: return self._Bisect(TryBisect(self._GetItems(), item, right))
    @final
    def TryBisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[TItem, U], right: bool = False) -> DualValueBool[int]: return self._Bisect(TryBisectWithKey(self._GetItems(), item, converter, right))
    
    @final
    def _ToImmutable(self) -> TTuple: return self.__immutable.GetValue()
class ImmutableSortedTuple[TItem: SupportsEqualityAndRichComparison, TCollection, TTuple](ImmutableSortedTupleCollection[TItem, TCollection, TTuple]):
    """
    An immutable sorted tuple that holds its items in a Python tuple.

    Args:
        items: The items, already in ascending order, which is not checked. They are shared if they are a Python tuple, and copied otherwise.
    """
    def __init__(self, items: ReadOnlyArray[TItem]|_Sequence[TItem]|Iterable[TItem]) -> None: super().__init__(CreateTuple(items))

    @final
    def AsSequence(self) -> _Sequence[TItem]: return self._GetItems()