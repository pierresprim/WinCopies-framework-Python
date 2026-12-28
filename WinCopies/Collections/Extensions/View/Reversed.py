from abc import abstractmethod
from collections.abc import Iterable, Sequence as SequenceBase
from typing import overload, final, SupportsIndex

from WinCopies.Collections.Abstraction.Selection.Enumeration import CreateCountableEnumerable
from WinCopies.Collections.Core import Mutability, IAbstractionWriteOnlyIndexable, IIndexableCollectionBase, ISortedTupleBase
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider, ILinkedCursorProvider
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider, ICursorProvider
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions import ICollection, Sequence
from WinCopies.Collections.Extensions.Core import (ICollectionMonitors,
                                                   ITuple, IEquatableTuple, IHashableTuple, ISortedTuple, IArray, IListBase, IList, ISortedList,
                                                   SequenceAbstract, MutableSequenceAbstract,
                                                   ImmutableTuple, ImmutableEquatableTuple, ImmutableSortedTuple)
from WinCopies.Collections.Extensions.Kernel import AreTuplesEqual
from WinCopies.Collections.Extensions.Util import GetEnumerator, GetResumableEnumerator, GetTupleHash, GetViewString
from WinCopies.Collections.Extensions.View import (IReversedTupleViewProvider as _IReversedTupleViewProvider, IReversedEquatableTupleViewProvider as _IReversedEquatableTupleViewProvider, IReversedHashableTupleViewProvider as _IReversedHashableTupleViewProvider,
                                                   IReversedSortedTupleViewProvider as _IReversedSortedTupleViewProvider,
                                                   IReadOnlyArrayViewProvider, IReadOnlySortedListViewProvider,
                                                   MutableList)
from WinCopies.Collections.Extensions.Monitoring.Core import ICollectionViewMonitor, ISortedCollectionViewMonitor
from WinCopies.Collections.Extensions.Monitoring.View.Core import CollectionViewMonitor, EquatableCollectionViewMonitor, SortedCollectionViewMonitor
from WinCopies.Collections.Iteration.Extensions import Reverse
from WinCopies.Collections.Registry.Collection.Indexable import IResumableEnumeratorMonitor
from WinCopies.Collections.Range import SetItems
from WinCopies.Collections.Util import ReverseIndexFromLast, ReverseFoundIndex, GetSequenceIndex
from WinCopies.Typing import INullable
from WinCopies.Typing.Comparison import INotHashableValue, EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Method, Function, Converter, EqualityComparison, IndexedValueFunction, IFunction, ValueFunctionUpdater
from WinCopies.Typing.Generic import GenericConstraint, GenericSpecializedConstraint, IGenericConstraintImplementation, IGenericSpecializedConstraintImplementation
from WinCopies.Typing.Pairing import DualValueBool, CreateDualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class _ReversedAbstract[TItem, TCollectionIn, TCollectionOut](SequenceBase[TItem], ITuple[TItem], GenericConstraint[TCollectionIn, ITuple[TItem]]):
    def __init__(self, items: TCollectionIn) -> None:
        super().__init__()

        self.__items: TCollectionIn = items
    
    @final
    def _GetContainer(self) -> TCollectionIn: return self.__items
    
    @abstractmethod
    def _SliceAt(self, key: slice) -> TCollectionOut:
        ...

    @final
    def _ToSlicedAt(self, key: slice) -> TCollectionOut:
        return self._SliceAt(self.ReverseKey(key))

    @final
    def IsTracked(self) -> bool: return self._GetInnerContainer().IsTracked()
    
    @final
    def GetCount(self) -> int: return self._GetInnerContainer().GetCount()
    
    @final
    def TryGetValue(self, key: int) -> INullable[TItem]: return self._GetInnerContainer().TryGetValue(self.ReverseIndex(key))
    
    @final
    def Contains(self, value: TItem|object) -> bool: return self._GetInnerContainer().Contains(value)
    
    @final
    def FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return ReverseFoundIndex(self._GetInnerContainer().FindLastIndex(item, predicate), self.GetCount())
    @final
    def FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return ReverseFoundIndex(self._GetInnerContainer().FindFirstIndex(item, predicate), self.GetCount())
    
    @final
    def ToString(self) -> str: return GetViewString(self, self._GetInnerContainer())
class _ReversedBase[TItem, TCollectionIn, TCollectionOut](_ReversedAbstract[TItem, TCollectionIn, TCollectionOut]):
    def __init__(self, items: TCollectionIn) -> None: super().__init__(items)

    @final
    def _TryGetEnumeratorMonitor(self) -> IResumableEnumeratorMonitor:
        return self.GetCollectionMonitors().GetEnumeratorMonitor()
    
    @final
    def GetCollectionMonitors(self) -> ICollectionMonitors: return self._GetInnerContainer().GetCollectionMonitors()
    
    @final
    def TryGetSourceMutability(self) -> Mutability: return self._GetInnerContainer().GetSourceMutability()
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]: return GetEnumerator(self, self._TryGetEnumeratorMonitor())
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[TItem]: return GetResumableEnumerator(self, self._TryGetEnumeratorMonitor())

class _Reversed[TItem, TCollection](_ReversedBase[TItem, TCollection, TCollection]):
    def __init__(self, items: TCollection) -> None: super().__init__(items)

class _ReversedTupleAbstract[TItem, TCollection](_Reversed[TItem, TCollection], IReadOnlyCursorProvider[TItem]):
    def __init__(self, items: TCollection) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[TItem]] = self._CreateCursorProvider(update) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[TItem]]: return self.__cursorProvider
@final
class _ReversedTuple[T](_ReversedTupleAbstract[T, ITuple[T]], SequenceAbstract[T], IGenericConstraintImplementation[ITuple[T]]):
    def __init__(self, items: ITuple[T]) -> None:
        super().__init__(items)

        self.__func: Function[ITuple[T]] = (lambda: self) if items.IsImmutable() else CollectionViewMonitor(self).GetImmutableView
    
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    
    def _SliceAt(self, key: slice) -> ITuple[T]: return self._GetContainer().SliceAt(key)
    def SliceAt(self, key: slice) -> ITuple[T]: return self._ToSlicedAt(key)

    def AsReversed(self) -> ITuple[T]: return self._GetContainer()

    def AsReadOnly(self) -> ITuple[T]: return self

    def AsImmutable(self) -> ITuple[T]: return self.__func()
    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable().AsReversed()
@final
class _ReversedTupleUpdater[T](ValueFunctionUpdater[ITuple[T]]):
    def __init__(self, array: ITuple[T], updater: Method[IFunction[ITuple[T]]]) -> None:
        super().__init__(updater)

        self.__array: ITuple[T] = array
    
    def _GetValue(self) -> ITuple[T]: return _ReversedTuple(self.__array)

class _IReversedSortedTuple[T: SupportsEqualityAndRichComparison](ISortedTupleBase[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetInnerSequence(self) -> ISortedTuple[T]:
        ...

    @final
    def TryBisect(self, item: T, right: bool = False) -> DualValueBool[int]:
        result: DualValueBool[int] = self._GetInnerSequence().TryBisect(item, not right)

        return CreateDualValueBool(self.GetCount() - result.GetKey(), result.GetValue())
    @final
    def TryBisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[T, U], right: bool = False) -> DualValueBool[int]:
        result: DualValueBool[int] = self._GetInnerSequence().TryBisectWithKey(item, converter, not right)

        return CreateDualValueBool(self.GetCount() - result.GetKey(), result.GetValue())

@final
class _ReversedSortedTuple[T: SupportsEqualityAndRichComparison](_ReversedTupleAbstract[T, ISortedTuple[T]], SequenceAbstract[T], ISortedTuple[T], _IReversedSortedTuple[T], IGenericConstraintImplementation[ISortedTuple[T]]):
    def __init__(self, items: ISortedTuple[T]) -> None:
        super().__init__(items)

        self.__func: Function[ISortedTuple[T]] = (lambda: self) if items.IsImmutable() else SortedCollectionViewMonitor(self).GetImmutableView

    def _GetInnerSequence(self) -> ISortedTuple[T]: return self._GetContainer()

    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable().AsReversed()
    def ToImmutableSorted(self) -> ImmutableSortedTuple[T]: return self._GetContainer().ToImmutableSorted().AsReversed()
    
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    
    def _SliceAt(self, key: slice) -> ISortedTuple[T]: return self._GetContainer().SliceAt(key)
    def SliceAt(self, key: slice) -> ISortedTuple[T]: return self._ToSlicedAt(key)

    def AsReversed(self) -> ISortedTuple[T]: return self._GetContainer()

    def AsReadOnly(self) -> ISortedTuple[T]: return self
    def AsImmutable(self) -> ISortedTuple[T]: return self.__func()
@final
class _ReversedSortedTupleUpdater[T: SupportsEqualityAndRichComparison](ValueFunctionUpdater[ISortedTuple[T]]):
    def __init__(self, array: ISortedTuple[T], updater: Method[IFunction[ISortedTuple[T]]]) -> None:
        super().__init__(updater)

        self.__array: ISortedTuple[T] = array
    
    def _GetValue(self) -> ISortedTuple[T]: return _ReversedSortedTuple(self.__array)

@final
class _ReversedEquatableTuple[T: EquatableProtocol](_ReversedTupleAbstract[T, IEquatableTuple[T]], SequenceAbstract[T], IEquatableTuple[T], INotHashableValue, IGenericConstraintImplementation[IEquatableTuple[T]]):
    def __init__(self, items: IEquatableTuple[T]) -> None:
        super().__init__(items)

        self.__func: Function[IEquatableTuple[T]] = (lambda: self) if items.IsImmutable() else EquatableCollectionViewMonitor(self).GetImmutableView

    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable().AsReversed()
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]: return self._GetContainer().ToImmutableEquatable().AsReversed()

    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    
    def _SliceAt(self, key: slice) -> IEquatableTuple[T]: return self._GetContainer().SliceAt(key)
    def SliceAt(self, key: slice) -> IEquatableTuple[T]: return self._ToSlicedAt(key)
    
    def Equals(self, item: object) -> bool: return AreTuplesEqual(self, item)

    def AsReversed(self) -> IEquatableTuple[T]: return self._GetContainer()

    def AsImmutable(self) -> IEquatableTuple[T]: return self.__func()
    def AsReadOnly(self) -> IEquatableTuple[T]: return self
@final
class _ReversedHashableTuple[T: HashableProtocol](_ReversedTupleAbstract[T, IHashableTuple[T]], SequenceAbstract[T], IHashableTuple[T], IGenericConstraintImplementation[IHashableTuple[T]]):
    def __init__(self, items: IHashableTuple[T]) -> None: super().__init__(items)

    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable().AsReversed()
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]: return self._GetContainer().ToImmutableEquatable().AsReversed()
    
    def _SliceAt(self, key: slice) -> IHashableTuple[T]: return self._GetContainer().SliceAt(key)
    def SliceAt(self, key: slice) -> IHashableTuple[T]: return self._ToSlicedAt(key)
    
    def Equals(self, item: object) -> bool: return AreTuplesEqual(self, item)
    def Hash(self) -> int: return GetTupleHash(self)

    def AsReversed(self) -> IHashableTuple[T]: return self._GetContainer()

    def AsReadOnly(self) -> IHashableTuple[T]: return self
@final
class _ReversedEquatableTupleUpdater[T: EquatableProtocol](ValueFunctionUpdater[IEquatableTuple[T]]):
    def __init__(self, array: IEquatableTuple[T], updater: Method[IFunction[IEquatableTuple[T]]]) -> None:
        super().__init__(updater)

        self.__array: IEquatableTuple[T] = array
    
    def _GetValue(self) -> IEquatableTuple[T]: return _ReversedEquatableTuple(self.__array)
@final
class _ReversedHashableTupleUpdater[T: HashableProtocol](ValueFunctionUpdater[IHashableTuple[T]]):
    def __init__(self, array: IHashableTuple[T], updater: Method[IFunction[IHashableTuple[T]]]) -> None:
        super().__init__(updater)

        self.__array: IHashableTuple[T] = array
    
    def _GetValue(self) -> IHashableTuple[T]: return _ReversedHashableTuple(self.__array)

class IReversableTuple[TItem, TCollection](ITuple[TItem]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _AsReversed(self) -> TCollection:
        ...

class ReversedArrayAbstract[TItem, TCollectionIn, TCollectionOut, TMonitor](_ReversedBase[TItem, TCollectionIn, TCollectionOut]):
    def __init__(self, items: TCollectionIn) -> None:
        super().__init__(items)

        self.__monitor: TMonitor = self._CreateCollectionViewMonitor()

    @abstractmethod
    def _CreateCollectionViewMonitor(self) -> TMonitor:
        ...

    @final
    def _GetCollectionViewMonitor(self) -> TMonitor: return self.__monitor
class ReversedArrayList[TItem, TCollectionIn, TCollectionOut](ReversedArrayAbstract[TItem, TCollectionIn, TCollectionOut, ICollectionViewMonitor[TItem]], IReadOnlyArrayViewProvider[TItem], IAbstractionWriteOnlyIndexable[TItem], GenericSpecializedConstraint[TCollectionIn, ITuple[TItem], IArray[TItem]]):
    def __init__(self, items: TCollectionIn) -> None:
        def update(func: IFunction[ITuple[TItem]]) -> None: self.__readOnly = func
        
        super().__init__(items)
        
        self.__readOnly: IFunction[ITuple[TItem]] = self._CreateReadOnlyView(update) # type: ignore[no-redef]

    @final
    def _CreateCollectionViewMonitor(self) -> ICollectionViewMonitor[TItem]: return CollectionViewMonitor(self)
    
    @final
    def _TrySetAt(self, key: int, value: TItem, throwOnError: bool) -> bool|None:
        if self.ContainsKey(key): return self._TrySetItemAt(self._GetSpecializedContainer(), self.ReverseIndex(key), value, throwOnError)

        if throwOnError: self._ThrowKeyNotFoundError(key)
        
        return None
    
    @final
    def _Move(self, x: int, y: int) -> None: self._GetSpecializedContainer().Move(self.ReverseIndex(x), self.ReverseIndex(y))
    # Delegated for the same reason as the reversal: the exchange goes to the source as
    # one operation, with its indices transposed, instead of two positional writes that
    # a constrained source may refuse one at a time.
    @final
    def _Swap(self, x: int, y: int) -> None: self._GetSpecializedContainer().Swap(self.ReverseIndex(x), self.ReverseIndex(y))
    
    @final
    def AsReadOnly(self) -> ITuple[TItem]: return self.__readOnly.GetValue()

    @final
    def AsImmutable(self) -> ITuple[TItem]: return self._GetCollectionViewMonitor().GetImmutableView()
    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]: return self.AsReversed().ToImmutable().AsReversed()
class ReversedArrayBase[TItem, TCollectionIn, TCollectionOut](ReversedArrayList[TItem, TCollectionIn, TCollectionOut], IReadOnlyCursorProvider[TItem]):
    def __init__(self, items: TCollectionIn) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func

        super().__init__(items)

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[TItem]] = self._CreateCursorProvider(update) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[TItem]]: return self.__cursorProvider

class ReversedArrayCollection[TItem, TCollection](ReversedArrayBase[TItem, TCollection, TCollection]):
    def __init__(self, items: TCollection) -> None: super().__init__(items)

class ReversedArray[T](ReversedArrayCollection[T, IArray[T]], SequenceAbstract[T], IGenericSpecializedConstraintImplementation[ITuple[T], IArray[T]]):
    def __init__(self, items: IArray[T]) -> None: super().__init__(items)
    
    def GetMutability(self) -> Mutability: return Mutability.FixedSize
    
    def AsReversed(self) -> IArray[T]: return self._GetSpecializedContainer()
    
    def _SliceAt(self, key: slice) -> IArray[T]: return self._GetSpecializedContainer().SliceAt(key)
    def SliceAt(self, key: slice) -> IArray[T]: return self._AsSpecialized(self._ToSlicedAt(key))

class _IIndexableCollectionAbstract[T](IIndexableCollectionBase):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetContainerAsList(self) -> IListBase[T]:
        ...
class _IReversedCollectionAbstract[T](_IIndexableCollectionAbstract[T], ICollection[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def TryRemoveAt(self, index: int) -> bool|None: return self._GetContainerAsList().TryRemoveAt(self.ReverseIndex(index))
    
    @final
    def Clear(self) -> None: self._GetContainerAsList().Clear()

class ReversedCollectionAbstract[TItem, TList, TMonitor](ReversedArrayAbstract[TItem, TList, TList, TMonitor], _IReversedCollectionAbstract[TItem]):
    def __init__(self, items: TList) -> None: super().__init__(items)
    
    @abstractmethod
    def SliceAt(self, key: slice) -> IListBase[TItem]:
        ...

    def AsReversed(self) -> IListBase[TItem]: return self._GetContainerAsList()
class ReversedCollectionBase[TItem, TListIn, TListOut](ReversedArrayList[TItem, TListIn, TListOut], _IReversedCollectionAbstract[TItem]):
    def __init__(self, items: TListIn) -> None: super().__init__(items)

    @abstractmethod
    def _GetContainerAsList(self) -> IList[TItem]:
        ...
    
    @abstractmethod
    def SliceAt(self, key: slice) -> IList[TItem]:
        ...

    def AsReversed(self) -> IList[TItem]: return self._GetContainerAsList()
class ReversedCollection[TItem, TList](ReversedArrayCollection[TItem, TList], _IReversedCollectionAbstract[TItem]):
    def __init__(self, items: TList) -> None: super().__init__(items)

class ReversedListAbstract[TItem, TListIn, TListOut](ReversedCollectionBase[TItem, TListIn, TListOut], MutableList[TItem], ICursorProvider[TItem]):
    def __init__(self, items: TListIn) -> None:
        def updateFixedSize(func: IFunction[IArray[TItem]]) -> None: self.__fixedSize = func
        def updateCursorProvider(func: IFunction[ILinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__fixedSize: IFunction[IArray[TItem]] = self._CreateFixedSizeView(updateFixedSize) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[ILinkedCursorProvider[TItem]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[ILinkedCursorProvider[TItem]]: return self.__cursorProvider
    
    @abstractmethod
    def _GetInnerContainerAsList(self, container: TListIn) -> IList[TItem]:
        ...

    @final
    def _GetContainerAsList(self) -> IList[TItem]: return self._GetInnerContainerAsList(self._GetContainer())
    
    # Reversing a reversed view is reversing its source, so this goes to the source whole
    # rather than through 2n positional writes. That also keeps it out of reach of a source
    # whose positional write is constrained -- an ordered set refuses a momentary duplicate,
    # which the inherited pairwise implementation produces at every step.
    @final
    def _Reverse(self) -> None: self._GetContainerAsList().AsMutableSequence().reverse()

    @final
    def AsFixedSize(self) -> IArray[TItem]: return self.__fixedSize.GetValue()
    @final
    def AsReversed(self) -> IList[TItem]: return self._GetContainerAsList()
    
    # ReverseIndexFromLast maps k to count - k, hence count at the reversed head and 0 at its tail, both of which the permissive source insertion accepts. No bound needs a special case, and staying on the Try* members keeps the refusal a returned value rather than an exception.
    @final
    def __TryInsert[T, U](self, index: int, value: T, default: U, inserter: Converter[IList[TItem], IndexedValueFunction[T, U]]) -> U:
        return inserter(self._GetContainerAsList())(ReverseIndexFromLast(index, self.GetCount()), value) if self.ValidateIndex(index, True) else default

    @final
    def _TryInsert(self, index: int, value: TItem) -> bool: return self.__TryInsert(index, value, False, lambda items: items.TryInsert)
    @final
    def _Insert(self, index: int, value: TItem) -> None: self.__TryInsert(index, value, None, lambda items: items.Insert)

    @final
    def _TryInsertRange(self, index: int, items: Iterable[TItem]) -> bool: return self.__TryInsert(index, Reverse(items), None, lambda items: items.TryInsertRange) is True
    @final
    def _InsertRange(self, index: int, items: Iterable[TItem]) -> None: self.__TryInsert(index, Reverse(items), None, lambda items: items.InsertRange)
    
    # Each position is mirrored, position k of this view being the inner count - 1 - k. The
    # items go as they came: the question is the content left behind, not where they land. A
    # refusal comes back as it is, the error of no cause naming a position.
    @final
    def CanSetRange(self, indices: ICountableEnumerable[int], items: ICountableEnumerable[TItem], throwOnError: bool = False) -> bool:
        return self._GetContainerAsList().CanSetRange(CreateCountableEnumerable(indices, self.ReverseIndex), items, throwOnError)
    
    @final
    def _RemoveRange(self, index: int, count: int) -> None: self._GetContainerAsList().RemoveRange(self.ReverseRangeStartIndex(index, count), count)

    @overload
    def __setitem__(self, index: SupportsIndex, value: TItem) -> None: ...
    @overload
    def __setitem__(self, index: slice, value: Iterable[TItem]) -> None: ...
    
    # Routed through the primitive rather than mirrored and handed to the inner list, for the
    # same reason as the reversal, extend and AddRange before it: a protocol face that redoes
    # the work by itself diverges from the one that was built for it. Two faces of that here.
    #
    # A resize could not pass at all. The mirror of a non-empty span carries a negated step,
    # which makes the inner assignment an extended slice demanding its exact length, so
    # v[1:3] = (7,) and v[1:3] = (7, 8, 9) both raised where CPython resizes -- and no single
    # mirrored slice can express a reversed resize, the reversal needing a negative step and
    # the resize a step of 1. The primitive expresses it as the two acts this class already
    # mirrors one by one, RemoveRange and InsertRange.
    #
    # And the span was written without being offered to the container: this skipped SetValues,
    # hence CanSetRange, so a container refusing a span for an invariant of its own was met
    # only once the removal had taken place.
    @final
    def __setitem__(self, index: SupportsIndex|slice, value: TItem|Iterable[TItem]) -> None: SetItems(self, index, value)
    
    @final
    def __delitem__(self, index: int|slice) -> None: del self._GetContainerAsList().AsMutableSequence()[self.ReverseIndex(GetSequenceIndex(index, self.GetCount())) if isinstance(index, int) else self.ReverseKey(index)]
class ReversedListBase[TItem, TList](ReversedListAbstract[TItem, TList, TList]):
    def __init__(self, items: TList) -> None: super().__init__(items)
    
    @final
    def SliceAt(self, key: slice) -> IList[TItem]: return self._GetInnerContainerAsList(self._ToSlicedAt(key))

class ReversedSortedListAbstract[TItem: SupportsEqualityAndRichComparison, TList](ReversedCollectionAbstract[TItem, TList, ISortedCollectionViewMonitor[TItem]], Sequence[TItem], IReadOnlySortedListViewProvider[TItem]):
    def __init__(self, items: TList) -> None:
        def update(func: IFunction[ISortedTuple[TItem]]) -> None: self.__readOnly = func
        
        super().__init__(items)
        
        self.__readOnly: IFunction[ISortedTuple[TItem]] = self._CreateReadOnlyView(update) # type: ignore[no-redef]
    
    @abstractmethod
    def _GetInnerContainerAsList(self, container: TList) -> ISortedList[TItem]:
        ...
    @abstractmethod
    def _GetSpecializedContainerAsList(self, container: TList) -> ISortedList[TItem]:
        ...

    @final
    def _CreateCollectionViewMonitor(self) -> ISortedCollectionViewMonitor[TItem]: return SortedCollectionViewMonitor(self)

    @final
    def _GetContainerAsList(self) -> ISortedList[TItem]: return self._GetInnerContainerAsList(self._GetContainer())

    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]: return self._GetContainerAsList().ToImmutable().AsReversed()
    @final
    def ToImmutableSorted(self) -> ImmutableSortedTuple[TItem]: return self._GetContainerAsList().ToImmutableSorted().AsReversed()
    
    @final
    def AddLeft(self, item: TItem) -> None: self._GetContainerAsList().Add(item)
    @final
    def Add(self, item: TItem) -> None: self._GetContainerAsList().AddLeft(item)
    @final
    def AddRange(self, items: Iterable[TItem]|None) -> bool: return self._GetContainerAsList().AddRange(items)
    
    @final
    def _RemoveRange(self, index: int, count: int) -> None: self._GetContainerAsList().RemoveRange(self.ReverseRangeStartIndex(index, count), count)
    
    @final
    def SliceAt(self, key: slice) -> ISortedList[TItem]: return self._GetSpecializedContainerAsList(self._ToSlicedAt(key))

    @final
    def AsReversed(self) -> ISortedList[TItem]: return self._GetContainerAsList()
    
    @final
    def AsReadOnly(self) -> ISortedTuple[TItem]: return self.__readOnly.GetValue()

    @final
    def AsImmutable(self) -> ISortedTuple[TItem]: return self._GetCollectionViewMonitor().GetImmutableView()

class ReversedList[T](ReversedListBase[T, IList[T]], MutableSequenceAbstract[T], IGenericSpecializedConstraintImplementation[ITuple[T], IList[T]]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)
    
    def GetMutability(self) -> Mutability: return Mutability.Mutable
    
    def _GetInnerContainerAsList(self, container: IList[T]) -> IList[T]: return container
    def _GetSpecializedContainerAsList(self, container: IList[T]) -> IList[T]:
        return container
    
    def _SliceAt(self, key: slice) -> IList[T]: return self._GetContainerAsList().SliceAt(key)

class ReversedSortedList[T: SupportsEqualityAndRichComparison](ReversedSortedListAbstract[T, ISortedList[T]], SequenceAbstract[T], _IReversedSortedTuple[T], IReadOnlyCursorProvider[T], IGenericSpecializedConstraintImplementation[ITuple[T], ISortedList[T]]):
    def __init__(self, items: ISortedList[T]) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(update) # type: ignore[no-redef]

    def _GetInnerSequence(self) -> ISortedTuple[T]: return self._GetContainer()

    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    def GetMutability(self) -> Mutability: return Mutability.Mutable
    
    def _GetInnerContainerAsList(self, container: ISortedList[T]) -> ISortedList[T]:
        return container
    def _GetSpecializedContainerAsList(self, container: ISortedList[T]) -> ISortedList[T]:
        return container
    
    def _SliceAt(self, key: slice) -> ISortedList[T]: return self._GetContainerAsList().SliceAt(key)

class IReversedTupleViewProvider[T](_IReversedTupleViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReversedView(self, updater: Method[IFunction[ITuple[T]]]) -> IFunction[ITuple[T]]: return _ReversedTupleUpdater(self, updater)
class IReversedEquatableTupleViewProvider[T](_IReversedEquatableTupleViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReversedView(self, updater: Method[IFunction[IEquatableTuple[T]]]) -> IFunction[IEquatableTuple[T]]: return _ReversedEquatableTupleUpdater(self, updater)
class IReversedHashableTupleViewProvider[T](_IReversedHashableTupleViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReversedView(self, updater: Method[IFunction[IHashableTuple[T]]]) -> IFunction[IHashableTuple[T]]: return _ReversedHashableTupleUpdater(self, updater)

class IReversedSortedTupleViewProvider[T: SupportsEqualityAndRichComparison](_IReversedSortedTupleViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReversedView(self, updater: Method[IFunction[ISortedTuple[T]]]) -> IFunction[ISortedTuple[T]]: return _ReversedSortedTupleUpdater(self, updater)