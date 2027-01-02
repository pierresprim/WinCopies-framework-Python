from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Iterator, Sequence as _Sequence, MutableSequence as _MutableSequence
from heapq import merge
from operator import index as _index
from typing import cast, overload, final, Any, SupportsIndex, Type

from WinCopies import IInterface, IStringable, Abstract
from WinCopies.Collections.Abstraction.Source import IterableCollectionSource, MutableIterableCollectionSource, CollectionSourceAbstract, MutableCollectionSource, MutableIterableTrackedCollectionSource, IsReadInPlace, GetTupleSource, GetListSource
from WinCopies.Collections.Core import Mutability
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions import IDefaultMutableSequence, ICollection, Sequence, MutableSequence
from WinCopies.Collections.Extensions.Collection import (IManagedCollection,
                                                         TupleBase as _TupleBase,
                                                         Tuple as _Tuple, EquatableTuple as _EquatableTuple, HashableTuple as _HashableTuple,
                                                         ArrayAbstractBase as _ArrayAbstractBase, ArrayAbstract as _ArrayAbstract, ArrayBase as _ArrayBase, ArrayAbstractAbstract as _ArrayAbstractAbstract,
                                                         Array as _Array, ArrayCollection as _ArrayCollectionBase,
                                                         List as _List, SortedList as _SortedList)
from WinCopies.Collections.Extensions.Core import (ITuple, IEquatableTuple, IHashableTuple,
                                                   IArray,
                                                   IListBase, IList, ISortedList, ISizedList, IListBuilder, ISortedListBuilder,
                                                   ImmutableTuple, ImmutableEquatableTuple, ImmutableSortedTuple,
                                                   CreateImmutableTuple, CreateImmutableEquatableTuple,
                                                   CreateTupleBuilderStorage, CreateEquatableTupleBuilderStorage)
from WinCopies.Collections.Extensions.Immutable.Builder import BuilderStorage, ImmutableBuilderBase
from WinCopies.Collections.Extensions.Immutable.Projection import IImmutableProjectionProvider, IImmutableEquatableProjectionProvider, IImmutableSortedProjectionsProvider, IImmutableProjection, IImmutableEquatableProjection, IImmutableSortedProjections
from WinCopies.Collections.Extensions.Kernel import ISequenceEquatableTuple, GetTupleString
from WinCopies.Collections.Extensions.Util import CountIterable
from WinCopies.Collections.Extensions.View import TupleAbstractBase as _TupleAbstractBase, TupleAbstract as _TupleAbstract
from WinCopies.Collections.Extensions.View.Core import IReversedArrayViewProvider, IReversedListViewProvider
from WinCopies.Collections.Registry import IObjectMonitor
from WinCopies.Collections.Registry.Collection import IViewProvider
from WinCopies.Collections.Registry.Collection.Indexable import IResumableEnumeratorMonitor
from WinCopies.Collections.Iteration import Select
from WinCopies.Collections.Iteration.Enumeration import Contains
from WinCopies.Collections.Range import GetItems, SetItems, RemoveItems
from WinCopies.Collections.Loop import IterateFromAllItems
from WinCopies.Collections.Util import (ThrowCapacityError, FindIndex, FindLastIndex, Move, GetSequenceIndex, GetSlice,
                                        CreateTuple as CreateImmutableSequence,
                                        TryBisect, TryBisectWithKey, TryInsert,
                                        ExtendAt)
from WinCopies.Delegates import GetEqualityComparison
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Comparison import EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Action, Function, Method, Converter, EqualityComparison, IndexedValueAction, IFunction, IStruct, Struct, Handle
from WinCopies.Typing.Generic import GenericConstraint, GenericSpecializedConstraint, IGenericConstraintImplementation, IGenericSpecializedConstraintImplementation
from WinCopies.Typing.Pairing import DualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison
from WinCopies.Typing.Reflection import AreSameClass

class _IOwnedListSource[T](MutableIterableTrackedCollectionSource[T]):
    """A tracked source that holds a list that nothing else holds, so that the collection of this module that receives it owns it."""

    def __init__(self) -> None: super().__init__()
class _IOwnedSortedListSource[T](_IOwnedListSource[T]):
    """An owned list source whose list is sorted, so that the sorted list of this module that receives it keeps it as it is."""

    def __init__(self) -> None: super().__init__()

class _OwnedListSource[T](MutableCollectionSource[T], _IOwnedListSource[T]):
    """An owned list source that holds, without copying it, the list that it receives."""

    def __init__(self, items: _MutableSequence[T]) -> None: super().__init__(items)
@final
class _OwnedSortedListSource[T](_OwnedListSource[T], _IOwnedSortedListSource[T]):
    """An owned sorted list source that holds, without copying it, the list that it receives, which must be sorted."""

    def __init__(self, items: _MutableSequence[T]) -> None: super().__init__(items)
class _BuilderListSource[T](CollectionSourceAbstract[T, _MutableSequence[T]], _IOwnedListSource[T]):
    """An owned list source that reads the list of the storage of a builder."""

    def __init__(self, storage: BuilderStorage[T, object]) -> None:
        super().__init__()

        self.__storage: BuilderStorage[T, object] = storage

    @final
    def GetItems(self) -> _MutableSequence[T]: return self.__storage.GetItems()

    @final
    def ToImmutable(self) -> ImmutableTuple[T]: return CreateImmutableTuple(self._GetItems())
@final
class _BuilderSortedListSource[T](_BuilderListSource[T], _IOwnedSortedListSource[T]):
    """An owned sorted list source that reads the list of the storage of a builder, which must be sorted."""

    def __init__(self, storage: BuilderStorage[T, object]) -> None: super().__init__(storage)

def _GetSequenceSlice[T](items: _Sequence[T], key: slice, start: int) -> _Sequence[T]:
    """
    Gets the slice of the given items to pass to the tuple that a slice creates.

    Args:
        items: The sequence that the sliced tuple reads.
        key: The slice.
        start: The position in items from which key counts.

    Returns:
        - The slice that items give, as a sequence, if they are a collection of the framework.
        - A tuple of the slice, if the class of items is exactly list, so that the tuple that receives it is immutable.
        - Otherwise, the slice of items.
    """
    def getSlice(items: ITuple[T]) -> _Sequence[T]: return items.SliceAt(key, start).AsSequence()

    if isinstance(items, ITuple): return getSlice(items)

    result: _Sequence[T] = GetSlice(items, key, start)

    return CreateImmutableSequence(result) if AreSameClass(type(items), list) else result

def _GetListSource[T](items: _MutableSequence[T]|Iterable[T]|None) -> MutableIterableCollectionSource[T]:
    """
    Gets the source of an array or a list of this module for the given items.

    Args:
        items: The items to read, or None for none.

    Returns:
        - items, if they are an owned list source.
        - Otherwise, the source that GetListSource returns for them.
    """
    return items if isinstance(items, _IOwnedListSource) else GetListSource(items)

def _GetListSlice[T](items: _MutableSequence[T], key: slice, start: int) -> _MutableSequence[T]|_OwnedListSource[T]:
    """
    Gets the slice of the given items to pass to the array or the list that a slice creates.

    Args:
        items: The sequence that the sliced collection reads.
        key: The slice.
        start: The position in items from which key counts.

    Returns:
        - The slice that items give, as a mutable sequence, if they are a list of the framework.
        - An owned list source that holds the slice, if the class of items is exactly list, whose slices are new lists.
        - Otherwise, the slice of items.
    """
    def getSlice(items: IList[T]) -> _MutableSequence[T]: return items.SliceAt(key, start).AsMutableSequence()

    if isinstance(items, IList): return getSlice(items)

    result: _MutableSequence[T] = GetSlice(items, key, start)

    return _OwnedListSource(result) if AreSameClass(type(items), list) else result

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
    def __getitem__(self, index: SupportsIndex|slice) -> TItem|_Sequence[TItem]: return self._GetInnerContainer()[index if isinstance(index, slice) else _index(index)]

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
    def __getitem__(self, index: SupportsIndex|slice) -> TItem|_Sequence[TItem]: return self._GetInnerContainer()[index if isinstance(index, slice) else _index(index)]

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

    # Over a source that cannot change, the immutable tuple is kept as a view would be. Otherwise, the source gives it: a
    # collection of the framework gives its own, which it keeps if it is tracked, and a Python sequence is copied at each call.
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
    def SliceAt(self, key: slice, start: int = 0) -> ITuple[T]: return CreateTuple(_GetSequenceSlice(self._GetInnerContainer(), key, start))
class EquatableTuple[T: EquatableProtocol](PolymorphTuple[T], _EquatableTuple[T], ISequenceEquatableTuple[T], _IStringableTuple[T], IImmutableEquatableProjectionProvider[T]):
    def __init__(self, items: _Sequence[T]|Iterable[T], copyIfNotTuple: bool = False) -> None:
        super().__init__(items, copyIfNotTuple)

        self.__immutableEquatable: ImmutableEquatableTuple[T]|None = None
        # Created once needed, so that building a collection builds nothing more.
        self.__immutableProjection: IImmutableEquatableProjection[T]|None = None

    @final
    def _GetImmutableProjectionOverride(self) -> IImmutableEquatableProjection[T]|None: return self.__immutableProjection
    @final
    def _SetImmutableProjection(self, projection: IImmutableEquatableProjection[T]) -> None: self.__immutableProjection = projection

    @final
    def _GetItems(self) -> _Sequence[T]: return self._GetInnerContainer()
    
    @final
    def SliceAt(self, key: slice, start: int = 0) -> IEquatableTuple[T]: return CreateEquatableTuple(_GetSequenceSlice(self._GetInnerContainer(), key, start))

    # Kept strongly over a source that cannot change, as ToImmutable is. Otherwise, kept by this tuple if it is tracked, and
    # copied at each call if not.
    @final
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[T]:
        immutable: ImmutableEquatableTuple[T]|None = self.__immutableEquatable

        if immutable is None:
            if not self.IsImmutable(): return self._GetImmutableProjection().GetImmutableEquatable(self._GetInnerContainer()) if self.IsTracked() else CreateImmutableEquatableTuple(self._GetInnerContainer())

            self.__immutableEquatable = (immutable := CreateImmutableEquatableTuple(self._GetInnerContainer()))
        
        return immutable
class HashableTuple[T: HashableProtocol](TupleBase[T, ReadOnlyArray[T]], _HashableTuple[T], ISequenceEquatableTuple[T], _IStringableTuple[T], IGenericConstraintImplementation[ReadOnlyArray[T]]):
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
    def SliceAt(self, key: slice, start: int = 0) -> IHashableTuple[T]: return CreateHashableTuple(GetSlice(self._GetContainer(), key, start))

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
    
    @abstractmethod
    def _GetSource(self) -> MutableIterableCollectionSource[TItem]:
        """Returns the source that holds what this collection reads."""
        ...

    # The source decides. Over a Python sequence, the copy is kept only if the source is tracked, since a sequence that
    # this collection encapsulates can be written outside the framework; over a list of the framework, it is the copy of
    # that list, which every write of this collection reaches through the list.
    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]: return self._GetSource().GetImmutable(self._GetImmutableProjection)
class ArrayAbstract[TItem, TSequence](ArrayBaseAbstract[TItem, TSequence, IArray[TItem]]):
    def __init__(self) -> None: super().__init__()

class ArrayBase[TItem, TSequence](MutableTupleBase[TItem, TSequence], ArrayAbstract[TItem, TSequence], _ArrayBase[TItem, IArray[TItem]], IReversedArrayViewProvider[TItem], GenericSpecializedConstraint[TSequence, _Sequence[TItem], _MutableSequence[TItem]]):
    def __init__(self, items: MutableIterableCollectionSource[TItem]) -> None:
        def updateReversed(func: IFunction[IArray[TItem]]) -> None: self.__reversed = func
        def updateReadOnly(func: IFunction[ITuple[TItem]]) -> None: self.__readOnly = func
        
        super().__init__(items)

        self.__reversed: IFunction[IArray[TItem]] = self._CreateReversedView(updateReversed) # type: ignore[no-redef]
        self.__readOnly: IFunction[ITuple[TItem]] = self._CreateReadOnlyView(updateReadOnly) # type: ignore[no-redef]

    @final
    def _AsReversed(self) -> IArray[TItem]: return self.__reversed.GetValue()

    @final
    def AsReadOnly(self) -> ITuple[TItem]: return self.__readOnly.GetValue()
class Array[T](ArrayBase[T, _MutableSequence[T]], _Array[T], _IStringableTuple[T], IGenericSpecializedConstraintImplementation[_Sequence[T], _MutableSequence[T]]):
    def __init__(self, items: _MutableSequence[T]|Iterable[T]) -> None: super().__init__(_GetListSource(items))
    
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
    def SliceAt(self, key: slice, start: int = 0) -> IArray[T]: return CreateArray(_GetListSlice(self._GetContainer(), key, start))
class SizedArray[T](Array[T]):
    def __init__(self, length: int, defaultValue: T) -> None: super().__init__(_OwnedListSource([defaultValue] * length))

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

        self.__items: MutableIterableCollectionSource[TItem] = _GetListSource(items)
        self.__reversed: IFunction[TCollection] = self._CreateReversedUpdater(updateReversed) # type: ignore[no-redef]

    @abstractmethod
    def _CreateReversedUpdater(self, updater: Method[IFunction[TCollection]]) -> IFunction[TCollection]:
        ...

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
class ListBase[T](ListAbstract[T], ArrayBaseAbstract[T, _MutableSequence[T], IList[T]], MutableSequence[T], _List[T], IReversedListViewProvider[T], IDefaultMutableSequence[T]):
    def __init__(self, items: _MutableSequence[T]|Iterable[T]|None) -> None:
        def updateReadOnly(func: IFunction[ITuple[T]]) -> None: self.__readOnly = func
        
        super().__init__(items)

        self.__readOnly: IFunction[ITuple[T]] = self._CreateReadOnlyView(updateReadOnly) # type: ignore[no-redef]

        # The registry of a collection of the framework read here holds the registries of this object weakly, so that its writes reach them, and that they leave it once this object is dropped. A Python sequence escapes the framework.
        self._GetSource().TryRegisterMonitor(self._GetCollectionRegistries())

    @final
    def _CreateReversedUpdater(self, updater: Method[IFunction[IList[T]]]) -> IFunction[IList[T]]: return self._CreateReversedView(updater)
    
    @final
    def _GetCollectionMonitors(self) -> IObjectMonitor: return self._GetCollectionRegistries()
    
    @final
    def _Swap(self, x: int, y: int) -> None:
        self._InvalidateViews()
        
        self._SwapDefault(x, y)
    
    @final
    def SliceAt(self, key: slice, start: int = 0) -> IList[T]: return CreateList(_GetListSlice(self._GetContainer(), key, start))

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

@final
class _ListBuilder[TItem, TImmutable](List[TItem], ImmutableBuilderBase[TItem, TImmutable], IListBuilder[TItem, TImmutable]):
    """A list that gathers its items in the given storage, which builds the immutable collection from them."""

    def __init__(self, storage: BuilderStorage[TItem, TImmutable]) -> None:
        super().__init__(_BuilderListSource(storage))

        self.__storage: BuilderStorage[TItem, TImmutable] = storage

    def _GetStorage(self) -> BuilderStorage[TItem, TImmutable]: return self.__storage

class _ISizedListInitializer[T](IInterface):
    def __init__(self) -> None:
        super().__init__()
    
    @abstractmethod
    def GetMaxLength(self) -> int:
        ...
    
    @abstractmethod
    def GetItems(self) -> _MutableSequence[T]|_Sequence[T]|None:
        ...

class _SizedListSequenceInitializer[T](Abstract, _ISizedListInitializer[T]):
    def __init__(self, items: _MutableSequence[T]|_Sequence[T]) -> None:
        super().__init__()

        self.__items: _MutableSequence[T]|_Sequence[T] = items
    
    @final
    def GetItems(self) -> _MutableSequence[T]|_Sequence[T]: return self.__items
    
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
    def __init__(self, length: int, items: _MutableSequence[T]|_Sequence[T]) -> None:
        super().__init__()

        self.__length: int = length
        self.__items: _MutableSequence[T]|_Sequence[T] = items
    
    @final
    def GetMaxLength(self) -> int: return self.__length
    
    @final
    def GetItems(self) -> _MutableSequence[T]|_Sequence[T]: return self.__items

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
        return SizedList(_SizedListLengthInitializer(length))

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

    def __iter__(self) -> Iterator[T]: return _ArrayCollectionValueIterator(self.__values)

def _CreateArray[TItem, TStruct](items: Iterable[TItem], selector: Converter[TItem, TStruct]) -> IArray[TStruct]: return CreateArray(Select(items, selector))

class _ArrayCollection[T](Sequence[T], _ArrayCollectionBase[T], IReversedArrayViewProvider[T], _IStringableTuple[T], IManagedCollection[T], IImmutableProjectionProvider[T]):
    def __init__(self, array: IArray[IStruct[T]]) -> None:
        def updateReversed(func: IFunction[IArray[T]]) -> None: self.__reversed = func
        def updateReadOnly(func: IFunction[ITuple[T]]) -> None: self.__readOnly = func

        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func

        super().__init__()

        self.__array: IArray[IStruct[T]] = array

        self.__reversed: IFunction[IArray[T]] = self._CreateReversedView(updateReversed) # type: ignore[no-redef]
        self.__readOnly: IFunction[ITuple[T]] = self._CreateReadOnlyView(updateReadOnly) # type: ignore[no-redef]

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

        self.__values: Iterable[T] = _ArrayCollectionValueIterable(self._GetItems())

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
        return self.GetCollectionMonitors().GetEnumeratorMonitor()
    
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
    def SliceAt(self, key: slice, start: int = 0) -> IArray[T]: return _ArrayCollection(_CreateArray(self._GetItems().SliceAt(key, start).AsIterable(), lambda item: item.Copy()))
    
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
    def __getitem__(self, index: SupportsIndex|slice) -> T|_Sequence[T]: return self.SliceAt(index).AsSequence() if isinstance(index, slice) else self.GetAt(GetSequenceIndex(index, self.GetCount()))
class ArrayCollection[T](_ArrayCollection[T]):
    def __init__(self, items: Iterable[T]) -> None: super().__init__(_CreateArray(items, Struct))

class ArrayList[T](_ArrayCollection[T]):
    def __init__(self, length: int, func: IFunction[T]) -> None: super().__init__(_CreateArray(range(length), lambda _: Handle(func)))

class SortedList[T: SupportsEqualityAndRichComparison](ListAbstractBase[T, ISortedList[T]], _Sequence[T], _SortedList[T], IImmutableSortedProjectionsProvider[T], IGenericSpecializedConstraintImplementation[_Sequence[T], _MutableSequence[T]]):
    def __init__(self, items: Iterable[T]|None = None) -> None:
        def getItems() -> _IOwnedSortedListSource[T]|None:
            match items:
                case None: return None
                case _IOwnedSortedListSource(): return items
                
                case _: return _OwnedSortedListSource(sorted(items))
        
        super().__init__(getItems())

        # Created once needed, so that building a tuple builds nothing more.
        self.__immutableProjection: IImmutableSortedProjections[T]|None = None

    @final
    def _CreateReversedUpdater(self, updater: Method[IFunction[ISortedList[T]]]) -> IFunction[ISortedList[T]]: return self._CreateReversedView(updater)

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
    
    @overload
    def SliceAt(self, key: slice) -> ISortedList[T]: ...
    @overload
    def SliceAt(self, key: slice, start: int = 0) -> IListBase[T]: ...
    
    @final
    def SliceAt(self, key: slice, start: int = 0) -> IListBase[T]:
        def createSortedList() -> ISortedList[T]: return CreateSortedList(_OwnedSortedListSource(items))

        if start != 0: return CreateList(_GetListSlice(self._GetContainer(), key, start))

        items: _MutableSequence[T] = self._GetContainer()[key]
        step: int|None = key.step

        if step is None or step > 0: return createSortedList()

        items.reverse()

        return createSortedList().AsReversed()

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
    def __getitem__(self, index: SupportsIndex|slice) -> T|_Sequence[T]: return self._GetInnerContainer()[index if isinstance(index, slice) else _index(index)]

@final
class _SortedListBuilder[T: SupportsEqualityAndRichComparison](SortedList[T], ImmutableBuilderBase[T, ImmutableSortedTuple[T]], ISortedListBuilder[T, ImmutableSortedTuple[T]]):
    """A sorted list that gathers its items in a storage, which builds the immutable sorted tuple from them."""

    def __init__(self) -> None:
        storage: BuilderStorage[T, ImmutableSortedTuple[T]] = self._CreateSortedTupleBuilderStorage()

        super().__init__(_BuilderSortedListSource(storage))

        self.__storage: BuilderStorage[T, ImmutableSortedTuple[T]] = storage

    def _GetStorage(self) -> BuilderStorage[T, ImmutableSortedTuple[T]]: return self.__storage

type ValueArray[T] = _ArrayCollection[T]

def CreateTuple[T](items: _Sequence[T]|Iterable[T]) -> ITuple[T]:
    """
    Creates a tuple of the given items.

    Args:
        items: The items to read.

    Returns:
        - A tuple that reads items where they are, and so sees their changes, if they are an ITuple, or a sequence that is not a Python tuple.
        - Otherwise, the immutable tuple that CreateImmutableTuple returns for items.
    """
    return Tuple(items) if IsReadInPlace(items) else CreateImmutableTuple(items)
def MakeTuple[T](*items: T) -> ITuple[T]:
    return CreateTuple(items)

def CreateEquatableTuple[T: EquatableProtocol](items: _Sequence[T]|Iterable[T], copyIfNotTuple: bool = False) -> IEquatableTuple[T]:
    """
    Creates a tuple that compares by the given items.

    Args:
        items: The items to read.
        copyIfNotTuple: Whether to copy items into a tuple whatever they are, unless they are a tuple already, so that the tuple returned is immutable.

    Returns:
        - A tuple that reads items where they are, and so sees their changes, if copyIfNotTuple is False, and if items are an ITuple, or a sequence that is not a Python tuple.
        - Otherwise, the immutable equatable tuple that CreateImmutableEquatableTuple returns for items.
    """
    return EquatableTuple(items) if not copyIfNotTuple and IsReadInPlace(items) else CreateImmutableEquatableTuple(items)
def MakeEquatableTuple[T: EquatableProtocol](*items: T) -> IEquatableTuple[T]:
    return CreateEquatableTuple(items)

__emptyHashableTuple: IHashableTuple[Any] = HashableTuple(())

def GetEmptyHashableTuple[T: HashableProtocol]() -> IHashableTuple[T]: # pyright: ignore[reportInvalidTypeVarUse]
    """
    Gets the hashable tuple that has no items.

    Returns:
        The empty hashable tuple, which is the same object at each call.
    """
    return __emptyHashableTuple

def CreateHashableTuple[T: HashableProtocol](items: _Sequence[T]|Iterable[T]) -> IHashableTuple[T]:
    """
    Creates a hashable tuple of the given items.

    Args:
        items: The items, shared if they are a Python tuple, and copied otherwise.

    Returns:
        - The tuple that GetEmptyHashableTuple returns, if there is no item.
        - Otherwise, a new hashable tuple of items.
    """
    values: ReadOnlyArray[T] = CreateImmutableSequence(items)

    return HashableTuple(values) if len(values) > 0 else GetEmptyHashableTuple()
def MakeHashableTuple[T: HashableProtocol](*items: T) -> IHashableTuple[T]:
    return CreateHashableTuple(items)

def CreateArray[T](items: _MutableSequence[T]|Iterable[T]) -> IArray[T]:
    return Array(items)
def MakeArray[T](*items: T) -> IArray[T]:
    return CreateArray(items)

def CreateList[T](items: _MutableSequence[T]|Iterable[T]|None = None) -> IList[T]:
    return List(items)
def MakeList[T](*items: T) -> IList[T]:
    return CreateList(items)

def CreateSizedList[T](items: _MutableSequence[T]|_Sequence[T]) -> ISizedList[T]:
    return SizedList(_SizedListSequenceInitializer(items))
def TryCreateSizedList[T](length: int, items: _MutableSequence[T]|_Sequence[T]|None) -> ISizedList[T]|None:
    return SizedList[T].Create(length) if items is None else (None if length < len(items) else SizedList(_SizedListInitializer(length, items)))

def MakeSizedList[T](*items: T) -> ISizedList[T]:
    return CreateSizedList(items)

def CreateListBuilder[T]() -> IListBuilder[T, ImmutableTuple[T]]:
    """
    Creates a list that builds an immutable tuple from its items.

    Returns:
        An empty list.
    """
    return _ListBuilder(CreateTupleBuilderStorage())
def CreateEquatableListBuilder[T: EquatableProtocol]() -> IListBuilder[T, ImmutableEquatableTuple[T]]:
    """
    Creates a list that builds from its items an immutable tuple that compares by them.

    Returns:
        An empty list.
    """
    return _ListBuilder(CreateEquatableTupleBuilderStorage())
def CreateSortedListBuilder[T: SupportsEqualityAndRichComparison]() -> ISortedListBuilder[T, ImmutableSortedTuple[T]]:
    """
    Creates a sorted list that builds an immutable sorted tuple from its items.

    Returns:
        An empty list.
    """
    return _SortedListBuilder()

def CreateArrayCollection[T](items: Iterable[T]) -> IArray[T]:
    return ArrayCollection(items)
def MakeArrayCollection[T](*items: T) -> IArray[T]:
    return CreateArrayCollection(items)

def CreateArrayList[T](length: int, func: IFunction[T]) -> IArray[T]:
    return ArrayList(length, func)

def CreateSortedList[T: SupportsEqualityAndRichComparison](items: Iterable[T]) -> ISortedList[T]:
    return SortedList(items)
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
def GetSizedList[T](items: ISizedList[T]|_MutableSequence[T]|_Sequence[T]) -> ISizedList[T]:
    return items if isinstance(items, ISizedList) else CreateSizedList(items)
def GetSortedList[T: SupportsEqualityAndRichComparison](items: ISortedList[T]|Iterable[T]) -> ISortedList[T]:
    return items if isinstance(items, ISortedList) else CreateSortedList(items)