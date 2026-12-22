from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Iterator, Sequence as _Sequence, MutableSequence as _MutableSequence
from heapq import merge
from typing import cast, overload, final, SupportsIndex, Type

from WinCopies import IInterface, IStringable, Abstract
from WinCopies.Collections import ReadOnlyArray
from WinCopies.Collections.Core import Mutability
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions import IDefaultMutableSequence, ICollection, Sequence, MutableSequence
from WinCopies.Collections.Extensions.Collection import (IManagedCollection, ICollectionRegistries,
                                                         IImmutableProjectionProvider, IImmutableSortedProjectionsProvider, IImmutableProjection, IImmutableSortedProjections,
                                                         TupleAbstractBase as _TupleAbstractBase, TupleAbstract as _TupleAbstract, TupleBase as _TupleBase,
                                                         Tuple as _Tuple, EquatableTuple as _EquatableTuple, HashableTuple as _HashableTuple,
                                                         ArrayAbstractBase as _ArrayAbstractBase, ArrayAbstract as _ArrayAbstract, ArrayBase as _ArrayBase, ArrayAbstractAbstract as _ArrayAbstractAbstract,
                                                         Array as _Array, ArrayCollection as _ArrayCollectionBase,
                                                         List as _List, SortedList as _SortedList,
                                                         TryRegisterMonitor)
from WinCopies.Collections.Extensions.Core import (ICollectionSource as _ICollectionSource,
                                                   ITuple, IEquatableTuple, IHashableTuple,
                                                   IArray,
                                                   IList, ISortedList, ISizedList,
                                                   ImmutableTuple, ImmutableEquatableTuple, ImmutableSortedTuple,
                                                   AreTuplesEqual,
                                                   CreateImmutableTuple, CreateImmutableEquatableTuple)
from WinCopies.Collections.Extensions.Util import CountIterable, GetTupleString
from WinCopies.Collections.Loop import AreEquals
from WinCopies.Collections.Registry import IObjectMonitor
from WinCopies.Collections.Registry.Collection import IViewProvider
from WinCopies.Collections.Registry.Collection.Indexable import IResumableEnumeratorMonitor
from WinCopies.Collections.Iteration import Select
from WinCopies.Collections.Iteration.Enumeration import Contains
from WinCopies.Collections.Range import GetItems, SetItems, RemoveItems
from WinCopies.Collections.Loop import IterateFromAllItems
from WinCopies.Collections.Util import (ThrowCapacityError, FindIndex, FindLastIndex, Move, GetSequenceIndex,
                                        CreateTuple as CreateImmutableSequence, CreateList as CreateMutableSequence,
                                        TryBisect, TryBisectWithKey, TryInsert,
                                        ExtendAt)
from WinCopies.Delegates import GetEqualityComparison
from WinCopies.Typing.Comparison import EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Action, Function, Method, Converter, EqualityComparison, IndexedValueAction, IFunction, IStruct, Struct, Handle
from WinCopies.Typing.Generic import IGenericConstraint, GenericConstraint, GenericSpecializedConstraint, IGenericConstraintImplementation, IGenericSpecializedConstraintImplementation
from WinCopies.Typing.Pairing import DualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison
from WinCopies.Typing.Reflection import AreSameClass, IsFromClass

class ICollectionSource(_ICollectionSource):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetMutability(self) -> Mutability|None:
        """
        Gets the mutability of what this source holds, as the source mutability of the collection that reads it.

        Returns:
            - None: what this source holds cannot change, or changes only through the collection that reads it, whose own mutability then applies.
            - Otherwise, the mutability of what this source holds."""
        ...
    @abstractmethod
    def TryRegisterMonitor(self, collectionRegistries: ICollectionRegistries|None) -> bool|None:
        """
        Registers the given registries in the collection monitors of the collection of the framework that this source holds, weakly, so that the writes of that collection reach them, and that they leave it once nothing else holds them.

        Args:
            collectionRegistries: The registries to register, or None.

        Returns:
            - None: this source holds no collection of the framework, or collectionRegistries is None.
            - False: the collection of the framework that this source holds has no collection monitors.
            - True: collectionRegistries is registered."""
        ...

class IStandaloneCollectionSource(ICollectionSource):
    def __init__(self) -> None: super().__init__()

    @final
    def TryRegisterMonitor(self, collectionRegistries: ICollectionRegistries|None) -> None: return None

class ITrackedCollectionSource(IStandaloneCollectionSource):
    def __init__(self) -> None: super().__init__()

    @final
    def IsTracked(self) -> bool: return True

    @final
    def GetMutability(self) -> None: return None
class IUntrackedCollectionSource(IStandaloneCollectionSource):
    def __init__(self) -> None: super().__init__()

    @final
    def IsTracked(self) -> bool: return False

    @final
    def GetMutability(self) -> Mutability: return Mutability.Mutable

class IForwardingCollectionSource[T](ICollectionSource):
    """A source that holds a collection of the framework, and answers as that collection does. IsTracked returns what it returns, GetMutability returns its source mutability, and TryRegisterMonitor registers in its collection monitors."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetCollection(self) -> ITuple[T]:
        """Gets the collection of the framework that this source holds."""
        ...

    @final
    def IsTracked(self) -> bool: return self.GetCollection().IsTracked()

    @final
    def GetMutability(self) -> Mutability: return self.GetCollection().GetSourceMutability()

    @final
    def TryRegisterMonitor(self, collectionRegistries: ICollectionRegistries|None) -> bool|None: return TryRegisterMonitor(self.GetCollection(), collectionRegistries)

class IterableCollectionSourceBase[TItem, TSequence](Iterable[TItem], ICollectionSource, IGenericConstraint[TSequence, _Sequence[TItem]]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetItems(self) -> TSequence:
        """Gets the sequence that this source reads."""
        ...
    @final
    def _GetItems(self) -> _Sequence[TItem]: return self._AsContainer(self.GetItems())

    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]:
        return CreateImmutableTuple(self._GetItems())

    @final
    def __iter__(self) -> Iterator[TItem]: return iter(self._GetItems())

class IterableCollectionSource[T](IterableCollectionSourceBase[T, _Sequence[T]], IGenericConstraintImplementation[_Sequence[T]]):
    def __init__(self) -> None: super().__init__()
class MutableIterableCollectionSource[T](IterableCollectionSourceBase[T, _MutableSequence[T]], IGenericConstraintImplementation[_MutableSequence[T]]):
    def __init__(self) -> None: super().__init__()

class CollectionSourceAbstract[TItem, TSequence](Abstract, IterableCollectionSourceBase[TItem, TSequence]):
    def __init__(self) -> None: super().__init__()
class CollectionSourceBase[TItem, TSequence](CollectionSourceAbstract[TItem, TSequence]):
    def __init__(self, collection: TSequence) -> None:
        super().__init__()

        self.__collection: TSequence = collection

    @final
    def GetItems(self) -> TSequence: return self.__collection

class CollectionSource[T](CollectionSourceBase[T, _Sequence[T]], IterableCollectionSource[T]):
    def __init__(self, collection: _Sequence[T]) -> None: super().__init__(collection)
class MutableCollectionSource[T](CollectionSourceBase[T, _MutableSequence[T]], MutableIterableCollectionSource[T]):
    def __init__(self, collection: _MutableSequence[T]) -> None: super().__init__(collection)

class SequenceSource[T](CollectionSource[T], IUntrackedCollectionSource):
    def __init__(self, collection: _Sequence[T]) -> None: super().__init__(collection)
class TupleSource[T](CollectionSource[T], ITrackedCollectionSource):
    def __init__(self, items: Iterable[T]) -> None: super().__init__(CreateImmutableSequence(items))

class MutableSequenceSource[T](MutableCollectionSource[T], IUntrackedCollectionSource):
    def __init__(self, collection: _MutableSequence[T]) -> None: super().__init__(collection)
class _TrackedMutableSequenceSource[T](MutableCollectionSource[T], ITrackedCollectionSource):
    def __init__(self, items: Iterable[T]|None) -> None: super().__init__(CreateMutableSequence(items))

class _IForwardingSource[TItem, TSequence](IForwardingCollectionSource[TItem], IGenericConstraintImplementation[TSequence]):
    def __init__(self) -> None: super().__init__()

class IterableForwardingCollectionSource[T](IterableCollectionSource[T], _IForwardingSource[T, _Sequence[T]]):
    def __init__(self) -> None: super().__init__()
class MutableIterableForwardingCollectionSource[T](MutableIterableCollectionSource[T], _IForwardingSource[T, _MutableSequence[T]]):
    def __init__(self) -> None: super().__init__()

class ForwardingSourceBase[T](CollectionSourceAbstract[T, _Sequence[T]], IterableForwardingCollectionSource[T]):
    def __init__(self) -> None: super().__init__()
class MutableForwardingSourceBase[T](CollectionSourceAbstract[T, _MutableSequence[T]], MutableIterableForwardingCollectionSource[T]):
    def __init__(self) -> None: super().__init__()

class ForwardingSource[T](ForwardingSourceBase[T]):
    """Holds a collection of the framework, which it reads as a sequence, through AsSequence."""

    def __init__(self, collection: ITuple[T]) -> None:
        super().__init__()

        self.__collection: ITuple[T] = collection

    @final
    def GetCollection(self) -> ITuple[T]: return self.__collection
    @final
    def GetItems(self) -> _Sequence[T]: return self.GetCollection().AsSequence()
class MutableForwardingSource[T](MutableForwardingSourceBase[T]):
    """Holds a list of the framework, which it reads as a mutable sequence, through AsMutableSequence."""

    def __init__(self, collection: IList[T]) -> None:
        super().__init__()

        self.__collection: IList[T] = collection

    @final
    def GetCollection(self) -> IList[T]: return self.__collection
    @final
    def GetItems(self) -> _MutableSequence[T]: return self.GetCollection().AsMutableSequence()

def CreateImmutableSequenceSource[T](collection: _Sequence[T]) -> SequenceSource[T]:
    return SequenceSource[T](collection)
def CreateImmutableTupleSource[T](items: Iterable[T]) -> TupleSource[T]:
    return TupleSource[T](items)
def CreateForwardingSource[T](collection: ITuple[T]) -> ForwardingSource[T]:
    """
    Creates a source that holds the given collection of the framework, and answers as it does.

    Args:
        collection: The collection of the framework to hold.

    Returns:
        A source that holds collection.
    """
    return ForwardingSource[T](collection)

def CreateMutableSequenceSource[T](collection: _MutableSequence[T]) -> MutableSequenceSource[T]:
    return MutableSequenceSource[T](collection)
def _CreateTrackedMutableSequenceSource[T](items: Iterable[T]|None = None) -> _TrackedMutableSequenceSource[T]:
    return _TrackedMutableSequenceSource[T](items)
def CreateMutableForwardingSource[T](collection: IList[T]) -> MutableForwardingSource[T]:
    """
    Creates a source that holds the given list of the framework, and answers as it does.

    Args:
        collection: The list of the framework to hold.

    Returns:
        A source that holds collection.
    """
    return MutableForwardingSource[T](collection)

def GetTupleSource[T](items: _Sequence[T]|Iterable[T], copyIfNotTuple: bool = False) -> IterableCollectionSource[T]:
    """
    Gets a source that reads the given items as a sequence.

    Args:
        items: The items to read.
        copyIfNotTuple: Whether to copy items into a tuple whatever they are, unless they are a tuple already.

    Returns:
        - If copyIfNotTuple is True, a tracked source that holds items if they are a tuple, or a copy of them in a tuple otherwise.
        - Otherwise, a source that holds items and answers as they do, if they are an ITuple.
        - Otherwise, a tracked source that holds items, if their class is exactly tuple.
        - Otherwise, an untracked source that holds items, if they are a sequence.
        - Otherwise, a tracked source that copies items into a tuple.
    """
    return CreateImmutableTupleSource(items) if copyIfNotTuple else (CreateForwardingSource(items) if isinstance(items, ITuple) else ((CreateImmutableTupleSource(cast(ReadOnlyArray[T], items)) if IsFromClass(items, tuple) else CreateImmutableSequenceSource(items)) if isinstance(items, _Sequence) else CreateImmutableTupleSource(items)))
def GetListSource[T](items: _MutableSequence[T]|Iterable[T]|None = None) -> MutableIterableCollectionSource[T]:
    """
    Gets a source that reads the given items as a mutable sequence.

    Args:
        items: The items to read, or None for none.

    Returns:
        - A tracked source that holds a new list, if items is None.
        - Otherwise, a source that holds items and answers as they do, if they are a mutable sequence and an IList.
        - Otherwise, an untracked source that holds items, if they are a mutable sequence.
        - Otherwise, a tracked source that copies items into a new list.
    """
    match items:
        case None: return _CreateTrackedMutableSequenceSource()
        case _MutableSequence(): return CreateMutableForwardingSource(items) if isinstance(items, IList) else CreateMutableSequenceSource(items)
        
        case _: return _CreateTrackedMutableSequenceSource(items)

class TupleAbstractBase[TItem, TSequence](Sequence[TItem], _TupleAbstractBase[TItem], IStringable, GenericConstraint[TSequence, _Sequence[TItem]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def GetCount(self) -> int: return len(self._GetInnerContainer())
    
    @final
    def _GetAt(self, key: int) -> TItem:
        return self._GetInnerContainer()[key]
    
    @final
    def Contains(self, value: TItem|object) -> bool: return value in self._GetInnerContainer()
class TupleAbstract[TItem, TSequence](TupleAbstractBase[TItem, TSequence], _TupleAbstract[TItem]):
    def __init__(self) -> None: super().__init__()
class TupleBase[TItem, TSequence](TupleAbstract[TItem, TSequence], _TupleBase[TItem]):
    def __init__(self, items: TSequence) -> None:
        self.__items: TSequence = items

        super().__init__()
    
    @final
    def _GetContainer(self) -> TSequence: return self.__items
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> TItem: ...
    @overload
    def __getitem__(self, index: slice) -> _Sequence[TItem]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> TItem|_Sequence[TItem]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> TItem|_Sequence[TItem]: return self._GetInnerContainer()[int(index) if isinstance(index, SupportsIndex) else index]

class MutableTupleBase[TItem, TSequence](TupleAbstract[TItem, TSequence], _ArrayAbstractAbstract[TItem]):
    def __init__(self, items: MutableIterableCollectionSource[TItem]) -> None:
        super().__init__()

        self.__items: MutableIterableCollectionSource[TItem] = items

        # The registry of a collection of the framework read here holds the registries of this object weakly, so that its writes reach them, and that they leave it once this object is dropped. A Python sequence escapes the framework.
        self._GetSource().TryRegisterMonitor(self._GetCollectionRegistries())
    
    @final
    def _GetSource(self) -> MutableIterableCollectionSource[TItem]:
        return self.__items
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> TItem: ...
    @overload
    def __getitem__(self, index: slice) -> _Sequence[TItem]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> TItem|_Sequence[TItem]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> TItem|_Sequence[TItem]: return self._GetInnerContainer()[int(index) if isinstance(index, SupportsIndex) else index]

class _IEquatableTuple[T: EquatableProtocol](IEquatableTuple[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetItems(self) -> _Sequence[T]:
        ...
    
    def Equals(self, item: object) -> bool:
        def equals(x: _Sequence[T], y: _Sequence[T]) -> bool:
            return x == y if isinstance(x, tuple) and isinstance(y, tuple) else AreEquals(x, y)
        
        return (self is item or equals(self._GetItems(), cast(_Sequence[T], item._GetItems()))) if isinstance(item, _IEquatableTuple) else (self._GetItems() is item or AreTuplesEqual(self, item))

class _IStringableTuple[T](ITuple[T]):
    def __init__(self) -> None: super().__init__()
    
    def ToString(self) -> str: return GetTupleString(self.AsIterable(), self.GetMutability())

class PolymorphTuple[T](TupleBase[T, IterableCollectionSource[T]]):
    def __init__(self, items: _Sequence[T]|Iterable[T], copyIfNotTuple: bool = False) -> None:
        super().__init__(GetTupleSource(items, copyIfNotTuple))

        self.__immutable: ImmutableTuple[T]|None = None

        # The registry of a collection of the framework read here holds the registries of this object weakly, so that its writes reach them, and that they leave it once this object is dropped. A Python sequence escapes the framework.
        self._GetContainer().TryRegisterMonitor(self._GetCollectionRegistries())

    @final
    def _AsContainer(self, container: IterableCollectionSource[T]) -> _Sequence[T]: return container.GetItems()

    @final
    def IsTracked(self) -> bool: return self._GetContainer().IsTracked()
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    @final
    def TryGetSourceMutability(self) -> Mutability|None: return self._GetContainer().GetMutability()

    # Over a tuple, which cannot change, the immutable tuple shares it, and is kept as a view would be. Over a
    # modifiable sequence, which can be a Python sequence that this abstractor does not follow, a kept copy could be outdated: it copies at each call.
    @final
    def ToImmutable(self) -> ImmutableTuple[T]:
        immutable: ImmutableTuple[T]|None = self.__immutable

        if immutable is None:
            immutable = self._GetContainer().ToImmutable()

            if self.IsImmutable(): self.__immutable = immutable
        
        return immutable

class Tuple[T](PolymorphTuple[T], _Tuple[T], _IStringableTuple[T]):
    def __init__(self, items: _Sequence[T]|Iterable[T]) -> None: super().__init__(items)
    
    @final
    def SliceAt(self, key: slice) -> ITuple[T]: return Tuple[T](self._GetInnerContainer()[key])
class EquatableTuple[T: EquatableProtocol](PolymorphTuple[T], _EquatableTuple[T], _IEquatableTuple[T], _IStringableTuple[T]):
    def __init__(self, items: _Sequence[T]|Iterable[T], copyIfNotTuple: bool = False) -> None:
        super().__init__(items, copyIfNotTuple)

        self.__immutableEquatable: ImmutableEquatableTuple[T]|None = None

    @final
    def _GetItems(self) -> _Sequence[T]: return self._GetInnerContainer()
    
    @final
    def SliceAt(self, key: slice) -> IEquatableTuple[T]: return EquatableTuple[T](self._GetInnerContainer()[key])

    # Kept as ToImmutable is.
    @final
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]:
        immutable: ImmutableEquatableTuple[T]|None = self.__immutableEquatable

        if immutable is None:
            immutable = CreateImmutableEquatableTuple(self._GetInnerContainer())

            if self.IsImmutable(): self.__immutableEquatable = immutable
        
        return immutable
class HashableTuple[T: HashableProtocol](TupleBase[T, ReadOnlyArray[T]], _HashableTuple[T], _IEquatableTuple[T], _IStringableTuple[T], IGenericConstraintImplementation[ReadOnlyArray[T]]):
    def __init__(self, items: _Sequence[T]|Iterable[T]) -> None:
        super().__init__(CreateImmutableSequence(items))

        self.__immutable: ImmutableTuple[T]|None = None
        self.__immutableEquatable: ImmutableEquatableTuple[T]|None = None

    @final
    def _GetItems(self) -> _Sequence[T]: return self._GetContainer()

    @final
    def IsTracked(self) -> bool: return True
    
    def Hash(self) -> int: return hash(self._GetContainer())
    
    @final
    def TryGetSourceMutability(self) -> None: return None
    
    @final
    def SliceAt(self, key: slice) -> IHashableTuple[T]: return HashableTuple[T](self._GetContainer()[key])

    # The immutable tuples share the tuple that this one holds, which cannot change, and are kept as views would be.
    @final
    def ToImmutable(self) -> ImmutableTuple[T]:
        immutable: ImmutableTuple[T]|None = self.__immutable

        if immutable is None: self.__immutable = (immutable := CreateImmutableTuple(self._GetContainer()))
        
        return immutable
    @final
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]:
        immutable: ImmutableEquatableTuple[T]|None = self.__immutableEquatable

        if immutable is None: self.__immutableEquatable = (immutable := CreateImmutableEquatableTuple(self._GetContainer()))
        
        return immutable

class ArrayAbstractAbstract[TItem, TSequence, TCollection](TupleAbstractBase[TItem, TSequence], _ArrayAbstractBase[TItem, TCollection], GenericSpecializedConstraint[TSequence, _Sequence[TItem], _MutableSequence[TItem]], IViewProvider):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _Move(self, x: int, y: int) -> None:
        self._InvalidateViews()

        Move(self._GetSpecializedContainer(), x, y)
class ArrayAbstractBase[TItem, TSequence](ArrayAbstractAbstract[TItem, TSequence, IArray[TItem]]):
    def __init__(self) -> None: super().__init__()

class ArrayBaseAbstract[TItem, TSequence, TCollection](ArrayAbstractAbstract[TItem, TSequence, TCollection], TupleAbstract[TItem, TSequence], _ArrayAbstract[TItem, TCollection], IImmutableProjectionProvider[TItem]):
    def __init__(self) -> None:
        super().__init__()

        # Created once needed, so that building a collection builds nothing more.
        self.__immutableProjection: IImmutableProjection[TItem]|None = None

    @final
    def _GetImmutableProjectionOverride(self) -> IImmutableProjection[TItem]|None: return self.__immutableProjection
    @final
    def _SetImmutableProjection(self, projection: IImmutableProjection[TItem]) -> None: self.__immutableProjection = projection
    
    @final
    def _SetAt(self, key: int, value: TItem, throwOnError: bool) -> bool:
        self._InvalidateViews()

        self._GetSpecializedContainer()[key] = value

        return True # The sequence protocol writes or raises; it has no refusal to report.
    
    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]: return self._GetImmutableProjection().GetImmutable(self._GetInnerContainer())
class ArrayAbstract[TItem, TSequence](ArrayBaseAbstract[TItem, TSequence, IArray[TItem]]):
    def __init__(self) -> None: super().__init__()

class ArrayBase[TItem, TSequence](MutableTupleBase[TItem, TSequence], ArrayAbstract[TItem, TSequence], _ArrayBase[TItem, IArray[TItem]], GenericSpecializedConstraint[TSequence, _Sequence[TItem], _MutableSequence[TItem]]):
    def __init__(self, items: MutableIterableCollectionSource[TItem]) -> None:
        def updateReversed(func: IFunction[IArray[TItem]]) -> None: self.__reversed = func
        def updateReadOnly(func: IFunction[ITuple[TItem]]) -> None: self.__readOnly = func
        
        super().__init__(items)

        self.__reversed: IFunction[IArray[TItem]] = self._GetReversedUpdater(updateReversed) # type: ignore[no-redef]
        self.__readOnly: IFunction[ITuple[TItem]] = self._CreateReadOnlyUpdater(updateReadOnly) # type: ignore[no-redef]

    @final
    def _AsReversed(self) -> IArray[TItem]: return self.__reversed.GetValue()

    @final
    def AsReadOnly(self) -> ITuple[TItem]: return self.__readOnly.GetValue()
class Array[T](ArrayBase[T, _MutableSequence[T]], _Array[T], _IStringableTuple[T], IGenericSpecializedConstraintImplementation[_Sequence[T], _MutableSequence[T]]):
    def __init__(self, items: _MutableSequence[T]|Iterable[T]) -> None: super().__init__(GetListSource(items))
    
    @final
    def _GetContainer(self) -> _MutableSequence[T]: return self._GetSource().GetItems()

    @final
    def IsTracked(self) -> bool: return self._GetSource().IsTracked()
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.FixedSize
    @final
    def TryGetSourceMutability(self) -> Mutability|None: return self._GetSource().GetMutability()
    
    @final
    def _Swap(self, x: int, y: int) -> None:
        self._InvalidateViews()
        
        self._SwapDefault(x, y)
    
    @final
    def SliceAt(self, key: slice) -> IArray[T]: return Array[T](self._GetContainer()[key])
class SizedArray[T](Array[T]):
    def __init__(self, length: int, defaultValue: T) -> None: super().__init__([defaultValue] * length)

def _TryAsBuiltinSequence[T](items: Iterable[T]) -> _Sequence[T]|None:
    """
    Gets the given items as they are if their class is exactly tuple or list, whose iteration runs no code of its own. A subclass of either does not qualify, since it can override its iteration.

    Args:
        items: The items to get.

    Returns:
        - items, if its class is exactly tuple or list.
        - Otherwise, None.
    """
    def areSameClass(items: _Sequence[T], t: Type[_Sequence[T]]) -> _Sequence[T]|None: return items if AreSameClass(type(items), t) else None
    
    match items:
        case tuple(): return areSameClass(items, tuple)
        case list(): return areSameClass(items, list)

        case _: return None

def _CreateBuiltinSequence[T](items: Iterable[T]) -> _Sequence[T]:
    """
    Gets the items to write in a collection as a sequence whose iteration runs no consumer code, so that they can be read once the write has begun.

    A write invalidates the registries of its collection before it changes its container. Consumer code that ran in between, such as a generator, a custom __iter__ or the converter of a selection, could create something that registers in these registries, such as a view or an enumerator, and that the write would not reach. A list or a tuple whose class is exactly list or tuple is returned as it is, since iterating it runs no code of its own. Any other iterable is materialized in a tuple, before the write.

    Args:
        items: The items to write.

    Returns:
        - items, if its class is exactly list or tuple.
        - Otherwise, a tuple of its items.
    """
    result: _Sequence[T]|None = _TryAsBuiltinSequence(items)

    return tuple(items) if result is None else result

def _WriteRange[T](items: Iterable[T], write: Method[Iterable[T]], invalidate: Action) -> bool:
    """
    Writes a range of items in a collection, so that no consumer code runs between the invalidation of its registries and the change of its container, and that a source that reads the collection itself raises and leaves it as it was.

    A list or a tuple whose class is exactly list or tuple runs no code of its own when it is iterated, and cannot be the collection itself. If it is not empty, write receives it as it is. Any other iterable is read up to its first item, then the registries are invalidated, so that a source that reads the collection itself raises at its next step, and write receives all its items. In both cases, write reads the items and runs whatever else calls consumer code, such as comparisons, before it invalidates the registries and changes the container, so that this invalidation reaches whatever that consumer code registered in them.

    Args:
        items: The items to write.
        write: Reads the items, invalidates the registries, then changes the container.
        invalidate: Invalidates the registries of the collection.

    Returns:
        True if items was not empty, False otherwise.
    """
    result: _Sequence[T]|None = _TryAsBuiltinSequence(items)

    if result is None: return IterateFromAllItems(items, write, invalidate) is True

    if len(result) == 0: return False

    write(items)

    return True

class ListAbstractBase[TItem, TCollection](ArrayAbstractAbstract[TItem, _MutableSequence[TItem], TCollection], _IStringableTuple[TItem], ICollection[TItem], IGenericSpecializedConstraintImplementation[_Sequence[TItem], _MutableSequence[TItem]]):
    def __init__(self, items: _MutableSequence[TItem]|Iterable[TItem]|None) -> None:
        def updateReversed(func: IFunction[TCollection]) -> None: self.__reversed = func
        
        super().__init__()

        self.__items: MutableIterableCollectionSource[TItem] = GetListSource(items)
        self.__reversed: IFunction[TCollection] = self._GetReversedUpdater(updateReversed) # type: ignore[no-redef]

    @final
    def _GetSource(self) -> MutableIterableCollectionSource[TItem]:
        return self.__items
    @final
    def _GetContainer(self) -> _MutableSequence[TItem]: return self._GetSource().GetItems()

    @abstractmethod
    def _GetCollectionMonitors(self) -> IObjectMonitor:
        ...

    @final
    def __InvalidateViews(self) -> None:
        self._GetCollectionMonitors().InvalidateObjects()
    
    @final
    def TryRemoveAt(self, index: int) -> bool|None:
        if index < 0: return None
        if index >= self.GetCount(): return False
        
        self.__InvalidateViews()
        
        self._GetContainer().pop(index)
        
        return True
    
    @final
    def Clear(self) -> None:
        if self.GetCount() > 0:
            self.__InvalidateViews()
            
            self._GetContainer().clear()

    @final
    def _AsReversed(self) -> TCollection: return self.__reversed.GetValue()

class ListAbstract[T](ListAbstractBase[T, IList[T]]):
    def __init__(self, items: _MutableSequence[T]|Iterable[T]|None) -> None: super().__init__(items)

    @final
    def IsTracked(self) -> bool: return self._GetSource().IsTracked()
    
    @final
    def TryGetSourceMutability(self) -> Mutability|None: return self._GetSource().GetMutability()
class ListBase[T](ListAbstract[T], ArrayBaseAbstract[T, _MutableSequence[T], IList[T]], MutableSequence[T], _List[T], IDefaultMutableSequence[T]):
    def __init__(self, items: _MutableSequence[T]|Iterable[T]|None) -> None:
        def updateReadOnly(func: IFunction[ITuple[T]]) -> None: self.__readOnly = func
        
        super().__init__(items)

        self.__readOnly: IFunction[ITuple[T]] = self._CreateReadOnlyUpdater(updateReadOnly) # type: ignore[no-redef]

        # The registry of a collection of the framework read here holds the registries of this object weakly, so that its writes reach them, and that they leave it once this object is dropped. A Python sequence escapes the framework.
        self._GetSource().TryRegisterMonitor(self._GetCollectionRegistries())
    
    @final
    def _GetCollectionMonitors(self) -> IObjectMonitor: return self._GetCollectionRegistries()
    
    @final
    def _Swap(self, x: int, y: int) -> None:
        self._InvalidateViews()
        
        self._SwapDefault(x, y)
    
    @final
    def SliceAt(self, key: slice) -> IList[T]: return List[T](self._GetContainer()[key])

    @final
    def __Insert[U](self, index: int, value: U, add: Converter[_MutableSequence[T], Method[U]], insert: Converter[_MutableSequence[T], IndexedValueAction[U]]) -> None:
        items: _MutableSequence[T] = self._GetContainer()

        add(items)(value) if index == self.GetCount() else insert(items)(index, value)
    
    @final
    def _InsertItem(self, index: int, value: T) -> None:
        self._InvalidateViews()

        self.__Insert(index, value, lambda items: items.append, lambda items: items.insert)
    @final
    def _InsertItemRange(self, index: int, items: Iterable[T]) -> None:
        def write(items: Iterable[T]) -> None:
            values: _Sequence[T] = _CreateBuiltinSequence(items)

            self._InvalidateViews()

            self.__Insert(index, values, lambda items: items.extend, lambda items: lambda index, values: ExtendAt(items, index, values))
        
        _WriteRange(items, write, self._InvalidateViews)
    @final
    def _RemoveRange(self, index: int, count: int) -> None:
        self._InvalidateViews()

        del self._GetContainer()[index:index + count]

    @final
    def AsReadOnly(self) -> ITuple[T]: return self.__readOnly.GetValue()
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> _MutableSequence[T]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> T|_MutableSequence[T]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> T|_MutableSequence[T]: return GetItems(self, index)
    
    @overload
    def __setitem__(self, index: SupportsIndex, value: T) -> None: ...
    @overload
    def __setitem__(self, index: slice, value: Iterable[T]) -> None: ...
    
    @final
    def __setitem__(self, index: SupportsIndex|slice, value: T|Iterable[T]) -> None: SetItems(self, index, value)
    
    @final
    def __delitem__(self, index: int|slice) -> None: RemoveItems(self, index)
class List[T](ListBase[T]):
    def __init__(self, items: _MutableSequence[T]|Iterable[T]|None = None) -> None: super().__init__(items)
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.Mutable
    
    @final
    def _Insert(self, index: int, value: T) -> None: self._InsertItem(index, value)
    @final
    def _InsertRange(self, index: int, items: Iterable[T]) -> None: self._InsertItemRange(index, items)
    
    # Nothing to refuse: under this one sits a Python list, which takes any value at any
    # position the caller has already resolved. Written out rather than inherited, there
    # being no default to inherit -- see Extensions.IList.CanSetRange for why there is none.
    def CanSetRange(self, indices: ICountableEnumerable[int], items: ICountableEnumerable[T], throwOnError: bool = False) -> bool: return True

class _ISizedListInitializer[T](IInterface):
    def __init__(self) -> None:
        super().__init__()
    
    @abstractmethod
    def GetMaxLength(self) -> int:
        ...
    
    @abstractmethod
    def GetItems(self) -> _MutableSequence[T]|None:
        ...

class _SizedListSequenceInitializer[T](Abstract, _ISizedListInitializer[T]):
    def __init__(self, items: _MutableSequence[T]) -> None:
        super().__init__()

        self.__items: _MutableSequence[T] = items
    
    @final
    def GetItems(self) -> _MutableSequence[T]: return self.__items
    
    @final
    def GetMaxLength(self) -> int: return len(self.GetItems())
class _SizedListLengthInitializer[T](Abstract, _ISizedListInitializer[T]):
    def __init__(self, length: int) -> None:
        super().__init__()

        self.__length: int = length
    
    @final
    def GetItems(self) -> None: return None
    
    @final
    def GetMaxLength(self) -> int: return self.__length

class _SizedListInitializer[T](Abstract, _ISizedListInitializer[T]):
    def __init__(self, length: int, items: _MutableSequence[T]) -> None:
        super().__init__()

        self.__length: int = length
        self.__items: _MutableSequence[T] = items
    
    @final
    def GetMaxLength(self) -> int: return self.__length
    
    @final
    def GetItems(self) -> _MutableSequence[T]: return self.__items

def _Throw(succeeded: bool) -> None:
    if not succeeded: ThrowCapacityError()

class SizedList[T](ListBase[T], ISizedList[T]):
    def __init__(self, initializer: _ISizedListInitializer[T]) -> None:
        self.__maxLength: int = initializer.GetMaxLength()

        super().__init__(initializer.GetItems())

    @final
    def __GetAdder(self) -> IndexedValueAction[T]:
        l: _MutableSequence[T] = self._GetContainer()

        return lambda index, item: l.insert(index, item) if index < self.GetCount() else l.append(item)
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.FixedSize
    
    @final
    def GetMaxLength(self) -> int: return self.__maxLength
    
    @final
    def ValidateLength(self, count: int) -> bool: return self.GetCount() + count <= self.GetMaxLength()

    @final
    def __TryInsert[U](self, length: int, index: int, items: U, adder: IndexedValueAction[U]) -> bool:
        if self.ValidateLength(length):
            self._InvalidateViews()

            adder(index, items)

            return True
        
        return False
    
    @final
    def __TryInsertRange(self, index: int, items: Iterable[T]) -> bool:
        result: bool = True

        def write(items: Iterable[T]) -> None:
            nonlocal result

            values: _Sequence[T] = _CreateBuiltinSequence(items)

            result = self.__TryInsert(len(values), index, values, lambda index, items: ExtendAt(self._GetContainer(), index, items))
        
        # A count known without iterating the items refuses them before any invalidation.
        count: int|None = CountIterable(items)

        if not (count is None or self.ValidateLength(count)): return False

        _WriteRange(items, write, self._InvalidateViews)

        return result
    
    @final
    def _TryInsert(self, index: int, value: T) -> bool: return self.__TryInsert(1, index, value, self.__GetAdder())
    @final
    def _Insert(self, index: int, value: T) -> None:
        _Throw(self.__TryInsert(1, index, value, self.__GetAdder()))
    
    @final
    def _TryInsertRange(self, index: int, items: Iterable[T]) -> bool:
        return self.__TryInsertRange(index, items)
    @final
    def _InsertRange(self, index: int, items: Iterable[T]) -> None:
        _Throw(self.__TryInsertRange(index, items))
    
    # The span's net effect on the length, which is all this type refuses: a replacement that
    # shrinks the count or leaves it alone always passes, one that grows it passes only within
    # the maximum. Answered here instead of being discovered by InsertRange, which is reached
    # only once the removal has freed the positions -- and that is what destroyed two items of
    # [0, 1, 2, 3] on l[1:3] = (7, 8, 9).
    @final
    def CanSetRange(self, indices: ICountableEnumerable[int], items: ICountableEnumerable[T], throwOnError: bool = False) -> bool:
        if self.ValidateLength(items.GetCount() - indices.GetCount()): return True

        if throwOnError: ThrowCapacityError()

        return False
    
    @staticmethod
    def Create(length: int) -> ISizedList[T]:
        return SizedList[T](_SizedListLengthInitializer[T](length))

@final
class _ArrayCollectionValueIterator[T](Abstract, Iterator[T]):
    def __init__(self, values: IArray[IStruct[T]]) -> None:
        super().__init__()

        self.__values: IArray[IStruct[T]] = values
        self.__current: int = 0

    def __iter__(self) -> Iterator[T]: return self

    def __next__(self) -> T:
        current: int = self.__current

        if current < self.__values.GetCount():
            self.__current = current + 1

            return self.__values.GetAt(current).GetValue()

        raise StopIteration()
@final
class _ArrayCollectionValueIterable[T](Abstract, Iterable[T]):
    def __init__(self, values: IArray[IStruct[T]]) -> None:
        super().__init__()

        self.__values: IArray[IStruct[T]] = values

    def __iter__(self) -> Iterator[T]: return _ArrayCollectionValueIterator[T](self.__values)

def _CreateArray[TItem, TStruct](items: Iterable[TItem], selector: Converter[TItem, TStruct]) -> IArray[TStruct]: return CreateArray(Select(items, selector))

class _ArrayCollection[T](Sequence[T], _ArrayCollectionBase[T], IArray[T], _IStringableTuple[T], IManagedCollection[T], IImmutableProjectionProvider[T]):
    def __init__(self, array: IArray[IStruct[T]]) -> None:
        def updateReversed(func: IFunction[IArray[T]]) -> None: self.__reversed = func
        def updateReadOnly(func: IFunction[ITuple[T]]) -> None: self.__readOnly = func

        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func

        super().__init__()

        self.__array: IArray[IStruct[T]] = array

        self.__reversed: IFunction[IArray[T]] = self._GetReversedUpdater(updateReversed) # type: ignore[no-redef]
        self.__readOnly: IFunction[ITuple[T]] = self._CreateReadOnlyUpdater(updateReadOnly) # type: ignore[no-redef]

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

        self.__values: Iterable[T] = _ArrayCollectionValueIterable[T](self._GetItems())

        # Created once needed, so that building a collection builds nothing more.
        self.__immutableProjection: IImmutableProjection[T]|None = None

    @final
    def _GetImmutableProjectionOverride(self) -> IImmutableProjection[T]|None: return self.__immutableProjection
    @final
    def _SetImmutableProjection(self, projection: IImmutableProjection[T]) -> None: self.__immutableProjection = projection

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    @final
    def _GetItems(self) -> IArray[IStruct[T]]:
        return self.__array

    @final
    def _GetEnumeratorMonitor(self) -> IResumableEnumeratorMonitor:
        return self.TryGetCollectionMonitors().GetEnumeratorMonitor()
    
    @final
    def _GetStructAt(self, index: int) -> IStruct[T]:
        return self._GetItems().GetAt(index)

    @final
    def _GetAt(self, key: int) -> T:
        return self._GetStructAt(key).GetValue()
    @final
    def _SetAt(self, key: int, value: T, throwOnError: bool) -> bool:
        self._InvalidateViews()

        self._GetStructAt(key).SetValue(value)

        # A cell takes whatever it is given; there is no refusal to report.
        return True

    @final
    def IsTracked(self) -> bool: return True
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.FixedSize
    @final
    def TryGetSourceMutability(self) -> None: return None
    
    @final
    def GetCount(self) -> int: return self._GetItems().GetCount()
    
    @final
    def Contains(self, value: T|object) -> bool: return Contains(self._GetItems(), lambda item: item.GetValue(), GetEqualityComparison(cast(T, value)))
    
    @final
    def _Move(self, x: int, y: int) -> None:
        self._InvalidateViews()
        
        self._GetItems().Move(x, y)
    @final
    def _Swap(self, x: int, y: int) -> None:
        self._InvalidateViews()
        
        self._GetItems()._SwapDefault(x, y)
    
    @final
    def SliceAt(self, key: slice) -> IArray[T]: return _ArrayCollection[T](_CreateArray(self._GetItems().SliceAt(key).AsIterable(), lambda item: item.Copy()))
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]: return self._GetEnumeratorMonitor().CreateEnumerator(self)
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]: return self._GetEnumeratorMonitor().CreateResumableEnumerator(self)

    @final
    def _AsReversed(self) -> IArray[T]: return self.__reversed.GetValue()

    @final
    def AsReadOnly(self) -> ITuple[T]: return self.__readOnly.GetValue()

    @final
    def AsImmutable(self) -> ITuple[T]: return self._GetCollectionViewMonitor().GetImmutableView()
    @final
    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetImmutableProjection().GetImmutable(self.__values)
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> _Sequence[T]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> T|_Sequence[T]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> T|_Sequence[T]: return self.GetAt(GetSequenceIndex(index, self.GetCount())) if isinstance(index, SupportsIndex) else self.SliceAt(index).AsSequence()
class ArrayCollection[T](_ArrayCollection[T]):
    def __init__(self, items: Iterable[T]) -> None: super().__init__(_CreateArray(items, Struct))

class ArrayList[T](_ArrayCollection[T]):
    def __init__(self, length: int, func: IFunction[T]) -> None: super().__init__(_CreateArray(range(length), lambda _: Handle[T](func)))

class SortedList[T: SupportsEqualityAndRichComparison](ListAbstractBase[T, ISortedList[T]], _Sequence[T], _SortedList[T], IImmutableSortedProjectionsProvider[T], IGenericSpecializedConstraintImplementation[_Sequence[T], _MutableSequence[T]]):
    def __init__(self, items: Iterable[T]|None = None) -> None:
        super().__init__(None if items is None else sorted(items))

        # Created once needed, so that building a tuple builds nothing more.
        self.__immutableProjection: IImmutableSortedProjections[T]|None = None

    @final
    def _GetImmutableSortedTupleProvider(self) -> Function[ImmutableSortedTuple[T]]: return self._CreateImmutableSortedTuple

    @final
    def _GetImmutableProjectionOverride(self) -> IImmutableSortedProjections[T]|None: return self.__immutableProjection
    @final
    def _SetImmutableProjection(self, projection: IImmutableSortedProjections[T]) -> None: self.__immutableProjection = projection

    @final
    def _GetInnerSequence(self) -> _Sequence[T]: return self._GetContainer()
    
    @final
    def _GetCollectionMonitors(self) -> IObjectMonitor: return self._GetCollectionRegistries()

    @final
    def IsTracked(self) -> bool: return True
    
    @final
    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._FindIndex(self.TryBisect(item), False) if predicate is None else FindIndex(self.AsSequence(), item, predicate)
    @final
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return self._FindIndex(self.TryBisect(item, True), True) if predicate is None else FindLastIndex(self.AsSequence(), item, predicate)

    @final
    def TryBisect(self, item: T, right: bool = False) -> DualValueBool[int]: return self._Bisect(TryBisect(self.AsSequence(), item, right))
    @final
    def TryBisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[T, U], right: bool = False) -> DualValueBool[int]: return self._Bisect(TryBisectWithKey(self.AsSequence(), item, converter, right))

    @final
    def __Add(self, item: T, right: bool) -> None:
        # Bisected before the invalidation: the comparisons run consumer code, which must not create anything that this write would not reach.
        index: DualValueBool[int]|None = TryBisect(self._GetContainer(), item, right)

        self._InvalidateViews()

        TryInsert(self._GetContainer(), 0 if index is None else index.GetKey(), item)
    
    @final
    def AddLeft(self, item: T) -> None: self.__Add(item, False)
    @final
    def Add(self, item: T) -> None: self.__Add(item, True)
    @final
    def AddRange(self, items: Iterable[T]|None) -> bool:
        def write(items: Iterable[T]) -> None:
            # Sorted and merged before the invalidation: the comparisons run consumer code, which must not create anything that this write would not reach.
            merged: list[T] = list(merge(self.AsSequence(), sorted(items)))

            self._InvalidateViews()

            self._GetContainer()[:] = merged
        
        return False if items is None else _WriteRange(items, write, self._InvalidateViews)
    
    @final
    def SliceAt(self, key: slice) -> ISortedList[T]: return SortedList[T](self._GetContainer()[key])

    @final
    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetImmutableProjection().GetImmutable(self._GetContainer())
    @final
    def ToImmutableSorted(self) -> ImmutableSortedTuple[T]: return self._GetImmutableProjection().GetImmutableSorted()
    
    @overload
    def __getitem__(self, index: SupportsIndex) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> _Sequence[T]: ...
    @overload
    def __getitem__(self, index: SupportsIndex|slice) -> T|_Sequence[T]: ...
    
    @final
    def __getitem__(self, index: SupportsIndex|slice) -> T|_Sequence[T]: return self._GetInnerContainer()[int(index) if isinstance(index, SupportsIndex) else index]

type ValueArray[T] = _ArrayCollection[T]

def CreateTuple[T](items: _Sequence[T]|Iterable[T]) -> ITuple[T]:
    return Tuple[T](items)
def MakeTuple[T](*items: T) -> ITuple[T]:
    return CreateTuple(items)

def CreateEquatableTuple[T: EquatableProtocol](items: _Sequence[T]|Iterable[T], copyIfNotTuple: bool = False) -> IEquatableTuple[T]:
    return EquatableTuple[T](items, copyIfNotTuple)
def MakeEquatableTuple[T: EquatableProtocol](*items: T) -> IEquatableTuple[T]:
    return CreateEquatableTuple(items)

def CreateHashableTuple[T: HashableProtocol](items: _Sequence[T]|Iterable[T]) -> IHashableTuple[T]:
    return HashableTuple[T](items)
def MakeHashableTuple[T: HashableProtocol](*items: T) -> IHashableTuple[T]:
    return CreateHashableTuple(items)

def CreateArray[T](items: _MutableSequence[T]|Iterable[T]) -> IArray[T]:
    return Array[T](items)
def MakeArray[T](*items: T) -> IArray[T]:
    return CreateArray(items)

def CreateList[T](items: _MutableSequence[T]|Iterable[T]|None = None) -> IList[T]:
    return List[T](items)
def MakeList[T](*items: T) -> IList[T]:
    return CreateList(items)

def CreateSizedList[T](items: _MutableSequence[T]) -> ISizedList[T]:
    return SizedList[T](_SizedListSequenceInitializer[T](items))
def TryCreateSizedList[T](length: int, items: _MutableSequence[T]|None) -> ISizedList[T]|None:
    return SizedList[T].Create(length) if items is None else (None if length < len(items) else SizedList[T](_SizedListInitializer[T](length, items)))

def CreateArrayList[T](length: int, func: IFunction[T]) -> IArray[T]:
    return ArrayList[T](length, func)

def CreateSortedList[T: SupportsEqualityAndRichComparison](items: Iterable[T]) -> ISortedList[T]:
    return SortedList[T](items)
def MakeSortedList[T: SupportsEqualityAndRichComparison](*items: T) -> ISortedList[T]:
    return CreateSortedList(items)



def GetTuple[T](items: ITuple[T]|_Sequence[T]|Iterable[T]) -> ITuple[T]:
    return items if isinstance(items, ITuple) else CreateTuple(items)
def GetEquatableTuple[T: EquatableProtocol](items: IEquatableTuple[T]|_Sequence[T]|Iterable[T], copyIfNotTuple: bool = False) -> IEquatableTuple[T]:
    return items if isinstance(items, IEquatableTuple) else CreateEquatableTuple(items, copyIfNotTuple)
def GetHashableTuple[T: HashableProtocol](items: IHashableTuple[T]|_Sequence[T]|Iterable[T]) -> IHashableTuple[T]:
    return items if isinstance(items, IHashableTuple) else CreateHashableTuple(items)

def GetArray[T](items: IArray[T]|_MutableSequence[T]|Iterable[T]) -> IArray[T]:
    return items if isinstance(items, IArray) else CreateArray(items)

def GetList[T](items: IList[T]|_MutableSequence[T]|Iterable[T]|None = None) -> IList[T]:
    return items if isinstance(items, IList) else CreateList(items)
def GetSizedList[T](items: ISizedList[T]|_MutableSequence[T]) -> ISizedList[T]:
    return items if isinstance(items, ISizedList) else CreateSizedList(items)
def GetSortedList[T: SupportsEqualityAndRichComparison](items: ISortedList[T]|Iterable[T]) -> ISortedList[T]:
    return items if isinstance(items, ISortedList) else CreateSortedList(items)