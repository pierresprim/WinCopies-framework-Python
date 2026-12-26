from abc import abstractmethod
from collections.abc import Iterable
from typing import final

from WinCopies import Abstract
from WinCopies.Collections.Extensions.Core import (ICollectionMonitorsProvider,
                                                   ImmutableTuple, ImmutableEquatableTuple, ImmutableSortedTuple,
                                                   CreateImmutableTuple, CreateImmutableEquatableTuple)
from WinCopies.Collections.Registry import IActivatableMonitor
from WinCopies.Collections.Registry.Core import ActivatableMonitor
from WinCopies.Typing.Comparison import EquatableProtocol
from WinCopies.Typing.Delegate import Function
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison
from WinCopies.Typing.Weak import IWeakReferenceBase, IUpdatableWeakReference, UpdatableWeakReference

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

        A collection calls it only if its copy can never be outdated while it is kept, which IsTracked tells. One that is not tracked, such as an abstractor over a Python sequence that it encapsulates, copies at each call instead.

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

        self.GetCollectionMonitors().RegisterMonitor(projection)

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