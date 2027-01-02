from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Sequence
from typing import cast, overload, final, SupportsIndex

from WinCopies import IInterface, IStringable, Abstract

from WinCopies.Collections.Core import (Mutability, IGetter, ISetter,
                                        IEquatableTuple as IEquatableTupleBase, IHashableTuple as IHashableTupleBase,
                                        IArray as IArrayAbstract,
                                        IListBase as IListAbstractBase,
                                        ISortedTuple as ISortedTupleBase, ISortedList as ISortedListBase)
from WinCopies.Collections.Core.Buffering import (ITuple as _ITuple,  IList as _IList,
                                                  IReadOnlyLinkedCursorProvider, ILinkedCursorProvider)
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEquatableEnumerable, IHashableEnumerable, IReversableCountableEnumerable
from WinCopies.Collections.Enumeration.Resumable import IResumableCountableEnumerable
from WinCopies.Collections.Extensions import ISequence, IMutableSequence, ReadOnlySequence
from WinCopies.Collections.Loop import AreEquals, DoForEachAndFirst

from WinCopies.IO.Stream import IMemoryTextStream, MemoryTextStream

from WinCopies.Typing import INullable, GetNullable, GetNullValue
from WinCopies.Typing.Comparison import EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Method, Converter
from WinCopies.Typing.Object import IItem
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

def _GetCollectionString[T](items: Iterable[T], opening: str, closing: str, converter: Converter[T, str] = repr, preserveTuple: bool = False) -> str:
    def enumerate() -> None:
        action: Method[T]|None = None

        def __write(item: T) -> None:
            def ___write(item: T) -> None:
                nonlocal action
                
                stream.Write(' ')

                _write(item)

                action = write

            nonlocal action

            _write(item)
            
            stream.Write(',')

            action = ___write

        action = __write
        
        for item in items: action(item)

    def _write(item: T) -> None: stream.Write(converter(item))
    def write(item: T) -> None:
        stream.Write(", ")

        _write(item)

    stream: IMemoryTextStream = MemoryTextStream()
    result: str = ''

    with stream:
        stream.Open()

        stream.Write(opening)

        enumerate() if preserveTuple else DoForEachAndFirst(items, _write, write)

        stream.Write(closing)

        result = stream.ToString()

    return result

def GetCollectionString[T](items: Iterable[T], opening: str, closing: str, converter: Converter[T, str] = repr) -> str:
    return _GetCollectionString(items, opening, closing, converter)
def GetTupleString[T](items: Iterable[T], mutability: Mutability) -> str:
    return _GetCollectionString(items, '(', ')', preserveTuple=True) if mutability == Mutability.ReadOnly else _GetCollectionString(items, '[', ']')

# Equality in the order a tuple renders, the rule of equatable and hashable tuples alike: a view
# compares what it reads, not what its source holds.
def AreTuplesEqual[T](items: ITuple[T], item: object) -> bool:
    if items is item: return True
    
    match item:
        case IEquatableTuple(): return AreEquals(items, item)
        case IEquatableTupleBase(): return item.Equals(items)
        
        case _: return False

class ICollectionSource(IInterface):
    """An object that a collection can read, and that tells whether every write of what it reads goes through the framework."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def IsTracked(self) -> bool:
        """
        Returns whether every write of what this object reads goes through the framework, so that its collection monitors see it.

        Returns:
            True if what this object reads cannot change, or changes only through the framework, and False otherwise."""
        ...

class ITupleBase[T](_ITuple[T]):
    """The base of the tuples of this module, which gives their immutable view."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsImmutable(self) -> ITuple[T]:
        ...
class ITuple[T](ITupleBase[T], ISequence[T], IReversableCountableEnumerable[T], IResumableCountableEnumerable[T], IReadOnlyLinkedCursorProvider[T], ICollectionSource, IStringable):
    """A tuple that can be read, sliced, reversed and viewed, and that promises neither immutable copies nor collection monitors."""

    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> ITuple[T]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> ITuple[T]:
        ...
    
    @abstractmethod
    def SliceAt(self, key: slice, start: int = 0) -> ITuple[T]:
        ...

class IEquatableTuple[T: EquatableProtocol](IEquatableTupleBase[T], IEquatableEnumerable[T], ITuple[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsReversed(self) -> IEquatableTuple[T]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> IEquatableTuple[T]:
        ...
    
    @abstractmethod
    def AsImmutable(self) -> IEquatableTuple[T]:
        ...

    @abstractmethod
    def SliceAt(self, key: slice, start: int = 0) -> IEquatableTuple[T]:
        ...
class IHashableTuple[T: HashableProtocol](IHashableTupleBase[T], IEquatableTuple[T], IHashableEnumerable[T], IItem):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsReversed(self) -> IHashableTuple[T]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> IHashableTuple[T]:
        ...
    
    @abstractmethod
    def AsImmutable(self) -> IHashableTuple[T]:
        ...
    
    @abstractmethod
    def SliceAt(self, key: slice, start: int = 0) -> IHashableTuple[T]:
        ...

class ISequenceEquatableTuple[T: EquatableProtocol](IEquatableTuple[T]):
    """An equatable tuple that gives the Python sequence of its items, by which it compares."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetItems(self) -> Sequence[T]:
        """Gets the Python sequence of the items of this tuple."""
        ...

    def Equals(self, item: object) -> bool:
        # Python compares two tuples, or two lists, by their items, but a list never equals a tuple.
        def equals(x: Sequence[T], y: Sequence[T]) -> bool: return x == y if (isinstance(x, tuple) and isinstance(y, tuple)) or (isinstance(x, list) and isinstance(y, list)) else AreEquals(x, y)

        return (self is item or equals(self._GetItems(), cast(Sequence[T], item._GetItems()))) if isinstance(item, ISequenceEquatableTuple) else (self._GetItems() is item or AreTuplesEqual(self, item))

class IArray[T](ITuple[T], IArrayAbstract[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> IArray[T]:
        ...
    
    @abstractmethod
    def SliceAt(self, key: slice, start: int = 0) -> IArray[T]:
        ...

class IListBase[T](ITuple[T], IListAbstractBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def SliceAt(self, key: slice, start: int = 0) -> IListBase[T]:
        ...

    @abstractmethod
    def AsReversed(self) -> IListBase[T]:
        ...
class IList[T](_IList[T], IArray[T], IListBase[T], IMutableSequence[T], ILinkedCursorProvider[T]):
    def __init__(self) -> None: super().__init__()
    
    # Asked before anything is written, because a span replacement cannot be taken back: the
    # removal that frees the positions runs first, so a refusal arriving after it has already
    # destroyed what it took -- measured on a sized list, where l[1:3] = (7, 8, 9) left [0, 3]
    # of [0, 1, 2, 3]. Undoing it is no answer either, since the restoration would go back
    # through TryInsertRange, the very member whose refusal triggered it, and its success is a
    # property of one container rather than of this contract.
    #
    # The positions say what leaves: a container holding an invariant over its content judges
    # the arriving items against what remains, not against what it still holds -- which is why
    # l[1:3] = (3, 9) is legitimate on an ordered set that already holds that 3 inside the span.
    # They are this container's own positions, each valid and none twice: a view that numbers
    # its items otherwise translates them before asking. The question is the content the write
    # leaves behind, not where the items land, so the positions come in no promised order and
    # are not paired with the items, and a span of no positions -- a pure insertion -- says
    # nothing of where it inserts.
    #
    # Asked with throwOnError, a refusal raises the error of its cause instead of answering
    # False -- the error the container's other routes raise for that cause -- since only the
    # container knows why it refuses, and a route that writes owes its caller the reason.
    #
    # No default answer. One that said True would reopen the defect, silently, for every
    # constrained container that forgot to narrow it -- which is exactly how the reversal hook
    # came to be a no-op that a whole commit did not notice.
    @abstractmethod
    def CanSetRange(self, indices: ICountableEnumerable[int], items: ICountableEnumerable[T], throwOnError: bool = False) -> bool:
        ...
    
    @abstractmethod
    def AsFixedSize(self) -> IArray[T]:
        ...
    
    @abstractmethod
    def AsReversed(self) -> IList[T]:
        ...
    
    @abstractmethod
    def SliceAt(self, key: slice, start: int = 0) -> IList[T]:
        ...

class ISortedTuple[T: SupportsEqualityAndRichComparison](ITuple[T], ISortedTupleBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @overload
    def SliceAt(self, key: slice) -> ISortedTuple[T]: ...
    @overload
    def SliceAt(self, key: slice, start: int = 0) -> ITuple[T]: ...
    
    @abstractmethod
    def SliceAt(self, key: slice, start: int = 0) -> ITuple[T]:
        """
        Returns a sorted tuple of the items that the given slice selects, in the order of the selection, or a plain tuple of them if they are read from another position than the first one.

        Args:
            key: The slice that selects the items.
            start: The position in this tuple from which key counts. The items are read from it to the last one, then from the first one, so that they can be out of order. It is reduced modulo the count of this tuple, and is 0 if this tuple is empty.

        Returns:
            - A sorted tuple of the selected items, in the order of the selection, if start is 0. It is sorted in the order of this tuple if the step of key is positive or None, and in the reverse order if it is negative.
            - Otherwise, a tuple of the selected items, in the order of the selection.

        Raises:
            ValueError: If the step of key is 0."""
        ...
    
    @abstractmethod
    def AsReversed(self) -> ISortedTuple[T]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> ISortedTuple[T]:
        ...

    @abstractmethod
    def AsImmutable(self) -> ISortedTuple[T]:
        ...
class ISortedList[T: SupportsEqualityAndRichComparison](IListBase[T], ISortedTuple[T], ISortedListBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @overload
    def SliceAt(self, key: slice) -> ISortedList[T]: ...
    @overload
    def SliceAt(self, key: slice, start: int = 0) -> IListBase[T]: ...
    
    @abstractmethod
    def SliceAt(self, key: slice, start: int = 0) -> IListBase[T]:
        ...
    
    @abstractmethod
    def AsReversed(self) -> ISortedList[T]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> ISortedTuple[T]:
        ...

class ISizedList[T](IList[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetMaxLength(self) -> int:
        ...
    
    @abstractmethod
    def ValidateLength(self, count: int) -> bool:
        ...

class SequenceAbstract[T](ReadOnlySequence[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetItem(self, index: SupportsIndex|slice) -> T|Sequence[T]:
        ...
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> Sequence[T]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> T|Sequence[T]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> T|Sequence[T]: return self._GetItem(index)

class GetterBase[TKey, TValue](Abstract, IGetter[TKey, TValue]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def _GetAt(self, key: TKey) -> TValue:
        ...
    
    @final
    def TryGetValue(self, key: TKey) -> INullable[TValue]: return GetNullable(self._GetAt(key)) if self.ContainsKey(key) else GetNullValue()
class SetterBase[TKey, TValue](Abstract, ISetter[TKey, TValue]):
    def __init__(self) -> None: super().__init__()
    
    # The hook answers whether the write happened, which only it can know: a container may
    # hold an invariant over its content that this value would break at this position, and
    # the unicity of an ordered set is one. Declared -> None, it could not say so, and the
    # refusal was lost here -- TrySetAt reporting that the key exists, and SetAt, whose whole
    # contract is to write or raise, doing neither.
    @abstractmethod
    def _SetAt(self, key: TKey, value: TValue, throwOnError: bool) -> bool:
        ...
    
    # The two refusals compose, and each belongs to the one that knows it: the key to this
    # layer, the value to the container. The short circuit also keeps the hook from ever
    # being called on an absent key.
    @final
    def _TrySetAt(self, key: TKey, value: TValue, throwOnError: bool) -> bool|None:
        if self.ContainsKey(key): return self._SetAt(key, value, throwOnError)

        if throwOnError: self._ThrowKeyNotFoundError(key)
        
        return None

class KeyableBase[TKey, TValue](GetterBase[TKey, TValue], SetterBase[TKey, TValue]):
    def __init__(self) -> None: super().__init__()