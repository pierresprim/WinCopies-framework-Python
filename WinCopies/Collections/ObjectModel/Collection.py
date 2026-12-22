from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, MutableSequence as MutableSequenceBase
from typing import overload, final, SupportsIndex

from WinCopies import IInterface, Abstract, IsTrue
from WinCopies.Collections.Core import Mutability, IAbstractionWriteOnlyIndexable
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider, ILinkedCursorProvider
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider, ICursorProvider
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions import MutableSequence
from WinCopies.Collections.Extensions.Collection import KeyableBase, CollectionAbstract
from WinCopies.Collections.Extensions.Core import (ICollectionMonitors,
                                                   ITuple, IArray, IList,
                                                   ImmutableTuple,
                                                   SequenceAbstract)
from WinCopies.Collections.Extensions.Util import GetViewString
from WinCopies.Collections.Generation import IRemovable
from WinCopies.Collections.Range import SetItems, RemoveItems
from WinCopies.Collections.Util import GetSequenceIndex
from WinCopies.Typing import INullable
from WinCopies.Typing.Delegate import Method, IFunction, EqualityComparison, ValueFunctionUpdater
from WinCopies.Typing.Delegate.Event import IEventManager, EventHandler, EventManager, SharedEventMonitor
from WinCopies.Typing.Enum import UnorderedIntEnum
from WinCopies.Typing.Generic import IGenericConstraintImplementation, GenericConstraint
from WinCopies.Typing.Monitoring import IMonitor

class CollectionAbstractor[T](MutableSequence[T], KeyableBase[int, T], IList[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.Mutable
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> MutableSequenceBase[T]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> T|MutableSequenceBase[T]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> T|MutableSequenceBase[T]: return self.GetAt(GetSequenceIndex(index, self.GetCount())) if isinstance(index, SupportsIndex) else self.SliceAt(index).AsMutableSequence()

class CollectionBase[TItem, TList](CollectionAbstractor[TItem], ICursorProvider[TItem], GenericConstraint[TList, IList[TItem]]):
    def __init__(self, items: TList) -> None:
        def updateCursorProvider(func: IFunction[ILinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func
        
        super().__init__()

        self.__items: TList = items
        
        self.__cursorProvider: IFunction[ILinkedCursorProvider[TItem]] = self._CreateCursorProvider(updateCursorProvider) #type: ignore[no-redef]
    
    @final
    def _GetCursorProvider(self) -> IFunction[ILinkedCursorProvider[TItem]]: return self.__cursorProvider
    
    @final
    def _GetContainer(self) -> TList: return self.__items
    
    def _SetItem(self, index: int, item: TItem, throwOnError: bool) -> bool:
        items: IList[TItem] = self._GetInnerContainer()

        return IsTrue((items.SetAt if throwOnError else items.TrySetAt)(index, item))
    
    def _MoveItem(self, x: int, y: int) -> None:
        self._GetInnerContainer().Move(x, y)
    
    def _SwapItems(self, x: int, y: int) -> None:
        self._GetInnerContainer().Swap(x, y)
    
    # The reversal had no hook of its own until now, which is how it came to bypass this
    # layer: it arrived from the collections.abc mixin, which reverses by pairwise
    # positional assignment, so it reached _SetItem n times and a derived collection saw n
    # replacements instead of one reordering. The container is asked to reverse itself
    # whole, through the protocol door, because the named API has no Reverse() to call --
    # Move and Swap have one, the reversal does not. Whatever the container is, it already
    # knows how to reverse itself: pairwise when its order is free, delegated when it is
    # constrained.
    def _ReverseItems(self) -> None:
        self._GetInnerContainer().AsMutableSequence().reverse()
    
    def _InsertItem(self, index: int|None, item: TItem, throwOnError: bool = False) -> bool:
        l: IList[TItem] = self._GetInnerContainer()

        if throwOnError:
            l.Add(item) if index is None else l.Insert(index, item)

            return True

        return l.TryAdd(item) if index is None else l.TryInsert(index, item)
    
    def _InsertItems(self, index: int|None, items: Iterable[TItem], throwOnError: bool = False) -> bool|None:
        l: IList[TItem] = self._GetInnerContainer()

        if throwOnError:
            l.AddRange(items) if index is None else l.InsertRange(index, items)

            return True

        return l.TryAddRange(items) if index is None else l.TryInsertRange(index, items)
    
    # Passed through, and overridden nowhere below unlike every hook around it: a question
    # writes nothing, so there is no act to announce on a channel and no reentrancy to
    # assert. What the observable layer owes a span is the event its write already sends.
    def CanSetRange(self, indices: ICountableEnumerable[int], items: ICountableEnumerable[TItem], throwOnError: bool = False) -> bool: return self._GetInnerContainer().CanSetRange(indices, items, throwOnError)
    
    def _TryRemoveItemsAt(self, index: int, count: int) -> bool:
        return self._GetInnerContainer().TryRemoveRange(index, count)
    
    def _RemoveItemAt(self, index: int) -> bool|None:
        return self._GetInnerContainer().TryRemoveAt(index)
    
    def _ClearItems(self) -> None:
        self._GetInnerContainer().Clear()

    @final
    def IsTracked(self) -> bool: return self._GetInnerContainer().IsTracked()
    
    @final
    def TryGetSourceMutability(self) -> Mutability: return self._GetInnerContainer().GetSourceMutability()

    @final
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None: return self._GetInnerContainer().TryGetCollectionMonitors()
    
    @final
    def GetCount(self) -> int: return self._GetInnerContainer().GetCount()
    
    @final
    def Contains(self, value: TItem|object) -> bool: return self._GetInnerContainer().Contains(value)
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]|None: return self._GetInnerContainer().TryGetEnumerator()
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[TItem]|None: return self._GetInnerContainer().TryGetResumableEnumerator()
    
    @final
    def FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._GetInnerContainer().FindFirstIndex(item, predicate)
    @final
    def FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._GetInnerContainer().FindLastIndex(item, predicate)
    
    @final
    def _GetAt(self, key: int) -> TItem:
        return self._GetInnerContainer().GetAt(key)
    @final
    def _SetAt(self, key: int, value: TItem, throwOnError: bool) -> bool:
        return self._SetItem(key, value, throwOnError)
    
    @final
    def _Move(self, x: int, y: int) -> None: self._MoveItem(x, y)
    @final
    def _Swap(self, x: int, y: int) -> None: self._SwapItems(x, y)
    
    @final
    def _Reverse(self) -> None: self._ReverseItems()
    
    @final
    def _RemoveRange(self, index: int, count: int) -> None: self._TryRemoveItemsAt(index, count)
    
    @final
    def SliceAt(self, key: slice) -> IList[TItem]: return self._GetInnerContainer().SliceAt(key)
    
    @final
    def _TryInsert(self, index: int, value: TItem) -> bool: return self._InsertItem(index if index < self.GetCount() else None, value)
    @final
    def _Insert(self, index: int, value: TItem) -> None: self._InsertItem(index if index < self.GetCount() else None, value, True)
    
    @final
    def _TryInsertRange(self, index: int, items: Iterable[TItem]) -> bool: return self._InsertItems(index if index < self.GetCount() else None, items) is True
    @final
    def _InsertRange(self, index: int, items: Iterable[TItem]) -> None: self._InsertItems(index if index < self.GetCount() else None, items, True)
    
    @final
    def TryRemoveAt(self, index: int) -> bool|None: return self._RemoveItemAt(index)
    
    @final
    def Clear(self) -> None: self._ClearItems()

    @final
    def AsImmutable(self) -> ITuple[TItem]: return self._GetInnerContainer().AsImmutable()
    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]: return self._GetInnerContainer().ToImmutable()
    
    @final
    def ToString(self) -> str: return GetViewString(self, self._GetInnerContainer())
    
    @overload
    def __setitem__(self, index: SupportsIndex, value: TItem) -> None: ...
    @overload
    def __setitem__(self, index: slice, value: Iterable[TItem]) -> None: ...
    
    @final
    def __setitem__(self, index: SupportsIndex|slice, value: TItem|Iterable[TItem]) -> None: SetItems(self, index, value)
    
    @final
    def __delitem__(self, index: int|slice) -> None: RemoveItems(self, index)
class Collection[T](CollectionBase[T, IList[T]], IGenericConstraintImplementation[IList[T]]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)

class IObservableCollectionEvents[T](IInterface):
    """
    The events of an observable collection, one for each kind of write, which form one group.

    A write is announced on the event that names it once it is done, whether it is made on the collection or through one of its views or cursors, and each handler is called with the collection and the arguments of the event. Some writes to a slice are made in several steps, each announced once it is done (IObservableCollection). While the handlers of an event are called, a handler can neither write to the collection, nor subscribe to any of its events, nor unsubscribe a handler of any of them, and InvalidOperationError refuses it. It can still read the collection, and write to another one. A handler that returns True is removed once the invocation is over. If handlers raise an Exception, the other handlers are called all the same, and the exceptions come out of the write in an InvocationExceptionGroup once the invocation is over. Any other BaseException comes out as it is, and stops the invocation.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def OnItemAdded(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable:
        """
        Subscribes a handler to the writes that add items.

        Args:
            handler: The handler, called with the collection and the arguments of the event after each such write. It returns True to be removed once the invocation is over.

        Returns:
            The subscription. Its removal is refused while the handlers of an event of the collection are called.

        Raises:
            InvalidOperationError: The handlers of an event of the collection are being called."""
        ...
    @abstractmethod
    def OnItemUpdated(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable:
        """
        Subscribes a handler to the writes that replace items.

        Args:
            handler: The handler, called with the collection and the arguments of the event after each such write. It returns True to be removed once the invocation is over.

        Returns:
            The subscription. Its removal is refused while the handlers of an event of the collection are called.

        Raises:
            InvalidOperationError: The handlers of an event of the collection are being called."""
        ...
    @abstractmethod
    def OnItemsSwapped(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable:
        """
        Subscribes a handler to the writes that swap two items.

        Args:
            handler: The handler, called with the collection and the arguments of the event after each such write. It returns True to be removed once the invocation is over.

        Returns:
            The subscription. Its removal is refused while the handlers of an event of the collection are called.

        Raises:
            InvalidOperationError: The handlers of an event of the collection are being called."""
        ...
    @abstractmethod
    def OnItemMoved(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable:
        """
        Subscribes a handler to the writes that move an item.

        Args:
            handler: The handler, called with the collection and the arguments of the event after each such write. It returns True to be removed once the invocation is over.

        Returns:
            The subscription. Its removal is refused while the handlers of an event of the collection are called.

        Raises:
            InvalidOperationError: The handlers of an event of the collection are being called."""
        ...
    @abstractmethod
    def OnItemsReversed(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable:
        """
        Subscribes a handler to the writes that reverse the order of the items.

        Args:
            handler: The handler, called with the collection and the arguments of the event after each such write. It returns True to be removed once the invocation is over.

        Returns:
            The subscription. Its removal is refused while the handlers of an event of the collection are called.

        Raises:
            InvalidOperationError: The handlers of an event of the collection are being called."""
        ...
    @abstractmethod
    def OnItemRemoved(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable:
        """
        Subscribes a handler to the writes that remove items.

        Args:
            handler: The handler, called with the collection and the arguments of the event after each such write. It returns True to be removed once the invocation is over.

        Returns:
            The subscription. Its removal is refused while the handlers of an event of the collection are called.

        Raises:
            InvalidOperationError: The handlers of an event of the collection are being called."""
        ...

@final
class _ObservableCollectionEvent[T](Abstract):
    def __init__(self, monitor: IMonitor) -> None:
        def createEventManager() -> IEventManager[IObservableCollection[T], CollectionChangedEventArgs]: return EventManager[IObservableCollection[T], CollectionChangedEventArgs](monitor)
        
        super().__init__()
        
        self.__itemAddedEvents: IEventManager[IObservableCollection[T], CollectionChangedEventArgs] = createEventManager()
        self.__itemUpdatedEvents: IEventManager[IObservableCollection[T], CollectionChangedEventArgs] = createEventManager()
        self.__itemsSwappedEvents: IEventManager[IObservableCollection[T], CollectionChangedEventArgs] = createEventManager()
        self.__itemMovedEvents: IEventManager[IObservableCollection[T], CollectionChangedEventArgs] = createEventManager()
        self.__itemsReversedEvents: IEventManager[IObservableCollection[T], CollectionChangedEventArgs] = createEventManager()
        self.__itemRemovedEvents: IEventManager[IObservableCollection[T], CollectionChangedEventArgs] = createEventManager()
    
    def GetAdded(self) -> IEventManager[IObservableCollection[T], CollectionChangedEventArgs]:
        return self.__itemAddedEvents
    def GetUpdated(self) -> IEventManager[IObservableCollection[T], CollectionChangedEventArgs]:
        return self.__itemUpdatedEvents
    def GetSwapped(self) -> IEventManager[IObservableCollection[T], CollectionChangedEventArgs]:
        return self.__itemsSwappedEvents
    def GetMoved(self) -> IEventManager[IObservableCollection[T], CollectionChangedEventArgs]:
        return self.__itemMovedEvents
    def GetReversed(self) -> IEventManager[IObservableCollection[T], CollectionChangedEventArgs]:
        return self.__itemsReversedEvents
    def GetRemoved(self) -> IEventManager[IObservableCollection[T], CollectionChangedEventArgs]:
        return self.__itemRemovedEvents
@final
class _ObservableCollectionEventManager[T](Abstract, IObservableCollectionEvents[T]):
    def __init__(self, events: _ObservableCollectionEvents[T]) -> None:
        super().__init__()

        self.__events: _ObservableCollectionEvents[T] = events

    def OnItemAdded(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self.__events.OnItemAdded(handler)
    def OnItemUpdated(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self.__events.OnItemUpdated(handler)
    def OnItemsSwapped(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self.__events.OnItemsSwapped(handler)
    def OnItemMoved(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self.__events.OnItemMoved(handler)
    def OnItemsReversed(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self.__events.OnItemsReversed(handler)
    def OnItemRemoved(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self.__events.OnItemRemoved(handler)
@final
class _ObservableCollectionEventInvoker[T](Abstract):
    def __init__(self, sender: IObservableCollection[T], events: _ObservableCollectionEvent[T]) -> None:
        super().__init__()

        self.__sender: IObservableCollection[T] = sender
        self.__events: _ObservableCollectionEvent[T] = events
    
    def __OnCollectionChanged(self, eventManager: IEventManager[IObservableCollection[T], CollectionChangedEventArgs], args: CollectionChangedEventArgs) -> None:
        eventManager.Invoke(self.__sender, args)
    
    def OnItemAdded(self, args: CollectionChangedEventArgs) -> None:
        self.__OnCollectionChanged(self.__events.GetAdded(), args)
    def OnItemUpdated(self, args: CollectionChangedEventArgs) -> None:
        self.__OnCollectionChanged(self.__events.GetUpdated(), args)
    def OnItemsSwapped(self, args: CollectionChangedEventArgs) -> None:
        self.__OnCollectionChanged(self.__events.GetSwapped(), args)
    def OnItemMoved(self, args: CollectionChangedEventArgs) -> None:
        self.__OnCollectionChanged(self.__events.GetMoved(), args)
    def OnItemsReversed(self, args: CollectionChangedEventArgs) -> None:
        self.__OnCollectionChanged(self.__events.GetReversed(), args)
    def OnItemRemoved(self, args: CollectionChangedEventArgs) -> None:
        self.__OnCollectionChanged(self.__events.GetRemoved(), args)

@final
class _ObservableCollectionEvents[T](SharedEventMonitor, IObservableCollectionEvents[T]):
    def __init__(self, sender: IObservableCollection[T]) -> None:
        super().__init__()

        events: _ObservableCollectionEvent[T] = _ObservableCollectionEvent[T](self._GetMonitor())
        
        self.__invoker: _ObservableCollectionEventInvoker[T] = _ObservableCollectionEventInvoker[T](sender, events)
        self.__events: _ObservableCollectionEvent[T] = events
    
    def AsInvoker(self) -> _ObservableCollectionEventInvoker[T]:
        return self.__invoker

    def OnItemAdded(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self._AddHandler(self.__events.GetAdded(), handler)
    def OnItemUpdated(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self._AddHandler(self.__events.GetUpdated(), handler)
    def OnItemsSwapped(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self._AddHandler(self.__events.GetSwapped(), handler)
    def OnItemMoved(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self._AddHandler(self.__events.GetMoved(), handler)
    def OnItemsReversed(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self._AddHandler(self.__events.GetReversed(), handler)
    def OnItemRemoved(self, handler: EventHandler[IObservableCollection[T], CollectionChangedEventArgs]) -> IRemovable: return self._AddHandler(self.__events.GetRemoved(), handler)

class IReadOnlyObservableCollection[T](ITuple[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetEventManager(self) -> IObservableCollectionEvents[T]:
        ...
class IFixedSizeObservableCollection[T](IReadOnlyObservableCollection[T], IArray[T]):
    def __init__(self) -> None: super().__init__()
class IObservableCollection[T](IFixedSizeObservableCollection[T], IList[T]):
    """
    A list that announces its writes through the events of GetEventManager.

    A write is announced on the event that names it once it is done, whether it is made on the collection or through one of its views or cursors, and a write that is refused announces nothing. While the handlers of an event are called, the collection refuses every write with InvalidOperationError. If handlers raise an Exception, their exceptions come out of the write once it is done, in an InvocationExceptionGroup, and any other BaseException comes out as it is.

    Some writes to a slice are made in several steps, each announced once it is done, so that its handlers see the collection between two steps, and a step that writes nothing announces nothing. An assignment to a slice whose step is 1 or -1 removes the items of the slice, and then inserts the new ones. An assignment to a slice whose step is neither 1 nor -1, like the deletion of such a slice, writes item by item. If a handler raises during such a write, the exceptions come out once the step that called it is done, and the following steps are not made. A caller that needs such a write to be made whole must make sure that no handler raises, for instance by having the handlers catch their own exceptions.
    """
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReadOnly(self) -> IReadOnlyObservableCollection[T]:
        ...

class _ReadOnlyObservableCollectionBase[TItem, TList](SequenceAbstract[TItem], IReadOnlyObservableCollection[TItem], IReadOnlyCursorProvider[TItem], GenericConstraint[TList, IFixedSizeObservableCollection[TItem]]):
    def __init__(self, items: TList) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func

        super().__init__()

        self.__items: TList = items
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[TItem]] = self._CreateCursorProvider(update) #type: ignore[no-redef]
    
    @final
    def _GetContainer(self) -> TList: return self.__items
    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[TItem]]: return self.__cursorProvider

    @final
    def IsTracked(self) -> bool: return self._GetInnerContainer().IsTracked()
    
    @final
    def TryGetSourceMutability(self) -> Mutability: return self._GetInnerContainer().GetSourceMutability()
    
    @final
    def GetCount(self) -> int: return self._GetInnerContainer().GetCount()
    
    @final
    def FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._GetInnerContainer().FindFirstIndex(item, predicate)
    @final
    def FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._GetInnerContainer().FindLastIndex(item, predicate)
    
    @final
    def Contains(self, value: TItem|object) -> bool: return self._GetInnerContainer().Contains(value)
    
    @final
    def TryGetValue(self, key: int) -> INullable[TItem]: return self._GetInnerContainer().TryGetValue(key)
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]|None: return self._GetInnerContainer().TryGetEnumerator()
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[TItem]|None: return self._GetInnerContainer().TryGetResumableEnumerator()
    
    @final
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None: return self._GetInnerContainer().TryGetCollectionMonitors()

    @final
    def AsImmutable(self) -> ITuple[TItem]: return self._GetInnerContainer().AsImmutable()
    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]: return self._GetInnerContainer().ToImmutable()
    
    @final
    def ToString(self) -> str: return GetViewString(self, self._GetInnerContainer())
    
    @final
    def GetEventManager(self) -> IObservableCollectionEvents[TItem]: return self._GetInnerContainer().GetEventManager()
@final
class _ReadOnlyObservableCollection[T](_ReadOnlyObservableCollectionBase[T, IFixedSizeObservableCollection[T]], IGenericConstraintImplementation[IFixedSizeObservableCollection[T]]):
    def __init__(self, items: IFixedSizeObservableCollection[T]) -> None: super().__init__(items)
    
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    
    def SliceAt(self, key: slice) -> ITuple[T]: return self._GetContainer().SliceAt(key)
    
    def AsReversed(self) -> ITuple[T]: return self._GetContainer().AsReversed().AsReadOnly()
    def AsReadOnly(self) -> ITuple[T]: return self
@final
class _FixedSizeObservableCollection[T](_ReadOnlyObservableCollectionBase[T, IObservableCollection[T]], IFixedSizeObservableCollection[T], IAbstractionWriteOnlyIndexable[T], IGenericConstraintImplementation[IObservableCollection[T]]):
    def __init__(self, items: IObservableCollection[T]) -> None: super().__init__(items)
    
    def GetMutability(self) -> Mutability: return Mutability.FixedSize
    
    def _TrySetAt(self, key: int, value: T, throwOnError: bool) -> bool|None: return self._TrySetItemAt(self._GetContainer(), key, value, throwOnError)
    
    def _Move(self, x: int, y: int) -> None: self._GetContainer().Move(x, y)
    def _Swap(self, x: int, y: int) -> None: self._GetContainer().Swap(x, y)
    
    def SliceAt(self, key: slice) -> IArray[T]: return self._GetContainer().SliceAt(key)
    
    def AsReversed(self) -> IArray[T]: return self._GetContainer().AsReversed().AsFixedSize()
    def AsReadOnly(self) -> ITuple[T]: return self._GetContainer().AsReadOnly()

class _ReadOnlyObservableCollectionUpdater[T](ValueFunctionUpdater[IReadOnlyObservableCollection[T]]):
    def __init__(self, items: IObservableCollection[T], updater: Method[IFunction[IReadOnlyObservableCollection[T]]]) -> None:
        super().__init__(updater)

        self.__items: IObservableCollection[T] = items
    
    def _GetValue(self) -> IReadOnlyObservableCollection[T]: return _ReadOnlyObservableCollection[T](self.__items)
class _FixedSizeObservableCollectionUpdater[T](ValueFunctionUpdater[IFixedSizeObservableCollection[T]]):
    def __init__(self, items: IObservableCollection[T], updater: Method[IFunction[IFixedSizeObservableCollection[T]]]) -> None:
        super().__init__(updater)

        self.__items: IObservableCollection[T] = items
    
    def _GetValue(self) -> IFixedSizeObservableCollection[T]: return _FixedSizeObservableCollection[T](self.__items)

class ObservableCollection[T](Collection[T], CollectionAbstract[T], IObservableCollection[T]):
    def __init__(self, items: IList[T]) -> None:
        def updateReadOnly(func: IFunction[IReadOnlyObservableCollection[T]]) -> None: self.__readOnly = func
        def updateFixedSize(func: IFunction[IFixedSizeObservableCollection[T]]) -> None: self.__fixedSize = func
        
        def updateReversed(func: IFunction[IList[T]]) -> None: self.__reversed = func
        
        super().__init__(items)

        events: _ObservableCollectionEvents[T] = _ObservableCollectionEvents[T](self)

        self.__eventManager: _ObservableCollectionEventManager[T] = _ObservableCollectionEventManager[T](events)
        self.__invoker: _ObservableCollectionEventInvoker[T] = events.AsInvoker()
        self.__events: _ObservableCollectionEvents[T] = events

        self.__readOnly: IFunction[IReadOnlyObservableCollection[T]] = _ReadOnlyObservableCollectionUpdater[T](self, updateReadOnly) #type: ignore[no-redef]
        self.__fixedSize: IFunction[IFixedSizeObservableCollection[T]] = _FixedSizeObservableCollectionUpdater[T](self, updateFixedSize) #type: ignore[no-redef]
        
        self.__reversed: IFunction[IList[T]] = self._GetReversedUpdater(updateReversed) #type: ignore[no-redef]
    
    @final
    def GetEventManager(self) -> IObservableCollectionEvents[T]: return self.__eventManager
    
    @final
    def __AssertReentrancy(self) -> None:
        self.__events.AssertReentrancy()
    
    @final
    def AsReversed(self) -> IList[T]: return self.__reversed.GetValue()
    
    @final
    def AsReadOnly(self) -> IReadOnlyObservableCollection[T]: return self.__readOnly.GetValue()
    @final
    def AsFixedSize(self) -> IFixedSizeObservableCollection[T]: return self.__fixedSize.GetValue()
    
    def _InsertItem(self, index: int|None, item: T, throwOnError: bool = False) -> bool:
        self.__AssertReentrancy()

        if super()._InsertItem(index, item, throwOnError):
            self.__invoker.OnItemAdded(CollectionChangedEventArgs(CollectionChangedAction.Add))

            return True
        
        return False
    
    def _InsertItems(self, index: int|None, items: Iterable[T], throwOnError: bool = False) -> bool|None:
        self.__AssertReentrancy()

        result: bool|None = super()._InsertItems(index, items, throwOnError)

        if result is True: self.__invoker.OnItemAdded(CollectionChangedEventArgs(CollectionChangedAction.Add))
        
        return result
    
    def _MoveItem(self, x: int, y: int) -> None:
        self.__AssertReentrancy()

        super()._MoveItem(x, y)

        self.__invoker.OnItemMoved(CollectionChangedEventArgs(CollectionChangedAction.Move))
    
    def _SwapItems(self, x: int, y: int) -> None:
        self.__AssertReentrancy()

        super()._SwapItems(x, y)

        self.__invoker.OnItemsSwapped(CollectionChangedEventArgs(CollectionChangedAction.Swap))
    
    def _ReverseItems(self) -> None:
        self.__AssertReentrancy()

        super()._ReverseItems()

        self.__invoker.OnItemsReversed(CollectionChangedEventArgs(CollectionChangedAction.Reverse))
    
    def _SetItem(self, index: int, item: T, throwOnError: bool) -> bool:
        self.__AssertReentrancy()

        if super()._SetItem(index, item, throwOnError):
            self.__invoker.OnItemUpdated(CollectionChangedEventArgs(CollectionChangedAction.Update))

            return True
        
        return False
    
    def _TryRemoveItemsAt(self, index: int, count: int) -> bool:
        self.__AssertReentrancy()

        if super()._TryRemoveItemsAt(index, count):
            self.__invoker.OnItemRemoved(CollectionChangedEventArgs(CollectionChangedAction.Remove))

            return True
        
        return False
    
    def _RemoveItemAt(self, index: int) -> bool|None:
        self.__AssertReentrancy()

        if super()._RemoveItemAt(index):
            self.__invoker.OnItemRemoved(CollectionChangedEventArgs(CollectionChangedAction.Remove))

            return True
        
        return False
    
    def _ClearItems(self) -> None:
        self.__AssertReentrancy()
        
        super()._ClearItems()

        self.__invoker.OnItemRemoved(CollectionChangedEventArgs(CollectionChangedAction.Remove))

class CollectionChangedAction(UnorderedIntEnum):
    Null = 0
    Add = 1
    Update = 2
    Swap = 3
    Move = 4
    Remove = 5
    # Appended because the numeric values are stable identifiers: an existing one does not
    # move to make room. The enum being unordered, the position says nothing else.
    Reverse = 6

class CollectionChangedEventArgs(Abstract):
    def __init__(self, action: CollectionChangedAction) -> None:
        super().__init__()

        self.__action: CollectionChangedAction = action
    
    @final
    def GetAction(self) -> CollectionChangedAction:
        return self.__action