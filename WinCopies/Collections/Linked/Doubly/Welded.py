from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Sized
from typing import final, Self as SelfType

from WinCopies import IInterface, Abstract
from WinCopies.Collections import EnumerationOrder, ThrowInvalidEnumerationOrderError
from WinCopies.Collections.Abstraction.Enumeration import CreateCountableEnumerable, TryCreateEnumerator
from WinCopies.Collections.Core import ICountable, IClearable, Countable
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerable, IReversableEnumerable, IReversableCountableEnumerable, IEnumerator, IInvalidatableEnumeratorBase, IInvalidatableEnumerator, Enumerable, CountableEnumerable, GetEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerable, IResumableCountableEnumerable, IResumableEnumerator, IInvalidatableResumableEnumerator, ResumableEnumerable, GetResumableEnumerator
from WinCopies.Collections.Enumeration.Resumable.Linked import TwoWayResumableNodeEnumerator
from WinCopies.Collections.Generation.Iteration import IIterator, GeneratorAbstract, ConverterBase
from WinCopies.Collections.Linked.Doubly import IReadOnlyList as _IReadOnlyList
from WinCopies.Collections.Linked.Doubly.Core import IReadWriteList, IListBase, ListNodeBase, ListBase as ListAbstract
from WinCopies.Collections.Linked.Doubly.Node import ICountableListCookie, INodeCookie, INode, IDoublyLinkedNode as IDoublyLinkedNodeAbstract, IDoublyLinkedNodeBase, IListCookie, NodeBase, DoublyLinkedNodeAbstract, DoublyLinkedNodeBase, DoublyLinkedNode
from WinCopies.Collections.Linked.Enumeration import ITwoWayNodeEnumerator, TwoWayNodeEnumeratorBase, GetValueEnumerator, GetValueEnumeratorFromNode
from WinCopies.Collections.Linked.Node import INode as _INode, IRemovableNode, ILinkedNode, ITwoWayLinkedNode, ITwoWayLinkedListCookie, ITwoWayEnumerableLinkedListCookie
from WinCopies.Collections.Linked.Singly import (ICountableListBase, ICountableCollection, IReadOnlyList as _IReadOnlySinglyLinkedList, IReadOnlyCountableList as _IReadOnlyCountableList, IList as _IList,
                                                 IReadOnlyQueue, IReadOnlyCountableQueue, IReadOnlyEnumerableQueue, IReadOnlyCountableEnumerableQueue,
                                                 IReadOnlyStack, IReadOnlyCountableStack, IReadOnlyEnumerableStack, IReadOnlyCountableEnumerableStack,
                                                 IEnumerableQueue, ICountableEnumerableQueue,
                                                 IEnumerableStack, ICountableEnumerableStack)
from WinCopies.Collections.Loop import Loop
from WinCopies.Collections.Registry.Collection import ICollectionRegistries, IViewProvider, IManagedEnumerableBase, CollectionRegistries
from WinCopies.Typing import INullable
from WinCopies.Typing.Delegate import Method, IFunction, ValueFunctionUpdater
from WinCopies.Typing.Generic import IContainer, IGenericConstraintImplementation, IGenericSpecializedConstraintImplementation, GenericConstraint, GenericSpecializedConstraint

class IDoublyLinkedNode[T](IDoublyLinkedNodeAbstract[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetList(self) -> IList[T]|None:
        ...

class IReadOnlyList[T](_IReadOnlyList[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsQueuedCursor(self) -> IReadOnlyQueue[T]:
        ...
    @abstractmethod
    def AsStackedCursor(self) -> IReadOnlyStack[T]:
        ...

class IReadOnlyEnumerableListBase[T](_IReadOnlyList[T], IEnumerable[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def IsResumable(self) -> bool|None: return True
class IReadOnlyEnumerableList[T](IReadOnlyEnumerableListBase[T], IReadOnlyList[T], IReversableEnumerable[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> IReadOnlyEnumerableList[T]:
        ...

    @abstractmethod
    def AsQueuedCursor(self) -> IReadOnlyEnumerableQueue[T]:
        ...
    @abstractmethod
    def AsStackedCursor(self) -> IReadOnlyEnumerableStack[T]:
        ...

class IReadWriteEnumerableListBase[T](IReadWriteList[T], IReadOnlyEnumerableListBase[T]):
    def __init__(self) -> None: super().__init__()
class IReadWriteEnumerableList[T](IReadWriteEnumerableListBase[T], IReadOnlyEnumerableList[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReadOnly(self) -> IReadOnlyEnumerableList[T]:
        ...
    
    @abstractmethod
    def AsReversed(self) -> IReadWriteEnumerableList[T]:
        ...

class IEnumerableListBase[TItem, TNode: _INode](IListBase[TItem, TNode], IReadWriteEnumerableListBase[TItem]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def TryGetNodeEnumerator(self) -> IEnumerator[TNode]|None:
        ...
    @final
    def GetNodeEnumerator(self) -> IEnumerator[TNode]:
        return GetEnumerator(self.TryGetNodeEnumerator())
    
    @abstractmethod
    def TryGetResumableNodeEnumerator(self) -> IResumableEnumerator[TNode]|None:
        ...
    @final
    def GetResumableNodeEnumerator(self) -> IResumableEnumerator[TNode]:
        return GetResumableEnumerator(self.TryGetResumableNodeEnumerator())
    
    @abstractmethod
    def AsNodeEnumerable(self) -> IResumableEnumerable[TNode]:
        ...

    @abstractmethod
    def AsNodeGenerator(self) -> IIterator[TNode]:
        ...
    @abstractmethod
    def AsGenerator(self) -> IIterator[TItem]:
        ...
class IEnumerableList[TItem, TNode: _INode](IEnumerableListBase[TItem, TNode], IReadWriteEnumerableList[TItem]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> IEnumerableList[TItem, TNode]:
        ...

    @abstractmethod
    def AsNodeGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[TNode]:
        ...
    @abstractmethod
    def AsGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[TItem]:
        ...

class IList[T](IEnumerableList[T, IDoublyLinkedNode[T]]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> IList[T]:
        ...

    @abstractmethod
    def AsQueuedCursor(self) -> IEnumerableQueue[T]:
        ...
    @abstractmethod
    def AsStackedCursor(self) -> IEnumerableStack[T]:
        ...

class ICountableLinkedListNode[T](INode[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetList(self) -> ICountableList[T]|None:
        ...

class IReadOnlyCountableList[T](IReadOnlyList[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsQueuedCursor(self) -> IReadOnlyCountableQueue[T]:
        ...
    @abstractmethod
    def AsStackedCursor(self) -> IReadOnlyCountableStack[T]:
        ...

class IReadOnlyCountableEnumerableList[T](IReadOnlyCountableList[T], IReadOnlyEnumerableList[T], IReversableCountableEnumerable[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> IReadOnlyCountableEnumerableList[T]:
        ...

    @abstractmethod
    def AsQueuedCursor(self) -> IReadOnlyCountableEnumerableQueue[T]:
        ...
    @abstractmethod
    def AsStackedCursor(self) -> IReadOnlyCountableEnumerableStack[T]:
        ...
class IReadWriteCountableEnumerableList[T](IReadOnlyCountableEnumerableList[T], IReadWriteEnumerableList[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> IReadWriteCountableEnumerableList[T]:
        ...

class ICountableList[T](IReadWriteCountableEnumerableList[T], IEnumerableList[T, ICountableLinkedListNode[T]]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsNodeEnumerable(self) -> IResumableCountableEnumerable[ICountableLinkedListNode[T]]:
        ...
    
    @abstractmethod
    def AsReadOnly(self) -> IReadOnlyCountableEnumerableList[T]:
        ...
    
    @abstractmethod
    def AsReversed(self) -> ICountableList[T]:
        ...

    @abstractmethod
    def AsQueuedCursor(self) -> ICountableEnumerableQueue[T]:
        ...
    @abstractmethod
    def AsStackedCursor(self) -> ICountableEnumerableStack[T]:
        ...

class _ReadOnlyListBase[TItem, TList](Abstract, IReadOnlyEnumerableListBase[TItem], GenericConstraint[TList, IReadOnlyEnumerableListBase[TItem]]):
    def __init__(self, items: TList) -> None:
        super().__init__()

        self.__items: TList = items
    
    @final
    def _GetContainer(self) -> TList: return self.__items
    
    @final
    def IsEmpty(self) -> bool: return self._GetInnerContainer().IsEmpty()
    
    @final
    def HasItems(self) -> bool: return super().HasItems()
    
    @final
    def TryGetFirst(self) -> INullable[TItem]: return self._GetInnerContainer().TryGetFirst()
    @final
    def TryGetLast(self) -> INullable[TItem]: return self._GetInnerContainer().TryGetLast()

@final
class _EnumerableListEnumerable[TItem, TNode: IRemovableNode](ResumableEnumerable[TNode]):
    def __init__(self, l: IEnumerableListBase[TItem, TNode]) -> None:
        super().__init__()

        self.__list: IEnumerableListBase[TItem, TNode] = l

    @final
    def IsResumable(self) -> bool|None: return True
    
    def TryGetEnumerator(self) -> IEnumerator[TNode]|None: return self.__list.TryGetNodeEnumerator()
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[TNode]|None: return self.__list.TryGetResumableNodeEnumerator()
@final
class _CountableEnumerableListEnumerable[T](Enumerable[ICountableLinkedListNode[T]], IResumableCountableEnumerable[ICountableLinkedListNode[T]]):
    def __init__(self, l: ICountableList[T]) -> None:
        super().__init__()

        self.__list: ICountableList[T] = l
    
    def GetCount(self) -> int: return self.__list.GetCount()

    @final
    def IsResumable(self) -> bool|None: return True
    
    def TryGetEnumerator(self) -> IEnumerator[ICountableLinkedListNode[T]]|None: return self.__list.TryGetNodeEnumerator()
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[ICountableLinkedListNode[T]]|None: return self.__list.TryGetResumableNodeEnumerator()
    
    def AsSized(self) -> Sized: return self.__list.AsSized()

@final
class _ReversedReadOnlyListUpdater[TItem, TNode: IRemovableNode](ValueFunctionUpdater[IReadOnlyEnumerableList[TItem]]):
    def __init__(self, items: IEnumerableList[TItem, TNode], cookie: ICookieProvider[TItem, TNode], updater: Method[IFunction[IReadOnlyEnumerableList[TItem]]]) -> None:
        super().__init__(updater)

        self.__items: IEnumerableList[TItem, TNode] = items
        self.__cookie: ICookieProvider[TItem, TNode] = cookie
    
    def _GetValue(self) -> IReadOnlyEnumerableList[TItem]: return _ReversedReadOnlyList[TItem, TNode](self.__items, self.__cookie)
@final
class _ReversedReadOnlyCountableListUpdater[T](ValueFunctionUpdater[IReadOnlyCountableEnumerableList[T]]):
    def __init__(self, items: ICountableList[T], cookie: ICookieProvider[T, ICountableLinkedListNode[T]], updater: Method[IFunction[IReadOnlyCountableEnumerableList[T]]]) -> None:
        super().__init__(updater)

        self.__items: ICountableList[T] = items
        self.__cookie: ICookieProvider[T, ICountableLinkedListNode[T]] = cookie
    
    def _GetValue(self) -> IReadOnlyCountableEnumerableList[T]: return _ReversedReadOnlyCountableList[T](self.__items, self.__cookie)

class _ReadOnlyEnumerableListAbstractAbstract[TItem, TList](_ReadOnlyListBase[TItem, TList], Enumerable[TItem], IReadOnlyEnumerableListBase[TItem]):
    def __init__(self, items: TList) -> None: super().__init__(items)
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]|None: return TryCreateEnumerator(self._GetInnerContainer().TryGetEnumerator())

@final
class _ReadOnlyEnumerableListAbstractBase[TItem, TNode: IRemovableNode](_ReadOnlyEnumerableListAbstractAbstract[TItem, IReadOnlyEnumerableListBase[TItem]], IGenericConstraintImplementation[IReadOnlyEnumerableListBase[TItem]]):
    def __init__(self, items: IEnumerableListBase[TItem, TNode]) -> None: super().__init__(items)
@final
class _ReadOnlyEnumerableList[TItem, TNode: IRemovableNode](_ReadOnlyEnumerableListAbstractAbstract[TItem, IReadOnlyEnumerableList[TItem]], Enumerable[TItem], IReadOnlyEnumerableList[TItem], IGenericConstraintImplementation[IReadOnlyEnumerableList[TItem]]):
    def __init__(self, items: IEnumerableList[TItem, TNode], cookie: ICookieProvider[TItem, TNode]) -> None:
        def update(func: IFunction[IReadOnlyEnumerableList[TItem]]) -> None: self.__reversed = func
        
        super().__init__(items)

        self.__cursorProvider: _ReadOnlyCursorProvider[TItem] = _ReadOnlyCursorProvider[TItem](self)
        
        self.__reversed: IFunction[IReadOnlyEnumerableList[TItem]] = _ReversedReadOnlyListUpdater[TItem, TNode](items, cookie, update) # type: ignore[no-redef]
    
    def AsReversed(self) -> IReadOnlyEnumerableList[TItem]: return self.__reversed.GetValue()

    def AsQueuedCursor(self) -> IReadOnlyEnumerableQueue[TItem]: return self.__cursorProvider.AsQueuedCursor()
    def AsStackedCursor(self) -> IReadOnlyEnumerableStack[TItem]: return self.__cursorProvider.AsStackedCursor()

@final
class _EnumerableUpdater[TItem, TNode: IRemovableNode](ValueFunctionUpdater[IResumableEnumerable[TNode]]):
    def __init__(self, items: IEnumerableListBase[TItem, TNode], updater: Method[IFunction[IResumableEnumerable[TNode]]]) -> None:
        super().__init__(updater)

        self.__items: IEnumerableListBase[TItem, TNode] = items
    
    def _GetValue(self) -> IResumableEnumerable[TNode]: return _EnumerableListEnumerable[TItem, TNode](self.__items)
@final
class _CountableEnumerableUpdater[T](ValueFunctionUpdater[IResumableCountableEnumerable[ICountableLinkedListNode[T]]]):
    def __init__(self, items: ICountableList[T], updater: Method[IFunction[IResumableCountableEnumerable[ICountableLinkedListNode[T]]]]) -> None:
        super().__init__(updater)

        self.__items: ICountableList[T] = items
    
    def _GetValue(self) -> IResumableCountableEnumerable[ICountableLinkedListNode[T]]: return _CountableEnumerableListEnumerable[T](self.__items)

@final
class _ReadOnlyEnumerableUpdaterBase[TItem, TNode: IRemovableNode](ValueFunctionUpdater[IReadOnlyEnumerableListBase[TItem]]):
    def __init__(self, items: IEnumerableListBase[TItem, TNode], updater: Method[IFunction[IReadOnlyEnumerableListBase[TItem]]]) -> None:
        super().__init__(updater)

        self.__items: IEnumerableListBase[TItem, TNode] = items
    
    def _GetValue(self) -> IReadOnlyEnumerableListBase[TItem]: return _ReadOnlyEnumerableListAbstractBase[TItem, TNode](self.__items)
@final
class _ReadOnlyEnumerableUpdater[TItem, TNode: IRemovableNode](ValueFunctionUpdater[IReadOnlyEnumerableList[TItem]]):
    def __init__(self, items: IEnumerableList[TItem, TNode], cookie: ICookieProvider[TItem, TNode], updater: Method[IFunction[IReadOnlyEnumerableList[TItem]]]) -> None:
        super().__init__(updater)

        self.__items: IEnumerableList[TItem, TNode] = items
        self.__cookie: ICookieProvider[TItem, TNode] = cookie
    
    def _GetValue(self) -> IReadOnlyEnumerableList[TItem]: return _ReadOnlyEnumerableList[TItem, TNode](self.__items, self.__cookie)

class IValueCookie[TItem, TNode: _INode](IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetItems(self) -> IEnumerableListBase[TItem, TNode]:
        ...
    
    @abstractmethod
    def GetNextNode(self, node: TNode) -> TNode|None:
        ...

    @abstractmethod
    def GetValue(self, node: TNode) -> TItem:
        ...

@final
class _Generator[TItem, TNode: IRemovableNode](ConverterBase[TNode, TItem]):
    def __init__(self, cookie: IValueCookie[TItem, TNode]) -> None:
        super().__init__()

        self.__cookie: IValueCookie[TItem, TNode] = cookie
    
    def _GetItems(self) -> IIterator[TNode]:
        return self.__cookie.GetItems().AsNodeGenerator()
    
    def _Convert(self, item: TNode) -> TItem:
        return self.__cookie.GetValue(item)
class _NodeGenerator[TItem, TNode: IRemovableNode](GeneratorAbstract[TNode]):
    def __init__(self, cookie: IValueCookie[TItem, TNode]) -> None:
        super().__init__()

        self.__cookie: IValueCookie[TItem, TNode] = cookie
    
    @final
    def _GetItems(self) -> Iterable[TNode]:
        # TODO: should throw if the list is modified during enumeration

        current: TNode|None = self.__cookie.GetItems().GetFirst()

        while current is not None:
            next: TNode|None = self.__cookie.GetNextNode(current)
            
            yield current
            
            current = next
    
    @final
    def _OnItemProcessed(self, item: TNode) -> bool: return False

@final
class _NodeGeneratorUpdater[TItem, TNode: IRemovableNode](ValueFunctionUpdater[IIterator[TNode]]):
    def __init__(self, cookie: IValueCookie[TItem, TNode], updater: Method[IFunction[IIterator[TNode]]]) -> None:
        super().__init__(updater)

        self.__cookie: IValueCookie[TItem, TNode] = cookie
    
    def _GetValue(self) -> IIterator[TNode]: return _NodeGenerator[TItem, TNode](self.__cookie)
@final
class _GeneratorUpdater[TItem, TNode: IRemovableNode](ValueFunctionUpdater[IIterator[TItem]]):
    def __init__(self, cookie: IValueCookie[TItem, TNode], updater: Method[IFunction[IIterator[TItem]]]) -> None:
        super().__init__(updater)

        self.__cookie: IValueCookie[TItem, TNode] = cookie
    
    def _GetValue(self) -> IIterator[TItem]: return _Generator[TItem, TNode](self.__cookie)

class _EnumerableListAbstract[TItem, TNode: _INode](IEnumerableListBase[TItem, TNode]):
    @final
    class _Cookie[_TItem, _TNode: _INode](Abstract, IValueCookie[_TItem, _TNode]):
        def __init__(self, items: _EnumerableListAbstract[_TItem, _TNode]) -> None:
            super().__init__()

            self.__items: _EnumerableListAbstract[_TItem, _TNode] = items
        
        def GetItems(self) -> IEnumerableListBase[_TItem, _TNode]: return self.__items

        def GetNextNode(self, node: _TNode) -> _TNode|None: return self.__items._GetNextNode(node)
        
        def GetValue(self, node: _TNode) -> _TItem: return self.__items._GetValue(node)
    
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def _GetNextNode(self, node: TNode) -> TNode|None:
        ...
    
    @final
    def _GetValue(self, node: TNode) -> TItem:
        return self._AsContainer(node).GetValue()
    
    def _GetValueCookie(self) -> IValueCookie[TItem, TNode]:
        return _EnumerableListAbstract[TItem, TNode]._Cookie(self)

class IEnumerableListCookieAbstractBase[TItem, TNode](IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetNodeGenerator(self) -> IIterator[TNode]:
        ...
    @abstractmethod
    def GetGenerator(self) -> IIterator[TItem]:
        ...
class IEnumerableListCookieAbstract[TItem, TNode: _INode, TReadOnly](IEnumerableListCookieAbstractBase[TItem, TNode]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetValueCookie(self) -> IValueCookie[TItem, TNode]:
        ...
    
    @abstractmethod
    def GetNodeEnumerable(self) -> IResumableEnumerable[TNode]:
        ...
    @abstractmethod
    def GetReadOnly(self) -> TReadOnly:
        ...
class ICountableEnumerableListCookieAbstract[TItem, TNode: _INode, TReadOnly](IEnumerableListCookieAbstract[TItem, TNode, TReadOnly]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetNodeEnumerable(self) -> IResumableCountableEnumerable[TNode]:
        ...

class IEnumerableListCookieBase[TItem, TNode: _INode](IEnumerableListCookieAbstract[TItem, TNode, IReadOnlyEnumerableListBase[TItem]]):
    def __init__(self) -> None: super().__init__()
class IEnumerableListCookie[TItem, TNode: _INode](IEnumerableListCookieAbstract[TItem, TNode, IReadOnlyEnumerableList[TItem]]):
    def __init__(self) -> None: super().__init__()

class ICountableEnumerableListCookie[TItem, TNode: _INode](ICountableEnumerableListCookieAbstract[TItem, TNode, IReadOnlyCountableEnumerableList[TItem]]):
    def __init__(self) -> None: super().__init__()

class _EnumerableListBaseAbstract[TItem, TNode: IRemovableNode, TReadOnly](Abstract, IEnumerableListCookieAbstract[TItem, TNode, TReadOnly]):
    def __init__(self, cookie: IValueCookie[TItem, TNode]) -> None:
        def updateNodeGenerator(func: IFunction[IIterator[TNode]]) -> None: self.__nodeGenerator = func
        def updateGenerator(func: IFunction[IIterator[TItem]]) -> None: self.__generator = func
        
        super().__init__()

        self.__cookie: IValueCookie[TItem, TNode] = cookie
        
        self.__nodeGenerator: IFunction[IIterator[TNode]] = _NodeGeneratorUpdater[TItem, TNode](cookie, updateNodeGenerator) # type: ignore[no-redef]
        self.__generator: IFunction[IIterator[TItem]] = _GeneratorUpdater[TItem, TNode](cookie, updateGenerator) # type: ignore[no-redef]
    
    @final
    def GetValueCookie(self) -> IValueCookie[TItem, TNode]: return self.__cookie
    
    @final
    def GetNodeGenerator(self) -> IIterator[TNode]: return self.__nodeGenerator.GetValue()
    @final
    def GetGenerator(self) -> IIterator[TItem]: return self.__generator.GetValue()

class _ListBase[TItem, TNode: IRemovableNode, TList, TReadOnly](_EnumerableListBaseAbstract[TItem, TNode, TReadOnly]):
    def __init__(self, items: TList, cookie: IValueCookie[TItem, TNode], cookieProvider: ICookieProvider[TItem, TNode]) -> None:
        def updateReadOnlyEnumerable(func: IFunction[TReadOnly]) -> None: self.__readOnlyEnumerable = func
        
        super().__init__(cookie)

        self.__readOnlyEnumerable: IFunction[TReadOnly] = self._CreateReadOnly(items, cookieProvider, updateReadOnlyEnumerable) # type: ignore[no-redef]
    
    @abstractmethod
    def _CreateReadOnly(self, items: TList, cookie: ICookieProvider[TItem, TNode], action: Method[IFunction[TReadOnly]]) -> IFunction[TReadOnly]:
        ...
    
    @final
    def GetReadOnly(self) -> TReadOnly: return self.__readOnlyEnumerable.GetValue()
class _EnumerableListBase[TItem, TNode: IRemovableNode, TList, TReadOnly](_EnumerableListBaseAbstract[TItem, TNode, TReadOnly]):
    def __init__(self, items: TList, cookie: IValueCookie[TItem, TNode]) -> None:
        def updateReadOnlyEnumerable(func: IFunction[TReadOnly]) -> None: self.__readOnlyEnumerable = func
        
        super().__init__(cookie)

        self.__readOnlyEnumerable: IFunction[TReadOnly] = self._CreateReadOnly(items, updateReadOnlyEnumerable) # type: ignore[no-redef]
    
    @abstractmethod
    def _CreateReadOnly(self, items: TList, action: Method[IFunction[TReadOnly]]) -> IFunction[TReadOnly]:
        ...
    
    @final
    def GetReadOnly(self) -> TReadOnly: return self.__readOnlyEnumerable.GetValue()

@final
class _ReadOnlyEnumerableListAbstract[TItem, TNode: IRemovableNode](_EnumerableListBase[TItem, TNode, IEnumerableListBase[TItem, TNode], IReadOnlyEnumerableListBase[TItem]], IEnumerableListCookieBase[TItem, TNode]):
    def __init__(self, items: IEnumerableListBase[TItem, TNode], cookie: IValueCookie[TItem, TNode]) -> None:
        def updateNodeEnumerable(func: IFunction[IResumableEnumerable[TNode]]) -> None: self.__nodeEnumerable = func
        
        super().__init__(items, cookie)

        self.__nodeEnumerable: IFunction[IResumableEnumerable[TNode]] = _EnumerableUpdater[TItem, TNode](items, updateNodeEnumerable) # type: ignore[no-redef]
    
    def _CreateReadOnly(self, items: IEnumerableListBase[TItem, TNode], action: Method[IFunction[IReadOnlyEnumerableListBase[TItem]]]) -> IFunction[IReadOnlyEnumerableListBase[TItem]]:
        return _ReadOnlyEnumerableUpdaterBase[TItem, TNode](items, action)
    
    def GetNodeEnumerable(self) -> IResumableEnumerable[TNode]: return self.__nodeEnumerable.GetValue()
@final
class _ReadOnlyEnumerableListBase[TItem, TNode: IRemovableNode](_ListBase[TItem, TNode, IEnumerableList[TItem, TNode], IReadOnlyEnumerableList[TItem]], IEnumerableListCookie[TItem, TNode]):
    def __init__(self, items: IEnumerableList[TItem, TNode], cookie: IValueCookie[TItem, TNode], cookieProvider: ICookieProvider[TItem, TNode]) -> None:
        def updateNodeEnumerable(func: IFunction[IResumableEnumerable[TNode]]) -> None: self.__nodeEnumerable = func
        
        super().__init__(items, cookie, cookieProvider)

        self.__nodeEnumerable: IFunction[IResumableEnumerable[TNode]] = _EnumerableUpdater[TItem, TNode](items, updateNodeEnumerable) # type: ignore[no-redef]
    
    def _CreateReadOnly(self, items: IEnumerableList[TItem, TNode], cookie: ICookieProvider[TItem, TNode], action: Method[IFunction[IReadOnlyEnumerableList[TItem]]]) -> IFunction[IReadOnlyEnumerableList[TItem]]:
        return _ReadOnlyEnumerableUpdater[TItem, TNode](items, cookie, action)
    
    def GetNodeEnumerable(self) -> IResumableEnumerable[TNode]: return self.__nodeEnumerable.GetValue()

class ICookieProvider[TItem, TNode: _INode](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetLinkedListCookie(self) -> ITwoWayLinkedListCookie[TNode]:
        ...
    @abstractmethod
    def GetEnumerableLinkedListCookie(self) -> ITwoWayEnumerableLinkedListCookie[TItem]:
        ...

class _Enumerable[TItem, TNode: _INode, TNodeInterface: IRemovableNode, TEnumerable, TList, TCookie](Enumerable[TItem], _EnumerableListAbstract[TItem, TNodeInterface], IManagedEnumerableBase):
    def __init__(self, items: Iterable[TItem]|None = None) -> None:
        super().__init__()

        # The registries come first: _CreateList hands them to the backing list.
        self.__registries: ICollectionRegistries = CollectionRegistries()

        # Build the backing list empty first so __items and __cookie are both in place before any
        # population: the welded add path consults the owner list (GetLast -> _GetItems), so
        # populating during construction would read __items before it is assigned.
        self.__items: TList = self._CreateList()
        self.__cookie: TCookie = self._CreateEnumerationCookie(super()._GetValueCookie(), self._GetNodeCookie())

        self.AddLastItems(items)
    
    @final
    def _GetCollectionRegistries(self) -> ICollectionRegistries:
        return self.__registries
    
    @final
    def __RegisterEnumerator[U: IInvalidatableEnumeratorBase](self, enumerator: U) -> U:
        self._GetCollectionRegistries().GetEnumeratorRegistry().RegisterEnumerator(enumerator)

        return enumerator
    
    @abstractmethod
    def _CreateList(self) -> TList:
        ...
    
    @final
    def _GetItems(self) -> TList:
        return self.__items
    
    @abstractmethod
    def _GetItemsAsClass(self, items: TList) -> ListAbstract[TItem, TNode, TNodeInterface]:
        ...
    @final
    def _GetInnerList(self) -> ListAbstract[TItem, TNode, TNodeInterface]:
        return self._GetItemsAsClass(self._GetItems())
    
    @abstractmethod
    def _CreateEnumerationCookie(self, cookie: IValueCookie[TItem, TNodeInterface], cookieProvider: ICookieProvider[TItem, TNodeInterface]) -> TCookie:
        ...

    @abstractmethod
    def _GetCookieAsEnumerationCookie(self, items: TCookie) -> IEnumerableListCookieAbstract[TItem, TNodeInterface, TEnumerable]:
        ...

    @final
    def _GetEnumerationCookie(self) -> TCookie:
        return self.__cookie
    @final
    def _GetInnerCookie(self) -> IEnumerableListCookieAbstract[TItem, TNodeInterface, TEnumerable]:
        return self._GetCookieAsEnumerationCookie(self._GetEnumerationCookie())

    @final
    def _AsReadOnly(self) -> TEnumerable:
        return self._GetInnerCookie().GetReadOnly()
    
    @final
    def _GetValueCookie(self) -> IValueCookie[TItem, TNodeInterface]:
        return self._GetInnerCookie().GetValueCookie()

    @abstractmethod
    def _GetNodeCookie(self) -> ICookieProvider[TItem, TNodeInterface]:
        ...

    @final
    def IsEmpty(self) -> bool: return self._GetInnerList().IsEmpty()
    @final
    def HasItems(self) -> bool: return self._GetInnerList().HasItems()
    
    @final
    def AddFirst(self, value: TItem) -> TNodeInterface:
        return self._GetInnerList().AddFirst(value)
    @final
    def AddLast(self, value: TItem) -> TNodeInterface:
        return self._GetInnerList().AddLast(value)
    
    @final
    def GetFirst(self) -> TNodeInterface|None: return self._GetInnerList().GetFirst()
    @final
    def GetLast(self) -> TNodeInterface|None: return self._GetInnerList().GetLast()
    
    @final
    def TryRemoveFirst(self) -> INullable[TItem]: return self._GetInnerList().TryRemoveFirst()
    @final
    def TryRemoveLast(self) -> INullable[TItem]: return self._GetInnerList().TryRemoveLast()
    
    def Clear(self) -> None: self._GetInnerList().Clear()
    
    @abstractmethod
    def _GetNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[TNodeInterface]) -> IInvalidatableEnumerator[TNodeInterface]:
        ...
    @abstractmethod
    def _GetResumableNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[TNodeInterface]) -> IInvalidatableResumableEnumerator[TNodeInterface]:
        ...
    
    @abstractmethod
    def _GetEnumerationCookieAsInterface(self, cookie: ITwoWayLinkedListCookie[TNodeInterface]) -> ITwoWayLinkedListCookie[ILinkedNode[TItem]]:
        ...
    @abstractmethod
    def _GetEnumeratorAsInterface(self, enumerator: IInvalidatableEnumerator[TNodeInterface]) -> IInvalidatableEnumerator[ILinkedNode[TItem]]:
        ...
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]: return GetValueEnumerator(self._GetEnumeratorAsInterface(self.TryGetNodeEnumerator()))
    
    @final
    def TryGetNodeEnumerator(self) -> IInvalidatableEnumerator[TNodeInterface]: return self.__RegisterEnumerator(self._GetNodeEnumerator(self._GetNodeCookie().GetLinkedListCookie()))
    @final
    def TryGetResumableNodeEnumerator(self) -> IResumableEnumerator[TNodeInterface]: return self.__RegisterEnumerator(self._GetResumableNodeEnumerator(self._GetNodeCookie().GetLinkedListCookie()))
class EnumerableListAbstract[TItem, TNode: _INode, TNodeInterface: IRemovableNode, TEnumerable, TList](_Enumerable[TItem, TNode, TNodeInterface, TEnumerable, TList, IEnumerableListCookieAbstract[TItem, TNodeInterface, TEnumerable]]):
    def __init__(self, items: Iterable[TItem]|None = None) -> None: super().__init__(items)
    
    @final
    def _GetCookieAsEnumerationCookie(self, items: IEnumerableListCookieAbstract[TItem, TNodeInterface, TEnumerable]) -> IEnumerableListCookieAbstract[TItem, TNodeInterface, TEnumerable]:
        return items
    
    @final
    def AsNodeEnumerable(self) -> IResumableEnumerable[TNodeInterface]: return self._GetInnerCookie().GetNodeEnumerable()

    @final
    def Clear(self) -> None: return super().Clear()
class EnumerableListBase[TItem, TNode: _INode, TNodeInterface: IRemovableNode, TList](EnumerableListAbstract[TItem, TNode, TNodeInterface, IReadOnlyEnumerableListBase[TItem], TList]):
    def __init__(self, items: Iterable[TItem]|None = None) -> None: super().__init__(items)
    
    @final
    def _CreateEnumerationCookie(self, cookie: IValueCookie[TItem, TNodeInterface], cookieProvider: ICookieProvider[TItem, TNodeInterface]) -> IEnumerableListCookieAbstract[TItem, TNodeInterface, IReadOnlyEnumerableListBase[TItem]]:
        return _ReadOnlyEnumerableListAbstract[TItem, TNodeInterface](self, cookie)

    @final
    def AsNodeGenerator(self) -> IIterator[TNodeInterface]: return self._GetInnerCookie().GetNodeGenerator()
    @final
    def AsGenerator(self) -> IIterator[TItem]: return self._GetInnerCookie().GetGenerator()
    
    @final
    def AsReadOnly(self) -> IReadOnlyEnumerableListBase[TItem]: return self._AsReadOnly()
class EnumerableList[TItem, TNode: _INode, TNodeInterface: IRemovableNode, TList](EnumerableListAbstract[TItem, TNode, TNodeInterface, IReadOnlyEnumerableList[TItem], TList], IEnumerableList[TItem, TNodeInterface]):
    def __init__(self, items: Iterable[TItem]|None) -> None: super().__init__(items)
    
    @final
    def _CreateEnumerationCookie(self, cookie: IValueCookie[TItem, TNodeInterface], cookieProvider: ICookieProvider[TItem, TNodeInterface]) -> IEnumerableListCookieAbstract[TItem, TNodeInterface, IReadOnlyEnumerableList[TItem]]:
        return _ReadOnlyEnumerableListBase[TItem, TNodeInterface](self, cookie, cookieProvider)
    
    @final
    def AsReadOnly(self) -> IReadOnlyEnumerableList[TItem]: return self._AsReadOnly()

    @final
    def AsNodeGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[TNodeInterface]:
        match order:
            case EnumerationOrder.FIFO: return self._GetInnerCookie().GetNodeGenerator()
            case EnumerationOrder.LIFO: return self.AsReversed().AsNodeGenerator()

            case _: ThrowInvalidEnumerationOrderError(order)
    @final
    def AsGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[TItem]:
        match order:
            case EnumerationOrder.FIFO: return self._GetInnerCookie().GetGenerator()
            case EnumerationOrder.LIFO: return self.AsReversed().AsGenerator()

            case _: ThrowInvalidEnumerationOrderError(order)

class ListBase[TItem, TNode: _INode](EnumerableList[TItem, TNode, IDoublyLinkedNode[TItem], ListAbstract[TItem, TNode, IDoublyLinkedNode[TItem]]], IList[TItem], IGenericConstraintImplementation[IDoublyLinkedNode[TItem]]):
    def __init__(self, items: Iterable[TItem]|None) -> None: super().__init__(items)

    @final
    def _GetItemsAsClass(self, items: ListAbstract[TItem, TNode, IDoublyLinkedNode[TItem]]) -> ListAbstract[TItem, TNode, IDoublyLinkedNode[TItem]]: return items
    
    def _GetNextNode(self, node: IDoublyLinkedNode[TItem]) -> IDoublyLinkedNode[TItem]|None: return node.GetNext()
    
    @final
    def _GetNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[IDoublyLinkedNode[TItem]]) -> IInvalidatableEnumerator[IDoublyLinkedNode[TItem]]:
        return DoublyLinkedNodeEnumerator[TItem](cookie)
    @final
    def _GetResumableNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[IDoublyLinkedNode[TItem]]) -> IInvalidatableResumableEnumerator[IDoublyLinkedNode[TItem]]:
        return ResumableDoublyLinkedNodeEnumerator[TItem](cookie)

@final
class _Node[T](DoublyLinkedNode[T, "_Node[T]", IList[T], ListBase[T, "_Node[T]"]], ListNodeBase["_Node[T]"], IDoublyLinkedNode[T], IGenericConstraintImplementation[IList[T]]):
    def __init__(self, value: T, l: ListBase[T, _Node[T]]|None, itemCookie: IListCookie[_Node[T]], cookie: INodeCookie[_Node[T]], previousNode: SelfType|None, nextNode: SelfType|None) -> None: super().__init__(value, l, itemCookie, cookie, previousNode, nextNode)
    
    def _AsLinkedNode(self, node: _Node[T]) -> _Node[T]:
        return node
    
    def _GetListAsClass(self, l: ListBase[T, _Node[T]]) -> IList[T]:
        return l
    
    def _AsNode(self) -> _Node[T]:
        return self
    
    def _CreateNode(self, value: T, previous: SelfType|None, next: SelfType|None) -> _Node[T]:
        return _Node[T](value, self._GetInnerList(), self._GetItemCookie(), self._GetCookie(), previous, next)
    
    def GetList(self) -> IList[T]|None: return self._GetList()

class _ReversedReadOnlyListAbstract[TItem, TNode: IRemovableNode, TList](Enumerable[TItem], IReadOnlyEnumerableList[TItem]):
    def __init__(self, items: TList, cookie: ICookieProvider[TItem, TNode]) -> None:
        super().__init__()
        
        self.__items: TList = items
        self.__cookie: ICookieProvider[TItem, TNode] = cookie
    
    @final
    def _GetInnerList(self) -> TList:
        return self.__items

    @final
    def _GetNodeCookie(self) -> ICookieProvider[TItem, TNode]:
        return self.__cookie
    
    @abstractmethod
    def _AsList(self, items: TList) -> IEnumerableList[TItem, TNode]:
        ...
    @final
    def _GetList(self) -> IEnumerableList[TItem, TNode]:
        return self._AsList(self._GetInnerList())
    
    @final
    def IsEmpty(self) -> bool: return self._GetList().IsEmpty()
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]|None:
        return GetValueEnumeratorFromNode(self.__cookie.GetEnumerableLinkedListCookie(), EnumerationOrder.LIFO)

class _ReversedReadOnlyListBase[TItem, TNode: IRemovableNode, TList](_ReversedReadOnlyListAbstract[TItem, TNode, TList]):
    def __init__(self, items: TList, cookie: ICookieProvider[TItem, TNode]) -> None: super().__init__(items, cookie)
    
    @final
    def TryGetFirst(self) -> INullable[TItem]: return self._GetList().TryGetLast()
    @final
    def TryGetLast(self) -> INullable[TItem]: return self._GetList().TryGetFirst()

@final
class _ReversedReadOnlyList[TItem, TNode: IRemovableNode](_ReversedReadOnlyListBase[TItem, TNode, IEnumerableList[TItem, TNode]]):
    def __init__(self, items: IEnumerableList[TItem, TNode], cookie: ICookieProvider[TItem, TNode]) -> None:
        super().__init__(items, cookie)

        self.__cursorProvider: _ReadOnlyCursorProvider[TItem] = _ReadOnlyCursorProvider[TItem](self)
    
    def _AsList(self, items: IEnumerableList[TItem, TNode]) -> IEnumerableList[TItem, TNode]:
        return items
    
    def AsReversed(self) -> IReadOnlyEnumerableList[TItem]: return self._GetInnerList()

    def AsQueuedCursor(self) -> IReadOnlyEnumerableQueue[TItem]: return self.__cursorProvider.AsQueuedCursor()
    def AsStackedCursor(self) -> IReadOnlyEnumerableStack[TItem]: return self.__cursorProvider.AsStackedCursor()

@final
class _ReversedReadOnlyCountableListBase[T](_ReversedReadOnlyListBase[T, ICountableLinkedListNode[T], ICountableList[T]], IReadOnlyCountableEnumerableList[T]):
    def __init__(self, items: ICountableList[T], cookie: ICookieProvider[T, ICountableLinkedListNode[T]]) -> None:
        super().__init__(items, cookie)

        self.__cursorProvider: _ReadOnlyCountableCursorProvider[T] = _ReadOnlyCountableCursorProvider[T](self)
    
    def GetCount(self) -> int: return self._GetInnerList().GetCount()
    
    def _AsList(self, items: ICountableList[T]) -> IEnumerableList[T, ICountableLinkedListNode[T]]:
        return items
    def _AsNode(self, node: ICountableLinkedListNode[T]) -> ILinkedNode[T]:
        return node
    
    def AsReversed(self) -> IReadOnlyCountableEnumerableList[T]: return self._GetInnerList()

    def AsQueuedCursor(self) -> IReadOnlyCountableEnumerableQueue[T]: return self.__cursorProvider.AsQueuedCursor()
    def AsStackedCursor(self) -> IReadOnlyCountableEnumerableStack[T]: return self.__cursorProvider.AsStackedCursor()
    
    def AsSized(self) -> Sized: return self._GetInnerList().AsSized()
@final
class _ReversedReadOnlyCountableList[T](Countable, IReadOnlyCountableEnumerableList[T]):
    def __init__(self, items: ICountableList[T], cookie: ICookieProvider[T, ICountableLinkedListNode[T]]) -> None:
        super().__init__()

        self.__items: IReadOnlyCountableEnumerableList[T] = _ReversedReadOnlyCountableListBase[T](items, cookie)
    
    def IsEmpty(self) -> bool: return self.__items.IsEmpty()
    
    def GetCount(self) -> int: return self.__items.GetCount()
    
    def TryGetFirst(self) -> INullable[T]: return self.__items.TryGetFirst()
    def TryGetLast(self) -> INullable[T]: return self.__items.TryGetLast()
    
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return self.__items.TryGetEnumerator()
    
    def AsIterable(self) -> Iterable[T]: return self.__items.AsIterable()
    
    def AsReversed(self) -> IReadOnlyCountableEnumerableList[T]: return self.__items.AsReversed()

    def AsQueuedCursor(self) -> IReadOnlyCountableEnumerableQueue[T]: return self.__items.AsQueuedCursor()
    def AsStackedCursor(self) -> IReadOnlyCountableEnumerableStack[T]: return self.__items.AsStackedCursor()

class _ReversedListBase[TItem, TNode: IRemovableNode, TList, TReadOnly, TCookie](_ReversedReadOnlyListAbstract[TItem, TNode, TList], _EnumerableListAbstract[TItem, TNode], IEnumerableList[TItem, TNode]):
    def __init__(self, items: TList, cookie: ICookieProvider[TItem, TNode]) -> None:
        super().__init__(items, cookie)

        self.__cookie: TCookie = self._CreateEnumerationCookie(super()._GetValueCookie(), cookie)
    
    @abstractmethod
    def _CreateEnumerationCookie(self, cookie: IValueCookie[TItem, TNode], cookieProvider: ICookieProvider[TItem, TNode]) -> TCookie:
        ...

    @abstractmethod
    def _GetCookieAsEnumerationCookie(self, items: TCookie) -> IEnumerableListCookieAbstract[TItem, TNode, TReadOnly]:
        ...

    @final
    def _GetEnumerationCookie(self) -> TCookie:
        return self.__cookie
    @final
    def _GetInnerCookie(self) -> IEnumerableListCookieAbstract[TItem, TNode, TReadOnly]:
        return self._GetCookieAsEnumerationCookie(self._GetEnumerationCookie())
    
    @final
    def _AsReadOnly(self) -> TReadOnly:
        return self._GetInnerCookie().GetReadOnly()
    
    @abstractmethod
    def _GetNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[TNode]) -> IEnumerator[TNode]:
        ...
    @abstractmethod
    def _GetResumableNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[TNode]) -> IResumableEnumerator[TNode]:
        ...
    
    @final
    def _GetValueCookie(self) -> IValueCookie[TItem, TNode]:
        return self._GetInnerCookie().GetValueCookie()
    
    @final
    def GetFirst(self) -> TNode|None: return self._GetList().GetLast()
    @final
    def GetLast(self) -> TNode|None: return self._GetList().GetFirst()
    
    @final
    def AddFirst(self, value: TItem) -> TNode: return self._GetList().AddLast(value)
    @final
    def AddLast(self, value: TItem) -> TNode: return self._GetList().AddFirst(value)
    
    @final
    def TryRemoveFirst(self) -> INullable[TItem]: return self._GetList().TryRemoveLast()
    @final
    def TryRemoveLast(self) -> INullable[TItem]: return self._GetList().TryRemoveFirst()
    
    @final
    def Clear(self) -> None: return self._GetList().Clear()
    
    @final
    def TryGetNodeEnumerator(self) -> IEnumerator[TNode]|None: return self._GetNodeEnumerator(self._GetNodeCookie().GetLinkedListCookie())
    @final
    def TryGetResumableNodeEnumerator(self) -> IResumableEnumerator[TNode]|None: return self._GetResumableNodeEnumerator(self._GetNodeCookie().GetLinkedListCookie())
    
    @final
    def AsNodeGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[TNode]:
        match order:
            case EnumerationOrder.FIFO: return self._GetInnerCookie().GetNodeGenerator()
            case EnumerationOrder.LIFO: return self.AsReversed().AsNodeGenerator()
        
            case _: ThrowInvalidEnumerationOrderError(order)
    @final
    def AsGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[TItem]:
        match order:
            case EnumerationOrder.FIFO: return self._GetInnerCookie().GetGenerator()
            case EnumerationOrder.LIFO: return self.AsReversed().AsGenerator()
        
            case _: ThrowInvalidEnumerationOrderError(order)

@final
class _ReversedList[T](_ReversedListBase[T, IDoublyLinkedNode[T], IList[T], IReadOnlyEnumerableList[T], IEnumerableListCookieAbstract[T, IDoublyLinkedNode[T], IReadOnlyEnumerableList[T]]], IList[T], IGenericConstraintImplementation[IDoublyLinkedNode[T]]):
    def __init__(self, items: IList[T], cookie: ICookieProvider[T, IDoublyLinkedNode[T]]) -> None:
        super().__init__(items, cookie)

        self.__cursorProvider: _CursorProvider[T] = _CursorProvider[T](self)
    
    def _CreateEnumerationCookie(self, cookie: IValueCookie[T, IDoublyLinkedNode[T]], cookieProvider: ICookieProvider[T, IDoublyLinkedNode[T]]) -> IEnumerableListCookieAbstract[T, IDoublyLinkedNode[T], IReadOnlyEnumerableList[T]]:
        return _ReadOnlyEnumerableListBase[T, IDoublyLinkedNode[T]](self, cookie, cookieProvider)
    
    def _GetCookieAsEnumerationCookie(self, items: IEnumerableListCookieAbstract[T, IDoublyLinkedNode[T], IReadOnlyEnumerableList[T]]) -> IEnumerableListCookieAbstract[T, IDoublyLinkedNode[T], IReadOnlyEnumerableList[T]]:
        return items
    
    def _AsList(self, items: IList[T]) -> IEnumerableList[T, IDoublyLinkedNode[T]]:
        return items
    def _AsNode(self, node: IDoublyLinkedNode[T]) -> ILinkedNode[T]:
        return node
    
    def _GetNextNode(self, node: IDoublyLinkedNode[T]) -> IDoublyLinkedNode[T]|None: return node.GetPrevious()
    
    def _GetNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[IDoublyLinkedNode[T]]) -> IEnumerator[IDoublyLinkedNode[T]]:
        return DoublyLinkedNodeEnumerator[T](cookie, EnumerationOrder.LIFO)
    def _GetResumableNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[IDoublyLinkedNode[T]]) -> IResumableEnumerator[IDoublyLinkedNode[T]]:
        return ResumableDoublyLinkedNodeEnumerator[T](cookie, EnumerationOrder.LIFO)
    
    def AsReadOnly(self) -> IReadOnlyEnumerableList[T]: return self._AsReadOnly()
    
    def AsReversed(self) -> IList[T]: return self._GetInnerList()
    
    def AsNodeEnumerable(self) -> IResumableEnumerable[IDoublyLinkedNode[T]]: return self._GetEnumerationCookie().GetNodeEnumerable()

    def AsQueuedCursor(self) -> IEnumerableQueue[T]: return self.__cursorProvider.AsQueuedCursor()
    def AsStackedCursor(self) -> IEnumerableStack[T]: return self.__cursorProvider.AsStackedCursor()
@final
class _ReversedCountableListBase[T](_ReversedListBase[T, ICountableLinkedListNode[T], ICountableList[T], IReadOnlyCountableEnumerableList[T], ICountableEnumerableListCookieAbstract[T, ICountableLinkedListNode[T], IReadOnlyCountableEnumerableList[T]]], ICountableList[T], IGenericConstraintImplementation[ICountableLinkedListNode[T]]):
    def __init__(self, items: ICountableList[T], cookie: ICookieProvider[T, ICountableLinkedListNode[T]]) -> None:
        super().__init__(items, cookie)

        self.__cursorProvider: _CountableCursorProvider[T] = _CountableCursorProvider[T](self)
    
    def _CreateEnumerationCookie(self, cookie: IValueCookie[T, ICountableLinkedListNode[T]], cookieProvider: ICookieProvider[T, ICountableLinkedListNode[T]]) -> ICountableEnumerableListCookieAbstract[T, ICountableLinkedListNode[T], IReadOnlyCountableEnumerableList[T]]:
        return _ReadOnlyCountableEnumerableListBase[T](self, cookie, cookieProvider)
    
    def _GetCookieAsEnumerationCookie(self, items: ICountableEnumerableListCookieAbstract[T, ICountableLinkedListNode[T], IReadOnlyCountableEnumerableList[T]]) -> IEnumerableListCookieAbstract[T, ICountableLinkedListNode[T], IReadOnlyCountableEnumerableList[T]]:
        return items
    
    def _AsList(self, items: ICountableList[T]) -> IEnumerableList[T, ICountableLinkedListNode[T]]:
        return items
    def _AsNode(self, node: ICountableLinkedListNode[T]) -> ILinkedNode[T]:
        return node
    
    def _GetNextNode(self, node: ICountableLinkedListNode[T]) -> ICountableLinkedListNode[T]|None: return node.GetPrevious()
    
    def _GetNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[ICountableLinkedListNode[T]]) -> IEnumerator[ICountableLinkedListNode[T]]:
        return CountableLinkedListNodeEnumerator[T](cookie, EnumerationOrder.LIFO)
    def _GetResumableNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[ICountableLinkedListNode[T]]) -> IResumableEnumerator[ICountableLinkedListNode[T]]:
        return ResumableCountableLinkedListNodeEnumerator[T](cookie, EnumerationOrder.LIFO)
    
    def GetCount(self) -> int: return self._GetInnerList().GetCount()
    
    def AsReadOnly(self) -> IReadOnlyCountableEnumerableList[T]: return self._AsReadOnly()
    
    def AsReversed(self) -> ICountableList[T]: return self._GetInnerList()
    
    def AsSized(self) -> Sized: return self._GetInnerList().AsSized()
    
    def AsNodeEnumerable(self) -> IResumableCountableEnumerable[ICountableLinkedListNode[T]]: return self._GetEnumerationCookie().GetNodeEnumerable()

    def AsQueuedCursor(self) -> ICountableEnumerableQueue[T]: return self.__cursorProvider.AsQueuedCursor()
    def AsStackedCursor(self) -> ICountableEnumerableStack[T]: return self.__cursorProvider.AsStackedCursor()

@final
class _ReversedUpdater[T](ValueFunctionUpdater[IList[T]]):
    def __init__(self, items: IList[T], cookie: ICookieProvider[T, IDoublyLinkedNode[T]], updater: Method[IFunction[IList[T]]]) -> None:
        super().__init__(updater)

        self.__items: IList[T] = items
        self.__cookie: ICookieProvider[T, IDoublyLinkedNode[T]] = cookie
    
    def _GetValue(self) -> IList[T]: return _ReversedList[T](self.__items, self.__cookie)

@final
class _List[T](ListAbstract[T, _Node[T], IDoublyLinkedNode[T]], IViewProvider, IGenericConstraintImplementation[IDoublyLinkedNode[T]]):
    def __init__(self, items: List[T], registries: ICollectionRegistries) -> None:
        # __items and __registries must exist before super().__init__ populates the list, since _CreateNode reads the former and _AddNode invalidates through the latter.
        self.__items: List[T] = items
        self.__registries: ICollectionRegistries = registries

        super().__init__()

    def _CreateNode(self, value: T) -> _Node[T]:
        return _Node[T](value, self.__items, self, self._GetCookie(), None, None)
    
    def _GetPreviousNode(self, node: _Node[T]) -> _Node[T]|None:
        return node.GetPreviousNode()
    def _GetNextNode(self, node: _Node[T]) -> _Node[T]|None:
        return node.GetNextNode()
    
    def _AddNode(self, value: T) -> _Node[T]:
        return super()._AddNode(value)
    
    def _GetNodeAsClass(self, node: _Node[T]) -> IDoublyLinkedNode[T]:
        return node
    def _GetNodeAsInterface(self, node: _Node[T]) -> IDoublyLinkedNodeBase[T, _Node[T]]:
        return node
    
    def _UnregisterNode(self, node: _Node[T]) -> None:
        return node._Unregister() # pyright: ignore[reportPrivateUsage]
    
    def _InvalidateViews(self) -> None: self.__registries.InvalidateObjects()
    
    def AsReadOnly(self) -> IReadOnlyList[T]: return self.__items.AsReadOnly()

class _ReadOnlyCursorBase[TItem, TList](Abstract, _IReadOnlySinglyLinkedList[TItem], Enumerable[TItem], GenericConstraint[TList, IReadOnlyEnumerableList[TItem]]):
    def __init__(self, items: TList) -> None:
        super().__init__()

        self.__items: TList = items

    @final
    def _GetContainer(self) -> TList: return self.__items

    @final
    def IsEmpty(self) -> bool: return self._GetInnerContainer().IsEmpty()

    @final
    def TryPeek(self) -> INullable[TItem]: return self._GetInnerContainer().TryGetFirst()

    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]|None: return self._GetInnerContainer().TryGetEnumerator()

class _ReadOnlyCursor[T](_ReadOnlyCursorBase[T, IReadOnlyEnumerableList[T]], IGenericConstraintImplementation[IReadOnlyEnumerableList[T]]):
    def __init__(self, items: IReadOnlyEnumerableList[T]) -> None: super().__init__(items)
class _ReadOnlyCountableCursor[T](_ReadOnlyCursorBase[T, IReadOnlyCountableEnumerableList[T]], _IReadOnlyCountableList[T], IGenericConstraintImplementation[IReadOnlyCountableEnumerableList[T]]):
    def __init__(self, items: IReadOnlyCountableEnumerableList[T]) -> None: super().__init__(items)

    @final
    def GetCount(self) -> int: return self._GetContainer().GetCount()
    @final
    def AsSized(self) -> Sized: return self._GetContainer().AsSized()

@final
class _ReadOnlyQueuedCursor[T](_ReadOnlyCursor[T], IReadOnlyEnumerableQueue[T]):
    def __init__(self, items: IReadOnlyEnumerableList[T]) -> None: super().__init__(items)
@final
class _ReadOnlyStackedCursor[T](_ReadOnlyCursor[T], IReadOnlyEnumerableStack[T]):
    def __init__(self, items: IReadOnlyEnumerableList[T]) -> None: super().__init__(items)

@final
class _ReadOnlyCountableQueuedCursor[T](_ReadOnlyCountableCursor[T], IReadOnlyCountableEnumerableQueue[T]):
    def __init__(self, items: IReadOnlyCountableEnumerableList[T]) -> None: super().__init__(items)
@final
class _ReadOnlyCountableStackedCursor[T](_ReadOnlyCountableCursor[T], IReadOnlyCountableEnumerableStack[T]):
    def __init__(self, items: IReadOnlyCountableEnumerableList[T]) -> None: super().__init__(items)

class _CursorBase[TItem, TList, TReadOnly](_ReadOnlyCursorBase[TItem, TList], _IList[TItem], GenericSpecializedConstraint[TList, IReadOnlyEnumerableList[TItem], IReadWriteEnumerableList[TItem]]):
    def __init__(self, items: TList) -> None:
        super().__init__(items)

        self.__readOnly: TReadOnly = self._GetAsReadOnly(items)

    @abstractmethod
    def _GetAsReadOnly(self, items: TList) -> TReadOnly:
        ...

    @final
    def TryPop(self) -> INullable[TItem]: return self._GetSpecializedContainer().TryRemoveFirst()

    @final
    def Clear(self) -> None: return self._GetSpecializedContainer().Clear()

    @final
    def _AsReadOnly(self) -> TReadOnly: return self.__readOnly

class _Cursor[TItem, TReadOnly](_CursorBase[TItem, IList[TItem], TReadOnly], IGenericSpecializedConstraintImplementation[IReadOnlyEnumerableList[TItem], IList[TItem]]):
    def __init__(self, items: IList[TItem]) -> None: super().__init__(items)
class _CountableCursor[TItem, TReadOnly](_CursorBase[TItem, ICountableList[TItem], TReadOnly], IGenericSpecializedConstraintImplementation[IReadOnlyEnumerableList[TItem], ICountableList[TItem]]):
    def __init__(self, items: ICountableList[TItem]) -> None: super().__init__(items)

class _IQueuedCursor[TItem, TList](_IList[TItem], GenericSpecializedConstraint[TList, IReadOnlyEnumerableList[TItem], IReadWriteEnumerableList[TItem]]):
    def __init__(self) -> None: super().__init__()

    @final
    def Push(self, value: TItem) -> None: self._GetSpecializedContainer().AddLastNode(value)
    @final
    def PushItems(self, items: Iterable[TItem]) -> bool: return self._GetSpecializedContainer().AddLastItems(items) # TODO: Should add in range
    @final
    def PushRange(self, items: Iterable[TItem]) -> bool: return self.PushItems(items) # TODO: Should add in range
class _IStackedCursor[TItem, TList](_IList[TItem], GenericSpecializedConstraint[TList, IReadOnlyEnumerableList[TItem], IReadWriteEnumerableList[TItem]]):
    def __init__(self) -> None: super().__init__()

    @final
    def Push(self, value: TItem) -> None: self._GetSpecializedContainer().AddFirstNode(value)
    @final
    def PushItems(self, items: Iterable[TItem]) -> bool:
        def add(item: TItem) -> None: container.AddFirstNode(item)

        container: IReadWriteEnumerableList[TItem] = self._GetSpecializedContainer()

        return Loop(items, add) # TODO: Should add in range
    @final
    def PushRange(self, items: Iterable[TItem]) -> bool: return self._GetSpecializedContainer().AddFirstItems(items) # TODO: Should add in range

class _ICountableList[T](ICountableListBase[T], ICountableCollection[T], IContainer[ICountableList[T]], IGenericSpecializedConstraintImplementation[IReadOnlyEnumerableList[T], ICountableList[T]]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetCountableGenerator(self) -> IFunction[ICountableEnumerable[T]]:
        ...

    @final
    def GetCount(self) -> int: return self._GetContainer().GetCount()

    @final
    def AsCountableGenerator(self) -> ICountableEnumerable[T]: return self._GetCountableGenerator().GetValue()

    @final
    def AsSized(self) -> Sized: return self._GetContainer().AsSized()

@final
class _QueuedCursor[T](_Cursor[T, IReadOnlyEnumerableQueue[T]], _IQueuedCursor[T, IList[T]], IEnumerableQueue[T]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)

    def _GetAsReadOnly(self, items: IList[T]) -> IReadOnlyEnumerableQueue[T]: return _ReadOnlyQueuedCursor[T](items)

    def AsReadOnly(self) -> IReadOnlyEnumerableQueue[T]: return self._AsReadOnly()
@final
class _StackedCursor[T](_Cursor[T, IReadOnlyEnumerableStack[T]], _IStackedCursor[T, IList[T]], IEnumerableStack[T]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)

    def _GetAsReadOnly(self, items: IList[T]) -> IReadOnlyEnumerableStack[T]: return _ReadOnlyStackedCursor[T](items)

    def AsReadOnly(self) -> IReadOnlyEnumerableStack[T]: return self._AsReadOnly()

@final
class _CountableQueuedCursor[T](_CountableCursor[T, IReadOnlyCountableEnumerableQueue[T]], _IQueuedCursor[T, ICountableList[T]], _ICountableList[T], ICountableEnumerableQueue[T]):
    def __init__(self, items: ICountableList[T]) -> None:
        def update(func: IFunction[ICountableEnumerable[T]]) -> None: self.__generator = func

        super().__init__(items)

        self.__generator: IFunction[ICountableEnumerable[T]] = self._AsCountableGenerator(update) # type: ignore[no-redef]

    def _GetCountableGenerator(self) -> IFunction[ICountableEnumerable[T]]: return self.__generator

    def _GetAsReadOnly(self, items: ICountableList[T]) -> IReadOnlyCountableEnumerableQueue[T]: return _ReadOnlyCountableQueuedCursor[T](items)

    def AsReadOnly(self) -> IReadOnlyCountableEnumerableQueue[T]: return self._AsReadOnly()
@final
class _CountableStackedCursor[T](_CountableCursor[T, IReadOnlyCountableEnumerableStack[T]], _IStackedCursor[T, ICountableList[T]], _ICountableList[T], ICountableEnumerableStack[T]):
    def __init__(self, items: ICountableList[T]) -> None:
        def update(func: IFunction[ICountableEnumerable[T]]) -> None: self.__generator = func

        super().__init__(items)

        self.__generator: IFunction[ICountableEnumerable[T]] = self._AsCountableGenerator(update) # type: ignore[no-redef]

    def _GetCountableGenerator(self) -> IFunction[ICountableEnumerable[T]]: return self.__generator

    def _GetAsReadOnly(self, items: ICountableList[T]) -> IReadOnlyCountableEnumerableStack[T]: return _ReadOnlyCountableStackedCursor[T](items)

    def AsReadOnly(self) -> IReadOnlyCountableEnumerableStack[T]: return self._AsReadOnly()

class _ReadOnlyCursorUpdaterBase[TIn, TOut](ValueFunctionUpdater[TOut]):
    def __init__(self, items: TIn, updater: Method[IFunction[TOut]]) -> None:
        super().__init__(updater)

        self.__items: TIn = items

    @abstractmethod
    def _CreateCursor(self, items: TIn) -> TOut:
        ...

    @final
    def _GetValue(self) -> TOut: return self._CreateCursor(self.__items)

class _ReadOnlyCursorUpdater[TItem, TList](_ReadOnlyCursorUpdaterBase[IReadOnlyEnumerableList[TItem], TList]):
    def __init__(self, items: IReadOnlyEnumerableList[TItem], updater: Method[IFunction[TList]]) -> None: super().__init__(items, updater)
class _CursorUpdater[TItem, TList](_ReadOnlyCursorUpdaterBase[IList[TItem], TList]):
    def __init__(self, items: IList[TItem], updater: Method[IFunction[TList]]) -> None: super().__init__(items, updater)

class _ReadOnlyCountableCursorUpdater[TItem, TList](_ReadOnlyCursorUpdaterBase[IReadOnlyCountableEnumerableList[TItem], TList]):
    def __init__(self, items: IReadOnlyCountableEnumerableList[TItem], updater: Method[IFunction[TList]]) -> None: super().__init__(items, updater)
class _CountableCursorUpdater[TItem, TList](_ReadOnlyCursorUpdaterBase[ICountableList[TItem], TList]):
    def __init__(self, items: ICountableList[TItem], updater: Method[IFunction[TList]]) -> None: super().__init__(items, updater)

@final
class _ReadOnlyQueuedCursorUpdater[T](_ReadOnlyCursorUpdater[T, IReadOnlyEnumerableQueue[T]]):
    def __init__(self, items: IReadOnlyEnumerableList[T], updater: Method[IFunction[IReadOnlyEnumerableQueue[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: IReadOnlyEnumerableList[T]) -> IReadOnlyEnumerableQueue[T]: return _ReadOnlyQueuedCursor[T](items)
@final
class _ReadOnlyStackedCursorUpdater[T](_ReadOnlyCursorUpdater[T, IReadOnlyEnumerableStack[T]]):
    def __init__(self, items: IReadOnlyEnumerableList[T], updater: Method[IFunction[IReadOnlyEnumerableStack[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: IReadOnlyEnumerableList[T]) -> IReadOnlyEnumerableStack[T]: return _ReadOnlyStackedCursor[T](items)

@final
class _QueuedCursorUpdater[T](_CursorUpdater[T, IEnumerableQueue[T]]):
    def __init__(self, items: IList[T], updater: Method[IFunction[IEnumerableQueue[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: IList[T]) -> IEnumerableQueue[T]: return _QueuedCursor[T](items)
@final
class _StackedCursorUpdater[T](_CursorUpdater[T, IEnumerableStack[T]]):
    def __init__(self, items: IList[T], updater: Method[IFunction[IEnumerableStack[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: IList[T]) -> IEnumerableStack[T]: return _StackedCursor[T](items)

@final
class _ReadOnlyCountableQueuedCursorUpdater[T](_ReadOnlyCountableCursorUpdater[T, IReadOnlyCountableEnumerableQueue[T]]):
    def __init__(self, items: IReadOnlyCountableEnumerableList[T], updater: Method[IFunction[IReadOnlyCountableEnumerableQueue[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: IReadOnlyCountableEnumerableList[T]) -> IReadOnlyCountableEnumerableQueue[T]: return _ReadOnlyCountableQueuedCursor[T](items)
@final
class _ReadOnlyCountableStackedCursorUpdater[T](_ReadOnlyCountableCursorUpdater[T, IReadOnlyCountableEnumerableStack[T]]):
    def __init__(self, items: IReadOnlyCountableEnumerableList[T], updater: Method[IFunction[IReadOnlyCountableEnumerableStack[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: IReadOnlyCountableEnumerableList[T]) -> IReadOnlyCountableEnumerableStack[T]: return _ReadOnlyCountableStackedCursor[T](items)

@final
class _CountableQueuedCursorUpdater[T](_CountableCursorUpdater[T, ICountableEnumerableQueue[T]]):
    def __init__(self, items: ICountableList[T], updater: Method[IFunction[ICountableEnumerableQueue[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: ICountableList[T]) -> ICountableEnumerableQueue[T]: return _CountableQueuedCursor[T](items)
@final
class _CountableStackedCursorUpdater[T](_CountableCursorUpdater[T, ICountableEnumerableStack[T]]):
    def __init__(self, items: ICountableList[T], updater: Method[IFunction[ICountableEnumerableStack[T]]]) -> None: super().__init__(items, updater)

    def _CreateCursor(self, items: ICountableList[T]) -> ICountableEnumerableStack[T]: return _CountableStackedCursor[T](items)

class _ReadOnlyCursorProviderBase[TList, TQueue, TStack](Abstract):
    def __init__(self, items: TList) -> None:
        def updateQueued(func: IFunction[TQueue]) -> None: self.__queued = func
        def updateStacked(func: IFunction[TStack]) -> None: self.__stacked = func

        super().__init__()

        self.__queued: IFunction[TQueue] = self._CreateQueuedCursorUpdater(items, updateQueued) # type: ignore[no-redef]
        self.__stacked: IFunction[TStack] = self._CreateStackedCursorUpdater(items, updateStacked) # type: ignore[no-redef]

    @abstractmethod
    def _CreateQueuedCursorUpdater(self, items: TList, updater: Method[IFunction[TQueue]]) -> IFunction[TQueue]:
        ...
    @abstractmethod
    def _CreateStackedCursorUpdater(self, items: TList, updater: Method[IFunction[TStack]]) -> IFunction[TStack]:
        ...

    @final
    def AsQueuedCursor(self) -> TQueue:
        return self.__queued.GetValue()
    @final
    def AsStackedCursor(self) -> TStack:
        return self.__stacked.GetValue()

@final
class _ReadOnlyCursorProvider[T](_ReadOnlyCursorProviderBase[IReadOnlyEnumerableList[T], IReadOnlyEnumerableQueue[T], IReadOnlyEnumerableStack[T]]):
    def __init__(self, items: IReadOnlyEnumerableList[T]) -> None: super().__init__(items)

    def _CreateQueuedCursorUpdater(self, items: IReadOnlyEnumerableList[T], updater: Method[IFunction[IReadOnlyEnumerableQueue[T]]]) -> IFunction[IReadOnlyEnumerableQueue[T]]:
        return _ReadOnlyQueuedCursorUpdater[T](items, updater)
    def _CreateStackedCursorUpdater(self, items: IReadOnlyEnumerableList[T], updater: Method[IFunction[IReadOnlyEnumerableStack[T]]]) -> IFunction[IReadOnlyEnumerableStack[T]]:
        return _ReadOnlyStackedCursorUpdater[T](items, updater)
@final
class _ReadOnlyCountableCursorProvider[T](_ReadOnlyCursorProviderBase[IReadOnlyCountableEnumerableList[T], IReadOnlyCountableEnumerableQueue[T], IReadOnlyCountableEnumerableStack[T]]):
    def __init__(self, items: IReadOnlyCountableEnumerableList[T]) -> None: super().__init__(items)

    def _CreateQueuedCursorUpdater(self, items: IReadOnlyCountableEnumerableList[T], updater: Method[IFunction[IReadOnlyCountableEnumerableQueue[T]]]) -> IFunction[IReadOnlyCountableEnumerableQueue[T]]:
        return _ReadOnlyCountableQueuedCursorUpdater[T](items, updater)
    def _CreateStackedCursorUpdater(self, items: IReadOnlyCountableEnumerableList[T], updater: Method[IFunction[IReadOnlyCountableEnumerableStack[T]]]) -> IFunction[IReadOnlyCountableEnumerableStack[T]]:
        return _ReadOnlyCountableStackedCursorUpdater[T](items, updater)

@final
class _CursorProvider[T](_ReadOnlyCursorProviderBase[IList[T], IEnumerableQueue[T], IEnumerableStack[T]]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)

    def _CreateQueuedCursorUpdater(self, items: IList[T], updater: Method[IFunction[IEnumerableQueue[T]]]) -> IFunction[IEnumerableQueue[T]]:
        return _QueuedCursorUpdater[T](items, updater)
    def _CreateStackedCursorUpdater(self, items: IList[T], updater: Method[IFunction[IEnumerableStack[T]]]) -> IFunction[IEnumerableStack[T]]:
        return _StackedCursorUpdater[T](items, updater)
@final
class _CountableCursorProvider[T](_ReadOnlyCursorProviderBase[ICountableList[T], ICountableEnumerableQueue[T], ICountableEnumerableStack[T]]):
    def __init__(self, items: ICountableList[T]) -> None: super().__init__(items)

    def _CreateQueuedCursorUpdater(self, items: ICountableList[T], updater: Method[IFunction[ICountableEnumerableQueue[T]]]) -> IFunction[ICountableEnumerableQueue[T]]:
        return _CountableQueuedCursorUpdater[T](items, updater)
    def _CreateStackedCursorUpdater(self, items: ICountableList[T], updater: Method[IFunction[ICountableEnumerableStack[T]]]) -> IFunction[ICountableEnumerableStack[T]]:
        return _CountableStackedCursorUpdater[T](items, updater)

@final
class _NodeCookie[T: _INode](Abstract, ITwoWayLinkedListCookie[T]):
    def __init__(self, items: ITwoWayLinkedListCookie[T]) -> None:
        super().__init__()

        self.__items: ITwoWayLinkedListCookie[T] = items

    def GetFirst(self) -> T|None: return self.__items.GetFirst()
    def GetLast(self) -> T|None: return self.__items.GetLast()

class EnumerableNodeCookie[TItem, TNode: _INode](Abstract, ITwoWayEnumerableLinkedListCookie[TItem]):
    def __init__(self, items: ITwoWayLinkedListCookie[TNode]) -> None:
        super().__init__()

        self.__items: ITwoWayLinkedListCookie[TNode] = items

    @abstractmethod
    def _AsNode(self, node: TNode) -> ITwoWayLinkedNode[TItem]:
        ...
    @final
    def _TryAsNode(self, node: TNode|None) -> ITwoWayLinkedNode[TItem]|None:
        return None if node is None else self._AsNode(node)

    @final
    def GetFirst(self) -> ITwoWayLinkedNode[TItem]|None: return self._TryAsNode(self.__items.GetFirst())
    @final
    def GetLast(self) -> ITwoWayLinkedNode[TItem]|None: return self._TryAsNode(self.__items.GetLast())

@final
class _EnumerableNodeCookie[T](EnumerableNodeCookie[T, IDoublyLinkedNode[T]]):
    def __init__(self, items: ITwoWayLinkedListCookie[IDoublyLinkedNode[T]]) -> None: super().__init__(items)

    def _AsNode(self, node: IDoublyLinkedNode[T]) -> ITwoWayLinkedNode[T]: return node
@final
class _CountableEnumerableNodeCookie[T](EnumerableNodeCookie[T, ICountableLinkedListNode[T]]):
    def __init__(self, items: ITwoWayLinkedListCookie[ICountableLinkedListNode[T]]) -> None: super().__init__(items)

    def _AsNode(self, node: ICountableLinkedListNode[T]) -> ITwoWayLinkedNode[T]: return node

class CookieProvider[TItem, TNode: _INode](Abstract, ICookieProvider[TItem, TNode]):
    def __init__(self, items: ITwoWayLinkedListCookie[TNode]) -> None:
        super().__init__()

        self.__nodeCookie: ITwoWayLinkedListCookie[TNode] = _NodeCookie[TNode](items)

    @final
    def GetLinkedListCookie(self) -> ITwoWayLinkedListCookie[TNode]: return self.__nodeCookie

@final
class _CookieProvider[T](CookieProvider[T, IDoublyLinkedNode[T]]):
    def __init__(self, items: ITwoWayLinkedListCookie[IDoublyLinkedNode[T]]) -> None:
        super().__init__(items)

        self.__enumerableNodeCookie: ITwoWayEnumerableLinkedListCookie[T] = _EnumerableNodeCookie[T](items)
    
    def GetEnumerableLinkedListCookie(self) -> ITwoWayEnumerableLinkedListCookie[T]: return self.__enumerableNodeCookie
@final
class _CountableCookieProvider[T](CookieProvider[T, ICountableLinkedListNode[T]]):
    def __init__(self, items: ITwoWayLinkedListCookie[ICountableLinkedListNode[T]]) -> None:
        super().__init__(items)

        self.__enumerableNodeCookie: ITwoWayEnumerableLinkedListCookie[T] = _CountableEnumerableNodeCookie[T](items)
    
    def GetEnumerableLinkedListCookie(self) -> ITwoWayEnumerableLinkedListCookie[T]: return self.__enumerableNodeCookie

class List[T](ListBase[T, _Node[T]]):
    def __init__(self, items: Iterable[T]|None = None) -> None:
        def update(func: IFunction[IList[T]]) -> None: self.__reversed = func

        self.__cookie: ICookieProvider[T, IDoublyLinkedNode[T]] = _CookieProvider[T](self)
        
        super().__init__(items)

        self.__reversed: IFunction[IList[T]] = _ReversedUpdater[T](self, self._GetNodeCookie(), update) # type: ignore[no-redef]
        self.__cursorProvider: _CursorProvider[T] = _CursorProvider[T](self)
    
    @final
    def _CreateList(self) -> ListAbstract[T, _Node[T], IDoublyLinkedNode[T]]: return _List[T](self, self._GetCollectionRegistries())
    
    @final
    def _GetNodeAsInterface(self, node: IDoublyLinkedNode[T]) -> ILinkedNode[T]: return node

    @final
    def _GetEnumeratorAsInterface(self, enumerator: IInvalidatableEnumerator[IDoublyLinkedNode[T]]) -> IInvalidatableEnumerator[ILinkedNode[T]]: return enumerator
    @final
    def _GetEnumerationCookieAsInterface(self, cookie: ITwoWayLinkedListCookie[IDoublyLinkedNode[T]]) -> ITwoWayLinkedListCookie[ILinkedNode[T]]: return cookie

    @final
    def _GetNodeCookie(self) -> ICookieProvider[T, IDoublyLinkedNode[T]]: return self.__cookie
    
    @final
    def AsReversed(self) -> IList[T]: return self.__reversed.GetValue()

    @final
    def AsQueuedCursor(self) -> IEnumerableQueue[T]: return self.__cursorProvider.AsQueuedCursor()
    @final
    def AsStackedCursor(self) -> IEnumerableStack[T]: return self.__cursorProvider.AsStackedCursor()

@final
class _CountableListCookie[T](Abstract, ICountableListCookie):
    def __init__(self, items: _CountableInnerList[T]) -> None:
        super().__init__()

        self.__items: _CountableInnerList[T] = items

    def OnRangeRemoved(self, count: int) -> None: return self.__items.Decrement(count)

class CountableListProvider[T](Abstract, IClearable):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetInnerItems(self) -> _CountableInnerList[T]:
        ...

    @abstractmethod
    def GetItems(self) -> ICountableList[T]:
        ...

    @abstractmethod
    def AsSized(self) -> Sized:
        ...

    @abstractmethod
    def OnAdded(self, node: ICountableLinkedListNode[T]) -> None:
        ...
    @abstractmethod
    def OnRemoved(self, value: T) -> None:
        ...

    @abstractmethod
    def GetCountableCookie(self) -> ICountableListCookie:
        ...

@final
class _ReadOnlyCountableEnumerableList[T](_ReadOnlyListBase[T, IReadOnlyCountableEnumerableList[T]], IReadOnlyCountableEnumerableList[T], IGenericConstraintImplementation[IReadOnlyCountableEnumerableList[T]]):
    def __init__(self, items: ICountableList[T], cookie: ICookieProvider[T, ICountableLinkedListNode[T]]) -> None:
        def update(func: IFunction[IReadOnlyCountableEnumerableList[T]]) -> None: self.__reversed = func
        
        super().__init__(items)

        self.__items: CountableEnumerable[T] = CreateCountableEnumerable(items)
        self.__reversed: IFunction[IReadOnlyCountableEnumerableList[T]] = _ReversedReadOnlyCountableListUpdater[T](items, cookie, update) # type: ignore[no-redef]
        self.__cursorProvider: _CountableCursorProvider[T] = _CountableCursorProvider[T](items)
    
    def GetCount(self) -> int: return self._GetContainer().GetCount()
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return self._GetContainer().TryGetEnumerator()
    
    def AsSized(self) -> Sized: return self.__items.AsSized()
    def AsIterable(self) -> Iterable[T]: return self.__items.AsIterable()
    
    def AsReversed(self) -> IReadOnlyCountableEnumerableList[T]: return self.__reversed.GetValue()

    def AsQueuedCursor(self) -> IReadOnlyCountableEnumerableQueue[T]: return self.__cursorProvider.AsQueuedCursor()
    def AsStackedCursor(self) -> IReadOnlyCountableEnumerableStack[T]: return self.__cursorProvider.AsStackedCursor()

@final
class _ReadOnlyCountableUpdater[T](ValueFunctionUpdater[IReadOnlyCountableEnumerableList[T]]):
    def __init__(self, items: ICountableList[T], cookie: ICookieProvider[T, ICountableLinkedListNode[T]], updater: Method[IFunction[IReadOnlyCountableEnumerableList[T]]]) -> None:
        super().__init__(updater)

        self.__items: ICountableList[T] = items
        self.__cookie: ICookieProvider[T, ICountableLinkedListNode[T]] = cookie
    
    def _GetValue(self) -> IReadOnlyCountableEnumerableList[T]: return _ReadOnlyCountableEnumerableList[T](self.__items, self.__cookie)

@final
class _ReadOnlyCountableEnumerableListBase[T](_ListBase[T, ICountableLinkedListNode[T], ICountableList[T], IReadOnlyCountableEnumerableList[T]], ICountableEnumerableListCookie[T, ICountableLinkedListNode[T]]):
    def __init__(self, items: ICountableList[T], cookie: IValueCookie[T, ICountableLinkedListNode[T]], cookieProvider: ICookieProvider[T, ICountableLinkedListNode[T]]) -> None:
        def updateNodeEnumerable(func: IFunction[IResumableCountableEnumerable[ICountableLinkedListNode[T]]]) -> None: self.__nodeEnumerable = func
        
        super().__init__(items, cookie, cookieProvider)

        self.__nodeEnumerable: IFunction[IResumableCountableEnumerable[ICountableLinkedListNode[T]]] = _CountableEnumerableUpdater[T](items, updateNodeEnumerable) # type: ignore[no-redef]
    
    def _CreateReadOnly(self, items: ICountableList[T], cookie: ICookieProvider[T, ICountableLinkedListNode[T]], action: Method[IFunction[IReadOnlyCountableEnumerableList[T]]]) -> IFunction[IReadOnlyCountableEnumerableList[T]]:
        return _ReadOnlyCountableUpdater[T](items, cookie, action)
    
    def GetNodeEnumerable(self) -> IResumableCountableEnumerable[ICountableLinkedListNode[T]]: return self.__nodeEnumerable.GetValue()

@final
class _CountableListNode[T](DoublyLinkedNodeBase[T, "_CountableListNode[T]", ICountableList[T], CountableListProvider[T]], NodeBase[T, "_CountableListNode[T]"], ListNodeBase["_CountableListNode[T]"], ICountableLinkedListNode[T], IGenericConstraintImplementation[ICountableList[T]]):
    def __init__(self, value: T, l: CountableListProvider[T]|None, itemCookie: IListCookie[_CountableListNode[T]], cookie: INodeCookie[_CountableListNode[T]], previousNode: SelfType|None, nextNode: SelfType|None) -> None:
        super().__init__(value, l, itemCookie, cookie, previousNode, nextNode)
    
    def _GetListAsClass(self, l: CountableListProvider[T]) -> ICountableList[T]:
        return l.GetItems()
    
    def _GetNodeAsClass(self, node: _CountableListNode[T]) -> ICountableLinkedListNode[T]:
        return node
    
    def _AsNode(self) -> SelfType:
        return self
    
    def _AsLinkedNode(self, node: _CountableListNode[T]) -> DoublyLinkedNodeAbstract[T, _CountableListNode[T], ICountableList[T], CountableListProvider[T]]:
        return node
    
    def _CreateNode(self, value: T, previous: SelfType|None, next: SelfType|None) -> _CountableListNode[T]:
        return _CountableListNode[T](value, self._GetInnerList(), self._GetItemCookie(), self._GetCookie(), previous, next)
    
    def GetList(self) -> ICountableList[T]|None: return self._GetList()
    
    def GetPrevious(self) -> _CountableListNode[T]|None: return self.GetPreviousNode()
    def GetNext(self) -> _CountableListNode[T]|None: return self.GetNextNode()
    
    def _OnAdded(self, node: ICountableLinkedListNode[T]) -> None:
        l: CountableListProvider[T]|None = self._GetInnerList()

        if l is not None: l.OnAdded(node)
    def _OnRemoved(self, l: CountableListProvider[T]|None, value: T) -> None:
        if l is not None: l.OnRemoved(value)
    def _GetCountableCookie(self, l: CountableListProvider[T]) -> ICountableListCookie: return l.GetCountableCookie()
    
    def SetPrevious(self, value: T) -> _CountableListNode[T]:
        node: _CountableListNode[T] = self._SetPreviousNode(value)

        self._OnAdded(node)

        return node
    def SetNext(self, value: T) -> _CountableListNode[T]:
        node: _CountableListNode[T] = self._SetNextNode(value)

        self._OnAdded(node)

        return node
    
    def RemoveNode(self) -> T:
        l: CountableListProvider[T]|None = self._GetInnerList()

        value: T = super().RemoveNode()

        self._OnRemoved(l, value)

        return value

@final
class _CountableInnerListBase[T](ListAbstract[T, _CountableListNode[T], ICountableLinkedListNode[T]], IViewProvider, IGenericConstraintImplementation[ICountableLinkedListNode[T]]):
    def __init__(self, items: CountableList[T], l: CountableListProvider[T], registries: ICollectionRegistries) -> None:
        self.__items: CountableList[T] = items
        self.__cookie: CountableListProvider[T] = l
        self.__registries: ICollectionRegistries = registries
        self.__count: int = 0

        super().__init__()
    
    def _GetNodeAsClass(self, node: _CountableListNode[T]) -> ICountableLinkedListNode[T]:
        return node
    def _GetNodeAsInterface(self, node: _CountableListNode[T]) -> IDoublyLinkedNodeBase[T, _CountableListNode[T]]:
        return node
    
    def _CreateNode(self, value: T) -> _CountableListNode[T]:
        return _CountableListNode[T](value, self.__cookie, self, self._GetCookie(), None, None)
    
    def _AddNode(self, value: T) -> _CountableListNode[T]:
        node: _CountableListNode[T] = super()._AddNode(value)

        self.Increment()

        return node
    
    def AsSized(self) -> Sized: return self.__cookie.AsSized()
    
    def GetCount(self) -> int: return self.__count
    
    def Increment(self) -> None: self.__count += 1
    def Decrement(self, count: int = 1) -> None: self.__count -= count

    def Reset(self) -> None:
        self.__count = 0
    
    def _GetPreviousNode(self, node: _CountableListNode[T]) -> _CountableListNode[T]|None:
        return node.GetPreviousNode()
    def _GetNextNode(self, node: _CountableListNode[T]) -> _CountableListNode[T]|None:
        return node.GetNextNode()
    
    def _UnregisterNode(self, node: _CountableListNode[T]) -> None:
        return node._Unregister() # pyright: ignore[reportPrivateUsage]
    
    def _InvalidateViews(self) -> None: self.__registries.InvalidateObjects()
    
    def AsReadOnly(self) -> IReadOnlyList[T]:
        return self.__items.AsReadOnly()

class CountableListBase[TItem, TNode: _INode](_Enumerable[TItem, TNode, ICountableLinkedListNode[TItem], IReadOnlyCountableEnumerableList[TItem], _CountableInnerListBase[TItem], ICountableEnumerableListCookieAbstract[TItem, ICountableLinkedListNode[TItem], IReadOnlyCountableEnumerableList[TItem]]], ICountableList[TItem], IGenericConstraintImplementation[ICountableLinkedListNode[TItem]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _CreateEnumerationCookie(self, cookie: IValueCookie[TItem, ICountableLinkedListNode[TItem]], cookieProvider: ICookieProvider[TItem, ICountableLinkedListNode[TItem]]) -> ICountableEnumerableListCookieAbstract[TItem, ICountableLinkedListNode[TItem], IReadOnlyCountableEnumerableList[TItem]]:
        return _ReadOnlyCountableEnumerableListBase[TItem](self, cookie, cookieProvider)
    
    @final
    def _GetCookieAsEnumerationCookie(self, items: ICountableEnumerableListCookieAbstract[TItem, ICountableLinkedListNode[TItem], IReadOnlyCountableEnumerableList[TItem]]) -> IEnumerableListCookieAbstract[TItem, ICountableLinkedListNode[TItem], IReadOnlyCountableEnumerableList[TItem]]:
        return items
    
    @final
    def _GetNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[ICountableLinkedListNode[TItem]]) -> IInvalidatableEnumerator[ICountableLinkedListNode[TItem]]:
        return CountableLinkedListNodeEnumerator[TItem](cookie)
    @final
    def _GetResumableNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[ICountableLinkedListNode[TItem]]) -> IInvalidatableResumableEnumerator[ICountableLinkedListNode[TItem]]:
        return ResumableCountableLinkedListNodeEnumerator[TItem](cookie)
    
    @final
    def AsNodeEnumerable(self) -> IResumableCountableEnumerable[ICountableLinkedListNode[TItem]]: return self._GetEnumerationCookie().GetNodeEnumerable()
    
    @final
    def AsReadOnly(self) -> IReadOnlyCountableEnumerableList[TItem]: return self._AsReadOnly()

@final
class _ReversedCountableList[T](CountableEnumerable[T], _EnumerableListAbstract[T, ICountableLinkedListNode[T]], ICountableList[T], IGenericConstraintImplementation[ICountableLinkedListNode[T]]):
    def __init__(self, items: ICountableList[T], cookie: ICookieProvider[T, ICountableLinkedListNode[T]]) -> None:
        super().__init__()

        self.__items: ICountableList[T] = _ReversedCountableListBase[T](items, cookie)
        self.__countable: ICountable = items
    
    def _GetNextNode(self, node: ICountableLinkedListNode[T]) -> ICountableLinkedListNode[T]|None: return node.GetPrevious()
    
    def IsEmpty(self) -> bool: return self.__items.IsEmpty()
    
    def GetCount(self) -> int: return self.__countable.GetCount()
    
    def GetFirst(self) -> ICountableLinkedListNode[T]|None: return self.__items.GetFirst()
    def GetLast(self) -> ICountableLinkedListNode[T]|None: return self.__items.GetLast()
    
    def AddFirst(self, value: T) -> ICountableLinkedListNode[T]: return self.__items.AddFirst(value)
    def AddLast(self, value: T) -> ICountableLinkedListNode[T]: return self.__items.AddLast(value)
    
    def TryRemoveFirst(self) -> INullable[T]: return self.__items.TryRemoveFirst()
    def TryRemoveLast(self) -> INullable[T]: return self.__items.TryRemoveLast()
    
    def Clear(self) -> None: return self.__items.Clear()
    
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return self.__items.TryGetEnumerator()
    
    def TryGetNodeEnumerator(self) -> IEnumerator[ICountableLinkedListNode[T]]|None: return self.__items.TryGetNodeEnumerator()
    def TryGetResumableNodeEnumerator(self) -> IResumableEnumerator[ICountableLinkedListNode[T]]|None: return self.__items.TryGetResumableNodeEnumerator()
    
    def AsReversed(self) -> ICountableList[T]: return self.__items.AsReversed()
    
    def AsNodeEnumerable(self) -> IResumableCountableEnumerable[ICountableLinkedListNode[T]]: return self.__items.AsNodeEnumerable()
    
    def AsReadOnly(self) -> IReadOnlyCountableEnumerableList[T]: return self.__items.AsReadOnly()

    def AsNodeGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[ICountableLinkedListNode[T]]: return self.__items.AsNodeGenerator(order)
    def AsGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[T]: return self.__items.AsGenerator(order)

    def AsQueuedCursor(self) -> ICountableEnumerableQueue[T]: return self.__items.AsQueuedCursor()
    def AsStackedCursor(self) -> ICountableEnumerableStack[T]: return self.__items.AsStackedCursor()
@final
class _ReversedCountableUpdater[T](ValueFunctionUpdater[ICountableList[T]]):
    def __init__(self, items: ICountableList[T], cookie: ICookieProvider[T, ICountableLinkedListNode[T]], updater: Method[IFunction[ICountableList[T]]]) -> None:
        super().__init__(updater)

        self.__items: ICountableList[T] = items
        self.__cookie: ICookieProvider[T, ICountableLinkedListNode[T]] = cookie
    
    def _GetValue(self) -> ICountableList[T]: return _ReversedCountableList[T](self.__items, self.__cookie)

@final
class _CountableInnerList[T](CountableListBase[T, _CountableListNode[T]]):
    def __init__(self, items: CountableList[T], l: CountableListProvider[T]) -> None:
        def update(func: IFunction[ICountableList[T]]) -> None: self.__reversed = func

        self.__items: CountableList[T] = items
        self.__cookie: CountableListProvider[T] = l
        self.__cookieProvider: ICookieProvider[T, ICountableLinkedListNode[T]] = _CountableCookieProvider[T](self)
        self.__countableListCookie: ICountableListCookie = _CountableListCookie[T](self)
        
        super().__init__()

        self.__reversed: IFunction[ICountableList[T]] = _ReversedCountableUpdater[T](self, self._GetNodeCookie(), update) # type: ignore[no-redef]
        self.__cursorProvider: _CountableCursorProvider[T] = _CountableCursorProvider[T](self)
    
    def _CreateList(self) -> _CountableInnerListBase[T]:
        return _CountableInnerListBase[T](self.__items, self.__cookie, self._GetCollectionRegistries())
    
    def _GetItemsAsClass(self, items: _CountableInnerListBase[T]) -> ListAbstract[T, _CountableListNode[T], ICountableLinkedListNode[T]]:
        return items
    
    def _GetNodeAsInterface(self, node: ICountableLinkedListNode[T]) -> ILinkedNode[T]:
        return node
    
    def _GetNextNode(self, node: ICountableLinkedListNode[T]) -> ICountableLinkedListNode[T]|None: return node.GetNext()

    def _GetEnumeratorAsInterface(self, enumerator: IInvalidatableEnumerator[ICountableLinkedListNode[T]]) -> IInvalidatableEnumerator[ILinkedNode[T]]: return enumerator
    def _GetEnumerationCookieAsInterface(self, cookie: ITwoWayLinkedListCookie[ICountableLinkedListNode[T]]) -> ITwoWayLinkedListCookie[ILinkedNode[T]]: return cookie

    def _GetNodeCookie(self) -> ICookieProvider[T, ICountableLinkedListNode[T]]: return self.__cookieProvider

    def GetCountableListCookie(self) -> ICountableListCookie: return self.__countableListCookie
    
    def GetCount(self) -> int: return self._GetItems().GetCount()
    
    def Increment(self) -> None: self._GetItems().Increment()
    def Decrement(self, count: int = 1) -> None: self._GetItems().Decrement(count)

    def Clear(self) -> None:
        super().Clear()

        self._GetItems().Reset()
    
    @final
    def AsNodeGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[ICountableLinkedListNode[T]]:
        match order:
            case EnumerationOrder.FIFO: return self._GetInnerCookie().GetNodeGenerator()
            case EnumerationOrder.LIFO: return self.AsReversed().AsNodeGenerator()
        
            case _: ThrowInvalidEnumerationOrderError(order)
    @final
    def AsGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[T]:
        match order:
            case EnumerationOrder.FIFO: return self._GetInnerCookie().GetGenerator()
            case EnumerationOrder.LIFO: return self.AsReversed().AsGenerator()
        
            case _: ThrowInvalidEnumerationOrderError(order)
    
    def AsReversed(self) -> ICountableList[T]: return self.__reversed.GetValue()
    def AsSized(self) -> Sized: return self._GetItems().AsSized()

    def AsQueuedCursor(self) -> ICountableEnumerableQueue[T]: return self.__cursorProvider.AsQueuedCursor()
    def AsStackedCursor(self) -> ICountableEnumerableStack[T]: return self.__cursorProvider.AsStackedCursor()

class CountableList[T](CountableEnumerable[T], ICountableList[T], IGenericConstraintImplementation[ICountableLinkedListNode[T]]):
    @final
    class _CountableListProvider[_T](CountableListProvider[_T]):
        def __init__(self, l: CountableList[_T]) -> None:
            super().__init__()

            self.__items: CountableList[_T] = l
        
        def GetInnerItems(self) -> _CountableInnerList[_T]: return self.__items._GetItems()
        
        def GetItems(self) -> ICountableList[_T]: return self.__items
        
        def Clear(self) -> None: return self.GetItems().Clear()
        
        def AsSized(self) -> Sized: return self.GetItems().AsSized()
        
        def OnAdded(self, node: ICountableLinkedListNode[_T]) -> None: self.__items._OnAdded(node)
        def OnRemoved(self, value: _T) -> None: self.__items._OnRemoved(value)
        
        def GetCountableCookie(self) -> ICountableListCookie: return self.__items._GetCountableCookie()
    
    def __init__(self, items: Iterable[T]|None = None) -> None:
        super().__init__()

        # Build the backing list empty first so __items is in place before any
        # population: the welded add path consults the owner list (GetLast -> _GetItems), so
        # populating during construction would read __items before it is assigned.
        self.__items: _CountableInnerList[T] = _CountableInnerList[T](self, CountableList[T]._CountableListProvider(self))

        self.AddLastItems(items)
    
    @final
    def _OnAdded(self, node: ICountableLinkedListNode[T]) -> None:
        self._GetItems().Increment()
    
    @final
    def _OnRemoved(self, value: T) -> None:
        items: _CountableInnerList[T] = self._GetItems()

        if items.GetCount() > 0: self._GetItems().Decrement() # Needed to avoid double decrementation when removing the last node.
    @final
    def _GetCountableCookie(self) -> ICountableListCookie:
        return self._GetItems().GetCountableListCookie()
    
    @final
    def _GetItems(self) -> _CountableInnerList[T]:
        return self.__items
    
    @final
    def AsReadOnly(self) -> IReadOnlyCountableEnumerableList[T]: return self._GetItems().AsReadOnly()
    
    @final
    def IsEmpty(self) -> bool: return self._GetItems().IsEmpty()
    
    @final
    def GetCount(self) -> int: return self._GetItems().GetCount()
    
    @final
    def GetFirst(self) -> ICountableLinkedListNode[T]|None: return self._GetItems().GetFirst()
    @final
    def GetLast(self) -> ICountableLinkedListNode[T]|None: return self._GetItems().GetLast()
    
    @final
    def AddFirst(self, value: T) -> ICountableLinkedListNode[T]: return self._GetItems().AddFirst(value)
    @final
    def AddLast(self, value: T) -> ICountableLinkedListNode[T]: return self._GetItems().AddLast(value)
    
    @final
    def TryRemoveFirst(self) -> INullable[T]: return self._GetItems().TryRemoveFirst()
    @final
    def TryRemoveLast(self) -> INullable[T]: return self._GetItems().TryRemoveLast()
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return self._GetItems().TryGetEnumerator()
    
    @final
    def TryGetNodeEnumerator(self) -> IEnumerator[ICountableLinkedListNode[T]]|None: return self._GetItems().TryGetNodeEnumerator()
    @final
    def TryGetResumableNodeEnumerator(self) -> IResumableEnumerator[ICountableLinkedListNode[T]]|None: return self._GetItems().TryGetResumableNodeEnumerator()
    
    @final
    def Clear(self) -> None: self._GetItems().Clear()
    
    @final
    def AsNodeEnumerable(self) -> IResumableCountableEnumerable[ICountableLinkedListNode[T]]: return self._GetItems().AsNodeEnumerable()
    
    @final
    def AsNodeGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[ICountableLinkedListNode[T]]: return self._GetItems().AsNodeGenerator(order)
    @final
    def AsGenerator(self, order: EnumerationOrder = EnumerationOrder.FIFO) -> IIterator[T]: return self._GetItems().AsGenerator(order)
    
    @final
    def AsReversed(self) -> ICountableList[T]: return self._GetItems().AsReversed()

    @final
    def AsQueuedCursor(self) -> ICountableEnumerableQueue[T]: return self._GetItems().AsQueuedCursor()
    @final
    def AsStackedCursor(self) -> ICountableEnumerableStack[T]: return self._GetItems().AsStackedCursor()

class IDoublyLinkedNodeEnumerator[T](ITwoWayNodeEnumerator[IDoublyLinkedNode[T]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _GetPrevious(self, node: IDoublyLinkedNode[T]) -> IDoublyLinkedNode[T]|None: return node.GetPrevious()
    @final
    def _GetNext(self, node: IDoublyLinkedNode[T]) -> IDoublyLinkedNode[T]|None: return node.GetNext()
class ICountableLinkedListNodeEnumerator[T](ITwoWayNodeEnumerator[ICountableLinkedListNode[T]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _GetPrevious(self, node: ICountableLinkedListNode[T]) -> ICountableLinkedListNode[T]|None: return node.GetPrevious()
    @final
    def _GetNext(self, node: ICountableLinkedListNode[T]) -> ICountableLinkedListNode[T]|None: return node.GetNext()

class DoublyLinkedNodeEnumerator[T](TwoWayNodeEnumeratorBase[IDoublyLinkedNode[T]], IDoublyLinkedNodeEnumerator[T]):
    def __init__(self, cookie: ITwoWayLinkedListCookie[IDoublyLinkedNode[T]], order: EnumerationOrder = EnumerationOrder.FIFO) -> None: super().__init__(cookie, order)
class CountableLinkedListNodeEnumerator[T](TwoWayNodeEnumeratorBase[ICountableLinkedListNode[T]], ICountableLinkedListNodeEnumerator[T], IGenericConstraintImplementation[ICountableLinkedListNode[T]]):
    def __init__(self, cookie: ITwoWayLinkedListCookie[ICountableLinkedListNode[T]], order: EnumerationOrder = EnumerationOrder.FIFO) -> None: super().__init__(cookie, order)

class ResumableDoublyLinkedNodeEnumerator[T](TwoWayResumableNodeEnumerator[IDoublyLinkedNode[T]], IDoublyLinkedNodeEnumerator[T]):
    def __init__(self, cookie: ITwoWayLinkedListCookie[IDoublyLinkedNode[T]], order: EnumerationOrder = EnumerationOrder.FIFO) -> None: super().__init__(cookie, order)
class ResumableCountableLinkedListNodeEnumerator[T](TwoWayResumableNodeEnumerator[ICountableLinkedListNode[T]], ICountableLinkedListNodeEnumerator[T], IGenericConstraintImplementation[ICountableLinkedListNode[T]]):
    def __init__(self, cookie: ITwoWayLinkedListCookie[ICountableLinkedListNode[T]], order: EnumerationOrder = EnumerationOrder.FIFO) -> None: super().__init__(cookie, order)

def CreateList[T](items: Iterable[T]|None = None) -> List[T]:
    return List[T](items)
def MakeList[T](*values: T) -> List[T]:
    return CreateList(values)

def CreateCountableList[T](items: Iterable[T]|None = None) -> CountableList[T]:
    return CountableList[T](items)
def MakeCountableList[T](*values: T) -> CountableList[T]:
    return CreateCountableList(values)