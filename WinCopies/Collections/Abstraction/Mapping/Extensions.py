from __future__ import annotations

from collections.abc import Container, Iterable, Sequence, MutableSequence, MutableSet
from typing import overload, final, NoReturn, SupportsIndex

from WinCopies import Abstract
from WinCopies.Collections.Abstraction.Collection import List
from WinCopies.Collections.Abstraction.Enumeration import TryCreateEnumerator
from WinCopies.Collections.Abstraction.Mapping import Set
from WinCopies.Collections.Core import Mutability, IDefaultWriteOnlyIndexable
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider, ILinkedCursorProvider
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider, ICursorProvider
from WinCopies.Collections.Core.Enumeration import TupleEnumerator, ResumableTupleEnumerator
from WinCopies.Collections.Enumeration import GetIterationContext
from WinCopies.Collections.Enumeration.Buffering import BuildIterable
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerator, CountableEnumerable
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions import (ICollectionMonitors, IEquatableCollectionViewMonitor,
                                              ITuple, IEquatableTuple, IArray, IList,
                                              EquatableCollectionViewMonitor,
                                              ImmutableTuple, ImmutableEquatableTuple,
                                              SequenceAbstract, MutableSequence,
                                              GetViewString,
                                              CreateImmutableEquatableTuple)
from WinCopies.Collections.Extensions.Collection import ImmutableEquatableProjection, MutableList, CollectionAbstract
from WinCopies.Collections.Extensions.Mapping import IReadOnlyOrderedSet, IReadOnlyKeyedSet, ISet, IOrderedSet, IKeyedSet
from WinCopies.Collections.Iteration import Select
from WinCopies.Collections.Linked.Singly import ICountableEnumerableQueue, CreateCountableEnumerableQueue
from WinCopies.Collections.Loop import AreEquals
from WinCopies.Collections.Range import RemoveItems
from WinCopies.Collections.Range.Extensions import SetOrderedItems, TrySetOrderedValue
from WinCopies.Collections.Util import MakeSet, ReverseFoundIndex, CreateSet, GetSequenceIndex, GetSequenceInsertionIndex, GetDuplicateItemError, ThrowDuplicateItemError, ThrowRepeatedItemError
from WinCopies.Typing import INullable
from WinCopies.Typing.Comparison import INotHashableValue, HashableProtocol
from WinCopies.Typing.Delegate import Method, Converter, NullablePredicate, EqualityComparison, IndexedValueAction, IndexedValueComparison, IFunction, ValueFunctionUpdater
from WinCopies.Typing.Generic import GenericConstraint, IGenericConstraintImplementation

@final
class _OrderedSetList[T: HashableProtocol](Abstract, MutableList[T], CollectionAbstract[T], IDefaultWriteOnlyIndexable[T], ICursorProvider[T]):
    def __init__(self, items: IOrderedSet[T], l: IList[T], s: ISet[T], innerSet: set[T]) -> None:
        def updateReversed(func: IFunction[IList[T]]) -> None: self.__reversed = func
        def updateFixedSize(func: IFunction[IArray[T]]) -> None: self.__fixedSize = func
        def updateCursorProvider(func: IFunction[ILinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__()

        self.__items: IOrderedSet[T] = items
        self.__list: IList[T] = l
        self.__set: ISet[T] = s
        self.__innerSet: set[T] = innerSet

        self.__reversed: IFunction[IList[T]] = self._GetReversedUpdater(updateReversed) # type: ignore[no-redef]
        self.__fixedSize: IFunction[IArray[T]] = self._GetFixedSizeUpdater(updateFixedSize) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[ILinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[ILinkedCursorProvider[T]]: return self.__cursorProvider

    def _GetValueError(self, key: int, value: T) -> LookupError: return GetDuplicateItemError(value)
    
    def GetMutability(self) -> Mutability: return Mutability.Mutable
    def TryGetSourceMutability(self) -> None: return None
    
    def GetCount(self) -> int: return self.__items.GetCount()
    
    def Contains(self, value: T|object) -> bool: return self.__set.Contains(value)
    
    def _Move(self, x: int, y: int) -> None: self.__list.Move(x, y)
    # An exchange is a permutation too, so it goes to the order alone. The default
    # implementation performs it as two positional writes, the first of which holds a
    # momentary duplicate that the unicity rule refuses.
    def _Swap(self, x: int, y: int) -> None: self.__list.Swap(x, y)
    # A permutation leaves membership untouched, so it goes to the order alone, exactly as
    # _Move does. The inherited protocol implementation reverses by pairwise positional
    # assignment instead, and each of those assignments momentarily holds a duplicate that
    # the unicity rule refuses -- rightly per assignment, wrongly for the operation.
    def _Reverse(self) -> None: self.__list.AsMutableSequence().reverse()
    
    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self.__list.FindFirstIndex(item, predicate)
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self.__list.FindLastIndex(item, predicate)
    
    def TryGetValue(self, key: int) -> INullable[T]: return self.__list.TryGetValue(key)
    
    def _TrySetItemAt(self, key: int, value: T) -> bool|None: return TrySetOrderedValue(self.__list, self.__innerSet, key, value)
    
    # The unicity clause, the rule SetOrderedValues applies in its own validation phase, and in
    # its order: item by item, an item given twice before one this set holds, so that an input
    # with both faults names the same cause on every route. What sits inside the span leaves,
    # so it is out of the test: l[1:3] = (3, 9) is legitimate on (1, 2, 3, 4) because the 3
    # this set holds is at position 2 and goes.
    def CanSetRange(self, indices: ICountableEnumerable[int], items: ICountableEnumerable[T], throwOnError: bool = False) -> bool:
        def cannotSetRange(condition: bool, selector: Converter[HashableProtocol, NoReturn]) -> bool:
            if condition:
                if throwOnError: selector(item)

                return True

            return False

        leaving: MutableSet[T] = CreateSet(Select(indices.AsIterable(), self.__list.GetAt))
        seen: MutableSet[T] = MakeSet()

        with items.GetIterationContext() as context:
            for item in context:
                if cannotSetRange(item in seen, ThrowRepeatedItemError): return False

                seen.add(item)

                if cannotSetRange(item in self.__innerSet and item not in leaving, ThrowDuplicateItemError): return False

        return True

    def __TryInsert[U](self, index: int, items: U, add: Converter[ISet[T], NullablePredicate[U]], insert: Converter[IList[T], IndexedValueAction[U]|IndexedValueComparison[U]]) -> bool:
        if add(self.__set)(items) is True:
            insert(self.__list)(index, items)

            return True
        
        return False
    def __Insert[U](self, index: int, items: U, add: Converter[ISet[T], Method[U]], insert: Converter[IList[T], IndexedValueAction[U]|IndexedValueComparison[U]]) -> None:
        add(self.__set)(items)
        insert(self.__list)(index, items)
    
    def _TryInsert(self, index: int, value: T) -> bool: return self.__TryInsert(index, value, lambda s: s.TryAdd, lambda l: l.Insert)
    def _Insert(self, index: int, value: T) -> None: self.__Insert(index, value, lambda s: s.Add, lambda l: l.Insert)
    
    def _TryInsertRange(self, index: int, items: Iterable[T]) -> bool: return self.__TryInsert(index, BuildIterable(items), lambda s: s.TryAddRange, lambda l: l.InsertRange)
    def _InsertRange(self, index: int, items: Iterable[T]) -> None: self.__Insert(index, BuildIterable(items), lambda s: s.AddRange, lambda l: l.InsertRange)
    
    def _RemoveRange(self, index: int, count: int) -> None: return super(MutableList, self)._RemoveRange(index, count)
    
    def TryRemoveAt(self, index: int) -> bool|None:
        if index < 0: return None
        if index >= self.GetCount(): return False
        
        self.__set.Remove(self.__list.GetAt(index))
        self.__list.RemoveAt(index)
        
        return True
    
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return self.__list.TryGetEnumerator()
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]|None: return self.__list.TryGetResumableEnumerator()
    
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None: return self.__list.TryGetCollectionMonitors()
    
    def Clear(self) -> None: self.__items.Clear()
    
    def SliceAt(self, key: slice) -> IList[T]: return self.__list.SliceAt(key)
    
    def ToString(self) -> str: return self.__items.ToString()

    def AsReversed(self) -> IList[T]: return self.__reversed.GetValue()

    def AsImmutable(self) -> ITuple[T]: return self.__list.AsImmutable()
    def ToImmutable(self) -> ImmutableTuple[T]: return self.__list.ToImmutable()
    
    def AsReadOnly(self) -> IEquatableTuple[T]: return self.__items.AsReadOnly().AsTuple()
    def AsFixedSize(self) -> IArray[T]: return self.__fixedSize.GetValue()
    
    def insert(self, index: int, value: T) -> None: self.Insert(GetSequenceInsertionIndex(index, self.GetCount()), value)
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> MutableSequence[T]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> T|MutableSequence[T]: ...
    
    def __getitem__(self, index: SupportsIndex|slice) -> T|MutableSequence[T]: return self.GetAt(GetSequenceIndex(index, self.GetCount())) if isinstance(index, SupportsIndex) else self.SliceAt(index).AsMutableSequence()
    
    @overload
    def __setitem__(self, index: SupportsIndex, value: T) -> None: ...
    @overload
    def __setitem__(self, index: slice, value: Iterable[T]) -> None: ...
    
    def __setitem__(self, index: SupportsIndex|slice, value: T|Iterable[T]) -> None: SetOrderedItems(self.__list, self.__innerSet, index, value) # type: ignore
    
    def __delitem__(self, index: int|slice) -> None: RemoveItems(self, index)
@final
class _OrderedSetListUpdater[T: HashableProtocol](ValueFunctionUpdater[IList[T]]):
    def __init__(self, items: IOrderedSet[T], l: IList[T], s: ISet[T], innerSet: set[T], updater: Method[IFunction[IList[T]]]) -> None:
        super().__init__(updater)

        self.__items: IOrderedSet[T] = items
        self.__list: IList[T] = l
        self.__set: ISet[T] = s
        self.__innerSet: set[T] = innerSet
    
    def _GetValue(self) -> IList[T]: return _OrderedSetList[T](self.__items, self.__list, self.__set, self.__innerSet)

class _ReadOnlyOrderedSetTupleBase[TItem: HashableProtocol, TCollection](SequenceAbstract[TItem], IEquatableTuple[TItem], INotHashableValue, IReadOnlyCursorProvider[TItem], GenericConstraint[TCollection, ITuple[TItem]]):
    def __init__(self, items: TCollection) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func

        super().__init__()
        
        self.__items: TCollection = items
        self.__monitor: IEquatableCollectionViewMonitor[TItem] = EquatableCollectionViewMonitor[TItem](self)
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[TItem]] = self._CreateCursorProvider(update) # type: ignore[no-redef]
    
    @final
    def _GetContainer(self) -> TCollection: return self.__items
    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[TItem]]: return self.__cursorProvider
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    @final
    def TryGetSourceMutability(self) -> Mutability: return self._GetInnerContainer().GetSourceMutability()
    
    @final
    def GetCount(self) -> int: return self._GetInnerContainer().GetCount()
    
    @final
    def Contains(self, value: TItem|object) -> bool: return self._GetInnerContainer().Contains(value)
    
    @staticmethod
    def _Equals(items: ITuple[TItem], item: object) -> bool:
        if item is items: return True

        match item:
            case ITuple()|Sequence()|Iterable(): return AreEquals(items, item) # pyright: ignore[reportUnknownArgumentType]

            case _: return False
    
    @final
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None: return self._GetInnerContainer().TryGetCollectionMonitors()

    @final
    def AsReadOnly(self) -> IEquatableTuple[TItem]: return self

    @final
    def AsImmutable(self) -> IEquatableTuple[TItem]: return self.__monitor.GetImmutableView()
    
    @final
    def ToString(self) -> str: return GetViewString(self, self._GetInnerContainer())

@final
class _ReadOnlyOrderedSetReversedTuple[T: HashableProtocol](_ReadOnlyOrderedSetTupleBase[T, IEquatableTuple[T]], IGenericConstraintImplementation[IEquatableTuple[T]]):
    def __init__(self, items: IEquatableTuple[T]) -> None: super().__init__(items)

    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable().AsReversed()
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]: return self._GetContainer().ToImmutableEquatable().AsReversed()
    
    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return ReverseFoundIndex(self._GetContainer().FindLastIndex(item, predicate), self.GetCount())
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return ReverseFoundIndex(self._GetContainer().FindFirstIndex(item, predicate), self.GetCount())
    
    def Equals(self, item: object) -> bool: return item is self or self._Equals(self, item)
    
    def TryGetValue(self, key: int) -> INullable[T]: return self._GetContainer().TryGetValue(self.ReverseIndex(key))
    
    def TryGetEnumerator(self) -> IEnumerator[T]:
        collectionMonitors: ICollectionMonitors|None = self.TryGetCollectionMonitors()

        return TupleEnumerator[T](self) if collectionMonitors is None else collectionMonitors.GetEnumeratorMonitor().CreateEnumerator(self)
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]:
        collectionMonitors: ICollectionMonitors|None = self.TryGetCollectionMonitors()

        return ResumableTupleEnumerator[T](self) if collectionMonitors is None else collectionMonitors.GetEnumeratorMonitor().CreateResumableEnumerator(self)
    
    def SliceAt(self, key: slice) -> IEquatableTuple[T]: return _ReadOnlyOrderedSetTuple(self._GetContainer().SliceAt(self.ReverseKey(key)))
    
    def AsReversed(self) -> IEquatableTuple[T]: return self._GetContainer()
@final
class _ReadOnlyOrderedSetReversedTupleUpdater[T: HashableProtocol](ValueFunctionUpdater[IEquatableTuple[T]]):
    def __init__(self, items: IEquatableTuple[T], updater: Method[IFunction[IEquatableTuple[T]]]) -> None:
        super().__init__(updater)

        self.__items: IEquatableTuple[T] = items
    
    def _GetValue(self) -> IEquatableTuple[T]: return _ReadOnlyOrderedSetReversedTuple[T](self.__items) # The _ReadOnlyOrderedSetReversedTuple type already reverses indices.

@final
class _ReadOnlyOrderedSetTuple[T: HashableProtocol](_ReadOnlyOrderedSetTupleBase[T, ITuple[T]], IGenericConstraintImplementation[ITuple[T]]):
    def __init__(self, items: ITuple[T]) -> None:
        def update(func: IFunction[IEquatableTuple[T]]) -> None: self.__reversed = func
        
        super().__init__(items)

        self.__reversed: IFunction[IEquatableTuple[T]] = _ReadOnlyOrderedSetReversedTupleUpdater[T](self, update) # type: ignore[no-redef]
        # Created once needed, so that building a tuple builds nothing more.
        self.__immutableProjection: ImmutableEquatableProjection[T]|None = None
    
    # The immutable tuple is the one of the container, which keeps it. Only the immutable equatable tuple is kept here.
    @final
    def __GetImmutableProjection(self) -> ImmutableEquatableProjection[T]:
        projection: ImmutableEquatableProjection[T]|None = self.__immutableProjection

        if projection is None:
            projection = ImmutableEquatableProjection[T]()

            collectionMonitors: ICollectionMonitors|None = self.TryGetCollectionMonitors()

            if collectionMonitors is not None: collectionMonitors.RegisterMonitor(projection)

            self.__immutableProjection = projection
        
        return projection

    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable()
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]: return self.__GetImmutableProjection().GetImmutableEquatable(lambda: CreateImmutableEquatableTuple(self._GetContainer().AsSequence()))
    
    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._GetContainer().FindFirstIndex(item, predicate)
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._GetContainer().FindLastIndex(item, predicate)
    
    def Equals(self, item: object) -> bool: return item is self or self._Equals(self._GetContainer(), item)
    
    def TryGetValue(self, key: int) -> INullable[T]: return self._GetContainer().TryGetValue(key)
    
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return self._GetContainer().TryGetEnumerator()
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]|None: return self._GetContainer().TryGetResumableEnumerator()
    
    def SliceAt(self, key: slice) -> IEquatableTuple[T]: return _ReadOnlyOrderedSetTuple(self._GetContainer().SliceAt(key))
    
    def AsReversed(self) -> IEquatableTuple[T]: return self.__reversed.GetValue()
@final
class _ReadOnlyOrderedSetTupleUpdater[T: HashableProtocol](ValueFunctionUpdater[IEquatableTuple[T]]):
    def __init__(self, items: IOrderedSet[T], updater: Method[IFunction[IEquatableTuple[T]]]) -> None:
        super().__init__(updater)

        self.__items: IOrderedSet[T] = items
    
    def _GetValue(self) -> IEquatableTuple[T]: return _ReadOnlyOrderedSetTuple[T](self.__items.AsList())

@final
class _ReadOnlyOrderedSetList[T: HashableProtocol](CountableEnumerable[T], IReadOnlyOrderedSet[T]):
    def __init__(self, items: IOrderedSet[T]) -> None:
        super().__init__()

        self.__items: IOrderedSet[T] = items
    
    def GetCount(self) -> int: return self.__items.GetCount()
    
    def Contains(self, value: T|object) -> bool: return self.__items.Contains(value)
    
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return self.__items.TryGetEnumerator()
    
    def ToString(self) -> str: return self.__items.ToString()

    @final
    def AsTuple(self) -> IEquatableTuple[T]: return self.__items.AsTuple()
    
    def AsContainer(self) -> Container[T]: return self.__items.AsContainer()
@final
class _ReadOnlyOrderedSetListUpdater[T: HashableProtocol](ValueFunctionUpdater[IReadOnlyOrderedSet[T]]):
    def __init__(self, items: IOrderedSet[T], updater: Method[IFunction[IReadOnlyOrderedSet[T]]]) -> None:
        super().__init__(updater)

        self.__items: IOrderedSet[T] = items
    
    def _GetValue(self) -> IReadOnlyOrderedSet[T]: return _ReadOnlyOrderedSetList[T](self.__items)

class OrderedSet[T: HashableProtocol](CountableEnumerable[T], IOrderedSet[T]):
    def __init__(self, items: Iterable[T]|None = None) -> None:
        def updateReadOnly(func: IFunction[IReadOnlyOrderedSet[T]]) -> None: self.__readOnly = func
        
        def updateList(func: IFunction[IList[T]]) -> None: self.__list = func
        def updateTuple(func: IFunction[IEquatableTuple[T]]) -> None: self.__tuple = func
        
        super().__init__()

        innerSet: set[T] = set[T]()

        l: IList[T] = List[T]()
        s: ISet[T] = Set[T](innerSet)
        
        self.__set: ISet[T] = s
        self.__items: IList[T] = l

        self.__readOnly: IFunction[IReadOnlyOrderedSet[T]] = _ReadOnlyOrderedSetListUpdater[T](self, updateReadOnly) # type: ignore[no-redef]
        self.__list: IFunction[IList[T]] = _OrderedSetListUpdater[T](self, l, s, innerSet, updateList) # type: ignore[no-redef]
        self.__tuple: IFunction[IEquatableTuple[T]] = _ReadOnlyOrderedSetTupleUpdater[T](self, updateTuple) # type: ignore[no-redef]

        # TryAdd rather than Add: the set starts empty, so a refusal here can only be an item the
        # caller gives twice, which is not an item the set already held.
        if items is not None:
            with GetIterationContext(items) as context:
                for item in context:
                    if not self.TryAdd(item): ThrowRepeatedItemError(item)
    
    @final
    def GetCount(self) -> int: return self.__items.GetCount()
    
    @final
    def Contains(self, value: T|object) -> bool: return self.__set.Contains(value)
    
    @final
    def TryAdd(self, item: T) -> bool:
        if self.__set.TryAdd(item):
            self.__items.Add(item)

            return True
        
        return False
    
    @final
    def TryAddRange(self, items: Iterable[T]) -> bool|None:
        result: bool|None = self.__set.TryAddRange(items := BuildIterable(items))

        if result is True:
            self.__items.AddRange(items)

            return True

        return result
    
    @final
    def TryRemove(self, item: T) -> bool:
        if self.__set.TryRemove(item):
            self.__items.Remove(item)

            return True

        return False
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return self.__items.TryGetEnumerator()
    
    @final
    def Clear(self) -> None:
        self.__set.Clear()
        self.__items.Clear()
    
    @final
    def ToString(self) -> str: return self.__items.ToString()
    
    @final
    def AsReadOnly(self) -> IReadOnlyOrderedSet[T]: return self.__readOnly.GetValue()
    
    @final
    def AsContainer(self) -> Container[T]: return self.AsReadOnly().AsContainer()
    @final
    def AsTuple(self) -> IEquatableTuple[T]: return self.__tuple.GetValue()
    @final
    def AsList(self) -> IList[T]: return self.__list.GetValue()

class _ReadOnlyKeyedSet[TKey: HashableProtocol, TValue](CountableEnumerable[ITuple[TValue]], IReadOnlyKeyedSet[TKey, TValue]):
    def __init__(self, items: IReadOnlyKeyedSet[TKey, TValue]) -> None:
        super().__init__()

        self.__set: IReadOnlyKeyedSet[TKey, TValue] = items
    
    @final
    def _GetItems(self) -> IReadOnlyKeyedSet[TKey, TValue]:
        return self.__set
    
    @final
    def GetKeys(self) -> IReadOnlyOrderedSet[TKey]: return self._GetItems().GetKeys()
    
    @final
    def IsEmpty(self) -> bool: return self._GetItems().IsEmpty()
    
    @final
    def GetCount(self) -> int: return self._GetItems().GetCount()
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[ITuple[TValue]]|None: return TryCreateEnumerator(self._GetItems().TryGetEnumerator())
@final
class _ReadOnlyKeyedSetUpdater[TKey: HashableProtocol, TValue](ValueFunctionUpdater[IReadOnlyKeyedSet[TKey, TValue]]):
    def __init__(self, items: KeyedSet[TKey, TValue], updater: Method[IFunction[IReadOnlyKeyedSet[TKey, TValue]]]) -> None:
        super().__init__(updater)

        self.__items: KeyedSet[TKey, TValue] = items
    
    def _GetValue(self) -> IReadOnlyKeyedSet[TKey, TValue]: return _ReadOnlyKeyedSet[TKey, TValue](self.__items)
class KeyedSet[TKey: HashableProtocol, TValue](CountableEnumerable[ITuple[TValue]], IKeyedSet[TKey, TValue]):
    def __init__(self, keys: Iterable[TKey], values: Iterable[ITuple[TValue]]|None = None) -> None:
        def validate(values: ITuple[TValue]) -> ITuple[TValue]:
            if self.ValidateValues(values): return values

            raise ValueError("Value count does not match.")

        def update(func: IFunction[IReadOnlyKeyedSet[TKey, TValue]]) -> None: self.__readOnly = func
        
        super().__init__()

        self.__keys: IReadOnlyOrderedSet[TKey] = CreateOrderedSet(keys).AsReadOnly()
        self.__values: ICountableEnumerableQueue[ITuple[TValue]] = CreateCountableEnumerableQueue(Select(values, validate))

        self.__readOnly: IFunction[IReadOnlyKeyedSet[TKey, TValue]] = _ReadOnlyKeyedSetUpdater[TKey, TValue](self, update) # type: ignore[no-redef]
    
    @final
    def _GetValues(self) -> ICountableEnumerableQueue[ITuple[TValue]]:
        return self.__values
    
    @final
    def IsEmpty(self) -> bool: return self.GetCount() < 1
    
    @final
    def GetKeys(self) -> IReadOnlyOrderedSet[TKey]: return self.__keys
    
    @final
    def GetCount(self) -> int: return self._GetValues().GetCount()

    @final
    def ValidateValues(self, values: ITuple[TValue]) -> bool:
        return values.GetCount() == self.GetKeys().GetCount()
    
    @final
    def TryAdd(self, values: ITuple[TValue]) -> bool:
        if self.ValidateValues(values):
            self._GetValues().Push(values)

            return True
        
        return False
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[ITuple[TValue]]|None: return self._GetValues().TryGetEnumerator()
    
    @final
    def Clear(self) -> None: return self._GetValues().Clear()

    @final
    def AsReadOnly(self) -> IReadOnlyKeyedSet[TKey, TValue]: return self.__readOnly.GetValue()

def CreateOrderedSet[T: HashableProtocol](items: Iterable[T]) -> IOrderedSet[T]:
    return OrderedSet[T](items)
def MakeOrderedSet[T: HashableProtocol](*items: T) -> IOrderedSet[T]:
    return CreateOrderedSet(items)

def CreateKeyedSet[TKey: HashableProtocol, TValue](keys: Iterable[TKey], values: Iterable[ITuple[TValue]]|None = None) -> IKeyedSet[TKey, TValue]:
    return KeyedSet[TKey, TValue](keys, values)
def MakeKeyedSet[TKey: HashableProtocol, TValue](keys: Iterable[TKey], *values: ITuple[TValue]) -> IKeyedSet[TKey, TValue]:
    return CreateKeyedSet(keys, values)

def MakeKeyedSetFromKeys[TKey: HashableProtocol, TValue](values: Iterable[ITuple[TValue]], *keys: TKey) -> IKeyedSet[TKey, TValue]:
    return CreateKeyedSet(keys, values)