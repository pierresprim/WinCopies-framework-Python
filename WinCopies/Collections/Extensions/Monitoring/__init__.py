from abc import abstractmethod
from typing import final

from WinCopies import IInterface
from WinCopies.Collections.Extensions.Kernel import ITuple, IEquatableTuple, IHashableTuple, ISortedTuple
from WinCopies.Collections.Registry.Collection.Indexable import ICollectionMonitors as _ICollectionMonitors
from WinCopies.Typing.Generic import GenericConstraint, IGenericConstraintImplementation
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class ICollectionMonitors[T](_ICollectionMonitors):
    """The collection monitors of a collection, with the monitor that creates its revocable views, of type T."""

    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetRevocableViewMonitor(self) -> T:
        """Returns the monitor that creates the revocable views of the collection."""
        ...

class ICollectionViewMonitor[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> ITuple[T]:
        ...

class IEquatableCollectionViewMonitor[T](ICollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> IEquatableTuple[T]:
        ...
class IHashableCollectionViewMonitor[T](ICollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> IHashableTuple[T]:
        ...

class ISortedCollectionViewMonitor[T: SupportsEqualityAndRichComparison](ICollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> ISortedTuple[T]:
        ...

class ICollectionMonitorsProvider[T](IInterface):
    """
    Gives the collection monitors that the writes of a collection invalidate.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetCollectionMonitors(self) -> ICollectionMonitors[T]:
        """
        Returns the collection monitors that the writes of this collection invalidate: its own, or those of the collection that it reads, for a collection that has none of its own, such as a selection tuple.

        Returns:
            The collection monitors. Those of a collection that cannot change register and invalidate nothing."""
        ...

class GenericCollectionViewMonitor[TContainer, TInterface](GenericConstraint[TContainer, TInterface]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _AsReadOnly(self, collection: TContainer) -> TContainer: return collection
class IGenericCollectionViewMonitorImplementation[T](GenericCollectionViewMonitor[T, T], IGenericConstraintImplementation[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _AsReadOnly(self, collection: T) -> T: return collection