from abc import abstractmethod
from collections.abc import Iterable, Iterator, Sequence as _Sequence, MutableSequence as _MutableSequence
from typing import final, Literal, TypeGuard

from WinCopies import Abstract
from WinCopies.Collections.Core import Mutability
from WinCopies.Collections.Extensions.Collection import ICollectionRegistries, TryRegisterMonitor
from WinCopies.Collections.Extensions.Core import ITuple, IList, ImmutableTuple, CreateImmutableTuple
from WinCopies.Collections.Extensions.Immutable.Projection import IImmutableProjection
from WinCopies.Collections.Extensions.Kernel import ICollectionSource as _ICollectionSource
from WinCopies.Collections.Util import CreateTuple as CreateImmutableSequence, CreateList as CreateMutableSequence
from WinCopies.Typing.Delegate import Function
from WinCopies.Typing.Generic import IGenericConstraint, IGenericConstraintImplementation

class ICollectionSource(_ICollectionSource):
    """The source of a collection, which holds what the collection reads, and tells how that can change and how the writes of a collection of the framework that it holds reach the collection."""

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
    def TryRegisterMonitor(self, collectionRegistries: ICollectionRegistries|None) -> bool:
        """
        Registers the given registries in the collection monitors of the collection of the framework that this source holds, weakly, so that the writes of that collection reach them, and that they leave it once nothing else holds them.

        Args:
            collectionRegistries: The registries to register, or None.

        Returns:
            True if collectionRegistries was given to the collection monitors of the collection that this source holds, False if this source holds no collection of the framework, or if collectionRegistries is None."""
        ...

class IStandaloneCollectionSource(ICollectionSource):
    """A source that holds no collection of the framework, and so registers no registries in collection monitors."""

    def __init__(self) -> None: super().__init__()

    @final
    def TryRegisterMonitor(self, collectionRegistries: ICollectionRegistries|None) -> Literal[False]: return False

class ITrackedCollectionSource(IStandaloneCollectionSource):
    """A source whose content cannot change, or is held by nothing but the collection that reads it, so that every write of that content goes through that collection. A class derives from it only if it guarantees so."""

    def __init__(self) -> None: super().__init__()

    @final
    def IsTracked(self) -> bool: return True

    @final
    def GetMutability(self) -> None: return None
class IUntrackedCollectionSource(IStandaloneCollectionSource):
    """A source whose content can change outside the framework, such as a Python sequence that it received, so that the collection that reads it cannot see every write of it. Its mutability is Mutable."""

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
    def TryRegisterMonitor(self, collectionRegistries: ICollectionRegistries|None) -> bool: return TryRegisterMonitor(self.GetCollection(), collectionRegistries)

class IterableCollectionSourceBase[TItem, TSequence](Iterable[TItem], ICollectionSource, IGenericConstraint[TSequence, _Sequence[TItem]]):
    """A source that reads a sequence, and iterates over its items."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetItems(self) -> TSequence:
        """Gets the sequence that this source reads."""
        ...
    @final
    def _GetItems(self) -> _Sequence[TItem]: return self._AsContainer(self.GetItems())

    @abstractmethod
    def ToImmutable(self) -> ImmutableTuple[TItem]:
        """
        Returns an immutable tuple of the items that this source reads, as they are at the time of the call.

        Returns:
            An immutable tuple of the items that this source reads."""
        ...

    @final
    def __iter__(self) -> Iterator[TItem]: return iter(self._GetItems())

class IterableCollectionSource[T](IterableCollectionSourceBase[T, _Sequence[T]], IGenericConstraintImplementation[_Sequence[T]]):
    """A source that reads a sequence."""

    def __init__(self) -> None: super().__init__()
class MutableIterableCollectionSource[T](IterableCollectionSourceBase[T, _MutableSequence[T]], IGenericConstraintImplementation[_MutableSequence[T]]):
    """A source that reads a mutable sequence."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutable(self, getProjection: Function[IImmutableProjection[T]]) -> ImmutableTuple[T]:
        """
        Returns the immutable tuple that the collection that holds this source returns from ToImmutable.

        Args:
            getProjection: Returns the monitor that keeps the immutable tuple of the collection, created on its first call.

        Returns:
            - The immutable tuple that the monitor keeps for what this source reads, if this source is tracked and holds a Python sequence.
            - A copy of what this source reads, if it is untracked.
            - The immutable tuple of the collection of the framework that this source holds, if it holds one."""
        ...
class MutableIterableTrackedCollectionSource[T](MutableIterableCollectionSource[T], ITrackedCollectionSource):
    """A tracked source that reads a mutable sequence, and gives back the immutable tuple that the projection of its collection keeps."""

    def __init__(self) -> None: super().__init__()

    @final
    def GetImmutable(self, getProjection: Function[IImmutableProjection[T]]) -> ImmutableTuple[T]: return getProjection().GetImmutable(self._GetItems())

class CollectionSourceAbstract[TItem, TSequence](Abstract, IterableCollectionSourceBase[TItem, TSequence]):
    """The root class of the sources."""

    def __init__(self) -> None: super().__init__()
class CollectionSourceBase[TItem, TSequence](CollectionSourceAbstract[TItem, TSequence]):
    """A source that holds the sequence that it reads, and copies it into an immutable tuple, or shares it if it is a tuple."""

    def __init__(self, collection: TSequence) -> None:
        super().__init__()

        self.__collection: TSequence = collection

    @final
    def GetItems(self) -> TSequence: return self.__collection

    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]: return CreateImmutableTuple(self._GetItems())

class CollectionSource[T](CollectionSourceBase[T, _Sequence[T]], IterableCollectionSource[T]):
    """A source that holds the sequence that it reads."""

    def __init__(self, collection: _Sequence[T]) -> None: super().__init__(collection)
class MutableCollectionSource[T](CollectionSourceBase[T, _MutableSequence[T]], MutableIterableCollectionSource[T]):
    """A source that holds the mutable sequence that it reads."""

    def __init__(self, collection: _MutableSequence[T]) -> None: super().__init__(collection)

class UntrackedSequenceSource[T](CollectionSource[T], IUntrackedCollectionSource):
    """An untracked source that holds a sequence that it received, which can change outside the framework."""

    def __init__(self, collection: _Sequence[T]) -> None: super().__init__(collection)
class TupleSource[T](CollectionSource[T], ITrackedCollectionSource):
    """A tracked source that holds the items that it receives if they are a tuple, and a copy of them in a tuple otherwise."""

    def __init__(self, items: Iterable[T]) -> None: super().__init__(CreateImmutableSequence(items))

class UntrackedMutableSequenceSource[T](MutableCollectionSource[T], IUntrackedCollectionSource):
    """An untracked source that holds a mutable sequence that it received, which can change outside the framework, and copies it at each call of GetImmutable."""

    def __init__(self, collection: _MutableSequence[T]) -> None: super().__init__(collection)

    @final
    def GetImmutable(self, getProjection: Function[IImmutableProjection[T]]) -> ImmutableTuple[T]: return self.ToImmutable()
@final
class _TrackedMutableSequenceSource[T](MutableCollectionSource[T], MutableIterableTrackedCollectionSource[T]):
    """A tracked source that holds a new list, empty or filled with the given items, which must not be a mutable sequence, since one would be held as it is."""

    def __init__(self, items: Iterable[T]|None) -> None: super().__init__(CreateMutableSequence(items))

class _IForwardingSource[TItem, TSequence](IForwardingCollectionSource[TItem], IGenericConstraintImplementation[TSequence]):
    """Combines IForwardingCollectionSource and IGenericConstraintImplementation, as a shortcut for inheritance."""

    def __init__(self) -> None: super().__init__()

class IterableForwardingCollectionSource[T](IterableCollectionSource[T], _IForwardingSource[T, _Sequence[T]]):
    """A forwarding source that reads a sequence, whose immutable tuple is that of the collection that it holds."""

    def __init__(self) -> None: super().__init__()

    @final
    def ToImmutable(self) -> ImmutableTuple[T]: return self.GetCollection().ToImmutable()
class MutableIterableForwardingCollectionSource[T](MutableIterableCollectionSource[T], _IForwardingSource[T, _MutableSequence[T]]):
    """A forwarding source that reads a mutable sequence, whose immutable tuples are those of the collection that it holds."""

    def __init__(self) -> None: super().__init__()

    @final
    def ToImmutable(self) -> ImmutableTuple[T]: return self.GetCollection().ToImmutable()

    @final
    def GetImmutable(self, getProjection: Function[IImmutableProjection[T]]) -> ImmutableTuple[T]: return self.GetCollection().ToImmutable()

class ForwardingSourceBase[T](CollectionSourceAbstract[T, _Sequence[T]], IterableForwardingCollectionSource[T]):
    """The root class of the forwarding sources that read a sequence."""

    def __init__(self) -> None: super().__init__()
class MutableForwardingSourceBase[T](CollectionSourceAbstract[T, _MutableSequence[T]], MutableIterableForwardingCollectionSource[T]):
    """The root class of the forwarding sources that read a mutable sequence."""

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

def CreateUntrackedSequenceSource[T](collection: _Sequence[T]) -> UntrackedSequenceSource[T]:
    """
    Creates an untracked source that holds the given sequence.

    Args:
        collection: The sequence to hold.

    Returns:
        An untracked source that holds collection.
    """
    return UntrackedSequenceSource(collection)
def CreateTupleSource[T](items: Iterable[T]) -> TupleSource[T]:
    """
    Creates a tracked source that holds the given items as a tuple.

    Args:
        items: The items to hold.

    Returns:
        A tracked source that holds items if they are a tuple, or a copy of them in a tuple otherwise.
    """
    return TupleSource(items)
def CreateForwardingSource[T](collection: ITuple[T]) -> ForwardingSource[T]:
    """
    Creates a source that holds the given collection of the framework, and answers as it does.

    Args:
        collection: The collection of the framework to hold.

    Returns:
        A source that holds collection.
    """
    return ForwardingSource(collection)

def CreateUntrackedMutableSequenceSource[T](collection: _MutableSequence[T]) -> UntrackedMutableSequenceSource[T]:
    """
    Creates an untracked source that holds the given mutable sequence.

    Args:
        collection: The mutable sequence to hold.

    Returns:
        An untracked source that holds collection.
    """
    return UntrackedMutableSequenceSource(collection)
def _CreateTrackedMutableSequenceSource[T](items: Iterable[T]|None = None) -> _TrackedMutableSequenceSource[T]:
    """
    Creates a tracked source that holds a new list.

    Args:
        items: The items to copy into the list, or None for none. They must not be a mutable sequence, which would be held as it is.

    Returns:
        A tracked source that holds a new list of items.
    """
    return _TrackedMutableSequenceSource(items)
def CreateMutableForwardingSource[T](collection: IList[T]) -> MutableForwardingSource[T]:
    """
    Creates a source that holds the given list of the framework, and answers as it does.

    Args:
        collection: The list of the framework to hold.

    Returns:
        A source that holds collection.
    """
    return MutableForwardingSource(collection)

def IsReadInPlace[T](items: _Sequence[T]|Iterable[T]) -> TypeGuard[_Sequence[T]]:
    """
    Returns whether a source reads the given items where they are, and so sees their changes, rather than a tuple of them.

    Args:
        items: The items to read.

    Returns:
        True if items are an ITuple, or a sequence that is not a tuple, and False otherwise.
    """
    # A sequence does not tell whether it can change, so that only a tuple, which cannot, is not read in place.
    return isinstance(items, ITuple) or (isinstance(items, _Sequence) and not isinstance(items, tuple))

def GetTupleSource[T](items: _Sequence[T]|Iterable[T], copyIfNotTuple: bool = False) -> IterableCollectionSource[T]:
    """
    Gets a source that reads the given items as a sequence.

    Args:
        items: The items to read.
        copyIfNotTuple: Whether to copy items into a tuple whatever they are, unless they are a tuple already.

    Returns:
        - If copyIfNotTuple is True, a tracked source that holds items if they are a tuple, or a copy of them in a tuple otherwise.
        - Otherwise, a source that holds items and answers as they do, if they are an ITuple.
        - Otherwise, a tracked source that holds items, if they are a tuple.
        - Otherwise, an untracked source that holds items, if they are a sequence.
        - Otherwise, a tracked source that copies items into a tuple.
    """
    return CreateTupleSource(items) if copyIfNotTuple or not IsReadInPlace(items) else (CreateForwardingSource(items) if isinstance(items, ITuple) else CreateUntrackedSequenceSource(items))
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
        case _MutableSequence(): return CreateMutableForwardingSource(items) if isinstance(items, IList) else CreateUntrackedMutableSequenceSource(items)
        
        case _: return _CreateTrackedMutableSequenceSource(items)