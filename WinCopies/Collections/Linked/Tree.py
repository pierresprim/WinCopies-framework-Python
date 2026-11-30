from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable
from typing import final, Self

from WinCopies.Collections import EnumerationOrder
from WinCopies.Collections.Enumeration.Abstraction import ConverterEnumeratorBase
from WinCopies.Collections.Enumeration.Core import IEnumerable, IEnumerator, IInvalidatableEnumerator, EnumeratorProvider
from WinCopies.Collections.Enumeration.Recursive import IRecursivelyEnumerable, IRecursiveEnumerationHandler, IRecursiveStackedEnumerationHandler, RecursiveEnumerationHandlerConverter, RecursiveStackedEnumerationHandlerConverter
from WinCopies.Collections.Enumeration.Recursive.Enumerable import RecursivelyEnumerable
from WinCopies.Collections.Enumeration.Resumable import IInvalidatableResumableEnumerator
from WinCopies.Collections.Enumeration.Resumable.Linked import TwoWayResumableNodeEnumerator
from WinCopies.Collections.Linked.Doubly import IReadOnlyList
from WinCopies.Collections.Linked.Doubly.Core import ListBase, ListNodeBase
from WinCopies.Collections.Linked.Doubly.Node import IListCookie, INodeCookie, INode, NodeBase, DoublyLinkedNodeBase
from WinCopies.Collections.Linked.Doubly.Welded import ICookieProvider, IEnumerableListBase, EnumerableListBase, EnumerableNodeCookie, CookieProvider
from WinCopies.Collections.Linked.Enumeration import ITwoWayNodeEnumerator, NodeEnumeratorBase
from WinCopies.Collections.Linked.Node import ILinkedNode, INode as _INode, ITwoWayLinkedNode, ITwoWayLinkedListCookie, ITwoWayEnumerableLinkedListCookie
from WinCopies.Collections.Registry.Collection import ICollectionRegistries, IViewProvider
from WinCopies.Typing.Delegate import IFunction, Method, ValueFunctionUpdater
from WinCopies.Typing.Generic import IGenericConstraintImplementation

class ITreeNode[T](INode[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetItems(self) -> ITree[T]:
        ...

class ITree[T](IEnumerableListBase[T, ITreeNode[T]], IRecursivelyEnumerable[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsNodeRecursivelyEnumerable(self) -> IRecursivelyEnumerable[ITreeNode[T]]:
        ...

@final
class _RecursivelyEnumerable[T](RecursivelyEnumerable[ITreeNode[T]]):
    def __init__(self, tree: ITree[T]) -> None:
        super().__init__()

        self.__tree: ITree[T] = tree
    
    def _AsRecursivelyEnumerable(self, container: ITreeNode[T]) -> IEnumerable[ITreeNode[T]]:
        return container.GetItems().AsNodeEnumerable()
    
    def IsResumable(self) -> bool|None: return True
    
    def TryGetEnumerator(self) -> IEnumerator[ITreeNode[T]]|None: return self.__tree.TryGetNodeEnumerator()

@final
class _RecursiveUpdater[T](ValueFunctionUpdater[IEnumerable[T]]):
    def __init__(self, tree: ITree[T], updater: Method[IFunction[IEnumerable[T]]]) -> None:
        super().__init__(updater)

        self.__tree: ITree[T] = tree
    
    def _GetValue(self) -> IEnumerable[T]: return EnumeratorProvider[T](lambda: self.__tree.TryGetRecursiveEnumerator())
@final
class _NodeRecursiveUpdater[T](ValueFunctionUpdater[IRecursivelyEnumerable[ITreeNode[T]]]):
    def __init__(self, tree: ITree[T], updater: Method[IFunction[IRecursivelyEnumerable[ITreeNode[T]]]]) -> None:
        super().__init__(updater)

        self.__tree: ITree[T] = tree
    
    def _GetValue(self) -> IRecursivelyEnumerable[ITreeNode[T]]: return _RecursivelyEnumerable[T](self.__tree)

class TreeValueEnumeratorBase[TItem, TNode](ConverterEnumeratorBase[TNode, TItem]):
    def __init__(self, enumerator: IEnumerator[TNode]) -> None: super().__init__(enumerator)
    
    @abstractmethod
    def _AsNode(self, node: TNode) -> ITreeNode[TItem]:
        ...

    @final
    def _Convert(self, value: TNode) -> TItem:
        return self._AsNode(value).GetValue()
class TreeValueEnumerator[T](TreeValueEnumeratorBase[T, ITreeNode[T]]):
    def __init__(self, enumerator: IEnumerator[ITreeNode[T]]) -> None: super().__init__(enumerator)
    
    @final
    def _AsNode(self, node: ITreeNode[T]) -> ITreeNode[T]:
        return node

@final
class _EnumerableNodeCookie[T](EnumerableNodeCookie[T, ITreeNode[T]]):
    def __init__(self, items: ITwoWayLinkedListCookie[ITreeNode[T]]) -> None: super().__init__(items)

    def _AsNode(self, node: ITreeNode[T]) -> ITwoWayLinkedNode[T]: return node
@final
class _CookieProvider[T](CookieProvider[T, ITreeNode[T]]):
    def __init__(self, items: ITwoWayLinkedListCookie[ITreeNode[T]]) -> None:
        super().__init__(items)

        self.__enumerableNodeCookie: ITwoWayEnumerableLinkedListCookie[T] = _EnumerableNodeCookie[T](items)
    
    def GetEnumerableLinkedListCookie(self) -> ITwoWayEnumerableLinkedListCookie[T]: return self.__enumerableNodeCookie

class TreeBase[TItem, TNode: _INode](EnumerableListBase[TItem, TNode, ITreeNode[TItem], "_Tree[TItem]"], ITree[TItem], IGenericConstraintImplementation[ITreeNode[TItem]]):
    def __init__(self, items: Iterable[TItem]|None = None) -> None:
        def updateRecursive(func: IFunction[IEnumerable[TItem]]) -> None: self.__recursive = func
        def updateNodeRecursive(func: IFunction[IRecursivelyEnumerable[ITreeNode[TItem]]]) -> None: self.__nodeRecursive = func
        
        self.__cookie: ICookieProvider[TItem, ITreeNode[TItem]] = _CookieProvider[TItem](self)

        super().__init__(items)

        self.__recursive: IFunction[IEnumerable[TItem]] = _RecursiveUpdater[TItem](self, updateRecursive) # type: ignore[no-redef]
        self.__nodeRecursive: IFunction[IRecursivelyEnumerable[ITreeNode[TItem]]] = _NodeRecursiveUpdater[TItem](self, updateNodeRecursive) # type: ignore[no-redef]
    
    @final
    def __TryGetRecursiveEnumerator(self, enumerator: IEnumerator[ITreeNode[TItem]]|None) -> IEnumerator[TItem]|None:
        return None if enumerator is None else TreeValueEnumerator[TItem](enumerator)
    
    def _GetNextNode(self, node: ITreeNode[TItem]) -> ITreeNode[TItem]|None: return node.GetNext()
    
    @final
    def _GetNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[ITreeNode[TItem]]) -> IInvalidatableEnumerator[ITreeNode[TItem]]:
        return TreeNodeEnumerator[TItem](cookie)

    @final
    def _GetEnumerationCookieAsInterface(self, cookie: ITwoWayLinkedListCookie[ITreeNode[TItem]]) -> ITwoWayLinkedListCookie[ILinkedNode[TItem]]: return cookie
    @final
    def _GetEnumeratorAsInterface(self, enumerator: IInvalidatableEnumerator[ITreeNode[TItem]]) -> IInvalidatableEnumerator[ILinkedNode[TItem]]: return enumerator

    @final
    def _GetNodeCookie(self) -> ICookieProvider[TItem, ITreeNode[TItem]]: return self.__cookie
    
    @final
    def AsRecursivelyEnumerable(self) -> IEnumerable[TItem]: return self.__recursive.GetValue()
    @final
    def AsNodeRecursivelyEnumerable(self) -> IRecursivelyEnumerable[ITreeNode[TItem]]: return self.__nodeRecursive.GetValue()
    
    @final
    def TryGetRecursiveEnumerator(self, enumerationOrder: EnumerationOrder = EnumerationOrder.FIFO, handler: IRecursiveEnumerationHandler[TItem]|None = None) -> IEnumerator[TItem]|None: return self.__TryGetRecursiveEnumerator(self.AsNodeRecursivelyEnumerable().TryGetRecursiveEnumerator(enumerationOrder, None if handler is None else RecursiveEnumerationHandlerConverter[ITreeNode[TItem], TItem](handler, lambda item: item.GetValue())))
    @final
    def TryGetRecursiveStackedEnumerator(self, enumerationOrder: EnumerationOrder = EnumerationOrder.FIFO, handler: IRecursiveStackedEnumerationHandler[TItem]|None = None) -> IEnumerator[TItem]|None: return self.__TryGetRecursiveEnumerator(self.AsNodeRecursivelyEnumerable().TryGetRecursiveStackedEnumerator(enumerationOrder, None if handler is None else RecursiveStackedEnumerationHandlerConverter[ITreeNode[TItem], TItem](handler, lambda node: node.GetValue())))
    
    @final
    def _GetResumableNodeEnumerator(self, cookie: ITwoWayLinkedListCookie[ITreeNode[TItem]]) -> IInvalidatableResumableEnumerator[ITreeNode[TItem]]:
        return ResumableTreeNodeEnumerator[TItem](cookie)

@final
class _TreeNode[T](DoublyLinkedNodeBase[T, "_TreeNode[T]", TreeBase[T, "_TreeNode[T]"], TreeBase[T, "_TreeNode[T]"]], NodeBase[T, "_TreeNode[T]"], ITreeNode[T], ListNodeBase["_TreeNode[T]"], IGenericConstraintImplementation[IEnumerableListBase[T, ITreeNode[T]]]):
    def __init__(self, value: T, l: TreeBase[T, _TreeNode[T]]|None, itemCookie: IListCookie[_TreeNode[T]], cookie: INodeCookie[_TreeNode[T]], previousNode: _TreeNode[T]|None, nextNode: _TreeNode[T]|None) -> None:
        super().__init__(value, l, itemCookie, cookie, previousNode, nextNode)

        self.__items: ITree[T] = Tree[T]()
    
    def _AsLinkedNode(self, node: _TreeNode[T]) -> _TreeNode[T]:
        return node
    
    def _GetNodeAsClass(self, node: _TreeNode[T]) -> ITreeNode[T]:
        return node
    
    @final
    def _GetListAsClass(self, l: TreeBase[T, _TreeNode[T]]) -> TreeBase[T, _TreeNode[T]]:
        return l
    
    @final
    def _AsNode(self) -> _TreeNode[T]:
        return self
    
    @final
    def _CreateNode(self, value: T, previous: Self|None, next: Self|None) -> _TreeNode[T]:
        return _TreeNode[T](value, self._GetList(), self._GetItemCookie(), self._GetCookie(), previous, next)
    
    @final
    def GetItems(self) -> ITree[T]: return self.__items
    
    @final
    def GetList(self) -> ITree[T]|None: return self._GetList()

@final
class _Tree[T](ListBase[T, _TreeNode[T], ITreeNode[T]], IViewProvider, IGenericConstraintImplementation[ITreeNode[T]]):
    def __init__(self, items: TreeBase[T, _TreeNode[T]], registries: ICollectionRegistries, values: Iterable[T]|None = None) -> None:
        self.__items: TreeBase[T, _TreeNode[T]] = items
        self.__registries: ICollectionRegistries = registries

        super().__init__(values)
    
    def _CreateNode(self, value: T) -> _TreeNode[T]:
        return _TreeNode[T](value, self.__items, self, self._GetCookie(), None, None)
    
    def _GetNodeAsClass(self, node: _TreeNode[T]) -> ITreeNode[T]:
        return node
    def _GetNodeAsInterface(self, node: _TreeNode[T]) -> _TreeNode[T]:
        return node
    
    def _GetPreviousNode(self, node: _TreeNode[T]) -> _TreeNode[T]|None:
        return node.GetPreviousNode()
    def _GetNextNode(self, node: _TreeNode[T]) -> _TreeNode[T]|None:
        return node.GetNextNode()
    
    def _UnregisterNode(self, node: _TreeNode[T]) -> None:
        return node._Unregister() # pyright: ignore[reportPrivateUsage]
    
    def _InvalidateViews(self) -> None: self.__registries.InvalidateObjects()
    
    def AsReadOnly(self) -> IReadOnlyList[T]:
        return self.__items.AsReadOnly()
class Tree[T](TreeBase[T, _TreeNode[T]]):
    def __init__(self, items: Iterable[T]|None = None) -> None: super().__init__(items)
    
    @final
    def _CreateList(self) -> _Tree[T]:
        return _Tree[T](self, self._GetCollectionRegistries())

    @final
    def _GetItemsAsClass(self, items: _Tree[T]) -> ListBase[T, _TreeNode[T], ITreeNode[T]]:
        return items

    @final
    def _GetNodeAsInterface(self, node: ITreeNode[T]) -> ITreeNode[T]:
        return node

class TreeNodeEnumerator[T](NodeEnumeratorBase[ITreeNode[T]]):
    def __init__(self, cookie: ITwoWayLinkedListCookie[ITreeNode[T]]) -> None: super().__init__(cookie)

    def _GetNextNode(self, node: ITreeNode[T]) -> ITreeNode[T]|None:
        return node.GetNext()
class ResumableTreeNodeEnumerator[T](TwoWayResumableNodeEnumerator[ITreeNode[T]], ITwoWayNodeEnumerator[ITreeNode[T]]):
    def __init__(self, node: ITwoWayLinkedListCookie[ITreeNode[T]], order: EnumerationOrder = EnumerationOrder.FIFO) -> None: super().__init__(node, order)
    
    @final
    def _GetPrevious(self, node: ITreeNode[T]) -> ITreeNode[T]|None: return node.GetPrevious()
    @final
    def _GetNext(self, node: ITreeNode[T]) -> ITreeNode[T]|None: return node.GetNext()