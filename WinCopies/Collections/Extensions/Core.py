from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Sequence as _Sequence, MutableSequence as _MutableSequence
from typing import overload, final, Any, SupportsIndex

from WinCopies import IInterface, Abstract
from WinCopies.Collections.Core import ITuple as _ITupleCore
from WinCopies.Collections.Core.Enumeration import TupleEnumerator, ResumableTupleEnumerator
from WinCopies.Collections.Enumeration.Core import IInvalidatableEnumerator
from WinCopies.Collections.Enumeration.Resumable import IInvalidatableResumableEnumerator
from WinCopies.Collections.Extensions import Sequence, MutableSequence
from WinCopies.Collections.Extensions.Immutable import ImmutableTupleCollection, ImmutableTuple as _ImmutableTupleBase, ImmutableEquatableTupleCollection, ImmutableEquatableTuple as _ImmutableEquatableTupleBase, ImmutableSortedTupleCollection, ImmutableSortedTuple as _ImmutableSortedTupleBase
from WinCopies.Collections.Extensions.Immutable.Builder import IImmutableBuilder, BuilderStorage
from WinCopies.Collections.Extensions.Immutable.Reversed import ReversedImmutableTuple, ReversedImmutableEquatableTuple
from WinCopies.Collections.Extensions.Kernel import (ITupleBase as _ITupleBase, ITuple as _ITuple, IEquatableTuple as _IEquatableTuple, IHashableTuple as _IHashableTuple, ISortedTuple as _ISortedTuple,
                                                     IArray as _IArray, IListBase as _IListBase, IList as _IList, ISortedList as _ISortedList, ISizedList as _ISizedList,
                                                     SequenceAbstract as SequenceAbstractBase)
from WinCopies.Collections.Extensions.Monitoring import ICollectionMonitors as _ICollectionMonitors, ICollectionMonitorsProvider as _ICollectionMonitorsProvider
from WinCopies.Collections.Extensions.Reversed import IReversedSortedTuple
from WinCopies.Collections.Extensions.Sorted import IImmutableSortedTupleProvider as _IImmutableSortedTupleProvider, ISortedTupleCollection as _ISortedTupleCollection, ISortedListCollection as _ISortedListCollection
from WinCopies.Collections.Generation import IRemovable
from WinCopies.Collections.Registry import IActivatableMonitor, IActivationObject
from WinCopies.Collections.Registry.Collection.Indexable import EnumeratorCreationOptions, IResumableEnumeratorMonitor
from WinCopies.Collections.Util import GetSequenceIndex, GetSlice, CreateTuple
from WinCopies.Enum import HasFlag
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Comparison import EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Method
from WinCopies.Typing.Discard import DiscardReason
from WinCopies.Typing.Generic import IGenericConstraintImplementation
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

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

class ICollectionMonitors(_ICollectionMonitors[IRevocableViewMonitor]):
    def __init__(self) -> None: super().__init__()

class ICollectionMonitorsProvider(_ICollectionMonitorsProvider[IRevocableViewMonitor]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetCollectionMonitors(self) -> ICollectionMonitors:
        ...

class ITupleBase[T](_ITupleBase[T], ICollectionMonitorsProvider):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsImmutable(self) -> ITuple[T]:
        ...

    @abstractmethod
    def ToImmutable(self) -> ImmutableTuple[T]:
        """
        Returns an immutable copy of this tuple, which later changes of this tuple do not affect.

        The copy returned is the same for as long as this tuple does not change and the copy returned before is held somewhere, if this tuple is tracked, as IsTracked tells. A tuple that is not tracked returns a new copy at each call, so that a write made outside the framework into what it reads, such as a Python sequence that it encapsulates, is never missed. An immutable tuple returns itself.

        Returns:
            An immutable copy of this tuple."""
        ...
class ITuple[T](ITupleBase[T], _ITuple[T]):
    """A tuple that also gives an immutable copy of itself and its collection monitors, which the ITuple of Kernel does not promise."""

    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> ITuple[T]:
        ...
    
    @abstractmethod
    def AsReversed(self) -> ITuple[T]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> ITuple[T]:
        ...

    @abstractmethod
    def AsImmutable(self) -> ITuple[T]:
        ...

class IEquatableTuple[T: EquatableProtocol](_IEquatableTuple[T], ITuple[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> IEquatableTuple[T]:
        ...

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
class IHashableTuple[T: HashableProtocol](_IHashableTuple[T], IEquatableTuple[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> IHashableTuple[T]:
        ...

    @abstractmethod
    def AsReversed(self) -> IHashableTuple[T]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> IHashableTuple[T]:
        ...
    
    @final
    def AsImmutable(self) -> IHashableTuple[T]: return self

class IArray[T](ITuple[T], _IArray[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> IArray[T]:
        ...
    
    @abstractmethod
    def AsReversed(self) -> IArray[T]:
        ...

class IListBase[T](ITuple[T], _IListBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> IListBase[T]:
        ...

    @abstractmethod
    def AsReversed(self) -> IListBase[T]:
        ...
class IList[T](IArray[T], IListBase[T], _IList[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def ToSlice(self, key: slice, start: int = 0) -> IList[T]:
        ...
    
    @abstractmethod
    def AsFixedSize(self) -> IArray[T]:
        ...
    
    @abstractmethod
    def AsReversed(self) -> IList[T]:
        ...

class ISortedTuple[T: SupportsEqualityAndRichComparison](ITuple[T], _ISortedTuple[T]):
    def __init__(self) -> None: super().__init__()
    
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
class ISortedList[T: SupportsEqualityAndRichComparison](IListBase[T], ISortedTuple[T], _ISortedList[T]):
    def __init__(self) -> None: super().__init__()
    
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

class ISizedList[T](IList[T], _ISizedList[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetMaxLength(self) -> int:
        ...
    
    @abstractmethod
    def ValidateLength(self, count: int) -> bool:
        ...

class IListBuilder[TItem, TImmutable](IList[TItem], IImmutableBuilder[TImmutable]):
    """A list that builds from its items an immutable collection of type TImmutable."""

    def __init__(self) -> None: super().__init__()

class _SequenceAbstract[T](SequenceAbstractBase[T], ITuple[T]):
    def __init__(self) -> None: super().__init__()

class SequenceAbstract[T](Sequence[T], _SequenceAbstract[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _GetItem(self, index: SupportsIndex|slice) -> T|_Sequence[T]: return self.ToSlice(index).AsSequence() if isinstance(index, slice) else self.GetAt(GetSequenceIndex(index, self.GetCount()))
class MutableSequenceAbstract[T](MutableSequence[T], IList[T]):
    def __init__(self) -> None: super().__init__()
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> _MutableSequence[T]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> T|_MutableSequence[T]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> T|_MutableSequence[T]: return self.ToSlice(index).AsMutableSequence() if isinstance(index, slice) else self.GetAt(GetSequenceIndex(index, self.GetCount()))

class IImmutableSortedTupleProvider[T: SupportsEqualityAndRichComparison](_IImmutableSortedTupleProvider[T, "ImmutableSortedTuple[T]"]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateImmutableSortedTuple(self) -> ImmutableSortedTuple[T]:
        return _CreateImmutableSortedTuple(self._GetInnerSequence())

    @staticmethod
    @final
    def _CreateSortedTupleBuilderStorage() -> BuilderStorage[T, ImmutableSortedTuple[T]]:
        """
        Creates a storage that builds an immutable sorted tuple.

        Returns:
            An empty storage, whose items must stand in ascending order when it builds, which is not checked.
        """
        return BuilderStorage(_BuiltSortedTuple)

class ISortedTupleCollection[T: SupportsEqualityAndRichComparison](ISortedTuple[T], _ISortedTupleCollection[T, "ImmutableSortedTuple[T]"], IImmutableSortedTupleProvider[T]):
    def __init__(self) -> None: super().__init__()
class ISortedListCollection[T: SupportsEqualityAndRichComparison](ISortedList[T], _ISortedListCollection[T, "ImmutableSortedTuple[T]"], ISortedTupleCollection[T], IImmutableSortedTupleProvider[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsImmutable(self) -> ISortedTuple[T]:
        ...

class ISortedListBuilder[TItem: SupportsEqualityAndRichComparison, TImmutable](ISortedList[TItem], IImmutableBuilder[TImmutable]):
    """A sorted list that builds from its items an immutable collection of type TImmutable."""

    def __init__(self) -> None: super().__init__()

class _DefaultMonitor(Abstract, IResumableEnumeratorMonitor, IRevocableViewMonitor, IRemovable):
    """The monitor of a collection that cannot change. It registers and invalidates nothing, gives a collection as its own view, and creates enumerators that it does not register."""

    def __init__(self) -> None: super().__init__()

    @overload
    def CreateRevocableView[T](self, items: IEquatableTuple[T], onDisposed: Method[DiscardReason]|None = None) -> IEquatableTuple[T]: ...
    @overload
    def CreateRevocableView[T](self, items: ITuple[T], onDisposed: Method[DiscardReason]|None = None) -> ITuple[T]: ...
    
    @final
    def CreateRevocableView[T](self, items: IEquatableTuple[T]|ITuple[T], onDisposed: Method[DiscardReason]|None = None) -> IEquatableTuple[T]|ITuple[T]: return items
    
    @final
    def CreateSortedRevocableView[T: SupportsEqualityAndRichComparison](self, items: ISortedTuple[T], onDisposed: Method[DiscardReason]|None = None) -> ISortedTuple[T]: return items

    @final
    def _SetActivationObject(self, activationObject: IActivationObject) -> None: pass

    @final
    def IsActive(self) -> bool: return False

    @final
    def RegisterMonitor(self, item: IActivatableMonitor) -> IRemovable: return self

    @final
    def InvalidateObjects(self) -> None: pass

    @final
    def Remove(self) -> None: pass

    @final
    def CreateEnumerator[T](self, items: _ITupleCore[T], options: EnumeratorCreationOptions = EnumeratorCreationOptions.Null) -> IInvalidatableEnumerator[T]: return TupleEnumerator(items, HasFlag(options, EnumeratorCreationOptions.Reversed))
    @final
    def CreateResumableEnumerator[T](self, items: _ITupleCore[T], options: EnumeratorCreationOptions = EnumeratorCreationOptions.Null) -> IInvalidatableResumableEnumerator[T]: return ResumableTupleEnumerator(items, HasFlag(options, EnumeratorCreationOptions.Reversed))

@final
class _CollectionMonitors(_DefaultMonitor, ICollectionMonitors):
    """The collection monitors of a collection that cannot change."""

    def __init__(self) -> None: super().__init__()

    def RegisterObject(self, item: IActivatableMonitor) -> None: pass

    def GetEnumeratorMonitor(self) -> IResumableEnumeratorMonitor: return self
    def GetRevocableViewMonitor(self) -> IRevocableViewMonitor: return self

__collectionMonitors: ICollectionMonitors = _CollectionMonitors()

def _GetCollectionMonitors() -> ICollectionMonitors:
    """Returns the collection monitors that all the collections that cannot change share."""

    return __collectionMonitors

def _CreateImmutableSortedTuple[T: SupportsEqualityAndRichComparison](items: _Sequence[T]) -> ImmutableSortedTuple[T]:
    """
    Creates an immutable sorted tuple of the given items.

    Args:
        items: The items, in ascending order, which is not checked.

    Returns:
        - The tuple that GetEmptyImmutableSortedTuple returns, if there is no item.
        - Otherwise, a new immutable sorted tuple of items.
    """
    return _ImmutableSortedTuple(items) if len(items) > 0 else GetEmptyImmutableSortedTuple()
def _CreateImmutableSortedSlice[T: SupportsEqualityAndRichComparison](items: _Sequence[T], key: slice, start: int) -> ImmutableSortedTuple[T]|ImmutableTuple[T]:
    """
    Creates the slice of an immutable sorted tuple.

    Args:
        items: The items of the tuple, in ascending order.
        key: The slice.
        start: The position in items from which key counts.

    Returns:
        - A plain immutable tuple of the items selected, if start is not 0, since they can be out of order.
        - Otherwise, an immutable sorted tuple of them, or its reversed view if the step of key is negative, since the items of an immutable sorted tuple stand in ascending order.
    """
    if start != 0: return CreateImmutableTuple(GetSlice(items, key, start))

    items = items[key]

    return _CreateImmutableSortedTuple(items[::-1]).AsReversed() if key.step is not None and key.step < 0 else _CreateImmutableSortedTuple(items)

@final
class _ImmutableTuple[T](_ImmutableTupleBase[T, "ImmutableTuple[T]"], ITuple[T]):
    def __init__(self, items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> None: super().__init__(items)

    def _CreateImmutableTuple(self, items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> ImmutableTuple[T]: return CreateImmutableTuple(items)
    def _CreateReversedView(self) -> ImmutableTuple[T]: return _ReversedImmutableTuple(self) if self.HasItems() else self

    def GetCollectionMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    def ToSlice(self, key: slice, start: int = 0) -> ImmutableTuple[T]: return self._ToSlice(key, start)

    def AsReversed(self) -> ImmutableTuple[T]: return self._AsReversed()

    def AsReadOnly(self) -> ImmutableTuple[T]: return self

    def AsImmutable(self) -> ImmutableTuple[T]: return self
    def ToImmutable(self) -> ImmutableTuple[T]: return self
@final
class _ImmutableEquatableTuple[T: EquatableProtocol](_ImmutableEquatableTupleBase[T, "ImmutableEquatableTuple[T]", "ImmutableTuple[T]"], IEquatableTuple[T]):
    def __init__(self, items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> None: super().__init__(items)

    def _CreateTuple(self, items: _Sequence[T]) -> ImmutableTuple[T]: return CreateImmutableTuple(items)
    def _CreateImmutableTuple(self, items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> ImmutableEquatableTuple[T]: return CreateImmutableEquatableTuple(items)
    def _CreateReversedView(self) -> ImmutableEquatableTuple[T]: return _ReversedImmutableEquatableTuple(self) if self.HasItems() else self

    def GetCollectionMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    def ToSlice(self, key: slice, start: int = 0) -> ImmutableEquatableTuple[T]: return self._ToSlice(key, start)

    def AsReversed(self) -> ImmutableEquatableTuple[T]: return self._AsReversed()

    def AsReadOnly(self) -> ImmutableEquatableTuple[T]: return self

    def AsImmutable(self) -> ImmutableEquatableTuple[T]: return self

    def ToImmutable(self) -> ImmutableTuple[T]: return self._ToImmutable()
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]: return self

@final
class _ImmutableSortedTuple[T: SupportsEqualityAndRichComparison](_ImmutableSortedTupleBase[T, "ImmutableSortedTuple[T]", "ImmutableTuple[T]"], ISortedTuple[T]):
    def __init__(self, items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> None: super().__init__(items)

    def _CreateTuple(self, items: _Sequence[T]) -> ImmutableTuple[T]: return CreateImmutableTuple(items)
    def _CreateReversedView(self) -> ImmutableSortedTuple[T]: return _ReversedImmutableSortedTuple(self) if self.HasItems() else self

    def GetCollectionMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    @overload
    def ToSlice(self, key: slice) -> ImmutableSortedTuple[T]: ...
    @overload
    def ToSlice(self, key: slice, start: int = 0) -> ImmutableSortedTuple[T]|ImmutableTuple[T]: ...
    
    def ToSlice(self, key: slice, start: int = 0) -> ImmutableSortedTuple[T]|ImmutableTuple[T]: return _CreateImmutableSortedSlice(self._GetItems(), key, start)

    def AsReversed(self) -> ImmutableSortedTuple[T]: return self._AsReversed()

    def AsReadOnly(self) -> ImmutableSortedTuple[T]: return self

    def AsImmutable(self) -> ImmutableSortedTuple[T]: return self

    def ToImmutable(self) -> ImmutableTuple[T]: return self._ToImmutable()
    def ToImmutableSorted(self) -> ImmutableSortedTuple[T]: return self

@final
class _BuiltTuple[T](ImmutableTupleCollection[T, "ImmutableTuple[T]"], ITuple[T]):
    """
    An immutable tuple that takes over the container in which its items were gathered, and copies nothing.

    Args:
        items: The container, which nothing may change any more.
    """
    def __init__(self, items: _Sequence[T]) -> None: super().__init__(items)

    def _CreateImmutableTuple(self, items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> ImmutableTuple[T]: return CreateImmutableTuple(items)
    def _CreateReversedView(self) -> ImmutableTuple[T]: return _ReversedImmutableTuple(self)

    def GetCollectionMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    def ToSlice(self, key: slice, start: int = 0) -> ImmutableTuple[T]: return self._ToSlice(key, start)

    def AsReversed(self) -> ImmutableTuple[T]: return self._AsReversed()

    def AsReadOnly(self) -> ImmutableTuple[T]: return self

    def AsImmutable(self) -> ImmutableTuple[T]: return self
    def ToImmutable(self) -> ImmutableTuple[T]: return self
@final
class _BuiltEquatableTuple[T: EquatableProtocol](ImmutableEquatableTupleCollection[T, "ImmutableEquatableTuple[T]", "ImmutableTuple[T]"], IEquatableTuple[T]):
    """
    An immutable tuple that compares by its items, takes over the container in which they were gathered, and copies nothing. Its plain form holds the same container.

    Args:
        items: The container, which nothing may change any more.
    """
    def __init__(self, items: _Sequence[T]) -> None: super().__init__(items)

    def _CreateTuple(self, items: _Sequence[T]) -> ImmutableTuple[T]: return _BuiltTuple(items)
    def _CreateImmutableTuple(self, items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> ImmutableEquatableTuple[T]: return CreateImmutableEquatableTuple(items)
    def _CreateReversedView(self) -> ImmutableEquatableTuple[T]: return _ReversedImmutableEquatableTuple(self)

    def GetCollectionMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    def ToSlice(self, key: slice, start: int = 0) -> ImmutableEquatableTuple[T]: return self._ToSlice(key, start)

    def AsReversed(self) -> ImmutableEquatableTuple[T]: return self._AsReversed()

    def AsReadOnly(self) -> ImmutableEquatableTuple[T]: return self

    def AsImmutable(self) -> ImmutableEquatableTuple[T]: return self

    def ToImmutable(self) -> ImmutableTuple[T]: return self._ToImmutable()
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]: return self

@final
class _BuiltSortedTuple[T: SupportsEqualityAndRichComparison](ImmutableSortedTupleCollection[T, "ImmutableSortedTuple[T]", "ImmutableTuple[T]"], ISortedTuple[T]):
    """
    An immutable sorted tuple that takes over the container in which its items were gathered, and copies nothing. Its plain form holds the same container.

    Args:
        items: The container, already in ascending order, which is not checked, and which nothing may change any more.
    """
    def __init__(self, items: _Sequence[T]) -> None: super().__init__(items)

    def _CreateTuple(self, items: _Sequence[T]) -> ImmutableTuple[T]: return _BuiltTuple(items)
    def _CreateReversedView(self) -> ImmutableSortedTuple[T]: return _ReversedImmutableSortedTuple(self)

    def GetCollectionMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    @overload
    def ToSlice(self, key: slice) -> ImmutableSortedTuple[T]: ...
    @overload
    def ToSlice(self, key: slice, start: int = 0) -> ImmutableSortedTuple[T]|ImmutableTuple[T]: ...
    
    def ToSlice(self, key: slice, start: int = 0) -> ImmutableSortedTuple[T]|ImmutableTuple[T]: return _CreateImmutableSortedSlice(self._GetItems(), key, start)

    def AsReversed(self) -> ImmutableSortedTuple[T]: return self._AsReversed()

    def AsReadOnly(self) -> ImmutableSortedTuple[T]: return self

    def AsImmutable(self) -> ImmutableSortedTuple[T]: return self

    def ToImmutable(self) -> ImmutableTuple[T]: return self._ToImmutable()
    def ToImmutableSorted(self) -> ImmutableSortedTuple[T]: return self

@final
class _ReversedImmutableTuple[T](ReversedImmutableTuple[T, "ImmutableTuple[T]"], ITuple[T], IGenericConstraintImplementation[_ITuple[T]]):
    def __init__(self, items: ImmutableTuple[T]) -> None: super().__init__(items)

    def GetCollectionMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    def ToSlice(self, key: slice, start: int = 0) -> ImmutableTuple[T]: return self._GetContainer().ToSlice(self.ReverseKey(key), -start)

    def AsReversed(self) -> ImmutableTuple[T]: return self._GetContainer()

    def AsReadOnly(self) -> ImmutableTuple[T]: return self

    def AsImmutable(self) -> ImmutableTuple[T]: return self
    def ToImmutable(self) -> ImmutableTuple[T]: return self
@final
class _ReversedImmutableEquatableTuple[T: EquatableProtocol](ReversedImmutableEquatableTuple[T, "ImmutableEquatableTuple[T]"], IEquatableTuple[T], IGenericConstraintImplementation[_ITuple[T]]):
    def __init__(self, items: ImmutableEquatableTuple[T]) -> None: super().__init__(items)

    def GetCollectionMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    def ToSlice(self, key: slice, start: int = 0) -> ImmutableEquatableTuple[T]: return self._GetContainer().ToSlice(self.ReverseKey(key), -start)

    def AsReversed(self) -> ImmutableEquatableTuple[T]: return self._GetContainer()

    def AsReadOnly(self) -> ImmutableEquatableTuple[T]: return self

    def AsImmutable(self) -> ImmutableEquatableTuple[T]: return self

    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable().AsReversed()
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]: return self

@final
class _ReversedImmutableSortedTuple[T: SupportsEqualityAndRichComparison](ReversedImmutableTuple[T, "ImmutableSortedTuple[T]"], IReversedSortedTuple[T], ISortedTuple[T], IGenericConstraintImplementation[_ITuple[T]]):
    def __init__(self, items: ImmutableSortedTuple[T]) -> None: super().__init__(items)

    def _GetInnerSequence(self) -> ImmutableSortedTuple[T]: return self._GetContainer()

    def GetCollectionMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    @overload
    def ToSlice(self, key: slice) -> ImmutableSortedTuple[T]: ...
    @overload
    def ToSlice(self, key: slice, start: int = 0) -> ImmutableSortedTuple[T]|ImmutableTuple[T]: ...
    
    def ToSlice(self, key: slice, start: int = 0) -> ImmutableSortedTuple[T]|ImmutableTuple[T]: return self._GetContainer().ToSlice(self.ReverseKey(key), -start)

    def AsReversed(self) -> ImmutableSortedTuple[T]: return self._GetContainer()

    def AsReadOnly(self) -> ImmutableSortedTuple[T]: return self

    def AsImmutable(self) -> ImmutableSortedTuple[T]: return self

    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable().AsReversed()
    def ToImmutableSorted(self) -> ImmutableSortedTuple[T]: return self

type ImmutableTuple[T] = _ImmutableTuple[T]|_BuiltTuple[T]|_ReversedImmutableTuple[T]
type ImmutableEquatableTuple[T: EquatableProtocol] = _ImmutableEquatableTuple[T]|_BuiltEquatableTuple[T]|_ReversedImmutableEquatableTuple[T]

type ImmutableSortedTuple[T: SupportsEqualityAndRichComparison] = _ImmutableSortedTuple[T]|_BuiltSortedTuple[T]|_ReversedImmutableSortedTuple[T]

__emptyTuple: ImmutableTuple[Any] = _ImmutableTuple(())
__emptyEquatableTuple: ImmutableEquatableTuple[Any] = _ImmutableEquatableTuple(())
__emptySortedTuple: ImmutableSortedTuple[Any] = _ImmutableSortedTuple(())

def GetEmptyImmutableTuple[T]() -> ImmutableTuple[T]:
    """
    Gets the immutable tuple that has no items.

    Returns:
        The empty immutable tuple, which is the same object at each call.
    """
    return __emptyTuple
def GetEmptyImmutableEquatableTuple[T: EquatableProtocol]() -> ImmutableEquatableTuple[T]:
    """
    Gets the immutable tuple that compares by its items and has none.

    Returns:
        The empty immutable equatable tuple, which is the same object at each call.
    """
    return __emptyEquatableTuple
def GetEmptyImmutableSortedTuple[T: SupportsEqualityAndRichComparison]() -> ImmutableSortedTuple[T]:
    """
    Gets the immutable sorted tuple that has no items.

    Returns:
        The empty immutable sorted tuple, which is the same object at each call.
    """
    return __emptySortedTuple

def CreateImmutableTuple[T](items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> ImmutableTuple[T]:
    """
    Creates an immutable tuple of the given items.

    Args:
        items: The items, shared if they are a Python tuple, and copied otherwise.

    Returns:
        - The tuple that GetEmptyImmutableTuple returns, if there is no item.
        - Otherwise, a new immutable tuple of items.
    """
    values: ReadOnlyArray[T] = CreateTuple(items)

    return _ImmutableTuple(values) if len(values) > 0 else GetEmptyImmutableTuple()
def CreateImmutableEquatableTuple[T: EquatableProtocol](items: ReadOnlyArray[T]|_Sequence[T]|Iterable[T]) -> ImmutableEquatableTuple[T]:
    """
    Creates an immutable tuple that compares by the given items.

    Args:
        items: The items, shared if they are a Python tuple, and copied otherwise.

    Returns:
        - The tuple that GetEmptyImmutableEquatableTuple returns, if there is no item.
        - Otherwise, a new immutable equatable tuple of items.
    """
    values: ReadOnlyArray[T] = CreateTuple(items)

    return _ImmutableEquatableTuple(values) if len(values) > 0 else GetEmptyImmutableEquatableTuple()

def CreateTupleBuilderStorage[T]() -> BuilderStorage[T, ImmutableTuple[T]]:
    """
    Creates a storage that builds an immutable tuple.

    Returns:
        An empty storage.
    """
    return BuilderStorage(_BuiltTuple)
def CreateEquatableTupleBuilderStorage[T: EquatableProtocol]() -> BuilderStorage[T, ImmutableEquatableTuple[T]]:
    """
    Creates a storage that builds an immutable tuple that compares by its items.

    Returns:
        An empty storage.
    """
    return BuilderStorage(_BuiltEquatableTuple)