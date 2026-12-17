from __future__ import annotations

from abc import abstractmethod
from collections.abc import Sized, Container as ContainerBase, Iterable, Iterator, Collection as _Collection, Sequence as _Sequence, MutableSequence as _MutableSequence
from typing import overload, final, Any, Callable, Literal, SupportsIndex
from weakref import ReferenceType, ref

from WinCopies import IInterface, IStringable, Abstract

from WinCopies.Collections import ReadOnlyArray
from WinCopies.Collections.Core import (Mutability, ICountable, IContainer,
                                        ICountableCollection, IReadOnlyCountableList,
                                        IEquatableTuple as IEquatableTupleBase, IHashableTuple as IHashableTupleBase,
                                        IArray as IArrayAbstract,
                                        IListBase as IListAbstractBase,
                                        ISortedTuple as ISortedTupleBase, ISortedList as ISortedListBase,
                                        ICountableList as ICountableListBase)
from WinCopies.Collections.Core.Buffering import (ITuple as _ITuple,  IList as _IList,
                                                  IReadOnlyLinkedCursorProvider, ILinkedCursorProvider)
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider
from WinCopies.Collections.Core.Enumeration import TupleEnumerator, ResumableTupleEnumerator
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerator, IEquatableEnumerable, IHashableEnumerable, IReversableCountableEnumerable, GetIterator, AsIterator
from WinCopies.Collections.Enumeration.Resumable import IResumableCountableEnumerable, IResumableEnumerator
from WinCopies.Collections.Loop import DoForEachAndFirst, AreEquals
from WinCopies.Collections.Registry.Collection.Indexable import IResumableEnumeratorMonitor, ICollectionMonitors as _ICollectionMonitors
from WinCopies.Collections.Util import CreateSequence, CreateTuple, GetSequenceIndex, FindIndex, FindLastIndex, TryBisect, TryBisectWithKey

from WinCopies.IO.Stream import IMemoryTextStream, MemoryTextStream

from WinCopies.Typing import INullable, NotSupportedError, GetNullable, GetNullValue, GetNullableValue
from WinCopies.Typing.Comparison import EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import EqualityComparison, Method, Function, Converter, IFunction, ValueFunction, ValueFunctionUpdater
from WinCopies.Typing.Discard import DiscardReason, DiscardedError
from WinCopies.Typing.Generic import GenericConstraint, IGenericConstraintImplementation
from WinCopies.Typing.Object import IItem
from WinCopies.Typing.Pairing import DualValueBool, CreateDualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class IReadOnlyCollection[T](IReadOnlyCountableList[T], ICountableEnumerable[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def IsResumable(self) -> bool|None: return True
    
    @abstractmethod
    def AsCollection(self) -> _Collection[T]:
        ...
    
    def AsSized(self) -> Sized: return self.AsCollection()
    def AsContainer(self) -> ContainerBase[T]: return self.AsCollection()
    def AsIterable(self) -> Iterable[T]: return self.AsCollection()

class IEnumerableCollection[T](IReadOnlyCollection[T], ICountableCollection[T]):
    def __init__(self) -> None: super().__init__()

class ICollection[T](IEnumerableCollection[T], ICountableListBase[T]):
    def __init__(self) -> None: super().__init__()

class ISequence[T](IReadOnlyCollection[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsSequence(self) -> _Sequence[T]:
        ...

    def AsSized(self) -> Sized: return self.AsSequence()
    def AsContainer(self) -> ContainerBase[T]: return self.AsSequence()
    def AsIterable(self) -> Iterable[T]: return self.AsSequence()
    def AsCollection(self) -> _Collection[T]: return self.AsSequence()
class IMutableSequence[T](ISequence[T], ICollection[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsMutableSequence(self) -> _MutableSequence[T]:
        ...

    def AsSized(self) -> Sized: return self.AsMutableSequence()
    def AsContainer(self) -> ContainerBase[T]: return self.AsMutableSequence()
    def AsIterable(self) -> Iterable[T]: return self.AsMutableSequence()
    def AsCollection(self) -> _Collection[T]: return self.AsMutableSequence()
    def AsSequence(self) -> _Sequence[T]: return self.AsMutableSequence()

class ReadOnlyCollectionBase[T](_Collection[T], IReadOnlyCollection[T]):
    def __init__(self) -> None: super().__init__()
    
    def _TryGetIterator(self) -> Iterator[T]|None: return AsIterator(self.TryGetEnumerator())
    
    @final
    def __len__(self) -> int: return self.GetCount()
    
    @final
    def AsSized(self) -> Sized: return self
    @final
    def AsContainer(self) -> ContainerBase[T]: return self
    @final
    def AsIterable(self) -> Iterable[T]: return self
    @final
    def AsCollection(self) -> _Collection[T]: return self
class ReadOnlyCollection[T](ReadOnlyCollectionBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def __contains__(self, x: object) -> bool: return self.Contains(x)
    
    @final
    def __iter__(self) -> Iterator[T]: return GetIterator(self._TryGetIterator())

class Container[T](ContainerBase[T], IContainer[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def __contains__(self, x: object) -> bool: return self.Contains(x)

class ReadOnlySequence[T](_Sequence[T], ReadOnlyCollectionBase[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def count(self, value: Any) -> int:
        return super().count(value)
    @final
    def index(self, value: Any, start: int = 0, stop: int|None = None) -> int:
        return super().index(value, start, self.GetCount() if stop is None else stop)
    
    @final
    def __contains__(self, x: object) -> bool: return self.Contains(x)
    
    @final
    def __iter__(self) -> Iterator[T]: return GetIterator(self._TryGetIterator())

class _IMutableSequence[T](IMutableSequence[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _ReverseDefault(self) -> None:
        ...

    @abstractmethod
    def _Reverse(self) -> None: # TODO: Should be part of public API and available for arrays and lists
        ...

class Sequence[T](ReadOnlySequence[T], ISequence[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def AsSequence(self) -> _Sequence[T]: return self
class MutableSequence[T](_MutableSequence[T], Sequence[T], _IMutableSequence[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _ReverseDefault(self) -> None:
        return super().reverse()
    
    @final
    def AsMutableSequence(self) -> _MutableSequence[T]: return self

    @final
    def pop(self, index: int = -1) -> T:
        count: int = self.GetCount()
        item: T = self[index := GetSequenceIndex(index, count)]

        self.RemoveAt(index)

        return item
    @final
    def remove(self, value: T) -> None: self.Remove(value)

    @final
    def reverse(self) -> None: self._Reverse()

    @final
    def extend(self, values: Iterable[T]) -> None: self.AddRange(values)

    @final
    def clear(self) -> None: self.Clear()

class IDefaultMutableSequence[T](_IMutableSequence[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _Reverse(self) -> None: self._ReverseDefault()

class IRevocableViewMonitor(IInterface):
    def __init__(self) -> None: super().__init__()
    
    @overload
    def CreateRevocableView[T](self, items: IEquatableTuple[T], onDisposed: Method[DiscardReason]|None = None) -> IEquatableTuple[T]: ...
    @overload
    def CreateRevocableView[T](self, items: ITuple[T], onDisposed: Method[DiscardReason]|None = None) -> ITuple[T]: ...
    
    @abstractmethod
    def CreateRevocableView[T](self, items: IEquatableTuple[T]|ITuple[T], onDisposed: Method[DiscardReason]|None = None) -> IEquatableTuple[T]|ITuple[T]:
        ...
    
    @abstractmethod
    def CreateSortedRevocableView[T: SupportsEqualityAndRichComparison](self, items: ISortedTuple[T], onDisposed: Method[DiscardReason]|None = None) -> ISortedTuple[T]:
        ...

class ICollectionMonitors(_ICollectionMonitors):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetRevocableViewMonitor(self) -> IRevocableViewMonitor:
        ...

class ICollectionViewMonitor[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> ITuple[T]:
        ...

class IEquatableCollectionViewMonitor[T](ICollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> IEquatableTuple[T]:
        ...
class IHashableCollectionViewMonitor[T](ICollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> IHashableTuple[T]:
        ...

class ISortedCollectionViewMonitor[T: SupportsEqualityAndRichComparison](ICollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> ISortedTuple[T]:
        ...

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
# A view reads through its source, so a view standing on a revoked one cannot read what it would
# render. It answers with the representation of its source instead, which degrades without raising,
# as the representation of a view did when it was its source's.
def GetViewString[T](view: ITuple[T], source: IStringable) -> str:
    try: return GetTupleString(view.AsIterable(), view.GetMutability())
    except DiscardedError: return source.ToString()

@overload
def GetImmutableView[T](items: IEquatableTuple[T], monitor: IEquatableCollectionViewMonitor[T]|None) -> IEquatableTuple[T]: ...
@overload
def GetImmutableView[T](items: ITuple[T], monitor: ICollectionViewMonitor[T]|None) -> ITuple[T]: ...

def GetImmutableView[T](items: ITuple[T], monitor: ICollectionViewMonitor[T]|None) -> ITuple[T]:
    """
    Returns the immutable view of a tuple through its view monitor, as AsImmutable does.

    A tuple without a view monitor is its own immutable view, provided that it is immutable.

    Args:
        items: The tuple whose immutable view is requested.
        monitor: The view monitor of the tuple, or None if it has none.

    Returns:
        - The immutable view that the monitor returns.
        - items: it has no view monitor, and is immutable.

    Raises:
        NotSupportedError: If the tuple has no view monitor but is not immutable, which reveals an implementation error, described in ITupleBase._GetCollectionViewMonitor.
    """
    if monitor is None:
        if items.IsImmutable(): return items

        raise NotSupportedError()

    return monitor.GetImmutableView()

# Equality in the order a tuple renders, the rule of equatable and hashable tuples alike: a view
# compares what it reads, not what its source holds.
def AreTuplesEqual[T](items: ITuple[T], item: object) -> bool:
    if items is item: return True
    
    match item:
        case IEquatableTuple(): return AreEquals(items, item)
        case IEquatableTupleBase(): return item.Equals(items)
        
        case _: return False
def GetTupleHash[T](items: Iterable[T]) -> int: return hash(CreateTuple(items)) # TODO: Results from this function should be cached for further use until the source change, like views.

class ICollectionMonitorsProvider(IInterface):
    """
    Gives the collection monitors that the writes of a collection invalidate.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None:
        """
        Returns the collection monitors that the writes of this collection invalidate: its own, or those of the collection that it reads, for a collection that has none of its own, such as a selection tuple.

        Returns:
            - The collection monitors.
            - None: this collection has no collection monitors, as a tuple that is immutable at its construction."""
        ...

class ITupleBase[T](_ITuple[T], ICollectionMonitorsProvider):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsImmutable(self) -> ITuple[T]:
        ...
    
    @abstractmethod
    def ToImmutable(self) -> ImmutableTuple[T]:
        """
        Returns an immutable copy of this tuple, which later changes of this tuple do not affect.

        The copy returned is the same for as long as this tuple does not change and the copy returned before is held somewhere. A tuple that cannot ensure that a kept copy would never be outdated returns a new copy at each call: one that reads a modifiable sequence it does not follow, such as Tuple over a list, and one that reads a modifiable tuple without knowing whether that tuple follows all its own changes, such as CircularTuple. An immutable tuple returns itself.

        Returns:
            An immutable copy of this tuple.

        Remarks:
            A write made directly into a Python sequence that a collection encapsulates escapes the framework: a copy kept by that collection then stays the copy of an earlier state."""
        ...
class ITuple[T](ITupleBase[T], ISequence[T], IReversableCountableEnumerable[T], IResumableCountableEnumerable[T], IReadOnlyLinkedCursorProvider[T], IStringable):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> ITuple[T]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> ITuple[T]:
        ...
    
    @abstractmethod
    def SliceAt(self, key: slice) -> ITuple[T]:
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
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]:
        """
        Returns an immutable equatable copy of this tuple, which later changes of this tuple do not affect.

        The copy returned is the same for as long as this tuple does not change and the copy returned before is held somewhere, with the same exceptions as for ToImmutable. An immutable equatable tuple returns itself.

        Returns:
            An immutable equatable copy of this tuple.

        Remarks:
            A write made directly into a Python sequence that a collection encapsulates escapes the framework: a copy kept by that collection then stays the copy of an earlier state."""
        ...
    
    @abstractmethod
    def SliceAt(self, key: slice) -> IEquatableTuple[T]:
        ...
class IHashableTuple[T: HashableProtocol](IHashableTupleBase[T], IEquatableTuple[T], IHashableEnumerable[T], IItem):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsReversed(self) -> IHashableTuple[T]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> IHashableTuple[T]:
        ...
    
    @final
    def AsImmutable(self) -> IHashableTuple[T]: return self
    
    @abstractmethod
    def SliceAt(self, key: slice) -> IHashableTuple[T]:
        ...

class IArray[T](ITuple[T], IArrayAbstract[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> IArray[T]:
        ...
    
    @abstractmethod
    def SliceAt(self, key: slice) -> IArray[T]:
        ...

class IListBase[T](ITuple[T], IListAbstractBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def SliceAt(self, key: slice) -> IListBase[T]:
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
    def SliceAt(self, key: slice) -> IList[T]:
        ...

class ISortedTuple[T: SupportsEqualityAndRichComparison](ITuple[T], ISortedTupleBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def SliceAt(self, key: slice) -> ISortedTuple[T]:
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

    @abstractmethod
    def ToImmutableSorted(self) -> ImmutableSortedTuple[T]:
        """
        Returns an immutable sorted copy of this tuple, which later changes of this tuple do not affect.

        The copy returned is the same for as long as this tuple does not change and the copy returned before is held somewhere. An immutable sorted tuple returns itself.

        Returns:
            An immutable sorted copy of this tuple.

        Remarks:
            A write made directly into a Python sequence that a collection encapsulates escapes the framework: a copy kept by that collection then stays the copy of an earlier state."""
        ...
class ISortedList[T: SupportsEqualityAndRichComparison](IListBase[T], ISortedListBase[T], ISortedTuple[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def SliceAt(self, key: slice) -> ISortedList[T]:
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

class ISizedList[T](IList[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetMaxLength(self) -> int:
        ...
    
    @abstractmethod
    def ValidateLength(self, count: int) -> bool:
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
class ISortedTupleCollection[T: SupportsEqualityAndRichComparison](ISortedTupleCollectionBase[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetInnerSequence(self) -> _Sequence[T]:
        ...

    @final
    def _CreateImmutableSortedTuple(self) -> ImmutableSortedTuple[T]:
        return _ImmutableSortedTuple[T](CreateTuple(self._GetInnerSequence()))
class ISortedListCollection[T: SupportsEqualityAndRichComparison](ISortedList[T], ISortedTupleCollection[T]):
    def __init__(self) -> None: super().__init__()

class GenericCollectionViewMonitor[TContainer, TInterface](GenericConstraint[TContainer, TInterface]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _AsReadOnly(self, collection: TContainer) -> TContainer: return collection
class IGenericCollectionViewMonitorImplementation[T](GenericCollectionViewMonitor[T, T], IGenericConstraintImplementation[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _AsReadOnly(self, collection: T) -> T: return collection

class CollectionViewMonitorAbstract[TItem, TCollection](Abstract, ICollectionViewMonitor[TItem], GenericCollectionViewMonitor[TCollection, ITuple[TItem]]):
    def __init__(self, items: TCollection) -> None:
        def createView() -> TCollection:
            def getView() -> TCollection:
                view: TCollection|None = _ref()

                return createView() if view is None else view

            view: TCollection = self._CreateView(self._AsReadOnly(self._GetContainer()), onDisposed)

            _ref: ReferenceType[TCollection] = ref(view)

            self.__view = getView

            return view

        def onDisposed(reason: DiscardReason) -> None:
            if reason.IsExplicit(): self.__view = createView

        super().__init__()

        self.__items: TCollection = items
        self.__view: Function[TCollection] = createView # type: ignore[no-redef]

    @abstractmethod
    def _CreateView(self, items: TCollection, onDisposed: Method[DiscardReason]) -> TCollection:
        ...

    @final
    def _GetContainer(self) -> TCollection: return self.__items

    @final
    def _GetImmutableView(self) -> TCollection: return self.__view()

    @final
    def _TryGetMonitor(self) -> IRevocableViewMonitor|None:
        collectionMonitors: ICollectionMonitors|None = self._GetInnerContainer().TryGetCollectionMonitors()

        return None if collectionMonitors is None else collectionMonitors.GetRevocableViewMonitor()

class CollectionViewMonitorBase[T](CollectionViewMonitorAbstract[T, ITuple[T]], IGenericCollectionViewMonitorImplementation[ITuple[T]]):
    def __init__(self, items: ITuple[T]) -> None: super().__init__(items)

    @final
    def GetImmutableView(self) -> ITuple[T]: return self._GetImmutableView()
class CollectionViewMonitor[T](CollectionViewMonitorBase[T]):
    def __init__(self, items: ITuple[T]) -> None: super().__init__(items)

    @final
    def _CreateView(self, items: ITuple[T], onDisposed: Method[DiscardReason]) -> ITuple[T]:
        monitor: IRevocableViewMonitor|None = self._TryGetMonitor()

        return self._GetContainer().ToImmutable() if monitor is None else monitor.CreateRevocableView(items, onDisposed)

class EquatableCollectionViewMonitorBase[T](CollectionViewMonitorAbstract[T, IEquatableTuple[T]], IEquatableCollectionViewMonitor[T], IGenericCollectionViewMonitorImplementation[IEquatableTuple[T]]):
    def __init__(self, items: IEquatableTuple[T]) -> None: super().__init__(items)

    @final
    def GetImmutableView(self) -> IEquatableTuple[T]: return self._GetImmutableView()
class EquatableCollectionViewMonitor[T](EquatableCollectionViewMonitorBase[T]):
    def __init__(self, items: IEquatableTuple[T]) -> None: super().__init__(items)

    @final
    def _CreateView(self, items: IEquatableTuple[T], onDisposed: Method[DiscardReason]) -> IEquatableTuple[T]:
        monitor: IRevocableViewMonitor|None = self._TryGetMonitor()

        return self._GetContainer().ToImmutableEquatable() if monitor is None else monitor.CreateRevocableView(items, onDisposed)

class HashableCollectionViewMonitorBase[T](CollectionViewMonitorAbstract[T, IHashableTuple[T]], IHashableCollectionViewMonitor[T], IGenericCollectionViewMonitorImplementation[IHashableTuple[T]]):
    def __init__(self, items: IHashableTuple[T]) -> None: super().__init__(items)

    @final
    def GetImmutableView(self) -> IHashableTuple[T]: return self._GetImmutableView()
# A HashableCollectionViewMonitor would not make sense as IHashableTuple always returns itself as its immutable view.

class SortedCollectionViewMonitorBase[T: SupportsEqualityAndRichComparison](CollectionViewMonitorAbstract[T, ISortedTuple[T]], ISortedCollectionViewMonitor[T], IGenericCollectionViewMonitorImplementation[ISortedTuple[T]]):
    def __init__(self, items: ISortedTuple[T]) -> None: super().__init__(items)

    @final
    def GetImmutableView(self) -> ISortedTuple[T]: return self._GetImmutableView()
class SortedCollectionViewMonitor[T: SupportsEqualityAndRichComparison](SortedCollectionViewMonitorBase[T]):
    def __init__(self, items: ISortedTuple[T]) -> None: super().__init__(items)

    @final
    def _CreateView(self, items: ISortedTuple[T], onDisposed: Method[DiscardReason]) -> ISortedTuple[T]:
        monitor: IRevocableViewMonitor|None = self._TryGetMonitor()

        return self._GetContainer().ToImmutableSorted() if monitor is None else monitor.CreateSortedRevocableView(items, onDisposed)

class _SequenceAbstract[T](ReadOnlySequence[T], ITuple[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetItem(self, index: SupportsIndex|slice) -> T|_Sequence[T]:
        ...
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> _Sequence[T]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> T|_Sequence[T]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> T|_Sequence[T]: return self._GetItem(index)

class SequenceAbstract[T](Sequence[T], _SequenceAbstract[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _GetItem(self, index: SupportsIndex|slice) -> T|_Sequence[T]: return self.GetAt(GetSequenceIndex(index, self.GetCount())) if isinstance(index, SupportsIndex) else self.SliceAt(index).AsSequence()
class MutableSequenceAbstract[T](MutableSequence[T], IList[T]):
    def __init__(self) -> None: super().__init__()
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> _MutableSequence[T]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> T|_MutableSequence[T]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> T|_MutableSequence[T]: return self.GetAt(GetSequenceIndex(index, self.GetCount())) if isinstance(index, SupportsIndex) else self.SliceAt(index).AsMutableSequence()

@final
class _ImmutableTupleUpdater[T](ValueFunctionUpdater[T]):
    def __init__(self, factory: Function[T], updater: Method[IFunction[T]]) -> None:
        super().__init__(updater)

        self.__factory: Function[T] = factory

    def _GetValue(self) -> T: return self.__factory()

class ImmutableTupleBase[TItem, TCollection](_SequenceAbstract[TItem], IReadOnlyCursorProvider[TItem]):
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

    @final
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None: return None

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

@final
class _ImmutableTuple[T](ImmutableTupleBase[T, "_ImmutableTuple[T]"]):
    def __init__(self, items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T], reversed: ImmutableTuple[T]|None = None) -> None: super().__init__(items, reversed)

    def _ToReversed(self, items: ReadOnlyArray[T]) -> ImmutableTuple[T]: return _ImmutableTuple[T](items, self)

    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._FindFirstIndex(item, predicate)
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._FindLastIndex(item, predicate)

    def SliceAt(self, key: slice) -> ImmutableTuple[T]: return _ImmutableTuple[T](self._GetItems()[key])

    def AsReversed(self) -> ImmutableTuple[T]: return self._AsReversed()

    def AsReadOnly(self) -> ITuple[T]: return self

    def AsImmutable(self) -> ITuple[T]: return self
    def ToImmutable(self) -> ImmutableTuple[T]: return self
@final
class _ImmutableEquatableTuple[T: EquatableProtocol](ImmutableTupleBase[T, "_ImmutableEquatableTuple[T]"], IEquatableTuple[T]):
    def __init__(self, items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T], reversed: ImmutableEquatableTuple[T]|None = None) -> None:
        def update(func: IFunction[ImmutableTuple[T]]) -> None: self.__immutable = func

        super().__init__(items, reversed)

        self.__immutable: IFunction[ImmutableTuple[T]] = _ImmutableTupleUpdater[ImmutableTuple[T]](lambda: _ImmutableTuple[T](self._GetItems()), update) # type: ignore[no-redef]

    def _ToReversed(self, items: ReadOnlyArray[T]) -> ImmutableEquatableTuple[T]: return _ImmutableEquatableTuple[T](items, self)
    
    def Equals(self, item: object) -> bool: return (self is item or self._GetItems() == item._GetItems()) if isinstance(item, _ImmutableEquatableTuple) else (self._GetItems() is item or AreTuplesEqual(self, item))

    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._FindFirstIndex(item, predicate)
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._FindLastIndex(item, predicate)

    def SliceAt(self, key: slice) -> ImmutableEquatableTuple[T]: return _ImmutableEquatableTuple[T](self._GetItems()[key])

    def AsReversed(self) -> ImmutableEquatableTuple[T]: return self._AsReversed()

    def AsReadOnly(self) -> IEquatableTuple[T]: return self

    def AsImmutable(self) -> IEquatableTuple[T]: return self
    
    def ToImmutable(self) -> ImmutableTuple[T]: return self.__immutable.GetValue()
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]: return self

class _ISortOrder(IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def TryBisect[T](self, items: ITuple[T], bisect: Callable[[_Sequence[T], bool], DualValueBool[int]|None], right: bool) -> DualValueBool[int]|None:
        ...

    @abstractmethod
    def Reverse(self) -> _ISortOrder:
        ...
@final
class __AscendingOrder(Abstract, _ISortOrder):
    def __init__(self) -> None: super().__init__()

    def TryBisect[T](self, items: ITuple[T], bisect: Callable[[_Sequence[T], bool], DualValueBool[int]|None], right: bool) -> DualValueBool[int]|None: return bisect(items.AsSequence(), right)

    def Reverse(self) -> _ISortOrder: return _GetDescendingOrder()
@final
class __DescendingOrder(Abstract, _ISortOrder):
    def __init__(self) -> None: super().__init__()

    # A descending tuple bisects its ascending reversed form, and answers in its own positions: its left
    # bound is the count minus the right bound of the ascending form, and the reverse.
    def TryBisect[T](self, items: ITuple[T], bisect: Callable[[_Sequence[T], bool], DualValueBool[int]|None], right: bool) -> DualValueBool[int]|None:
        result: DualValueBool[int]|None = bisect(items.AsReversed().AsSequence(), not right)

        return None if result is None else CreateDualValueBool(items.GetCount() - result.GetKey(), result.GetValue())

    def Reverse(self) -> _ISortOrder: return _GetAscendingOrder()

__ascendingOrder: _ISortOrder = __AscendingOrder()
__descendingOrder: _ISortOrder = __DescendingOrder()

def _GetAscendingOrder() -> _ISortOrder: return __ascendingOrder
def _GetDescendingOrder() -> _ISortOrder: return __descendingOrder

@final
class _ImmutableSortedTuple[T: SupportsEqualityAndRichComparison](ImmutableTupleBase[T, "_ImmutableSortedTuple[T]"], ISortedTupleCollectionBase[T]):
    def __init__(self, items: ReadOnlyArray[T]|_Sequence[T], reversed: _ImmutableSortedTuple[T]|None = None, order: _ISortOrder|None = None) -> None:
        def update(func: IFunction[ImmutableTuple[T]]) -> None: self.__immutable = func

        super().__init__(items, reversed)

        self.__order: _ISortOrder = _GetAscendingOrder() if order is None else order
        self.__immutable: IFunction[ImmutableTuple[T]] = _ImmutableTupleUpdater[ImmutableTuple[T]](lambda: _ImmutableTuple[T](self._GetItems()), update) # type: ignore[no-redef]

    def _ToReversed(self, items: ReadOnlyArray[T]) -> _ImmutableSortedTuple[T]: return _ImmutableSortedTuple[T](items, self, self.__order.Reverse())

    @final
    def __TryBisect(self, bisect: Callable[[_Sequence[T], bool], DualValueBool[int]|None], right: bool) -> DualValueBool[int]: return self._Bisect(self.__order.TryBisect(self, bisect, right))
    
    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._FindIndex(self.TryBisect(item), False) if predicate is None else self._FindFirstIndex(item, predicate)
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._FindIndex(self.TryBisect(item, True), True) if predicate is None else self._FindLastIndex(item, predicate)

    def TryBisect(self, item: T, right: bool = False) -> DualValueBool[int]: return self.__TryBisect(lambda items, right: TryBisect(items, item, right), right)
    def TryBisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[T, U], right: bool = False) -> DualValueBool[int]: return self.__TryBisect(lambda items, right: TryBisectWithKey(items, item, converter, right), right)

    def SliceAt(self, key: slice) -> _ImmutableSortedTuple[T]: return _ImmutableSortedTuple[T](self._GetItems()[key], None, self.__order.Reverse() if key.step is not None and key.step < 0 else self.__order)

    def AsReversed(self) -> _ImmutableSortedTuple[T]: return self._AsReversed()

    def AsReadOnly(self) -> ISortedTuple[T]: return self

    def AsImmutable(self) -> ISortedTuple[T]: return self
    
    def ToImmutable(self) -> ImmutableTuple[T]: return self.__immutable.GetValue()
    def ToImmutableSorted(self) -> _ImmutableSortedTuple[T]: return self

type ImmutableTuple[T] = _ImmutableTuple[T]
type ImmutableEquatableTuple[T: EquatableProtocol] = _ImmutableEquatableTuple[T]

type ImmutableSortedTuple[T: SupportsEqualityAndRichComparison] = _ImmutableSortedTuple[T]

def CreateImmutableTuple[T](items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> ImmutableTuple[T]:
    return _ImmutableTuple[T](items)
def CreateImmutableEquatableTuple[T: EquatableProtocol](items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> ImmutableEquatableTuple[T]:
    return _ImmutableEquatableTuple[T](items)

def GetCount(items: ICountable|Sized) -> int:
    match items:
        case ICountable(): return items.GetCount()
        case Sized(): return len(items)
def TryGetCount(items: ICountable|Sized|None) -> int|None:
    return None if items is None else GetCount(items)

def CountIterable[T](items: ICountable|Sized|Iterable[T]) -> int|None:
    """
    Gets the count of the given items without iterating them, if it is known.

    Unlike Count and CountAsIterable, which materialize an iterable whose count is not known in order to count it, this function never iterates the items. It reads the count of an ICountable, or the length of a Sized, and gives up for any other iterable.

    Args:
        items: The items to count.

    Returns:
        - The count of items, if items is an ICountable or a Sized.
        - Otherwise, None.
    """
    match items:
        case ICountable(): return items.GetCount()
        case Sized(): return len(items)

        case _: return None
def TryCountIterable[T](items: ICountable|Sized|Iterable[T]|None) -> INullable[int]|None:
    """
    Gets the count of the given items without iterating them, if it is known, as CountIterable does, for items that can be None.

    The count is given in a nullable, so that None keeps meaning that items is None, whereas a nullable without a value means that the count of items is not known without iterating them.

    Args:
        items: The items to count, or None.

    Returns:
        - None, if items is None.
        - Otherwise, a nullable that holds the count of items if items is an ICountable or a Sized, and no value for any other iterable.
    """
    return None if items is None else GetNullableValue(CountIterable(items))

def __GetItems[T](items: _Collection[T]) -> tuple[_Collection[T], int]: return (items, len(items))
def __GetSelector[T](selector: Converter[Iterable[T], _Collection[T]]|None) -> Converter[Iterable[T], tuple[_Collection[T], int]]: return lambda items: __GetItems((CreateSequence if selector is None else selector)(items))

@overload
def TryCountFromContainer[TItem, TList](items: ICountableEnumerable[TItem], asIterable: Literal[True], selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> tuple[Iterable[TItem], int]: ...
@overload
def TryCountFromContainer[TItem, TList](items: ICountableEnumerable[TItem], asIterable: Literal[False], selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> tuple[ICountableEnumerable[TItem], int]: ...
@overload
def TryCountFromContainer[T](items: Iterable[T], asIterable: Literal[False] = False, selector: None = None) -> None: ...
@overload
def TryCountFromContainer[TItem, TList](items: Iterable[TItem], asIterable: bool, selector: Converter[Iterable[TItem], tuple[TList, int]]) -> tuple[TList, int]: ...
@overload
def TryCountFromContainer[TItem, TList](items: None, asIterable: bool = False, selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> None: ...
@overload
def TryCountFromContainer[TItem, TList](items: _Collection[TItem], asIterable: Literal[False] = False, selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> tuple[_Collection[TItem]|TList, int]|None: ...

def TryCountFromContainer[TItem, TList](items: ICountableEnumerable[TItem]|_Collection[TItem]|Iterable[TItem]|None, asIterable: bool = False, selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> tuple[ICountableEnumerable[TItem]|_Collection[TItem]|Iterable[TItem]|TList, int]|None:
    match items:
        case None: return None

        case ICountableEnumerable(): return (items.AsIterable() if asIterable else items, items.GetCount())
        case _Collection(): return __GetItems(items)
        
        case _: return None if selector is None else selector(items)

@overload
def Count[T](items: ICountableEnumerable[T], selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[ICountableEnumerable[T], int]: ...
@overload
def Count[T](items: _Collection[T]|Iterable[T], selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[_Collection[T], int]: ...
@overload
def Count[T](items: None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> None: ...
@overload
def Count[T](items: ICountableEnumerable[T]|_Collection[T]|Iterable[T]|None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[ICountableEnumerable[T]|_Collection[T], int]|None: ...

def Count[T](items: ICountableEnumerable[T]|_Collection[T]|Iterable[T]|None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[ICountableEnumerable[T]|_Collection[T], int]|None:
    """
    Gets the given items with their count, and materializes them first if their count is not known without iterating them.

    An ICountableEnumerable is given as it is, with its count, and a Collection, in the sense of collections.abc, as it is, with its length. Any other iterable is materialized by selector, and the result is given with its length.

    Args:
        items: The items to count, or None.
        selector: Materializes an iterable whose count is not known without iterating it. If None, the iterable is materialized in a tuple.

    Returns:
        - None, if items is None.
        - Otherwise, the items, or their materialization, with their count.
    """
    return TryCountFromContainer(items, False, __GetSelector(selector))

@overload
def CountAsIterable[T](items: ICountableEnumerable[T], selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[Iterable[T], int]: ...
@overload
def CountAsIterable[T](items: _Collection[T]|Iterable[T], selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[_Collection[T], int]: ...
@overload
def CountAsIterable[T](items: None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> None: ...
@overload
def CountAsIterable[T](items: ICountableEnumerable[T]|_Collection[T]|Iterable[T]|None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[_Collection[T]|Iterable[T], int]|None: ...

def CountAsIterable[T](items: ICountableEnumerable[T]|_Collection[T]|Iterable[T]|None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[_Collection[T]|Iterable[T], int]|None:
    """
    Gets the given items as an iterable with their count, and materializes them first if their count is not known without iterating them.

    It does what Count does, except that an ICountableEnumerable is given as its AsIterable method gives it.

    Args:
        items: The items to count, or None.
        selector: Materializes an iterable whose count is not known without iterating it. If None, the iterable is materialized in a tuple.

    Returns:
        - None, if items is None.
        - Otherwise, the items as an iterable, or their materialization, with their count.
    """
    return TryCountFromContainer(items, True, __GetSelector(selector))

@overload
def TryGetEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor, strict: bool = False) -> IEnumerator[T]: ...
@overload
def TryGetEnumerator[T](items: ITuple[T], enumeratorMonitor: None, strict: bool = False) -> None: ...
@overload
def TryGetEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IEnumerator[T]|None: ...

def TryGetEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IEnumerator[T]|None:
    return None if enumeratorMonitor is None else enumeratorMonitor.CreateEnumerator(items, strict)
def GetEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IEnumerator[T]:
    enumerator: IEnumerator[T]|None = TryGetEnumerator(items, enumeratorMonitor, strict)

    return TupleEnumerator[T](items) if enumerator is None else enumerator

@overload
def TryGetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor, strict: bool = False) -> IResumableEnumerator[T]: ...
@overload
def TryGetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: None, strict: bool = False) -> None: ...
@overload
def TryGetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IResumableEnumerator[T]|None: ...

def TryGetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IResumableEnumerator[T]|None:
    return None if enumeratorMonitor is None else enumeratorMonitor.CreateResumableEnumerator(items, strict)
def GetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IResumableEnumerator[T]:
    enumerator: IResumableEnumerator[T]|None = TryGetResumableEnumerator(items, enumeratorMonitor, strict)

    return ResumableTupleEnumerator[T](items) if enumerator is None else enumerator