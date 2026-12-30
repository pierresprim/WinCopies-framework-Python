from abc import abstractmethod
from enum import auto
from typing import final

from WinCopies import IInterface
from WinCopies.Collections.Core import ITuple
from WinCopies.Collections.Enumeration.Core import IInvalidatableEnumerator
from WinCopies.Collections.Enumeration.Resumable import IInvalidatableResumableEnumerator
from WinCopies.Collections.Registry import IActivatableMonitor, ICollectionRegistrar
from WinCopies.Collections.Registry.Collection import IEnumeratorRegistry as _IEnumeratorRegistry, ICollectionRegistries as _ICollectionRegistries, MonitorsBase as _MonitorsBase, CollectionRegistriesBase as _CollectionRegistries
from WinCopies.Typing.Enum import IntFlag

class EnumeratorCreationOptions(IntFlag):
    """Tells how a write of a collection reaches an enumerator that its monitor creates, and in which order that enumerator reads the items."""

    Null = 0
    """The enumerator reads the items from the first one. A write invalidates it only while it is enumerating, and it can then be reset."""
    Strict = auto()
    """A write revokes the enumerator, whether it is started or not, and it can then no longer be reset."""
    Reversed = auto()
    """The enumerator reads the items from the last one."""

class IEnumeratorMonitor(IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def CreateEnumerator[T](self, items: ITuple[T], options: EnumeratorCreationOptions = EnumeratorCreationOptions.Null) -> IInvalidatableEnumerator[T]:
        """
        Creates an enumerator over the given items, which the writes of the collection that this monitor belongs to reach.

        Args:
            items: The items to enumerate.
            options: How the writes reach the enumerator, and in which order it reads the items.

        Returns:
            A new enumerator over items."""
        ...
class IResumableEnumeratorMonitor(IEnumeratorMonitor):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def CreateResumableEnumerator[T](self, items: ITuple[T], options: EnumeratorCreationOptions = EnumeratorCreationOptions.Null) -> IInvalidatableResumableEnumerator[T]:
        """
        Creates a resumable enumerator over the given items, which the writes of the collection that this monitor belongs to reach.

        Args:
            items: The items to enumerate.
            options: How the writes reach the enumerator, and in which order it reads the items.

        Returns:
            A new resumable enumerator over items."""
        ...

class IEnumeratorRegistry(_IEnumeratorRegistry[IEnumeratorMonitor], IEnumeratorMonitor):
    def __init__(self) -> None: super().__init__()
class IResumableEnumeratorRegistry(IEnumeratorRegistry, IResumableEnumeratorMonitor):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsMonitor(self) -> IResumableEnumeratorMonitor:
        ...

class ICollectionMonitors(ICollectionRegistrar[IActivatableMonitor]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetEnumeratorMonitor(self) -> IResumableEnumeratorMonitor:
        ...

class ICollectionRegistries(_ICollectionRegistries):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsMonitors(self) -> ICollectionMonitors:
        ...

    @abstractmethod
    def GetEnumeratorRegistry(self) -> IResumableEnumeratorRegistry:
        ...

class MonitorsBase[T: ICollectionRegistries](_MonitorsBase[T], ICollectionMonitors):
    def __init__(self, registries: T) -> None: super().__init__(registries)

    @final
    def GetEnumeratorMonitor(self) -> IResumableEnumeratorMonitor: return self._GetRegistries().GetEnumeratorRegistry().AsMonitor()
class Monitors(MonitorsBase[ICollectionRegistries]):
    def __init__(self, registries: ICollectionRegistries) -> None: super().__init__(registries)

class CollectionRegistriesBase[T: ICollectionMonitors](_CollectionRegistries[T, IResumableEnumeratorRegistry], ICollectionRegistries):
    def __init__(self) -> None: super().__init__()

    @final
    def AsMonitors(self) -> T: return self._AsMonitors()

    @final
    def GetEnumeratorRegistry(self) -> IResumableEnumeratorRegistry: return self._GetRegistry()
class CollectionRegistries(CollectionRegistriesBase[ICollectionMonitors]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateMonitors(self) -> ICollectionMonitors: return Monitors(self)