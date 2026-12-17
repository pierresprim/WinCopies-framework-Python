from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Sequence as SequenceBase
from typing import overload, final, SupportsIndex



from WinCopies import IInterface, Abstract

from WinCopies.Collections.Abstraction.Enumeration import TryCreateEnumerator, TryCreateResumableEnumerator
from WinCopies.Collections.Abstraction.Selection.Enumeration import CreateCountableEnumerable
from WinCopies.Collections.Range import SetItems
from WinCopies.Collections.Core import Mutability, IIndexableCollectionBase, IAbstractionWriteOnlyIndexable, IGetter, ISetter, ISwappable, ISortedTupleBase, Tuple as _Tuple, Array as _Array, List as _List, SortedList as _SortedList
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider, ILinkedCursorProvider
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider, ICursorProvider
from WinCopies.Collections.Core.Enumeration import TupleEnumerator, ResumableTupleEnumerator, ResumableEnumeratorRegistry
from WinCopies.Collections.Enumeration.Core import IInvalidatableEnumeratorBase, ICountableEnumerable, IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions import (ICollectionViewMonitor, IEquatableCollectionViewMonitor, IHashableCollectionViewMonitor, ISortedCollectionViewMonitor,
                                              ICollectionMonitors, ICollectionMonitorsProvider, IRevocableViewMonitor, ICollection,
                                              ITupleBase as ITupleAbstract, ITuple, IEquatableTuple, IHashableTuple, ISortedTuple,
                                              IArray,
                                              IListBase, IList, ISortedList, ISortedListCollection,
                                              CollectionViewMonitor, EquatableCollectionViewMonitor, SortedCollectionViewMonitor,
                                              ImmutableTuple, ImmutableEquatableTuple, ImmutableSortedTuple,
                                              SequenceAbstract, MutableSequenceAbstract, Sequence, MutableSequence,
                                              GetViewString, GetImmutableView, AreTuplesEqual, GetTupleHash,
                                              GetEnumerator, GetResumableEnumerator,
                                              CreateImmutableTuple, CreateImmutableEquatableTuple)
from WinCopies.Collections.Extensions.Revocable import IRevocableViewRegistry, RevocableViewRegistry
from WinCopies.Collections.Generation import IRemovable
from WinCopies.Collections.Registry import IActivatableMonitor
from WinCopies.Collections.Registry.Core import ActivatableMonitor
from WinCopies.Collections.Registry.Collection import ICollection as _ICollection, IManagedTuple, IManagedCollection as _IManagedCollection
from WinCopies.Collections.Registry.Collection.Indexable import IResumableEnumeratorMonitor, ICollectionRegistries as _ICollectionRegistries, MonitorsBase, CollectionRegistriesBase, IResumableEnumeratorRegistry
from WinCopies.Collections.Iteration.Extensions import Reverse
from WinCopies.Collections.ObjectModel import ReadOnlyCollection, ReadOnlyEquatableCollection, SortedCollection as SortedCollectionBase, FixedSizeCollection
from WinCopies.Collections.Util import FindIndex, FindLastIndex, ReverseIndexFromLast, ReverseFoundIndex, GetSequenceIndex, GetSequenceInsertionIndex

from WinCopies.Typing import INullable, GetNullable, GetNullValue
from WinCopies.Typing.Comparison import INotHashableValue, EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Method, Function, Converter, NullableConverter, EqualityComparison, IndexedValueFunction, IFunction, ValueFunctionUpdater
from WinCopies.Typing.Generic import IGenericConstraint, GenericConstraint, GenericSpecializedConstraint, IGenericConstraintImplementation, IGenericSpecializedConstraintImplementation
from WinCopies.Typing.Object import IWeakReferenceBase, IUpdatableWeakReference, UpdatableWeakReference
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
    def _TryGetEnumeratorMonitor(self) -> IResumableEnumeratorMonitor|None:
        collectionMonitors: ICollectionMonitors|None = self.TryGetCollectionMonitors()
        
        return None if collectionMonitors is None else collectionMonitors.GetEnumeratorMonitor()
    
    @final
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None: return self._GetInnerContainer().TryGetCollectionMonitors()
    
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

        self.__func: Function[ITuple[T]] = (lambda: self) if items.IsImmutable() else CollectionViewMonitor[T](self).GetImmutableView
    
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
    
    def _GetValue(self) -> ITuple[T]: return _ReversedTuple[T](self.__array)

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

        self.__func: Function[ISortedTuple[T]] = (lambda: self) if items.IsImmutable() else SortedCollectionViewMonitor[T](self).GetImmutableView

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
    
    def _GetValue(self) -> ISortedTuple[T]: return _ReversedSortedTuple[T](self.__array)

class _IReadOnlyTuple[TItem, TList](ITuple[TItem], GenericConstraint[TList, ITuple[TItem]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None: return self._GetInnerContainer().TryGetCollectionMonitors()
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    @final
    def TryGetSourceMutability(self) -> Mutability: return self._GetInnerContainer().GetSourceMutability()
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]|None: return TryCreateEnumerator(self._GetInnerContainer().TryGetEnumerator())
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[TItem]|None: return TryCreateResumableEnumerator(self._GetInnerContainer().TryGetResumableEnumerator())

class _IReadOnlyEquatableTuple[TItem, TList](_IReadOnlyTuple[TItem, TList], IEquatableTuple[TItem], GenericSpecializedConstraint[TList, ITuple[TItem], IEquatableTuple[TItem]]):
    def __init__(self) -> None: super().__init__()

    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]: return self._GetSpecializedContainer().ToImmutable()
    @final
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[TItem]: return self._GetSpecializedContainer().ToImmutableEquatable()

    @final
    def AsImmutable(self) -> IEquatableTuple[TItem]: return self._GetSpecializedContainer().AsImmutable()

@final
class _ReadOnlyTuple[T](ReadOnlyCollection[T], _IReadOnlyTuple[T, ITuple[T]], IReadOnlyCursorProvider[T]):
    def __init__(self, items: ITuple[T]) -> None:
        def updateReversed(func: IFunction[ITuple[T]]) -> None: self.__reversed = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__reversed: IFunction[ITuple[T]] = _ReversedTupleUpdater[T](self, updateReversed) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    def AsReversed(self) -> ITuple[T]: return self.__reversed.GetValue()
    
    def AsReadOnly(self) -> ITuple[T]: return self

    def AsImmutable(self) -> ITuple[T]: return self._GetInnerContainer().AsImmutable()
    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetInnerContainer().ToImmutable()
@final
class _ReadOnlyEquatableTuple[T](ReadOnlyEquatableCollection[T], _IReadOnlyEquatableTuple[T, IEquatableTuple[T]], IReadOnlyCursorProvider[T]):
    def __init__(self, items: IEquatableTuple[T]) -> None:
        def updateReversed(func: IFunction[IEquatableTuple[T]]) -> None: self.__reversed = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__reversed: IFunction[IEquatableTuple[T]] = _ReversedEquatableTupleUpdater[T](self, updateReversed) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider

    def _AsSpecialized(self, container: IEquatableTuple[T]) -> IEquatableTuple[T]: return container

    def Equals(self, item: object) -> bool: return AreTuplesEqual(self, item)
    
    def AsReversed(self) -> IEquatableTuple[T]: return self.__reversed.GetValue()
    
    def AsReadOnly(self) -> IEquatableTuple[T]: return self

@final
class _ReadOnlySortedTuple[T: SupportsEqualityAndRichComparison](SortedCollectionBase[T], _IReadOnlyTuple[T, ISortedTuple[T]], IReadOnlyCursorProvider[T]):
    def __init__(self, items: ISortedList[T]) -> None:
        def updateReversed(func: IFunction[ISortedTuple[T]]) -> None: self.__reversed = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__reversed: IFunction[ISortedTuple[T]] = _ReversedSortedTupleUpdater[T](self, updateReversed) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable()
    def ToImmutableSorted(self) -> ImmutableSortedTuple[T]: return self._GetContainer().ToImmutableSorted()
    
    def TryBisect(self, item: T, right: bool = False) -> DualValueBool[int]: return self._GetContainer().TryBisect(item, right)
    def TryBisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[T, U], right: bool = False) -> DualValueBool[int]: return self._GetContainer().TryBisectWithKey(item, converter, right)
    
    def AsReversed(self) -> ISortedTuple[T]: return self.__reversed.GetValue()
    
    def AsReadOnly(self) -> ISortedTuple[T]: return self

    def AsImmutable(self) -> ISortedTuple[T]: return self._GetContainer().AsImmutable()

class GetterBase[TKey, TValue](Abstract, IGetter[TKey, TValue]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def _GetAt(self, key: TKey) -> TValue:
        ...
    
    @final
    def TryGetValue(self, key: TKey) -> INullable[TValue]: return GetNullable(self._GetAt(key)) if self.ContainsKey(key) else GetNullValue()
class SetterBase[TKey, TValue](Abstract, ISetter[TKey, TValue]):
    def __init__(self) -> None: super().__init__()
    
    # The hook answers whether the write happened, which only it can know: a container may
    # hold an invariant over its content that this value would break at this position, and
    # the unicity of an ordered set is one. Declared -> None, it could not say so, and the
    # refusal was lost here -- TrySetAt reporting that the key exists, and SetAt, whose whole
    # contract is to write or raise, doing neither.
    @abstractmethod
    def _SetAt(self, key: TKey, value: TValue, throwOnError: bool) -> bool:
        ...
    
    # The two refusals compose, and each belongs to the one that knows it: the key to this
    # layer, the value to the container. The short circuit also keeps the hook from ever
    # being called on an absent key.
    @final
    def _TrySetAt(self, key: TKey, value: TValue, throwOnError: bool) -> bool|None:
        if self.ContainsKey(key): return self._SetAt(key, value, throwOnError)

        if throwOnError: self._ThrowKeyNotFoundError(key)
        
        return None

class KeyableBase[TKey, TValue](GetterBase[TKey, TValue], SetterBase[TKey, TValue]):
    def __init__(self) -> None: super().__init__()

class TupleAbstractBase[T](GetterBase[int, T], _Tuple[T], ITuple[T]):
    def __init__(self) -> None: super().__init__()
class TupleAbstract[T](TupleAbstractBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return FindIndex(self.AsSequence(), item, predicate)
    @final
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return FindLastIndex(self.AsSequence(), item, predicate)

class IImmutableTupleReferenceAbstract[T](IWeakReferenceBase[T]):
    """
    Holds weakly one form of immutable tuple that a collection returned, for the monitor that keeps the immutable tuples of the collection.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def IsActive(self) -> bool:
        """
        Tells whether this reference was given an immutable tuple since it was last reset, whether that tuple is still alive or not.

        The monitor that holds this reference stays active while it is, so that the next write of the collection resets it.

        Returns:
            True if this reference was given an immutable tuple since it was last reset, False otherwise."""
        ...
    
    @abstractmethod
    def Reset(self) -> None:
        """
        Makes this reference hold no immutable tuple, so that the next request creates a new one."""
        ...
class IImmutableTupleReferenceBase[TItem, TImmutable](IImmutableTupleReferenceAbstract[TImmutable]):
    """
    A reference to one form of immutable tuple, which creates it from the items that it is given.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def Update(self, items: Iterable[TItem]) -> TImmutable:
        """
        Creates the immutable tuple from the given items, and holds it in place of the one that this reference held.

        Args:
            items: The items of the immutable tuple.

        Returns:
            The immutable tuple created."""
        ...
class ImmutableTupleReferenceAbstract[T](Abstract, IImmutableTupleReferenceAbstract[T]):
    """
    Holds an immutable tuple through an UpdatableWeakReference.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__reference: IUpdatableWeakReference[T] = UpdatableWeakReference[T]()

    @final
    def _SetValue(self, value: T) -> T|None:
        """
        Makes this reference hold an immutable tuple weakly, in place of the one it held.

        Args:
            value: The immutable tuple to hold.

        Returns:
            - The immutable tuple that this reference held before, if it was still alive.
            - None otherwise.
        """
        return self.__reference.SetValue(value)

    @final
    def IsActive(self) -> bool: return self.__reference.HasReference()

    @final
    def TryGetValue(self) -> T|None: return self.__reference.TryGetValue()
    
    @final
    def Reset(self) -> None: self.__reference.UnsetValue()
class ImmutableTupleReferenceBase[TItem, TImmutable](ImmutableTupleReferenceAbstract[TImmutable], IImmutableTupleReferenceBase[TItem, TImmutable]):
    """
    Holds an immutable tuple, which a derived class creates from the items given to Update.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _CreateImmutableTuple(self, items: Iterable[TItem]) -> TImmutable:
        """
        Creates the immutable tuple that Update holds.

        Args:
            items: The items of the immutable tuple.

        Returns:
            The immutable tuple created."""
        ...

    @final
    def Update(self, items: Iterable[TItem]) -> TImmutable:
        result: TImmutable = self._CreateImmutableTuple(items)

        self._SetValue(result)

        return result

class IImmutableTupleReference[T](IImmutableTupleReferenceBase[T, ImmutableTuple[T]]):
    """
    A reference to the ImmutableTuple that a collection returned from ToImmutable.
    """
    def __init__(self) -> None: super().__init__()
class ImmutableTupleReference[T](ImmutableTupleReferenceBase[T, ImmutableTuple[T]], IImmutableTupleReference[T]):
    """
    Holds the ImmutableTuple that a collection returned from ToImmutable, and creates it through CreateImmutableTuple.
    """
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateImmutableTuple(self, items: Iterable[T]) -> ImmutableTuple[T]: return CreateImmutableTuple(items)

class IImmutableEquatableTupleReference[T](IImmutableTupleReferenceBase[T, ImmutableEquatableTuple[T]]):
    """
    A reference to the ImmutableEquatableTuple that a collection returned from ToImmutableEquatable.
    """
    def __init__(self) -> None: super().__init__()
class ImmutableEquatableTupleReference[T](ImmutableTupleReferenceBase[T, ImmutableEquatableTuple[T]], IImmutableEquatableTupleReference[T]):
    """
    Holds the ImmutableEquatableTuple that a collection returned from ToImmutableEquatable, and creates it through CreateImmutableEquatableTuple.
    """
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateImmutableTuple(self, items: Iterable[T]) -> ImmutableEquatableTuple[T]: return CreateImmutableEquatableTuple(items)

class IImmutableCollectionReference[T](IImmutableTupleReferenceAbstract[T]):
    """
    A reference to one form of immutable tuple that only its collection can create, such as an immutable sorted tuple, which only a collection sorted by construction may build: the reference creates it without being given the items.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def Update(self) -> T:
        """
        Creates the immutable tuple, and holds it in place of the one that this reference held.

        Returns:
            The immutable tuple created."""
        ...
class ImmutableCollectionReference[T](ImmutableTupleReferenceAbstract[T], IImmutableCollectionReference[T]):
    """
    Holds an immutable tuple, which a derived class creates for Update.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _CreateImmutableTuple(self) -> T:
        """
        Creates the immutable tuple that Update holds.

        Returns:
            The immutable tuple created."""
        ...

    @final
    def Update(self) -> T:
        result: T = self._CreateImmutableTuple()

        self._SetValue(result)

        return result

class IImmutableSortedTupleReference[T: SupportsEqualityAndRichComparison](IImmutableCollectionReference[ImmutableSortedTuple[T]]):
    """
    A reference to the ImmutableSortedTuple that a sorted collection returned from ToImmutableSorted.
    """
    def __init__(self) -> None: super().__init__()
class ImmutableSortedTupleReference[T: SupportsEqualityAndRichComparison](ImmutableCollectionReference[ImmutableSortedTuple[T]], IImmutableSortedTupleReference[T]):
    """
    Holds the ImmutableSortedTuple that a sorted collection returned from ToImmutableSorted, and creates it through the function that the collection gives.

    Args:
        func: Creates the immutable sorted tuple, as a copy of the collection.
    """
    def __init__(self, func: Function[ImmutableSortedTuple[T]]) -> None:
        super().__init__()

        self.__func: Function[ImmutableSortedTuple[T]] = func

    @final
    def _CreateImmutableTuple(self) -> ImmutableSortedTuple[T]: return self.__func()

class ImmutableProjectionBase(ActivatableMonitor):
    """
    Keeps the immutable tuples that a collection returned, so that the next calls return the same tuples for as long as the collection does not change.

    Each tuple is held weakly: once nobody holds it, the next call creates a new one. The collection registers this monitor among its collection monitors when it creates it, if it has some, so that every write they see empties it. A collection without collection monitors does not change, and this monitor is never emptied.

    A derived class keeps one form of immutable tuple, as ImmutableProjection and ImmutableEquatableProjection do, or the plain form and another, as ImmutableEquatableProjections and ImmutableSortedProjections do.
    """
    def __init__(self) -> None: super().__init__()
    
    @final
    def _Get[TItem, TImmutable](self, reference: IImmutableTupleReferenceBase[TItem, TImmutable], items: Iterable[TItem]) -> TImmutable:
        """
        Returns the immutable tuple that a reference holds, or creates it from the given items if the reference holds none, and then makes this monitor active.

        The items are given at each call, whether the tuple is created or not: building them must cost next to nothing, and read none of them.

        Args:
            reference: The reference to the immutable tuple of a form.
            items: The items of the immutable tuple, read only if it is created.

        Returns:
            The immutable tuple that reference holds, or the one created.
        """
        item: TImmutable|None = reference.TryGetValue()

        if item is None:
            item = reference.Update(items)

            self._Activate()
        
        return item
    @final
    def _GetCollection[T](self, reference: IImmutableCollectionReference[T]) -> T:
        """
        Returns the immutable tuple that a reference holds, or has the reference create it if it holds none, and then makes this monitor active. It serves the forms that only their collection can create, as _Get serves the others.

        Args:
            reference: The reference to the immutable tuple of a form.

        Returns:
            The immutable tuple that reference holds, or the one created.
        """
        item: T|None = reference.TryGetValue()

        if item is None:
            item = reference.Update()

            self._Activate()
        
        return item

class IImmutableProjection[T](IActivatableMonitor):
    """
    The monitor that keeps the immutable tuple that a collection returned from ToImmutable, and that every write seen by the collection monitors of that collection empties.
    """
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetImmutable(self, items: Iterable[T]) -> ImmutableTuple[T]:
        """
        Returns the immutable tuple that this monitor keeps, or creates it from the given items if this monitor keeps none.

        Args:
            items: The items of the collection, read only if the tuple is created, and cheap to build, since they are given at each call.

        Returns:
            The immutable tuple that this monitor keeps, or the one created."""
        ...
class IImmutableEquatableProjections[T](IImmutableProjection[T]):
    """
    The monitor that keeps the immutable tuple and the immutable equatable tuple that an equatable collection returned.
    """
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetImmutableEquatable(self, items: Iterable[T]) -> ImmutableEquatableTuple[T]:
        """
        Returns the immutable equatable tuple that this monitor keeps, or creates it from the given items if this monitor keeps none.

        Args:
            items: The items of the collection, read only if the tuple is created, and cheap to build, since they are given at each call.

        Returns:
            The immutable equatable tuple that this monitor keeps, or the one created."""
        ...

class IImmutableSortedProjections[T: SupportsEqualityAndRichComparison](IImmutableProjection[T]):
    """
    The monitor that keeps the immutable tuple and the immutable sorted tuple that a sorted collection returned.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableSorted(self) -> ImmutableSortedTuple[T]:
        """
        Returns the immutable sorted tuple that this monitor keeps, or has its reference create it if this monitor keeps none.

        Returns:
            The immutable sorted tuple that this monitor keeps, or the one created."""
        ...

class ImmutableProjection[T](ImmutableProjectionBase, IImmutableProjection[T]):
    """
    Keeps the immutable tuple that a collection returned from ToImmutable, as ImmutableProjectionBase describes.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__immutable: IImmutableTupleReference[T] = ImmutableTupleReference[T]()
    
    @final
    def GetImmutable(self, items: Iterable[T]) -> ImmutableTuple[T]: return self._Get(self.__immutable, items)
    
    def IsActive(self) -> bool: return self.__immutable.IsActive()
    def InvalidateObjects(self) -> None: self.__immutable.Reset()
class ImmutableEquatableProjections[T: EquatableProtocol](ImmutableProjection[T], IImmutableEquatableProjections[T]):
    """
    Keeps the immutable tuple and the immutable equatable tuple that an equatable collection returned from ToImmutable and ToImmutableEquatable, as ImmutableProjectionBase describes.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__immutableEquatable: IImmutableEquatableTupleReference[T] = ImmutableEquatableTupleReference[T]()
    
    @final
    def GetImmutableEquatable(self, items: Iterable[T]) -> ImmutableEquatableTuple[T]: return self._Get(self.__immutableEquatable, items)
    
    def IsActive(self) -> bool: return super().IsActive() or self.__immutableEquatable.IsActive()
    def InvalidateObjects(self) -> None:
        super().InvalidateObjects()

        self.__immutableEquatable.Reset()

class ImmutableSortedProjectionsBase[T: SupportsEqualityAndRichComparison](ImmutableProjection[T], IImmutableSortedProjections[T]):
    """
    Keeps the immutable tuple and the immutable sorted tuple that a sorted collection returned from ToImmutable and ToImmutableSorted, as ImmutableProjectionBase describes.

    A derived class gives the reference to the immutable sorted tuple, which creates it.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__immutableSorted: IImmutableSortedTupleReference[T] = self._CreateReference()

    @abstractmethod
    def _CreateReference(self) -> IImmutableSortedTupleReference[T]:
        """
        Creates the reference to the immutable sorted tuple. The constructor of this class calls it, so a derived class sets beforehand the state that it reads, or it raises AttributeError.

        Returns:
            The reference created."""
        ...
    
    @final
    def GetImmutableSorted(self) -> ImmutableSortedTuple[T]: return self._GetCollection(self.__immutableSorted)
    
    def IsActive(self) -> bool: return super().IsActive() or self.__immutableSorted.IsActive()
    def InvalidateObjects(self) -> None:
        super().InvalidateObjects()

        self.__immutableSorted.Reset()
class ImmutableSortedProjections[T: SupportsEqualityAndRichComparison](ImmutableSortedProjectionsBase[T]):
    """
    Keeps the immutable tuples of a sorted collection, whose immutable sorted tuple is created through the function that the collection gives.

    Args:
        func: Creates the immutable sorted tuple, as a copy of the collection.
    """
    def __init__(self, func: Function[ImmutableSortedTuple[T]]) -> None:
        self.__func: Function[ImmutableSortedTuple[T]] = func

        super().__init__()

    @final
    def _CreateReference(self) -> IImmutableSortedTupleReference[T]: return ImmutableSortedTupleReference[T](self.__func)

class IImmutableEquatableProjection[T](IActivatableMonitor):
    """
    The monitor that keeps the immutable equatable tuple of an equatable collection whose ToImmutable returns the immutable tuple of another collection, which keeps it.
    """
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetImmutableEquatable(self, items: Iterable[T]) -> ImmutableEquatableTuple[T]:
        """
        Returns the immutable equatable tuple that this monitor keeps, or creates it from the given items if this monitor keeps none.

        Args:
            items: The items of the collection, read only if the tuple is created, and cheap to build, since they are given at each call.

        Returns:
            The immutable equatable tuple that this monitor keeps, or the one created."""
        ...
class ImmutableEquatableProjection[T: EquatableProtocol](ImmutableProjectionBase, IImmutableEquatableProjection[T]):
    """
    Keeps the immutable equatable tuple that an equatable collection returned from ToImmutableEquatable, as ImmutableProjectionBase describes, for a collection whose ToImmutable returns the immutable tuple of another collection, which keeps it.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__immutableEquatable: IImmutableEquatableTupleReference[T] = ImmutableEquatableTupleReference[T]()
    
    @final
    def GetImmutableEquatable(self, items: Iterable[T]) -> ImmutableEquatableTuple[T]: return self._Get(self.__immutableEquatable, items)
    
    def IsActive(self) -> bool: return self.__immutableEquatable.IsActive()
    def InvalidateObjects(self) -> None: self.__immutableEquatable.Reset()

class IImmutableProjectionProviderBase[T: IActivatableMonitor](ICollectionMonitorsProvider):
    """
    Provides a collection with the monitor that keeps the immutable tuples that it returned, created at the first call of _GetImmutableProjection.

    The collection stores the monitor in a field of its own, typed by the variant of the monitor, which holds None until the monitor is created, so that building the collection builds nothing more. A derived interface creates the monitor of its variant.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetImmutableProjectionOverride(self) -> T|None:
        """
        Returns the monitor that this collection stores.

        Returns:
            - The monitor that this collection stores.
            - None: the monitor has not been created yet."""
        ...
    @abstractmethod
    def _CreateImmutableProjectionOverride(self) -> T:
        """
        Creates the monitor of the variant of this provider, which _CreateImmutableProjection then registers and stores.

        Returns:
            The monitor created."""
        ...

    @final
    def _GetImmutableProjection(self) -> T:
        """
        Returns the monitor that keeps the immutable tuples of this collection, and creates it, through _CreateImmutableProjection, on the first call.

        A collection calls it only if its copy can never be outdated while it is kept. One that reads a source whose changes its collection monitors may not see, such as an abstractor over a modifiable sequence, or a tuple that reads a modifiable container, copies at each call instead.

        Returns:
            The monitor that keeps the immutable tuples of this collection.
        """
        projection: T|None = self._GetImmutableProjectionOverride()

        return self._CreateImmutableProjection() if projection is None else projection
    @abstractmethod
    def _SetImmutableProjection(self, projection: T) -> None:
        """
        Stores the monitor that keeps the immutable tuples of this collection. Only _CreateImmutableProjection calls it, once, after it registered the monitor.

        Args:
            projection: The monitor to store."""
        ...

    @final
    def _CreateImmutableProjection(self) -> T:
        """
        Creates the monitor that keeps the immutable tuples of this collection, through _CreateImmutableProjectionOverride, registers it weakly among the collection monitors of this collection, if it has some, then stores it through _SetImmutableProjection.

        _GetImmutableProjection calls it once. The monitor is stored only once it is registered, so that a registration that fails stores nothing.

        Returns:
            The monitor created.
        """
        projection: T = self._CreateImmutableProjectionOverride()

        monitors: ICollectionMonitors|None = self.TryGetCollectionMonitors()

        if monitors is not None: monitors.RegisterMonitor(projection)

        self._SetImmutableProjection(projection)

        return projection

class IImmutableProjectionProvider[T](IImmutableProjectionProviderBase[IImmutableProjection[T]]):
    """
    Provides the monitor of a collection that returns the plain form of immutable tuple only, an ImmutableProjection.
    """
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateImmutableProjectionOverride(self) -> IImmutableProjection[T]: return ImmutableProjection[T]()
class IImmutableEquatableProjectionsProvider[T](IImmutableProjectionProviderBase[IImmutableEquatableProjections[T]]):
    """
    Provides the monitor of an equatable collection, an ImmutableEquatableProjections, which keeps the plain and the equatable forms of immutable tuple.
    """
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateImmutableProjectionOverride(self) -> IImmutableEquatableProjections[T]: return ImmutableEquatableProjections[T]()

class IImmutableSortedProjectionsProvider[T: SupportsEqualityAndRichComparison](IImmutableProjectionProviderBase[IImmutableSortedProjections[T]]):
    """
    Provides the monitor of a sorted collection, an ImmutableSortedProjections, which keeps the plain and the sorted forms of immutable tuple, and creates the sorted one through the function that the collection gives.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetImmutableSortedTupleProvider(self) -> Function[ImmutableSortedTuple[T]]:
        """
        Returns the function that creates the immutable sorted tuple of this collection, as a copy of it, which only a collection sorted by construction can create.

        Returns:
            The function that creates the immutable sorted tuple of this collection."""
        ...

    @final
    def _CreateImmutableProjectionOverride(self) -> IImmutableSortedProjections[T]: return ImmutableSortedProjections[T](self._GetImmutableSortedTupleProvider())

class IImmutableEquatableProjectionProvider[T](IImmutableProjectionProviderBase[IImmutableEquatableProjection[T]]):
    """
    Provides the monitor of an equatable collection whose ToImmutable returns the immutable tuple of another collection, an ImmutableEquatableProjection, which keeps the equatable form of immutable tuple only.
    """
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateImmutableProjectionOverride(self) -> IImmutableEquatableProjection[T]: return ImmutableEquatableProjection[T]()

class ITupleBase[T](ITupleAbstract[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetCollectionViewMonitor(self) -> ICollectionViewMonitor[T]|None:
        """
        Returns the view monitor through which AsImmutable gets the immutable view of this tuple, or None for a tuple that is its own immutable view.

        An implementation returns None only for a tuple whose IsImmutable returns True, and which stays so for its whole lifetime. Otherwise an AsImmutable that relies on this method, through GetImmutableView, raises NotSupportedError, which reveals an implementation error.

        Returns:
            - The view monitor of this tuple.
            - None: this tuple is immutable, and is its own immutable view."""
        ...
class IArrayBase[T](ITupleBase[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetCollectionViewMonitor(self) -> ICollectionViewMonitor[T]:
        """
        Returns the view monitor through which AsImmutable gets the immutable view of this array.

        An array, or a list, can be written through its own methods, so it always has one.

        Returns:
            The view monitor of this array."""
        ...

class ICollectionRegistries(_ICollectionRegistries):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsMonitors(self) -> ICollectionMonitors:
        ...
    
    @abstractmethod
    def GetRevocableViewRegistry(self) -> IRevocableViewRegistry:
        ...

class IManagedCollectionAbstract[T](ITupleAbstract[T], _ICollection[ICollectionRegistries]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _RegisterMonitor[U](self, container: ITuple[U]) -> None:
        ...
    @abstractmethod
    def _RegisterObject[U](self, container: ITuple[U]) -> None:
        ...
class IManagedCollectionBase[T](ITupleBase[T], IManagedCollectionAbstract[T], IManagedTuple[ICollectionRegistries]):
    def __init__(self) -> None: super().__init__()

    def __Register[U](self, container: ITuple[U], collectionRegistries: ICollectionRegistries, registrar: Converter[ICollectionMonitors, NullableConverter[IActivatableMonitor, IRemovable]]) -> None:
        collectionMonitors: ICollectionMonitors|None = container.TryGetCollectionMonitors()
        
        if collectionMonitors is not None: registrar(collectionMonitors)(collectionRegistries)
    
    @final
    def _RegisterMonitor[U](self, container: ITuple[U]) -> None:
        collectionRegistries: ICollectionRegistries|None = self._GetCollectionRegistries()

        if collectionRegistries is not None: self.__Register(container, collectionRegistries, lambda collectionMonitors: collectionMonitors.RegisterMonitor)
    @final
    def _RegisterObject[U](self, container: ITuple[U]) -> None:
        collectionRegistries: ICollectionRegistries|None = self._GetCollectionRegistries()

        if collectionRegistries is not None: self.__Register(container, collectionRegistries, lambda collectionMonitors: collectionMonitors.RegisterObject)
    
    @final
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None:
        collectionRegistries: ICollectionRegistries|None = self._GetCollectionRegistries()

        return None if collectionRegistries is None else collectionRegistries.AsMonitors()
class IManagedCollection[T](IArrayBase[T], _IManagedCollection[ICollectionRegistries], IManagedCollectionAbstract[T]):
    def __init__(self) -> None: super().__init__()

    def __Register[U](self, container: ITuple[U], registrar: Converter[ICollectionMonitors, NullableConverter[IActivatableMonitor, IRemovable]]) -> None:
        collectionMonitors: ICollectionMonitors|None = container.TryGetCollectionMonitors()
        
        if collectionMonitors is not None: registrar(collectionMonitors)(self._GetCollectionRegistries())
    
    @final
    def _RegisterMonitor[U](self, container: ITuple[U]) -> None:
        self.__Register(container, lambda collectionMonitors: collectionMonitors.RegisterMonitor)
    @final
    def _RegisterObject[U](self, container: ITuple[U]) -> None:
        self.__Register(container, lambda collectionMonitors: collectionMonitors.RegisterObject)
    
    @final
    def TryGetCollectionMonitors(self) -> ICollectionMonitors: return self._GetCollectionRegistries().AsMonitors()

class _TupleBase[T](TupleAbstractBase[T], IManagedCollectionBase[T]):
    def __init__(self) -> None: super().__init__()

    def __RegisterEnumerator[U: IInvalidatableEnumeratorBase](self, enumerator: U) -> U:
        collectionRegistries: ICollectionRegistries|None = self._GetCollectionRegistries()

        if collectionRegistries is None: return enumerator

        collectionRegistries.GetEnumeratorRegistry().RegisterEnumerator(enumerator)

        return enumerator
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]: return self.__RegisterEnumerator(TupleEnumerator[T](self))
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]: return self.__RegisterEnumerator(ResumableTupleEnumerator[T](self))
class TupleBase[T](_TupleBase[T], TupleAbstract[T]):
    def __init__(self) -> None: super().__init__()

class _ArrayAbstract[T](TupleAbstractBase[T], IManagedCollection[T]):
    def __init__(self) -> None: super().__init__()

    def __RegisterEnumerator[U: IInvalidatableEnumeratorBase](self, enumerator: U) -> U:
        self._GetCollectionRegistries().GetEnumeratorRegistry().RegisterEnumerator(enumerator)

        return enumerator
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]: return self.__RegisterEnumerator(TupleEnumerator[T](self))
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]: return self.__RegisterEnumerator(ResumableTupleEnumerator[T](self))
class ArrayAbstractAbstract[T](_ArrayAbstract[T], TupleAbstract[T]):
    def __init__(self) -> None: super().__init__()

@final
class _ReversedEquatableTuple[T: EquatableProtocol](_ReversedTupleAbstract[T, IEquatableTuple[T]], SequenceAbstract[T], IEquatableTuple[T], INotHashableValue, IGenericConstraintImplementation[IEquatableTuple[T]]):
    def __init__(self, items: IEquatableTuple[T]) -> None:
        super().__init__(items)

        self.__func: Function[IEquatableTuple[T]] = (lambda: self) if items.IsImmutable() else EquatableCollectionViewMonitor[T](self).GetImmutableView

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
    
    def _GetValue(self) -> IEquatableTuple[T]: return _ReversedEquatableTuple[T](self.__array)
@final
class _ReversedHashableTupleUpdater[T: HashableProtocol](ValueFunctionUpdater[IHashableTuple[T]]):
    def __init__(self, array: IHashableTuple[T], updater: Method[IFunction[IHashableTuple[T]]]) -> None:
        super().__init__(updater)

        self.__array: IHashableTuple[T] = array
    
    def _GetValue(self) -> IHashableTuple[T]: return _ReversedHashableTuple[T](self.__array)

@final
class _Monitors(MonitorsBase[ICollectionRegistries], ICollectionMonitors):
    def __init__(self, registries: ICollectionRegistries) -> None: super().__init__(registries)
    
    def GetRevocableViewMonitor(self) -> IRevocableViewMonitor: return self._GetRegistries().GetRevocableViewRegistry().AsMonitor()
class CollectionRegistries(CollectionRegistriesBase[ICollectionMonitors], ICollectionRegistries):
    def __init__(self) -> None:
        super().__init__()

        self.__view: IRevocableViewRegistry = self._CreateRegistry(RevocableViewRegistry())

    @final
    def _CreateEnumeratorRegistry(self) -> IResumableEnumeratorRegistry: return ResumableEnumeratorRegistry()

    @final
    def _CreateMonitors(self) -> _Monitors: return _Monitors(self)
    
    @final
    def GetRevocableViewRegistry(self) -> IRevocableViewRegistry: return self.__view

class ICollectionRegistryProviderBase[TItem, TMonitor](IGenericConstraint[TMonitor, ICollectionViewMonitor[TItem]]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetRegistries(self) -> ICollectionRegistries:
        ...
    @abstractmethod
    def GetMonitor(self) -> TMonitor:
        ...

class ICollectionRegistryProvider[T](ICollectionRegistryProviderBase[T, ICollectionViewMonitor[T]], IGenericConstraintImplementation[ICollectionViewMonitor[T]]):
    def __init__(self) -> None: super().__init__()

class IEquatableCollectionRegistryProvider[T](ICollectionRegistryProviderBase[T, IEquatableCollectionViewMonitor[T]], IGenericConstraintImplementation[IEquatableCollectionViewMonitor[T]]):
    def __init__(self) -> None: super().__init__()
class IHashableCollectionRegistryProvider[T](ICollectionRegistryProviderBase[T, IHashableCollectionViewMonitor[T]], IGenericConstraintImplementation[IHashableCollectionViewMonitor[T]]):
    def __init__(self) -> None: super().__init__()

class ISortedCollectionRegistryProvider[T: SupportsEqualityAndRichComparison](ICollectionRegistryProviderBase[T, ISortedCollectionViewMonitor[T]], IGenericConstraintImplementation[ISortedCollectionViewMonitor[T]]):
    def __init__(self) -> None: super().__init__()

class CollectionRegistryProviderAbstract[TItem, TMonitor](Abstract, ICollectionRegistryProviderBase[TItem, TMonitor]):
    def __init__(self, monitor: TMonitor) -> None:
        super().__init__()

        self.__registries: ICollectionRegistries = CollectionRegistries()
        self.__monitor: TMonitor = monitor

    @final
    def GetRegistries(self) -> ICollectionRegistries: return self.__registries
    @final
    def GetMonitor(self) -> TMonitor: return self.__monitor

class CollectionRegistryProviderBase[T](CollectionRegistryProviderAbstract[T, ICollectionViewMonitor[T]], ICollectionRegistryProvider[T]):
    def __init__(self, monitor: ICollectionViewMonitor[T]) -> None: super().__init__(monitor)
class CollectionRegistryProvider[T](CollectionRegistryProviderBase[T]):
    def __init__(self, items: ITuple[T]) -> None: super().__init__(CollectionViewMonitor[T](items))

class EquatableCollectionRegistryProviderBase[T](CollectionRegistryProviderAbstract[T, IEquatableCollectionViewMonitor[T]], IEquatableCollectionRegistryProvider[T]):
    def __init__(self, monitor: IEquatableCollectionViewMonitor[T]) -> None: super().__init__(monitor)
class EquatableCollectionRegistryProvider[T](EquatableCollectionRegistryProviderBase[T]):
    def __init__(self, items: IEquatableTuple[T]) -> None: super().__init__(EquatableCollectionViewMonitor[T](items))

class HashableCollectionRegistryProviderBase[T](CollectionRegistryProviderAbstract[T, IHashableCollectionViewMonitor[T]], IHashableCollectionRegistryProvider[T]):
    def __init__(self, monitor: IHashableCollectionViewMonitor[T]) -> None: super().__init__(monitor)

class SortedCollectionRegistryProviderBase[T: SupportsEqualityAndRichComparison](CollectionRegistryProviderAbstract[T, ISortedCollectionViewMonitor[T]], ISortedCollectionRegistryProvider[T]):
    def __init__(self, monitor: ISortedCollectionViewMonitor[T]) -> None: super().__init__(monitor)
class SortedCollectionRegistryProvider[T: SupportsEqualityAndRichComparison](SortedCollectionRegistryProviderBase[T]):
    def __init__(self, items: ISortedTuple[T]) -> None: super().__init__(SortedCollectionViewMonitor[T](items))

class IGenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor](IManagedCollectionAbstract[TItem]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _AsRegistries(self, registryProvider: TRegistryProvider) -> ICollectionRegistries:
        ...
    
    @abstractmethod
    def _AsCollectionViewMonitor(self, registryProvider: TRegistryProvider) -> TMonitor:
        ...
    @abstractmethod
    def _AsMonitor(self, monitor: TMonitor) -> ICollectionViewMonitor[TItem]:
        ...
class IGenericManagedCollection[TItem, TRegistryProvider, TMonitor](IGenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor], IManagedCollectionBase[TItem]):
    def __init__(self) -> None: super().__init__()
class IGenericMutableCollection[TItem, TRegistryProvider, TMonitor](IGenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor], IManagedCollection[TItem]):
    def __init__(self) -> None: super().__init__()

class _IMutableCollectionAbstractBase[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _CreateRegistryProvider(self) -> T:
        ...

class IMutableCollectionAbstract[TItem, TRegistryProvider, TMonitor](ITuple[TItem], IGenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor], _IMutableCollectionAbstractBase[TRegistryProvider]):
    def __init__(self) -> None: super().__init__()
class IMutableCollectionBase[TItem, TRegistryProvider, TMonitor](IMutableCollectionAbstract[TItem, TRegistryProvider, TMonitor], IGenericManagedCollection[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class IMutableCollection[TItem, TRegistryProvider, TMonitor](IMutableCollectionAbstract[TItem, TRegistryProvider, TMonitor], IGenericMutableCollection[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()

class GenericManagedCollectionAbstract[TItem, TRegistryProvider, TMonitor](IMutableCollectionAbstract[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class GenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor](GenericManagedCollectionAbstract[TItem, TRegistryProvider, TMonitor], IMutableCollectionBase[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class GenericMutableCollection[TItem, TRegistryProvider, TMonitor](GenericManagedCollectionAbstract[TItem, TRegistryProvider, TMonitor], IMutableCollection[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()

class GenericManagedCollection[TItem, TRegistryProvider, TMonitor](Abstract, GenericManagedCollectionAbstract[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class GenericManagedTuple[TItem, TRegistryProvider, TMonitor](GenericManagedCollection[TItem, TRegistryProvider, TMonitor], GenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class GenericManagedArray[TItem, TRegistryProvider, TMonitor](GenericManagedCollection[TItem, TRegistryProvider, TMonitor], GenericMutableCollection[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()

class IDefaultGenericManagedCollectionBase[T](IGenericManagedCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _AsRegistries(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionRegistries: return registryProvider.GetRegistries()
    
    @final
    def _AsCollectionViewMonitor(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionViewMonitor[T]: return registryProvider.GetMonitor()
    @final
    def _AsMonitor(self, monitor: ICollectionViewMonitor[T]) -> ICollectionViewMonitor[T]: return monitor
class IDefaultGenericManagedCollection[T](GenericManagedCollectionBase[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IDefaultGenericManagedCollectionBase[T]):
    def __init__(self) -> None: super().__init__()

class IDefaultGenericMutableCollectionBase[T](IGenericMutableCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _AsRegistries(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionRegistries: return registryProvider.GetRegistries()
    
    @final
    def _AsCollectionViewMonitor(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionViewMonitor[T]: return registryProvider.GetMonitor()
    @final
    def _AsMonitor(self, monitor: ICollectionViewMonitor[T]) -> ICollectionViewMonitor[T]: return monitor
class IDefaultGenericMutableCollection[T](GenericMutableCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IDefaultGenericMutableCollectionBase[T]):
    def __init__(self) -> None: super().__init__()

class IDefaultGenericManagedCollectionAbstract[T](ITuple[T], _IMutableCollectionAbstractBase[ICollectionRegistryProvider[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateRegistryProvider(self) -> ICollectionRegistryProvider[T]: return CollectionRegistryProvider[T](self)

class DefaultGenericManagedCollection[T](GenericManagedTuple[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IDefaultGenericManagedCollection[T], IDefaultGenericManagedCollectionAbstract[T]):
    def __init__(self) -> None: super().__init__()
class DefaultGenericMutableCollection[T](GenericManagedArray[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IDefaultGenericMutableCollection[T], IDefaultGenericManagedCollectionAbstract[T]):
    def __init__(self) -> None: super().__init__()

class ManagedTupleBase[TItem, TRegistryProvider, TMonitor](GenericManagedTuple[TItem, TRegistryProvider, TMonitor]):
    """
    Holds the registries and the view monitor of a tuple, and builds none for a tuple that is immutable at its construction.

    Such a tuple has nothing to invalidate or revoke. It has no registries and no view monitor, TryGetCollectionMonitors returns None, its enumerators are not registered, and the tuples of the framework built on this class are then their own immutable view.

    The decision is made once, in the constructor of this class, through IsImmutable. A derived type whose mutability depends on its own state sets that state before calling the constructor of its base, or IsImmutable raises AttributeError. A tuple immutable at its construction must stay so for its whole lifetime, or an AsImmutable that relies on its view monitor, through GetImmutableView, raises NotSupportedError.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__registryProvider: TRegistryProvider|None = None if self.IsImmutable() else self._CreateRegistryProvider()

    @final
    def _GetCollectionRegistries(self) -> ICollectionRegistries|None:
        registryProvider: TRegistryProvider|None = self.__registryProvider

        return None if registryProvider is None else self._AsRegistries(registryProvider)
    
    @final
    def _GetInnerCollectionViewMonitor(self) -> TMonitor|None:
        registryProvider: TRegistryProvider|None = self.__registryProvider

        return None if registryProvider is None else self._AsCollectionViewMonitor(registryProvider)
    @final
    def _GetCollectionViewMonitor(self) -> ICollectionViewMonitor[TItem]|None:
        collectionViewMonitor: TMonitor|None = self._GetInnerCollectionViewMonitor()

        return None if collectionViewMonitor is None else self._AsMonitor(collectionViewMonitor)
class ManagedTuple[T](ManagedTupleBase[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], DefaultGenericManagedCollection[T]):
    def __init__(self) -> None: super().__init__()

class ManagedCollectionBase[TItem, TRegistryProvider, TMonitor](GenericManagedArray[TItem, TRegistryProvider, TMonitor]):
    """
    Holds the registries and the view monitor of an array or a list, which it always builds, unlike ManagedTupleBase.

    An array or a list can be written through its own methods, so its registries and its view monitor exist from its construction, whatever the mutability of what it reads.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__registryProvider: TRegistryProvider = self._CreateRegistryProvider()

    @final
    def _GetCollectionRegistries(self) -> ICollectionRegistries: return self._AsRegistries(self.__registryProvider)
    
    @final
    def _GetInnerCollectionViewMonitor(self) -> TMonitor:
        return self._AsCollectionViewMonitor(self.__registryProvider)
    @final
    def _GetCollectionViewMonitor(self) -> ICollectionViewMonitor[TItem]: return self._AsMonitor(self._GetInnerCollectionViewMonitor())
class ManagedCollection[T](ManagedCollectionBase[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], DefaultGenericMutableCollection[T]):
    def __init__(self) -> None: super().__init__()

class _TupleCollectionBase[T](TupleAbstract[T], ITupleBase[T]):
    def __init__(self) -> None: super().__init__()
class _TupleCollection[TItem, TRegistryProvider, TMonitor](ManagedTupleBase[TItem, TRegistryProvider, TMonitor], _TupleCollectionBase[TItem], IReadOnlyCursorProvider[TItem]):
    def __init__(self) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func

        super().__init__()

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[TItem]] = self._CreateCursorProvider(update) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[TItem]]: return self.__cursorProvider

class TupleCollectionBase[T](_TupleCollectionBase[T]):
    def __init__(self) -> None:
        def update(func: IFunction[ITuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[ITuple[T]] = _ReversedTupleUpdater[T](self, update) # type: ignore[no-redef]
    
    @final
    def AsReversed(self) -> ITuple[T]: return self.__reversed.GetValue()

    @final
    def AsImmutable(self) -> ITuple[T]: return GetImmutableView(self, self._GetCollectionViewMonitor())
class EquatableTupleCollectionBase[T: EquatableProtocol](_TupleCollectionBase[T], IEquatableTuple[T], INotHashableValue):
    def __init__(self) -> None:
        def update(func: IFunction[IEquatableTuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[IEquatableTuple[T]] = _ReversedEquatableTupleUpdater[T](self, update) # type: ignore[no-redef]
    
    @final
    def AsReversed(self) -> IEquatableTuple[T]: return self.__reversed.GetValue()

    @final
    def AsReadOnly(self) -> IEquatableTuple[T]: return self
class HashableTupleCollectionBase[T: HashableProtocol](TupleAbstract[T], IHashableTuple[T]):
    def __init__(self) -> None:
        def update(func: IFunction[IHashableTuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[IHashableTuple[T]] = _ReversedHashableTupleUpdater[T](self, update) # type: ignore[no-redef]
    
    @final
    def AsReversed(self) -> IHashableTuple[T]: return self.__reversed.GetValue()

    @final
    def AsReadOnly(self) -> IHashableTuple[T]: return self

class TupleCollection[T](_TupleCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], DefaultGenericManagedCollection[T]):
    def __init__(self) -> None:
        def update(func: IFunction[ITuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[ITuple[T]] = _ReversedTupleUpdater[T](self, update) # type: ignore[no-redef]
    
    @final
    def AsReversed(self) -> ITuple[T]: return self.__reversed.GetValue()

class _ReadOnlyArrayUpdaterBase[T](ValueFunctionUpdater[T]):
    def __init__(self, array: T, updater: Method[IFunction[T]]) -> None:
        super().__init__(updater)

        self.__array: T = array

    @abstractmethod
    def _Convert(self, array: T) -> T:
        ...
    
    def _GetValue(self) -> T: return self._Convert(self.__array)

@final
class _ReadOnlyTupleUpdater[T](_ReadOnlyArrayUpdaterBase[ITuple[T]]):
    def __init__(self, array: ITuple[T], updater: Method[IFunction[ITuple[T]]]) -> None: super().__init__(array, updater)

    def _Convert(self, array: ITuple[T]) -> ITuple[T]: return _ReadOnlyTuple[T](array)
@final
class _ReadOnlyEquatableTupleUpdater[T](_ReadOnlyArrayUpdaterBase[IEquatableTuple[T]]):
    def __init__(self, array: IEquatableTuple[T], updater: Method[IFunction[IEquatableTuple[T]]]) -> None: super().__init__(array, updater)

    def _Convert(self, array: IEquatableTuple[T]) -> IEquatableTuple[T]: return _ReadOnlyEquatableTuple[T](array)

@final
class _ReadOnlySortedArrayUpdater[T: SupportsEqualityAndRichComparison](ValueFunctionUpdater[ISortedTuple[T]]):
    def __init__(self, array: ISortedList[T], updater: Method[IFunction[ISortedTuple[T]]]) -> None:
        super().__init__(updater)

        self.__array: ISortedList[T] = array
    
    def _GetValue(self) -> ISortedTuple[T]: return _ReadOnlySortedTuple[T](self.__array)

class MutableTupleBase[T](TupleCollection[T], TupleBase[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsImmutable(self) -> ITuple[T]: return GetImmutableView(self, self._GetCollectionViewMonitor())

class _IMutableTuple[TItem, TList](ITuple[TItem]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _AsReadOnlyTuple(self) -> IFunction[TList]:
        ...

    @final
    def _AsReadOnly(self) -> TList:
        return self._AsReadOnlyTuple().GetValue()

class _IMutableTupleCollection[T](ITuple[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReadOnlyUpdater(self, updater: Method[IFunction[ITuple[T]]]) -> IFunction[ITuple[T]]:
        return _ReadOnlyTupleUpdater[T](self, updater)
class IMutableTupleCollection[T](IArray[T], _IMutableTupleCollection[T]):
    def __init__(self) -> None: super().__init__()

class IReversableTuple[TItem, TCollection](ITuple[TItem]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _AsReversed(self) -> TCollection:
        ...

class Tuple[T](MutableTupleBase[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsReadOnly(self) -> ITuple[T]: return self
class MutableTuple[T](MutableTupleBase[T], _IMutableTuple[T, ITuple[T]], _IMutableTupleCollection[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsReadOnly(self) -> ITuple[T]: return self._AsReadOnly()

class _EquatableTupleCollection[T: EquatableProtocol](_TupleCollection[T, IEquatableCollectionRegistryProvider[T], IEquatableCollectionViewMonitor[T]], GenericManagedCollectionBase[T, IEquatableCollectionRegistryProvider[T], IEquatableCollectionViewMonitor[T]], IEquatableTuple[T], INotHashableValue):
    def __init__(self) -> None:
        def update(func: IFunction[IEquatableTuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[IEquatableTuple[T]] = _ReversedEquatableTupleUpdater[T](self, update) # type: ignore[no-redef]

    @final
    def _AsRegistries(self, registryProvider: IEquatableCollectionRegistryProvider[T]) -> ICollectionRegistries: return registryProvider.GetRegistries()
    
    @final
    def _AsCollectionViewMonitor(self, registryProvider: IEquatableCollectionRegistryProvider[T]) -> IEquatableCollectionViewMonitor[T]: return registryProvider.GetMonitor()
    @final
    def _AsMonitor(self, monitor: ICollectionViewMonitor[T]) -> ICollectionViewMonitor[T]: return monitor

    @final
    def _CreateRegistryProvider(self) -> IEquatableCollectionRegistryProvider[T]: return EquatableCollectionRegistryProvider[T](self)
    
    @final
    def AsReversed(self) -> IEquatableTuple[T]: return self.__reversed.GetValue()

class EquatableTupleCollection[T: EquatableProtocol](_EquatableTupleCollection[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsReadOnly(self) -> IEquatableTuple[T]: return self
class MutableEquatableTupleCollection[T: EquatableProtocol](_EquatableTupleCollection[T], _IMutableTuple[T, IEquatableTuple[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReadOnlyUpdater(self, updater: Method[IFunction[IEquatableTuple[T]]]) -> IFunction[IEquatableTuple[T]]:
        return _ReadOnlyEquatableTupleUpdater[T](self, updater)

    @final
    def AsReadOnly(self) -> IEquatableTuple[T]: return self._AsReadOnly()

class EquatableTupleBase[T: EquatableProtocol](_EquatableTupleCollection[T], TupleBase[T], IEquatableTuple[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsImmutable(self) -> IEquatableTuple[T]: return GetImmutableView(self, self._GetInnerCollectionViewMonitor())

class EquatableTuple[T: EquatableProtocol](EquatableTupleBase[T], EquatableTupleCollection[T]):
    def __init__(self) -> None: super().__init__()
class MutableEquatableTuple[T: EquatableProtocol](EquatableTupleBase[T], MutableEquatableTupleCollection[T]):
    def __init__(self) -> None: super().__init__()

class HashableTupleCollection[T: HashableProtocol](_TupleCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IHashableTuple[T]):
    def __init__(self) -> None:
        def update(func: IFunction[IHashableTuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[IHashableTuple[T]] = _ReversedHashableTupleUpdater[T](self, update) # type: ignore[no-redef]

    @final
    def _AsRegistries(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionRegistries: return registryProvider.GetRegistries()
    
    @final
    def _AsCollectionViewMonitor(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionViewMonitor[T]: return registryProvider.GetMonitor()
    @final
    def _AsMonitor(self, monitor: ICollectionViewMonitor[T]) -> ICollectionViewMonitor[T]: return monitor

    @final
    def _CreateRegistryProvider(self) -> ICollectionRegistryProvider[T]: return CollectionRegistryProvider[T](self)
    
    @final
    def AsReversed(self) -> IHashableTuple[T]: return self.__reversed.GetValue()

    @final
    def AsReadOnly(self) -> IHashableTuple[T]: return self
class HashableTuple[T: HashableProtocol](HashableTupleCollection[T], TupleBase[T], IHashableTuple[T]):
    def __init__(self) -> None: super().__init__()

class ReversedArrayAbstract[TItem, TCollectionIn, TCollectionOut, TMonitor](_ReversedBase[TItem, TCollectionIn, TCollectionOut]):
    def __init__(self, items: TCollectionIn) -> None:
        super().__init__(items)

        self.__monitor: TMonitor = self._CreateCollectionViewMonitor()

    @abstractmethod
    def _CreateCollectionViewMonitor(self) -> TMonitor:
        ...

    @final
    def _GetCollectionViewMonitor(self) -> TMonitor: return self.__monitor
class ReversedArrayList[TItem, TCollectionIn, TCollectionOut](ReversedArrayAbstract[TItem, TCollectionIn, TCollectionOut, ICollectionViewMonitor[TItem]], IArray[TItem], IAbstractionWriteOnlyIndexable[TItem], GenericSpecializedConstraint[TCollectionIn, ITuple[TItem], IArray[TItem]]):
    def __init__(self, items: TCollectionIn) -> None:
        def update(func: IFunction[ITuple[TItem]]) -> None: self.__readOnly = func
        
        super().__init__(items)
        
        self.__readOnly: IFunction[ITuple[TItem]] = _ReadOnlyTupleUpdater[TItem](self, update) # type: ignore[no-redef]

    @final
    def _CreateCollectionViewMonitor(self) -> ICollectionViewMonitor[TItem]: return CollectionViewMonitor[TItem](self)
    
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

class ReversedArray[TItem, TCollection](ReversedArrayBase[TItem, TCollection, TCollection]):
    def __init__(self, items: TCollection) -> None: super().__init__(items)

class IArrayAbstractBase[TItem, TCollection](ITuple[TItem]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def _GetReversedUpdater(self, func: Method[IFunction[TCollection]]) -> IFunction[TCollection]:
        ...
class IArrayAbstract[TItem, TCollection](IArrayAbstractBase[TItem, TCollection], IReversableTuple[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()
class ArrayAbstractBase[TItem, TCollection](TupleAbstractBase[TItem], GetterBase[int, TItem], IArrayAbstract[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()

class ArrayListBase[TItem, TCollection](ArrayAbstractBase[TItem, TCollection], KeyableBase[int, TItem], TupleAbstract[TItem], IArray[TItem], ITupleBase[TItem]):
    def __init__(self) -> None: super().__init__()
class ArrayAbstract[TItem, TCollection](ArrayListBase[TItem, TCollection], IManagedCollection[TItem]):
    def __init__(self) -> None: super().__init__()

class _ArrayCollectionAbstractBase[TItem, TCollection](ArrayAbstractBase[TItem, TCollection], ITupleBase[TItem]):
    def __init__(self) -> None: super().__init__()

class _ArrayListAbstract[TItem, TCollection](_ArrayCollectionAbstractBase[TItem, TCollection], IReversableTuple[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()
class _ArrayListBase[TItem, TCollection](_ArrayListAbstract[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()

class _ManagedArrayCollectionBase[TItem, TCollection](_ArrayCollectionAbstractBase[TItem, TCollection], IManagedCollection[TItem]):
    def __init__(self) -> None: super().__init__()
class _ManagedArrayCollection[TItem, TCollection, TRegistry, TMonitor](ManagedCollectionBase[TItem, TRegistry, TMonitor], _ManagedArrayCollectionBase[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()

class _SortedArrayCollectionAbstract[TItem: SupportsEqualityAndRichComparison, TCollection](_ManagedArrayCollection[TItem, TCollection, ISortedCollectionRegistryProvider[TItem], ISortedCollectionViewMonitor[TItem]], _ManagedArrayCollectionBase[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()

class _ArrayCollectionAbstract[TItem, TCollection, TRegistryProvider, TMonitor](ManagedCollectionBase[TItem, TRegistryProvider, TMonitor], _ManagedArrayCollectionBase[TItem, TCollection], IReversableTuple[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()
class _ArrayCollectionBase[TItem, TCollection](ManagedCollection[TItem], _ManagedArrayCollectionBase[TItem, TCollection], IReversableTuple[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()

class ArrayCollectionAbstract[TItem, TCollection](_ArrayListBase[TItem, TCollection], ArrayListBase[TItem, TCollection], IMutableTupleCollection[TItem]):
    def __init__(self) -> None: super().__init__()
class ArrayCollectionBase[TItem, TCollection](_ArrayCollectionBase[TItem, TCollection], ArrayAbstract[TItem, TCollection], IMutableTupleCollection[TItem]):
    def __init__(self) -> None: super().__init__()

class _ArrayBaseAbstract[TItem, TCollection, TRegistryProvider, TMonitor](_ArrayCollectionAbstract[TItem, TCollection, TRegistryProvider, TMonitor], _ArrayAbstract[TItem], _IMutableTupleCollection[TItem]):
    def __init__(self) -> None: super().__init__()
class _ArrayBase[TItem, TCollection](_ArrayCollectionBase[TItem, TCollection], _ArrayAbstract[TItem], IMutableTupleCollection[TItem]):
    def __init__(self) -> None: super().__init__()

class ArrayBase[TItem, TCollection](_ArrayBase[TItem, TCollection], ArrayCollectionBase[TItem, TCollection], ArrayAbstractAbstract[TItem]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsImmutable(self) -> ITuple[TItem]: return self._GetCollectionViewMonitor().GetImmutableView()

@final
class _ReversedArray[T](ReversedArray[T, IArray[T]], SequenceAbstract[T], IGenericSpecializedConstraintImplementation[ITuple[T], IArray[T]]):
    def __init__(self, items: IArray[T]) -> None: super().__init__(items)
    
    def GetMutability(self) -> Mutability: return Mutability.FixedSize
    
    def AsReversed(self) -> IArray[T]: return self._GetSpecializedContainer()
    
    def _SliceAt(self, key: slice) -> IArray[T]: return self._GetSpecializedContainer().SliceAt(key)
    def SliceAt(self, key: slice) -> IArray[T]: return self._AsSpecialized(self._ToSlicedAt(key))
@final
class _ReversedArrayUpdater[T](ValueFunctionUpdater[IArray[T]]):
    def __init__(self, array: IArray[T], updater: Method[IFunction[IArray[T]]]) -> None:
        super().__init__(updater)

        self.__array: IArray[T] = array
    
    def _GetValue(self) -> IArray[T]: return _ReversedArray[T](self.__array)

class ArrayList[T](_Array[T], ArrayCollectionAbstract[T, IArray[T]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _GetReversedUpdater(self, func: Method[IFunction[IArray[T]]]) -> IFunction[IArray[T]]: return _ReversedArrayUpdater[T](self, func)
    
    @final
    def AsReversed(self) -> IArray[T]: return self._AsReversed()
class ArrayCollection[T](_Array[T], ArrayCollectionBase[T, IArray[T]], IReadOnlyCursorProvider[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _GetReversedUpdater(self, func: Method[IFunction[IArray[T]]]) -> IFunction[IArray[T]]: return _ReversedArrayUpdater[T](self, func)
    
    @final
    def AsReversed(self) -> IArray[T]: return self._AsReversed()
class Array[T](ArrayBase[T, IArray[T]], ArrayCollection[T]):
    def __init__(self) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func

        super().__init__()

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(update) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider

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
class ReversedCollection[TItem, TList](ReversedArray[TItem, TList], _IReversedCollectionAbstract[TItem]):
    def __init__(self, items: TList) -> None: super().__init__(items)

@final
class _FixedSizeArray[T](FixedSizeCollection[T], IArray[T], ISwappable[int, T], IReadOnlyCursorProvider[T]):
    def __init__(self, items: IList[T]) -> None:
        def updateReversed(func: IFunction[IArray[T]]) -> None: self.__reversed = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__reversed: IFunction[IArray[T]] = _ReversedArrayUpdater[T](self, updateReversed) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    def GetMutability(self) -> Mutability: return Mutability.FixedSize
    def TryGetSourceMutability(self) -> Mutability: return self._GetContainer().GetSourceMutability()
    
    def TryGetCollectionMonitors(self) -> ICollectionMonitors|None: return self._GetContainer().TryGetCollectionMonitors()
    
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return TryCreateEnumerator(self._GetContainer().TryGetEnumerator())
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]|None: return TryCreateResumableEnumerator(self._GetContainer().TryGetResumableEnumerator())
    
    def AsReversed(self) -> IArray[T]: return self.__reversed.GetValue()

    def AsImmutable(self) -> ITuple[T]: return self._GetContainer().AsImmutable()
    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable()
@final
class _FixedSizeArrayUpdater[T](ValueFunctionUpdater[IArray[T]]):
    def __init__(self, items: IList[T], updater: Method[IFunction[IArray[T]]]) -> None:
        super().__init__(updater)

        self.__items: IList[T] = items
    
    def _GetValue(self) -> IArray[T]: return _FixedSizeArray[T](self.__items)

class MutableList[T](MutableSequence[T], IList[T]):
    def __init__(self, ) -> None: super().__init__()

    @final
    def _GetFixedSizeUpdater(self, updater: Method[IFunction[IArray[T]]]) -> IFunction[IArray[T]]:
        return _FixedSizeArrayUpdater[T](self, updater)

class ReversedListAbstract[TItem, TListIn, TListOut](ReversedCollectionBase[TItem, TListIn, TListOut], MutableList[TItem], ICursorProvider[TItem]):
    def __init__(self, items: TListIn) -> None:
        def updateFixedSize(func: IFunction[IArray[TItem]]) -> None: self.__fixedSize = func
        def updateCursorProvider(func: IFunction[ILinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__fixedSize: IFunction[IArray[TItem]] = self._GetFixedSizeUpdater(updateFixedSize) # type: ignore[no-redef]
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
    
    @final
    def insert(self, index: int, value: TItem) -> None: self.Insert(GetSequenceInsertionIndex(index, self.GetCount()), value)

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

class ReversedSortedListAbstract[TItem: SupportsEqualityAndRichComparison, TList](ReversedCollectionAbstract[TItem, TList, ISortedCollectionViewMonitor[TItem]], Sequence[TItem], ISortedList[TItem]):
    def __init__(self, items: TList) -> None:
        def update(func: IFunction[ISortedTuple[TItem]]) -> None: self.__readOnly = func
        
        super().__init__(items)
        
        self.__readOnly: IFunction[ISortedTuple[TItem]] = _ReadOnlySortedArrayUpdater[TItem](self, update) # type: ignore[no-redef]
    
    @abstractmethod
    def _GetInnerContainerAsList(self, container: TList) -> ISortedList[TItem]:
        ...
    @abstractmethod
    def _GetSpecializedContainerAsList(self, container: TList) -> ISortedList[TItem]:
        ...

    @final
    def _CreateCollectionViewMonitor(self) -> ISortedCollectionViewMonitor[TItem]: return SortedCollectionViewMonitor[TItem](self)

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

@final
class _ReversedList[T](ReversedListBase[T, IList[T]], MutableSequenceAbstract[T], IGenericSpecializedConstraintImplementation[ITuple[T], IList[T]]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)
    
    def GetMutability(self) -> Mutability: return Mutability.Mutable
    
    def _GetInnerContainerAsList(self, container: IList[T]) -> IList[T]: return container
    def _GetSpecializedContainerAsList(self, container: IList[T]) -> IList[T]:
        return container
    
    def _SliceAt(self, key: slice) -> IList[T]: return self._GetContainerAsList().SliceAt(key)
@final
class _ReversedListUpdater[T](ValueFunctionUpdater[IList[T]]):
    def __init__(self, array: IList[T], updater: Method[IFunction[IList[T]]]) -> None:
        super().__init__(updater)

        self.__array: IList[T] = array
    
    def _GetValue(self) -> IList[T]: return _ReversedList[T](self.__array)

@final
class _ReversedSortedList[T: SupportsEqualityAndRichComparison](ReversedSortedListAbstract[T, ISortedList[T]], SequenceAbstract[T], _IReversedSortedTuple[T], IReadOnlyCursorProvider[T], IGenericSpecializedConstraintImplementation[ITuple[T], ISortedList[T]]):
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
@final
class _ReversedSortedListUpdater[T: SupportsEqualityAndRichComparison](ValueFunctionUpdater[ISortedList[T]]):
    def __init__(self, array: ISortedList[T], updater: Method[IFunction[ISortedList[T]]]) -> None:
        super().__init__(updater)

        self.__array: ISortedList[T] = array
    
    def _GetValue(self) -> ISortedList[T]: return _ReversedSortedList[T](self.__array)

class CollectionAbstract[T](IArrayAbstractBase[T, IList[T]], IList[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _GetReversedUpdater(self, func: Method[IFunction[IList[T]]]) -> IFunction[IList[T]]: return _ReversedListUpdater[T](self, func)

class _CollectionBase[T](_List[T], CollectionAbstract[T]):
    def __init__(self) -> None:
        def update(func: IFunction[IArray[T]]) -> None: self.__fixedSize = func
        
        super().__init__()

        self.__fixedSize: IFunction[IArray[T]] = _FixedSizeArrayUpdater[T](self, update) # type: ignore[no-redef]
    
    @final
    def AsFixedSize(self) -> IArray[T]: return self.__fixedSize.GetValue()
class CollectionBase[T](_CollectionBase[T], ArrayCollectionAbstract[T, IList[T]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def AsReversed(self) -> IList[T]: return self._AsReversed()
class Collection[T](_CollectionBase[T], ArrayCollectionBase[T, IList[T]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def AsReversed(self) -> IList[T]: return self._AsReversed()

class SortedCollection[T: SupportsEqualityAndRichComparison](_SortedList[T], _SortedArrayCollectionAbstract[T, ISortedList[T]], ISortedListCollection[T], IReadOnlyCursorProvider[T]):
    def __init__(self) -> None:
        def updateReadOnly(func: IFunction[ISortedTuple[T]]) -> None: self.__readOnly = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__()

        self.__readOnly: IFunction[ISortedTuple[T]] = _ReadOnlySortedArrayUpdater[T](self, updateReadOnly) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    @final
    def AsImmutable(self) -> ISortedTuple[T]: return self._GetInnerCollectionViewMonitor().GetImmutableView()
    @final
    def AsReadOnly(self) -> ISortedTuple[T]: return self.__readOnly.GetValue()
    
    @final
    def _GetReversedUpdater(self, func: Method[IFunction[ISortedList[T]]]) -> IFunction[ISortedList[T]]: return _ReversedSortedListUpdater[T](self, func)
    
    @final
    def AsReversed(self) -> ISortedList[T]: return self._AsReversed()

class List[T](ArrayBase[T, IList[T]], Collection[T], ICursorProvider[T]):
    def __init__(self) -> None:
        def update(func: IFunction[ILinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__()

        self.__cursorProvider: IFunction[ILinkedCursorProvider[T]] = self._CreateCursorProvider(update) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[ILinkedCursorProvider[T]]: return self.__cursorProvider

class DefaultSortedCollection[T: SupportsEqualityAndRichComparison](GenericMutableCollection[T, ISortedCollectionRegistryProvider[T], ISortedCollectionViewMonitor[T]], ISortedTuple[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _AsRegistries(self, registryProvider: ISortedCollectionRegistryProvider[T]) -> ICollectionRegistries: return registryProvider.GetRegistries()
    
    @final
    def _AsCollectionViewMonitor(self, registryProvider: ISortedCollectionRegistryProvider[T]) -> ISortedCollectionViewMonitor[T]: return registryProvider.GetMonitor()
    @final
    def _AsMonitor(self, monitor: ICollectionViewMonitor[T]) -> ICollectionViewMonitor[T]: return monitor

    @final
    def _CreateRegistryProvider(self) -> ISortedCollectionRegistryProvider[T]: return SortedCollectionRegistryProvider[T](self)

class SortedList[T: SupportsEqualityAndRichComparison](_ArrayBaseAbstract[T, ISortedList[T], ISortedCollectionRegistryProvider[T], ISortedCollectionViewMonitor[T]], SortedCollection[T], DefaultSortedCollection[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.Mutable
    @final
    def TryGetSourceMutability(self) -> None: return None