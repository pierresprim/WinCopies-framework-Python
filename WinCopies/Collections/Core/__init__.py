from __future__ import annotations

from abc import abstractmethod
from collections.abc import Sized, Iterable, Container as _Container, Collection
from typing import overload, final, Any, NoReturn

from WinCopies import IInterface, Abstract
from WinCopies.Collections import EmptyException
from WinCopies.Collections.Util import GetKeyNotFoundError, GetIndexError, ThrowIndexError, ThrowValueNotFoundError, ReverseIndex, GetOffset, GetIndex, ValidateIndex, ReverseRangeStartIndex, TryGetRangeLength
from WinCopies.Typing import INullable
from WinCopies.Typing.Comparison import IEquatableValue, IHashableValue, EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Converter, Comparison, EqualityComparison, ItemComparison, IndexedValueComparison
from WinCopies.Typing.Enum import IntEnum
from WinCopies.Typing.Pairing import DualValueBool, CreateDualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class Mutability(IntEnum):
    """Tells how much of a collection can be changed."""

    ReadOnly = 0
    """Nothing can be changed."""
    FixedSize = 1
    """What each index gives can be changed, but not the count, so that the same indices are available at any time."""
    Mutable = 2
    """The count can be changed, even if it has a maximum."""

class IReadOnlyCollection(IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def IsEmpty(self) -> bool:
        ...
    
    def HasItems(self) -> bool: return not self.IsEmpty()
    
    def ThrowIfEmpty(self) -> None:
        if self.IsEmpty(): raise EmptyException()

class IContainer[T](IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def Contains(self, value: T|object) -> bool:
        ...

class IReadOnlyList[T](IContainer[T], IReadOnlyCollection):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsContainer(self) -> _Container[T]:
        ...

class Container[T](_Container[T], IContainer[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def __contains__(self, x: object) -> bool: return self.Contains(x)
class ReadOnlyList[T](Container[T], IReadOnlyList[T]):
    def __init__(self) -> None: super().__init__()
    
    def AsContainer(self) -> _Container[T]: return self

class ICollection[T](IReadOnlyList[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _NormalizeItems(self, items: Iterable[T]|None) -> Iterable[T]|None:
        def normalize(items: Iterable[T]) -> Iterable[T]|None:
            def iterate(items: Iterable[T]) -> tuple[T, Iterable[T]]|None:
                for item in (items := items.__iter__()): return (item, items)

                return None
            def enumerate(first: T, other: Iterable[T]) -> Iterable[T]:
                yield first

                yield from other

            result: tuple[T, Iterable[T]]|None = iterate(items)
            
            return None if result is None else enumerate(*result)
        
        match items:
            case None: return None

            case Collection(): return None if len(items) < 1 else items

            case _: return normalize(items)
    
    @abstractmethod
    def Add(self, item: T) -> None:
        ...
    def TryAdd(self, item: T) -> bool:
        self.Add(item)

        return True

    @abstractmethod
    def AddRange(self, items: Iterable[T]|None) -> bool:
        ...
    
    def _TryAddRange(self, items: Iterable[T]) -> bool:
        self.AddRange(items)

        return True
    @final
    def TryAddRange(self, items: Iterable[T]|None) -> bool|None:
        return False if (items := self._NormalizeItems(items)) is None else (True if self._TryAddRange(items) else None)

    @abstractmethod
    def TryRemoveAt(self, index: int) -> bool|None:
        ...
    @final
    def RemoveAt(self, index: int) -> None:
        if self.TryRemoveAt(index) is not True: ThrowIndexError(index)

    @abstractmethod
    def TryRemove(self, item: T, predicate: EqualityComparison[T]|None = None) -> bool:
        ...
    @final
    def Remove(self, item: T, predicate: EqualityComparison[T]|None = None) -> None:
        if not self.TryRemove(item, predicate): ThrowValueNotFoundError(item)
    
    @abstractmethod
    def TryRemoveRange(self, index: int, count: int|None) -> bool:
        ...
    @final
    def RemoveRange(self, index: int, count: int|None) -> None:
        if not self.TryRemoveRange(index, count): ThrowIndexError(index)

class ICountable(IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetCount(self) -> int:
        ...

    @final
    def GetLastIndex(self) -> int:
        return self.GetCount() - 1
    
    @final
    def ValidateIndex(self, index: int, permissive: bool = False) -> bool:
        return ValidateIndex(index, self.GetCount(), permissive)
    
    @abstractmethod
    def AsSized(self) -> Sized:
        ...

class Countable(Sized, ICountable):
    def __init__(self) -> None: super().__init__()
    
    def AsSized(self) -> Sized: return self
    
    @final
    def __len__(self) -> int: return self.GetCount()

class IReadOnlyCountableList[T](IReadOnlyList[T], ICountable):
    def __init__(self) -> None: super().__init__()

class ICountableCollection[T](IReadOnlyCountableList[T], ICollection[T]):
    def __init__(self) -> None: super().__init__()

class IClearable(IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def Clear(self) -> None:
        ...

class ICountableList[T](ICountableCollection[T], IClearable):
    def __init__(self) -> None: super().__init__()

class IKeyableBase[T](IInterface):
    def __init__(self) -> None: super().__init__()

    def _GetKeyNotFoundError(self, key: T) -> LookupError:
        return GetKeyNotFoundError(key)
    @final
    def _ThrowKeyNotFoundError(self, key: T) -> NoReturn:
        raise self._GetKeyNotFoundError(key)

    def _GetKeysError(self, x: T, y: T) -> LookupError:
        return self._GetKeyNotFoundError(y if self.ContainsKey(x) else x)
    @final
    def _ThrowKeysError(self, x: T, y: T) -> NoReturn:
        raise self._GetKeysError(x, y)
    
    @abstractmethod
    def ContainsKey(self, key: T) -> bool:
        ...

class IGetter[TKey, TValue](IKeyableBase[TKey]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def TryGetValue(self, key: TKey) -> INullable[TValue]:
        ...
    
    @final
    def TryGetAt[TDefault](self, key: TKey, defaultValue: TDefault) -> DualValueBool[TValue|TDefault]:
        def getResult(value: TValue|TDefault, info: bool) -> DualValueBool[TValue|TDefault]: return CreateDualValueBool(value, info)
        
        result: INullable[TValue] = self.TryGetValue(key)

        return getResult(result.GetValue(), True) if result.HasValue() else getResult(defaultValue, False)
    @final
    def GetAt(self, key: TKey) -> TValue:
        result: INullable[TValue] = self.TryGetValue(key)
        
        if result.HasValue(): return result.GetValue()
        
        raise self._GetKeyNotFoundError(key)
class ISetter[TKey, TValue](IKeyableBase[TKey]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def _TrySetAt(self, key: TKey, value: TValue, throwOnError: bool) -> bool|None:
        ...
    
    @final
    def TrySetItemAt(self, key: TKey, value: TValue) -> bool|None:
        return self._TrySetAt(key, value, False)
    
    @final
    def TrySetAt(self, key: TKey, value: TValue) -> bool:
        return self.TrySetItemAt(key, value) is True
    @final
    def SetAt(self, key: TKey, value: TValue) -> None:
        self._TrySetAt(key, value, True)

class IDefaultSetter[TKey, TValue](ISetter[TKey, TValue]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetValueError(self, key: TKey, value: TValue) -> LookupError:
        ...
    @final
    def _ThrowValueError(self, key: TKey, value: TValue) -> NoReturn:
        raise self._GetValueError(key, value)
    
    @abstractmethod
    def _TrySetItemAt(self, key: TKey, value: TValue) -> bool|None:
        ...

    @final
    def _TrySetAt(self, key: TKey, value: TValue, throwOnError: bool) -> bool|None:
        result: bool|None = self._TrySetItemAt(key, value)

        if throwOnError:
            match result:
                case None: raise self._GetKeyNotFoundError(key)
                case False: raise self._GetValueError(key, value)
                case True: return True

        return result

class IAbstractionSetterBase[TKey, TValue](IInterface):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _TrySetItemAt(self, items: ISetter[TKey, TValue], key: TKey, value: TValue, throwOnError: bool) -> bool|None:
        if throwOnError:
            items.SetAt(key, value)

            return True
        
        return items.TrySetItemAt(key, value)
class IAbstractionSetter[TKey, TValue](IAbstractionSetterBase[TKey, TValue]):
    def __init__(self) -> None: super().__init__()

class IAbstractionWriteOnlyIndexable[T](IAbstractionSetter[int, T]):
    def __init__(self) -> None: super().__init__()

class IIndexableBase(IKeyableBase[int]):
    def __init__(self) -> None: super().__init__()

    def _GetKeyNotFoundError(self, key: int) -> LookupError: return GetIndexError(key)

class IReadOnlyIndexable[T](IGetter[int, T], IIndexableBase):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def ToSlice(self, key: slice) -> IReadOnlyIndexable[T]:
        ...
class IWriteOnlyIndexable[T](ISetter[int, T], IIndexableBase):
    def __init__(self) -> None: super().__init__()

class IDefaultWriteOnlyIndexable[T](IDefaultSetter[int, T], IIndexableBase):
    def __init__(self) -> None: super().__init__()

class IReadWriteCollection[TKey, TValue](IGetter[TKey, TValue], ISetter[TKey, TValue]):
    def __init__(self) -> None: super().__init__()

    @final
    def __ChangePosition(self, x: TKey, y: TKey, updater: Comparison[TKey]) -> None:
        if updater(x, y) is None: self._ThrowKeysError(x, y)

    @abstractmethod
    def TryMove(self, x: TKey, y: TKey) -> bool|None:
        ...
    @final
    def Move(self, x: TKey, y: TKey) -> None:
        self.__ChangePosition(x, y, self.TryMove)
    
    @abstractmethod
    def TrySwap(self, x: TKey, y: TKey) -> bool|None:
        ...
    @final
    def Swap(self, x: TKey, y: TKey) -> None:
        self.__ChangePosition(x, y, self.TrySwap)

class ICountableIndexableBase(IKeyableBase[int], ICountable):
    def __init__(self) -> None: super().__init__()
    
    @final
    def ContainsKey(self, key: int) -> bool: return self.ValidateIndex(key)

class IIndexableCollectionBase(ICountable):
    def __init__(self) -> None: super().__init__()
    
    @final
    def ReverseIndex(self, index: int) -> int:
        return ReverseIndex(index, self.GetCount())
    
    @final
    def GetOffset(self, inStart: int, outStart: int) -> int:
        return GetOffset(inStart, outStart, self.GetCount())
    @final
    def GetIndex(self, start: int, offset: int) -> tuple[int, int]:
        return GetIndex(start, self.GetCount(), offset)
    
    @final
    def ReverseKey(self, key: slice) -> slice:
        indices: range = range(*key.indices(self.GetCount()))
        
        # An empty span designates no element, so there is no direction to mirror -- but it
        # does designate a position, and that position is the one this used to discard: every
        # empty span came back as slice(0, 0), which is the mirror of exactly one of them. A
        # caller writing through the answer therefore placed its items at the wrong end,
        # measured at six of seven empty keys on a four-element view.
        #
        # The position is the count less the resolved start, not the last index less it: what
        # is mirrored here is an insertion point and not an element, and the two differ by one.
        #
        # The step comes back as given rather than negated, unlike the branch below, and that
        # is not a matter of consistency: CPython reads a step of 1 as resizable and anything
        # else as an extended slice, by the step itself and not by its magnitude. Negating
        # would turn an empty resizable span into an extended one, which refuses the very
        # insertion this answer exists to place -- measured, l[1:1] = (7, 8) inserts where
        # l[1:1:-1] = (7, 8) raises. Away from a magnitude of 1 the sign is unobservable on
        # all three operations, measured, so one rule serves both without a special case.
        if len(indices) == 0:
            position: int = self.GetCount() - indices.start
            
            return slice(position, position, indices.step)
        
        step: int = -indices.step
        stop: int = self.ReverseIndex(indices[-1]) + step
        
        return slice(self.ReverseIndex(indices[0]), None if stop < 0 else stop, step)
    
    @final
    def ReverseRangeStartIndex(self, index: int, count: int) -> int:
        return ReverseRangeStartIndex(index, count, self.GetCount())
class IIndexableCollection(IIndexableCollectionBase, ICountableIndexableBase):
    def __init__(self) -> None: super().__init__()

class IReadOnlyCountableIndexable[T](IReadOnlyIndexable[T], IIndexableCollection):
    def __init__(self) -> None: super().__init__()
    
    @final
    def TryGetFirst[TDefault](self, defaultValue: TDefault) -> DualValueBool[T|TDefault]:
        return self.TryGetAt(0, defaultValue)
    @final
    def TryGetFirstItem(self) -> INullable[T]:
        return self.TryGetValue(0)

    @final
    def GetFirstItem(self) -> T:
        return self.GetAt(0)
    
    @final
    def TryGetLast[TDefault](self, defaultValue: TDefault) -> DualValueBool[T|TDefault]:
        return self.TryGetAt(self.GetLastIndex(), defaultValue)
    @final
    def TryGetLastItem(self) -> INullable[T]:
        return self.TryGetValue(self.GetLastIndex())

    @final
    def GetLastItem(self) -> T:
        return self.GetAt(self.GetLastIndex())
    
    @abstractmethod
    def ToSlice(self, key: slice) -> IReadOnlyCountableIndexable[T]:
        ...
class IWriteOnlyCountableIndexable[T](IWriteOnlyIndexable[T], IIndexableCollection):
    def __init__(self) -> None: super().__init__()

class IIndexable[T](IReadOnlyIndexable[T], IWriteOnlyIndexable[T], IReadWriteCollection[int, T]):
    def __init__(self) -> None: super().__init__()
class ICountableIndexable[T](IIndexable[T], IReadOnlyCountableIndexable[T], IWriteOnlyCountableIndexable[T]):
    def __init__(self) -> None: super().__init__()

class IReadOnlyCountableIndexableList[T](IReadOnlyCountableIndexable[T], IReadOnlyCountableList[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int:
        """
        Finds the first occurrence of an item in this collection.

        Args:
            item: The item to find.
            predicate: The comparison of each item of this collection with item, or None to compare them by identity, then by equality. A sorted collection given None bisects instead, and compares by order, then by equality.

        Returns:
            - The index of the first occurrence, counted from the start of this collection, as GetAt reads it.
            - -1: no item matches."""
        ...
    @abstractmethod
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int:
        """
        Finds the last occurrence of an item in this collection.

        The index is counted from the start, as that of FindFirstIndex, whatever the direction in which the collection is searched, so that GetAt reads the occurrence found.

        Args:
            item: The item to find.
            predicate: The comparison of each item of this collection with item, or None to compare them by identity, then by equality. A sorted collection given None bisects instead, and compares by order, then by equality.

        Returns:
            - The index of the last occurrence, counted from the start of this collection, as GetAt reads it.
            - -1: no item matches."""
        ...

class IMutabilityInfo(IInterface):
    """Tells how an object can be changed, and how what it reads can."""

    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetMutability(self) -> Mutability:
        """
        Returns how this object can be changed through its own members.

        Returns:
            The mutability of this object."""
        ...

    @abstractmethod
    def TryGetSourceMutability(self) -> Mutability|None:
        """
        Returns how what this object reads can be changed.

        Returns:
            - The mutability of what this object reads.
            - None: what this object reads cannot change, or changes only through this object, whose own mutability then applies.

        Remarks:
            IsImmutable relies on the source mutability alone. An object that can change by itself, whatever it reads, never returns ReadOnly."""
        ...
    @final
    def GetSourceMutability(self) -> Mutability:
        """
        Returns how what this object reads can be changed, or how this object can be if TryGetSourceMutability returns None.

        Returns:
            The source mutability of this object, or its own.
        """
        result: Mutability|None = self.TryGetSourceMutability()

        return self.GetMutability() if result is None else result
    
    @final
    def IsImmutable(self) -> bool:
        """
        Tells whether nothing can change what this object reads.

        Returns:
            True if the mutability that GetSourceMutability returns is ReadOnly, False otherwise.
        """
        return self.GetSourceMutability() == Mutability.ReadOnly

class ITuple[T](IMutabilityInfo, IReadOnlyCountableIndexableList[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def IsEmpty(self) -> bool: return self.GetCount() < 1
    
    @abstractmethod
    def AsReversed(self) -> ITuple[T]:
        ...

    @abstractmethod
    def AsReadOnly(self) -> ITuple[T]:
        ...
    
    @abstractmethod
    def AsImmutable(self) -> ITuple[T]:
        """
        Returns an immutable view of this collection, which reads it as long as it does not change.

        A collection whose IsImmutable returns True returns itself. Any other collection returns the same view until it changes. A change revokes the view, and the next call returns a new one. A revoked view raises InvalidatedError when it is read, and its enumerators are invalidated.

        Returns:
            - This collection, if it is immutable.
            - Otherwise, a view of this collection, which its next change revokes.

        Raises:
            NotSupportedError: If this collection is not immutable, but its implementation provides no view monitor to get a view from. This reveals an implementation error, described in ITupleBase._GetCollectionViewMonitor.

        Remarks:
            The changes that revoke the view are those that this collection sees, whether they are made through its methods or through its Python protocol. A collection that reads another collection of the framework sees the changes of the latter too. A change made directly to an encapsulated Python sequence is not seen, which is an assumed limitation."""
        ...
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> ITuple[T]:
        """
        Returns a copy of the items that the given slice selects, in the order of the selection. Later changes of this tuple do not affect it, and its own do not affect this tuple.

        Args:
            key: The slice that selects the items, as Python resolves it against a sequence.
            start: The position in this tuple from which key counts. The items are read from it to the last one, then from the first one. It is reduced modulo the count of this tuple, and is 0 if this tuple is empty.

        Returns:
            The selected items, in a collection that cannot be changed if this one cannot, and whose count cannot be changed if that of this one cannot.

        Raises:
            ValueError: If the step of key is 0."""
        ...
class IEquatableTuple[T: EquatableProtocol](ITuple[T], IEquatableValue):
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
    def ToSlice(self, key: slice, start: int = 0) -> IEquatableTuple[T]:
        ...
class IHashableTuple[T: HashableProtocol](IEquatableTuple[T], IHashableValue):
    def __init__(self) -> None: super().__init__()
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    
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
    def ToSlice(self, key: slice, start: int = 0) -> IHashableTuple[T]:
        ...

class ISwappableBase[TKey, TValue](IReadWriteCollection[TKey, TValue]):
    def __init__(self) -> None: super().__init__()

    @final
    def _ChangePosition(self, x: TKey, y: TKey, validator: EqualityComparison[TKey], updater: ItemComparison[TKey, None]) -> bool|None:
        if x == y: return False if self.ContainsKey(x) else None

        if validator(x, y):
            updater(x, y)

            return True

        return None

    @final
    def _SwapDefault(self, x: TKey, y: TKey) -> None:
        value: TValue = self.GetAt(x)
        
        self.SetAt(x, self.GetAt(y))
        self.SetAt(y, value)
    
    @abstractmethod
    def _Swap(self, x: TKey, y: TKey) -> None:
        ...
class ISwappable[TKey, TValue](ISwappableBase[TKey, TValue]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _Swap(self, x: TKey, y: TKey) -> None: self._SwapDefault(x, y)

class IArray[T](ITuple[T], ICountableIndexable[T], ISwappableBase[int, T]):
    def __init__(self) -> None: super().__init__()

    @final
    def __ChangePosition(self, x: int, y: int, updater: ItemComparison[int, None]) -> bool|None: return self._ChangePosition(x, y, self.ValidateIndices, updater)

    def ValidateIndices(self, x: int, y: int) -> bool:
        return self.ValidateIndex(x) and self.ValidateIndex(y)

    @abstractmethod
    def _Move(self, x: int, y: int) -> None:
        ...
    @final
    def TryMove(self, x: int, y: int) -> bool|None: return self.__ChangePosition(x, y, self._Move)

    @final
    def TrySwap(self, x: int, y: int) -> bool|None: return self.__ChangePosition(x, y, self._Swap)

    @abstractmethod
    def AsReversed(self) -> IArray[T]:
        ...
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> IArray[T]:
        ...

class IListAbstract[T](IInterface):
    """Inserts an item at a position of a list."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def Insert(self, index: int, value: T) -> None:
        """
        Inserts the given value at the given position, which counts from the start of this list, the items from that position on moving one place further.

        Args:
            index: The position of the value once inserted, from 0 to the count of this list, which inserts it at the end.
            value: The value to insert.

        Raises:
            IndexError: If index is negative or greater than the count of this list.

        Remarks:
            Unlike the insert of the Python protocol, a negative position is refused rather than counted from the end. A list can also refuse the value itself, as the list of an ordered set refuses an item that it already holds."""
        ...
class IListBase[T](ITuple[T], ICountableList[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> IListBase[T]:
        ...
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> IListBase[T]:
        ...
    
    @final
    def TryRemove(self, item: T, predicate: EqualityComparison[T]|None = None) -> bool:
        return self.TryRemoveAt(self.FindFirstIndex(item, predicate)) is True

    def _RemoveRange(self, index: int, count: int) -> None:
        for _ in range(count): self.RemoveAt(index)
    @final
    def TryRemoveRange(self, index: int, count: int|None) -> bool:
        if (count := TryGetRangeLength(index, self.GetCount(), count)) is None: return False

        self._RemoveRange(index, count)
        
        return True

class IList[T](IArray[T], IListBase[T], IListAbstract[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def __Insert(self, index: int, value: T, adder: IndexedValueComparison[T]) -> bool:
        return self.ValidateIndex(index, True) and adder(index, value)
    @final
    def __InsertRange(self, index: int, items: Iterable[T]|None, adder: IndexedValueComparison[Iterable[T]]) -> bool|None:
        return (False if (items := self._NormalizeItems(items)) is None else (True if adder(index, items) else None)) if self.ValidateIndex(index, True) else None
    
    @abstractmethod
    def AsFixedSize(self) -> IArray[T]:
        ...

    @abstractmethod
    def AsReversed(self) -> IList[T]:
        ...
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> IList[T]:
        ...
    
    @abstractmethod
    def _Insert(self, index: int, value: T) -> None:
        ...
    @final
    def Insert(self, index: int, value: T) -> None:
        def insert(index: int, value: T) -> bool:
            self._Insert(index, value)

            return True
        
        if not self.__Insert(index, value, insert): ThrowIndexError(index)

    def _TryInsert(self, index: int, value: T) -> bool:
        self._Insert(index, value)

        return True
    @final
    def TryInsert(self, index: int, value: T) -> bool:
        return self.__Insert(index, value, self._TryInsert)

    @abstractmethod
    def _InsertRange(self, index: int, items: Iterable[T]) -> None:
        ...
    @final
    def InsertRange(self, index: int, items: Iterable[T]|None) -> bool:
        def insert(index: int, value: Iterable[T]) -> bool:
            self._InsertRange(index, value)

            return True
        
        result: bool|None = self.__InsertRange(index, items, insert)
        
        if result is None: ThrowIndexError(index)

        return result

    def _TryInsertRange(self, index: int, items: Iterable[T]) -> bool:
        self._InsertRange(index, items)

        return True
    @final
    def TryInsertRange(self, index: int, items: Iterable[T]|None) -> bool|None:
        return self.__InsertRange(index, items, self._TryInsertRange)

    @final
    def TryAdd(self, item: T) -> bool:
        return self.TryInsert(self.GetCount(), item)
    @final
    def Add(self, item: T) -> None:
        return self.Insert(self.GetCount(), item)

    @final
    def _TryAddRange(self, items: Iterable[T]) -> bool: return self.TryInsertRange(self.GetCount(), items) is True
    @final
    def AddRange(self, items: Iterable[T]|None) -> bool: return self.InsertRange(self.GetCount(), items)

    @final
    def TryInsertValues(self, index: int, *values: T) -> bool|None: return self.TryInsertRange(index, values)
    @final
    def InsertValues(self, index: int, *values: T) -> None:
        if self.TryInsertValues(index, *values) is None: ThrowIndexError(index)

class ISortedTupleBase[T: SupportsEqualityAndRichComparison](ITuple[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def TryBisect(self, item: T, right: bool = False) -> DualValueBool[int]:
        ...
    @abstractmethod
    def TryBisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[T, U], right: bool = False) -> DualValueBool[int]:
        ...
class ISortedTuple[T: SupportsEqualityAndRichComparison](ISortedTupleBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def Bisect(self, item: T, right: bool = False) -> int:
        return self.TryBisect(item, right).GetKey()
    @final
    def BisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[T, U], right: bool = False) -> int:
        return self.TryBisectWithKey(item, converter, right).GetKey()
    
    @overload
    def ContainsValue(self, value: T, converter: None = None) -> bool: ...
    @overload
    def ContainsValue[U: SupportsEqualityAndRichComparison](self, value: U, converter: Converter[T, U]) -> bool: ...
    
    @final
    def ContainsValue[U: SupportsEqualityAndRichComparison](self, value: T|U, converter: Converter[T, U]|None = None) -> bool:
        def contains(value: Any) -> bool: return (self.TryBisect(value) if converter is None else self.TryBisectWithKey(value, converter)).GetValue()

        return contains(value)
    
    @overload
    def ToSlice(self, key: slice) -> ISortedTuple[T]: ...
    @overload
    def ToSlice(self, key: slice, start: int = 0) -> ITuple[T]: ...
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> ITuple[T]:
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
class ISortedList[T: SupportsEqualityAndRichComparison](IListBase[T], ISortedTuple[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AddLeft(self, item: T) -> None:
        ...
    
    @overload
    def ToSlice(self, key: slice) -> ISortedList[T]: ...
    @overload
    def ToSlice(self, key: slice, start: int = 0) -> IListBase[T]: ...
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> IListBase[T]:
        ...

    @abstractmethod
    def AsReversed(self) -> ISortedList[T]:
        ...

    @abstractmethod
    def AsReadOnly(self) -> ISortedTuple[T]:
        ...

    @abstractmethod
    def AsImmutable(self) -> ISortedTuple[T]:
        ...

class Tuple[T](Abstract, ITuple[T]):
    def __init__(self) -> None: super().__init__()

class ArrayBase[T](Tuple[T]):
    def __init__(self) -> None: super().__init__()
class Array[T](ArrayBase[T], IArray[T]):
    def __init__(self) -> None: super().__init__()

class List[T](Array[T], IList[T]):
    def __init__(self) -> None: super().__init__()
class SortedList[T: SupportsEqualityAndRichComparison](ArrayBase[T], ISortedList[T]):
    def __init__(self) -> None: super().__init__()