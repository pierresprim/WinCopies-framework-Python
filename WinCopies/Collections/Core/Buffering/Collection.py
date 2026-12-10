from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable
from typing import final, Callable

from WinCopies import Abstract
from WinCopies.Collections.Core.Buffering import ITuple, IList, IReadOnlyLinkedCursorProvider, ILinkedCursorProvider
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerator, CountableEnumerable
from WinCopies.Collections.Linked.Singly import IReadOnlyCountableEnumerableList, IReadOnlyCountableEnumerableQueue, IReadOnlyCountableEnumerableStack, ICountableCollection, ICountableEnumerableList, ICountableEnumerableQueue, ICountableEnumerableStack

from WinCopies.Delegates import Self

from WinCopies.Typing import INullable
from WinCopies.Typing.Delegate import Method, Predicate, Selector, IFunction, ValueFunctionUpdater
from WinCopies.Typing.Generic import GenericConstraint, GenericSpecializedConstraint, IGenericConstraintImplementation, IGenericSpecializedConstraintImplementation

class _ReadOnlyCursor[TItems, TList](CountableEnumerable[TItems], IReadOnlyCountableEnumerableList[TItems], GenericConstraint[TList, ITuple[TItems]]):
    def __init__(self, items: TList) -> None:
        super().__init__()

        self.__list: TList = items
    
    @final
    def _GetContainer(self) -> TList: return self.__list
    
    @final
    def IsEmpty(self) -> bool: return self._GetInnerContainer().IsEmpty()

    @final
    def GetCount(self) -> int: return self._GetInnerContainer().GetCount()
    
    @final
    def TryPeek(self) -> INullable[TItems]: return self._GetInnerContainer().TryGetValue(0)

    @final
    def TryGetEnumerator(self) -> IEnumerator[TItems]|None: return self._GetInnerContainer().TryGetEnumerator()
class _Cursor[TItems, TList](_ReadOnlyCursor[TItems, TList], ICountableEnumerableList[TItems], ICountableCollection[TItems], GenericSpecializedConstraint[TList, ITuple[TItems], IList[TItems]]):
    def __init__(self, items: TList) -> None:
        def update(func: IFunction[ICountableEnumerable[TItems]]) -> None: self.__generator = func

        super().__init__(items)

        self.__generator: IFunction[ICountableEnumerable[TItems]] = self._AsCountableGenerator(update) # type: ignore[no-redef]
    
    @final
    def TryPop(self) -> INullable[TItems]:
        result: INullable[TItems] = self.TryPeek()
        
        if result.HasValue(): self._GetSpecializedContainer().TryRemoveAt(0)
        
        return result
    
    @final
    def Clear(self) -> None: self._GetSpecializedContainer().Clear()

    @final
    def AsCountableGenerator(self) -> ICountableEnumerable[TItems]: return self.__generator.GetValue()

class ReadOnlyBufferedQueueBase[TItems, TList](_ReadOnlyCursor[TItems, TList], IReadOnlyCountableEnumerableQueue[TItems]):
    def __init__(self, items: TList) -> None: super().__init__(items)
class BufferedQueueBase[TItems, TList](_Cursor[TItems, TList], ICountableEnumerableQueue[TItems]):
    def __init__(self, items: TList) -> None:
        super().__init__(items)

        self.__readOnly: IReadOnlyCountableEnumerableQueue[TItems] = _ReadOnlyBufferedQueue[TItems](self._GetInnerContainer())
    
    @final
    def Push(self, value: TItems) -> None: self._GetSpecializedContainer().Add(value)
    @final
    def PushItems(self, items: Iterable[TItems]) -> bool: return self._GetSpecializedContainer().AddRange(items)
    @final
    def PushRange(self, items: Iterable[TItems]) -> bool: return self._GetSpecializedContainer().AddRange(items)

    @final
    def AsReadOnly(self) -> IReadOnlyCountableEnumerableQueue[TItems]: return self.__readOnly

class ReadOnlyBufferedStackBase[TItems, TList](_ReadOnlyCursor[TItems, TList], IReadOnlyCountableEnumerableStack[TItems]):
    def __init__(self, items: TList) -> None: super().__init__(items)
class BufferedStackBase[TItems, TList](_Cursor[TItems, TList], ICountableEnumerableStack[TItems]):
    def __init__(self, items: TList) -> None:
        super().__init__(items)

        self.__readOnly: IReadOnlyCountableEnumerableStack[TItems] = _ReadOnlyBufferedStack[TItems](self._GetInnerContainer())

    @final
    def __Push[T](self, items: T, containerProvider: Selector[IList[TItems]], add: Callable[[IList[TItems], bool], Predicate[T]]) -> bool:
        return add(containerProvider(self._GetSpecializedContainer()), self.IsEmpty())(items)
    
    @final
    def Push(self, value: TItems) -> None: self._GetSpecializedContainer().Add(value) if self.IsEmpty() else self._GetSpecializedContainer().Insert(0, value)
    @final
    def PushItems(self, items: Iterable[TItems]) -> bool: return self.__Push(items, lambda items: items.AsReversed(), lambda items, _: items.AddRange)
    @final
    def PushRange(self, items: Iterable[TItems]) -> bool: return self.__Push(items, Self, lambda items, empty: items.AddRange if empty else lambda item: items.InsertRange(0, item))

    @final
    def AsReadOnly(self) -> IReadOnlyCountableEnumerableStack[TItems]: return self.__readOnly

@final
class _ReadOnlyBufferedQueue[T](ReadOnlyBufferedQueueBase[T, ITuple[T]], IGenericConstraintImplementation[ITuple[T]]):
    def __init__(self, l: ITuple[T]) -> None: super().__init__(l)
@final
class _BufferedQueue[T](BufferedQueueBase[T, IList[T]], IGenericSpecializedConstraintImplementation[ITuple[T], IList[T]]):
    def __init__(self, l: IList[T]) -> None: super().__init__(l)

@final
class _ReadOnlyBufferedStack[T](ReadOnlyBufferedStackBase[T, ITuple[T]], IGenericConstraintImplementation[ITuple[T]]):
    def __init__(self, l: ITuple[T]) -> None: super().__init__(l)
@final
class _BufferedStack[T](BufferedStackBase[T, IList[T]], IGenericSpecializedConstraintImplementation[ITuple[T], IList[T]]):
    def __init__(self, l: IList[T]) -> None: super().__init__(l)

class _CursorProviderUpdaterBase[TCollection, TCursor](ValueFunctionUpdater[TCursor]):
    def __init__(self, items: TCollection, updater: Method[IFunction[TCursor]]) -> None:
        super().__init__(updater)

        self.__items: TCollection = items

    @abstractmethod
    def _CreateCursor(self, items: TCollection) -> TCursor:
        ...

    @final
    def _GetValue(self) -> TCursor: return self._CreateCursor(self.__items)

@final
class _ReadOnlyQueuedCursorUpdater[T](_CursorProviderUpdaterBase[ITuple[T], IReadOnlyCountableEnumerableQueue[T]]):
    def __init__(self, items: ITuple[T], updater: Method[IFunction[IReadOnlyCountableEnumerableQueue[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: ITuple[T]) -> IReadOnlyCountableEnumerableQueue[T]: return _ReadOnlyBufferedQueue[T](items)
@final
class _ReadOnlyStackedCursorUpdater[T](_CursorProviderUpdaterBase[ITuple[T], IReadOnlyCountableEnumerableStack[T]]):
    def __init__(self, items: ITuple[T], updater: Method[IFunction[IReadOnlyCountableEnumerableStack[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: ITuple[T]) -> IReadOnlyCountableEnumerableStack[T]: return _ReadOnlyBufferedStack[T](items)

@final
class _QueuedCursorUpdater[T](_CursorProviderUpdaterBase[IList[T], ICountableEnumerableQueue[T]]):
    def __init__(self, items: IList[T], updater: Method[IFunction[ICountableEnumerableQueue[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: IList[T]) -> ICountableEnumerableQueue[T]: return _BufferedQueue[T](items)
@final
class _StackedCursorUpdater[T](_CursorProviderUpdaterBase[IList[T], ICountableEnumerableStack[T]]):
    def __init__(self, items: IList[T], updater: Method[IFunction[ICountableEnumerableStack[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: IList[T]) -> ICountableEnumerableStack[T]: return _BufferedStack[T](items)

class _CursorProviderBase[TItem, TCollection, TQueue, TStack](Abstract, IReadOnlyLinkedCursorProvider[TItem]):
    def __init__(self, items: TCollection) -> None:
        def updateQueued(func: IFunction[TQueue]) -> None: self.__queued = func
        def updateStacked(func: IFunction[TStack]) -> None: self.__stacked = func
        
        super().__init__()

        self.__queued: IFunction[TQueue] = self._CreateQueueUpdater(items, updateQueued) # type: ignore[no-redef]
        self.__stacked: IFunction[TStack] = self._CreateStackUpdater(items, updateStacked) # type: ignore[no-redef]

    @abstractmethod
    def _CreateQueueUpdater(self, items: TCollection, updater: Method[IFunction[TQueue]]) -> IFunction[TQueue]:
        ...
    @abstractmethod
    def _CreateStackUpdater(self, items: TCollection, updater: Method[IFunction[TStack]]) -> IFunction[TStack]:
        ...

    def _AsQueuedCursor(self) -> TQueue: return self.__queued.GetValue()
    def _AsStackedCursor(self) -> TStack: return self.__stacked.GetValue()

@final
class _ReadOnlyCursorProvider[T](_CursorProviderBase[T, ITuple[T], IReadOnlyCountableEnumerableQueue[T], IReadOnlyCountableEnumerableStack[T]]):
    def __init__(self, items: ITuple[T]) -> None: super().__init__(items)

    def _CreateQueueUpdater(self, items: ITuple[T], updater: Method[IFunction[IReadOnlyCountableEnumerableQueue[T]]]) -> IFunction[IReadOnlyCountableEnumerableQueue[T]]: return _ReadOnlyQueuedCursorUpdater[T](items, updater)
    def _CreateStackUpdater(self, items: ITuple[T], updater: Method[IFunction[IReadOnlyCountableEnumerableStack[T]]]) -> IFunction[IReadOnlyCountableEnumerableStack[T]]: return _ReadOnlyStackedCursorUpdater[T](items, updater)

    def AsQueuedCursor(self) -> IReadOnlyCountableEnumerableQueue[T]: return self._AsQueuedCursor()
    def AsStackedCursor(self) -> IReadOnlyCountableEnumerableStack[T]: return self._AsStackedCursor()
@final
class _CursorProvider[T](_CursorProviderBase[T, IList[T], ICountableEnumerableQueue[T], ICountableEnumerableStack[T]], ILinkedCursorProvider[T]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)

    def _CreateQueueUpdater(self, items: IList[T], updater: Method[IFunction[ICountableEnumerableQueue[T]]]) -> IFunction[ICountableEnumerableQueue[T]]: return _QueuedCursorUpdater[T](items, updater)
    def _CreateStackUpdater(self, items: IList[T], updater: Method[IFunction[ICountableEnumerableStack[T]]]) -> IFunction[ICountableEnumerableStack[T]]: return _StackedCursorUpdater[T](items, updater)

    def AsQueuedCursor(self) -> ICountableEnumerableQueue[T]: return self._AsQueuedCursor()
    def AsStackedCursor(self) -> ICountableEnumerableStack[T]: return self._AsStackedCursor()

@final
class _ReadOnlyCursorProviderUpdater[T](ValueFunctionUpdater[IReadOnlyLinkedCursorProvider[T]]):
    def __init__(self, items: ITuple[T], updater: Method[IFunction[IReadOnlyLinkedCursorProvider[T]]]) -> None:
        super().__init__(updater)

        self.__items: ITuple[T] = items

    def _GetValue(self) -> IReadOnlyLinkedCursorProvider[T]: return _ReadOnlyCursorProvider[T](self.__items)
@final
class _CursorProviderUpdater[T](ValueFunctionUpdater[ILinkedCursorProvider[T]]):
    def __init__(self, items: IList[T], updater: Method[IFunction[ILinkedCursorProvider[T]]]) -> None:
        super().__init__(updater)

        self.__items: IList[T] = items

    def _GetValue(self) -> ILinkedCursorProvider[T]: return _CursorProvider[T](self.__items)

class _ICursorProviderBase[TItem, TCursorProvider](ITuple[TItem]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _CreateCursorProvider(self, updater: Method[IFunction[TCursorProvider]]) -> IFunction[TCursorProvider]:
        ...
    @abstractmethod
    def _GetCursorProvider(self) -> IFunction[TCursorProvider]:
        ...

    @final
    def _GetCursor(self) -> TCursorProvider: return self._GetCursorProvider().GetValue()
class IReadOnlyCursorProvider[T](_ICursorProviderBase[T, IReadOnlyLinkedCursorProvider[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateCursorProvider(self, updater: Method[IFunction[IReadOnlyLinkedCursorProvider[T]]]) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return _ReadOnlyCursorProviderUpdater[T](self, updater)

    @final
    def AsQueuedCursor(self) -> IReadOnlyCountableEnumerableQueue[T]: return self._GetCursor().AsQueuedCursor()
    @final
    def AsStackedCursor(self) -> IReadOnlyCountableEnumerableStack[T]: return self._GetCursor().AsStackedCursor()
class ICursorProvider[T](IList[T], _ICursorProviderBase[T, ILinkedCursorProvider[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateCursorProvider(self, updater: Method[IFunction[ILinkedCursorProvider[T]]]) -> IFunction[ILinkedCursorProvider[T]]: return _CursorProviderUpdater[T](self, updater)

    @final
    def AsQueuedCursor(self) -> ICountableEnumerableQueue[T]: return self._GetCursor().AsQueuedCursor()
    @final
    def AsStackedCursor(self) -> ICountableEnumerableStack[T]: return self._GetCursor().AsStackedCursor()