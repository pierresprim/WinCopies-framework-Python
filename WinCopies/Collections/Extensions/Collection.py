from __future__ import annotations

from abc import abstractmethod
from typing import final, Any



from WinCopies import IInterface, Abstract

from WinCopies.Collections.Core import (Mutability,
                                        IMutabilityInfo,
                                        Array as _Array, List as _List, SortedList as _SortedList)
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider, ILinkedCursorProvider
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider, ICursorProvider
from WinCopies.Collections.Core.Enumeration import TupleEnumerator, ResumableTupleEnumerator, ResumableEnumeratorRegistry
from WinCopies.Collections.Enumeration.Core import IInvalidatableEnumeratorBase, IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions.Core import (IRevocableViewMonitor, ICollectionMonitors,
                                                   ISortedListCollection,
                                                   ITupleBase as ITupleAbstract, ITuple, IEquatableTuple, IHashableTuple, ISortedTuple,
                                                   IArray, IList, ISortedList,
                                                   _DefaultMonitor, _GetCollectionMonitors) # pyright: ignore[reportPrivateUsage]
from WinCopies.Collections.Extensions.Kernel import GetterBase, KeyableBase
from WinCopies.Collections.Extensions.Monitoring.Core import ICollectionViewMonitor, IEquatableCollectionViewMonitor, IHashableCollectionViewMonitor, ISortedCollectionViewMonitor
from WinCopies.Collections.Extensions.Monitoring.View.Core import CollectionViewMonitor, EquatableCollectionViewMonitor, SortedCollectionViewMonitor
from WinCopies.Collections.Extensions.Revocable import IRevocableViewRegistry, RevocableViewRegistry
from WinCopies.Collections.Extensions.Util import GetImmutableView
from WinCopies.Collections.Extensions.View import TupleAbstractBase, TupleAbstract
from WinCopies.Collections.Extensions.View.Core import IFixedSizeArrayViewProvider, IReadOnlyTupleViewProvider, IReadOnlyEquatableTupleViewProvider, IReadOnlySortedTupleViewProvider, IReversedSortedListViewProvider
from WinCopies.Collections.Extensions.View.Reversed import IReversableTuple, IReversedTupleViewProvider, IReversedEquatableTupleViewProvider, IReversedHashableTupleViewProvider
from WinCopies.Collections.Generation import IRemovable
from WinCopies.Collections.Registry import IActivatableMonitor, IObjectMonitor, IObjectRegistrar
from WinCopies.Collections.Registry.Collection import ICollection as _ICollection, IManagedCollection as _IManagedCollection
from WinCopies.Collections.Registry.Collection.Indexable import IResumableEnumeratorMonitor, ICollectionRegistries as _ICollectionRegistries, MonitorsBase, CollectionRegistriesBase, IResumableEnumeratorRegistry

from WinCopies.Typing.Comparison import INotHashableValue, EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Converter, NullableConverter, IFunction
from WinCopies.Typing.Generic import IGenericConstraint, IGenericConstraintImplementation
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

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

@final
class _ResumableEnumeratorRegistry(_DefaultMonitor, IResumableEnumeratorRegistry):
    def __init__(self) -> None: super().__init__()

    def RegisterEnumerator(self, enumerator: IInvalidatableEnumeratorBase, strict: bool = False) -> None: pass

    def AsMonitor(self) -> IResumableEnumeratorMonitor: return self
@final
class _RevocableViewRegistry(_DefaultMonitor, IRevocableViewRegistry):
    def __init__(self) -> None: super().__init__()

    def AsMonitor(self) -> IRevocableViewMonitor: return self

class ICollectionRegistries(_ICollectionRegistries):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsMonitors(self) -> ICollectionMonitors:
        ...
    
    @abstractmethod
    def GetRevocableViewRegistry(self) -> IRevocableViewRegistry:
        ...
@final
class _CollectionRegistries(_DefaultMonitor, ICollectionRegistries, IResumableEnumeratorMonitor, IRevocableViewMonitor):
    def __init__(self) -> None:
        super().__init__()

        self.__resumableEnumeratorRegistry: IResumableEnumeratorRegistry = _ResumableEnumeratorRegistry()
        self.__revocableViewRegistry: IRevocableViewRegistry = _RevocableViewRegistry()

    def RegisterObject(self, item: IActivatableMonitor) -> None: pass

    def AsMonitor(self) -> IObjectMonitor: return self

    def AsMonitors(self) -> ICollectionMonitors: return _GetCollectionMonitors()

    def GetEnumeratorRegistry(self) -> IResumableEnumeratorRegistry: return self.__resumableEnumeratorRegistry
    def GetRevocableViewRegistry(self) -> IRevocableViewRegistry: return self.__revocableViewRegistry

    def AsRegistrar(self) -> IObjectRegistrar[IActivatableMonitor]: return self

def _Register[U](container: ITuple[U], collectionRegistries: ICollectionRegistries, registrar: Converter[ICollectionMonitors, NullableConverter[IActivatableMonitor, IRemovable]]) -> None:
    registrar(container.GetCollectionMonitors())(collectionRegistries)
def _TryRegister[U](container: ITuple[U], collectionRegistries: ICollectionRegistries|None, registrar: Converter[ICollectionMonitors, NullableConverter[IActivatableMonitor, IRemovable]]) -> bool:
    if collectionRegistries is None: return False
    
    _Register(container, collectionRegistries, registrar)

    return True

def TryRegisterMonitor[U](container: ITuple[U], collectionRegistries: ICollectionRegistries|None) -> bool:
    """
    Registers the given registries in the collection monitors of the given collection, through their RegisterMonitor method.

    Args:
        container: The collection in whose collection monitors to register.
        collectionRegistries: The registries to register, or None.

    Returns:
        True if collectionRegistries was given to the collection monitors of container, False if it is None.

    Raises:
        InvalidOperationError: If collectionRegistries already received an activation object, as when they are registered already.

    Remarks:
        The collection monitors of a container that cannot change register nothing, and raise nothing.
    """
    return _TryRegister(container, collectionRegistries, lambda collectionMonitors: collectionMonitors.RegisterMonitor)
def TryRegisterObject[U](container: ITuple[U], collectionRegistries: ICollectionRegistries|None) -> bool:
    """
    Registers the given registries in the collection monitors of the given collection, through their RegisterObject method.

    Args:
        container: The collection in whose collection monitors to register.
        collectionRegistries: The registries to register, or None.

    Returns:
        True if collectionRegistries was given to the collection monitors of container, False if it is None.

    Raises:
        InvalidOperationError: If collectionRegistries already received an activation object, as when they are registered already.

    Remarks:
        The collection monitors of a container that cannot change register nothing, and raise nothing.
    """
    return _TryRegister(container, collectionRegistries, lambda collectionMonitors: collectionMonitors.RegisterObject)

class IManagedCollectionAbstract[T](ITupleAbstract[T], _ICollection[ICollectionRegistries]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _RegisterMonitor[U](self, container: ITuple[U]) -> None:
        ...
    @abstractmethod
    def _RegisterObject[U](self, container: ITuple[U]) -> None:
        ...

class IDefaultManagedCollection[T](_IManagedCollection[ICollectionRegistries], IManagedCollectionAbstract[T]):
    def __init__(self) -> None: super().__init__()

    def __Register[U](self, container: ITuple[U], registrar: Converter[ICollectionMonitors, NullableConverter[IActivatableMonitor, IRemovable]]) -> None:
        _Register(container, self._GetCollectionRegistries(), registrar)
    
    @final
    def _RegisterMonitor[U](self, container: ITuple[U]) -> None: self.__Register(container, lambda collectionMonitors: collectionMonitors.RegisterMonitor)
    @final
    def _RegisterObject[U](self, container: ITuple[U]) -> None: self.__Register(container, lambda collectionMonitors: collectionMonitors.RegisterObject)
    
    @final
    def GetCollectionMonitors(self) -> ICollectionMonitors: return self._GetCollectionRegistries().AsMonitors()

class IManagedCollectionBase[T](ITupleBase[T], IDefaultManagedCollection[T]):
    def __init__(self) -> None: super().__init__()
class IManagedCollection[T](IArrayBase[T], IDefaultManagedCollection[T]):
    def __init__(self) -> None: super().__init__()

class _TupleBase[T](TupleAbstractBase[T], IManagedCollectionBase[T]):
    def __init__(self) -> None: super().__init__()

    def __RegisterEnumerator[U: IInvalidatableEnumeratorBase](self, enumerator: U) -> U:
        self._GetCollectionRegistries().GetEnumeratorRegistry().RegisterEnumerator(enumerator)

        return enumerator
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]: return self.__RegisterEnumerator(TupleEnumerator(self))
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]: return self.__RegisterEnumerator(ResumableTupleEnumerator(self))
class TupleBase[T](_TupleBase[T], TupleAbstract[T]):
    def __init__(self) -> None: super().__init__()

class _ArrayAbstract[T](TupleAbstractBase[T], IManagedCollection[T]):
    def __init__(self) -> None: super().__init__()

    def __RegisterEnumerator[U: IInvalidatableEnumeratorBase](self, enumerator: U) -> U:
        self._GetCollectionRegistries().GetEnumeratorRegistry().RegisterEnumerator(enumerator)

        return enumerator
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]: return self.__RegisterEnumerator(TupleEnumerator(self))
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]: return self.__RegisterEnumerator(ResumableTupleEnumerator(self))
class ArrayAbstractAbstract[T](_ArrayAbstract[T], TupleAbstract[T]):
    def __init__(self) -> None: super().__init__()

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

class ICollectionRegistryProviderAbstract(IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetRegistries(self) -> ICollectionRegistries:
        ...
class ICollectionRegistryProviderBase[TItem, TMonitor](ICollectionRegistryProviderAbstract, IGenericConstraint[TMonitor, ICollectionViewMonitor[TItem]]):
    def __init__(self) -> None: super().__init__()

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
    def __init__(self, items: ITuple[T]) -> None: super().__init__(CollectionViewMonitor(items))

class EquatableCollectionRegistryProviderBase[T](CollectionRegistryProviderAbstract[T, IEquatableCollectionViewMonitor[T]], IEquatableCollectionRegistryProvider[T]):
    def __init__(self, monitor: IEquatableCollectionViewMonitor[T]) -> None: super().__init__(monitor)
class EquatableCollectionRegistryProvider[T](EquatableCollectionRegistryProviderBase[T]):
    def __init__(self, items: IEquatableTuple[T]) -> None: super().__init__(EquatableCollectionViewMonitor(items))

class HashableCollectionRegistryProviderBase[T](CollectionRegistryProviderAbstract[T, IHashableCollectionViewMonitor[T]], IHashableCollectionRegistryProvider[T]):
    def __init__(self, monitor: IHashableCollectionViewMonitor[T]) -> None: super().__init__(monitor)

class SortedCollectionRegistryProviderBase[T: SupportsEqualityAndRichComparison](CollectionRegistryProviderAbstract[T, ISortedCollectionViewMonitor[T]], ISortedCollectionRegistryProvider[T]):
    def __init__(self, monitor: ISortedCollectionViewMonitor[T]) -> None: super().__init__(monitor)
class SortedCollectionRegistryProvider[T: SupportsEqualityAndRichComparison](SortedCollectionRegistryProviderBase[T]):
    def __init__(self, items: ISortedTuple[T]) -> None: super().__init__(SortedCollectionViewMonitor(items))

class IGenericManagedCollectionBase[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](IManagedCollectionAbstract[TItem]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _AsCollectionViewMonitor(self, registryProvider: TRegistryProvider) -> TMonitor:
        ...
    @abstractmethod
    def _AsMonitor(self, monitor: TMonitor) -> ICollectionViewMonitor[TItem]:
        ...
class IGenericManagedCollection[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](IGenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor], IManagedCollectionBase[TItem]):
    def __init__(self) -> None: super().__init__()

    @final
    def _TryAsCollectionViewMonitor(self, registryProvider: TRegistryProvider|None) -> TMonitor|None:
        return None if registryProvider is None else self._AsCollectionViewMonitor(registryProvider)
    @final
    def _TryAsMonitor(self, monitor: TMonitor|None) -> ICollectionViewMonitor[TItem]|None:
        return None if monitor is None else self._AsMonitor(monitor)
class IGenericMutableCollection[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](IGenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor], IManagedCollection[TItem]):
    def __init__(self) -> None: super().__init__()

class _IMutableCollectionAbstractBase[T](IMutabilityInfo):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _CreateRegistryProvider(self) -> T:
        ...

class IMutableCollectionAbstract[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](ITuple[TItem], IGenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor], _IMutableCollectionAbstractBase[TRegistryProvider]):
    def __init__(self) -> None: super().__init__()
class IMutableCollectionBase[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](IMutableCollectionAbstract[TItem, TRegistryProvider, TMonitor], IGenericManagedCollection[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class IMutableCollection[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](IMutableCollectionAbstract[TItem, TRegistryProvider, TMonitor], IGenericMutableCollection[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()

class GenericManagedCollectionAbstract[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](IMutableCollectionAbstract[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class GenericManagedCollectionBase[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](GenericManagedCollectionAbstract[TItem, TRegistryProvider, TMonitor], IMutableCollectionBase[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class GenericMutableCollection[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](GenericManagedCollectionAbstract[TItem, TRegistryProvider, TMonitor], IMutableCollection[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()

class GenericManagedCollection[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](Abstract, GenericManagedCollectionAbstract[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class GenericManagedTuple[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](GenericManagedCollection[TItem, TRegistryProvider, TMonitor], GenericManagedCollectionBase[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()
class GenericManagedArray[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](GenericManagedCollection[TItem, TRegistryProvider, TMonitor], GenericMutableCollection[TItem, TRegistryProvider, TMonitor]):
    def __init__(self) -> None: super().__init__()

class IDefaultGenericManagedCollectionBase[T](IGenericManagedCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _AsCollectionViewMonitor(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionViewMonitor[T]: return registryProvider.GetMonitor()
    @final
    def _AsMonitor(self, monitor: ICollectionViewMonitor[T]) -> ICollectionViewMonitor[T]: return monitor
class IDefaultGenericManagedCollection[T](GenericManagedCollectionBase[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IDefaultGenericManagedCollectionBase[T]):
    def __init__(self) -> None: super().__init__()

class IDefaultGenericMutableCollectionBase[T](IGenericMutableCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _AsCollectionViewMonitor(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionViewMonitor[T]: return registryProvider.GetMonitor()
    @final
    def _AsMonitor(self, monitor: ICollectionViewMonitor[T]) -> ICollectionViewMonitor[T]: return monitor
class IDefaultGenericMutableCollection[T](GenericMutableCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IDefaultGenericMutableCollectionBase[T]):
    def __init__(self) -> None: super().__init__()

class IDefaultGenericManagedCollectionAbstract[T](ITuple[T], _IMutableCollectionAbstractBase[ICollectionRegistryProvider[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateRegistryProvider(self) -> ICollectionRegistryProvider[T]: return CollectionRegistryProvider(self)

class DefaultGenericManagedCollection[T](GenericManagedTuple[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IDefaultGenericManagedCollection[T], IDefaultGenericManagedCollectionAbstract[T]):
    def __init__(self) -> None: super().__init__()
class DefaultGenericMutableCollection[T](GenericManagedArray[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IDefaultGenericMutableCollection[T], IDefaultGenericManagedCollectionAbstract[T]):
    def __init__(self) -> None: super().__init__()

class _IRegistryProvider[T: ICollectionRegistryProviderAbstract](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetRegistryProvider(self) -> T|None:
        ...

    @abstractmethod
    def GetCollectionRegistries(self) -> ICollectionRegistries:
        ...

@final
class _RegistryProvider[T: ICollectionRegistryProviderAbstract](Abstract, _IRegistryProvider[T]):
    def __init__(self, registryProvider: T) -> None:
        super().__init__()

        self.__registryProvider: T = registryProvider

    def GetRegistryProvider(self) -> T: return self.__registryProvider

    def GetCollectionRegistries(self) -> ICollectionRegistries: return self.__registryProvider.GetRegistries()
@final
class _DefaultRegistryProvider[T: ICollectionRegistryProviderAbstract](Abstract, _IRegistryProvider[T]):
    def __init__(self) -> None:
        super().__init__()

        self.__collectionRegistries: ICollectionRegistries = _CollectionRegistries()

    def GetRegistryProvider(self) -> None: return None

    def GetCollectionRegistries(self) -> ICollectionRegistries: return self.__collectionRegistries

__registryProvider: _IRegistryProvider[Any] = _DefaultRegistryProvider()

def _GetDefaultRegistryProvider() -> _IRegistryProvider[Any]:
    return __registryProvider

class ManagedTupleBase[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](GenericManagedTuple[TItem, TRegistryProvider, TMonitor]):
    """
    Holds the registries and the view monitor of a tuple, and builds none for a tuple that is immutable at its construction.

    Such a tuple has nothing to invalidate or revoke. It has no view monitor, its registries and the monitors that GetCollectionMonitors returns are default ones, which all such tuples share and which register and invalidate nothing, and the tuples of the framework built on this class are then their own immutable view.

    The decision is made once, in the constructor of this class, through IsImmutable. A derived type whose mutability depends on its own state sets that state before calling the constructor of its base, or IsImmutable raises AttributeError. A tuple immutable at its construction must stay so for its whole lifetime, or an AsImmutable that relies on its view monitor, through GetImmutableView, raises NotSupportedError.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__registryProvider: _IRegistryProvider[TRegistryProvider] = _GetDefaultRegistryProvider() if self.IsImmutable() else _RegistryProvider(self._CreateRegistryProvider())

    @final
    def _GetCollectionRegistries(self) -> ICollectionRegistries: return self.__registryProvider.GetCollectionRegistries()
    
    @final
    def _TryGetInnerCollectionViewMonitor(self) -> TMonitor|None: return self._TryAsCollectionViewMonitor(self.__registryProvider.GetRegistryProvider())
    @final
    def _GetCollectionViewMonitor(self) -> ICollectionViewMonitor[TItem]|None: return self._TryAsMonitor(self._TryGetInnerCollectionViewMonitor())
class ManagedTuple[T](ManagedTupleBase[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], DefaultGenericManagedCollection[T]):
    def __init__(self) -> None: super().__init__()

class ManagedCollectionBase[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](GenericManagedArray[TItem, TRegistryProvider, TMonitor]):
    """
    Holds the registries and the view monitor of an array or a list, which it always builds, unlike ManagedTupleBase.

    An array or a list can be written through its own methods, so its registries and its view monitor exist from its construction, whatever the mutability of what it reads.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__registryProvider: TRegistryProvider = self._CreateRegistryProvider()

    @final
    def _GetCollectionRegistries(self) -> ICollectionRegistries: return self.__registryProvider.GetRegistries()
    
    @final
    def _GetInnerCollectionViewMonitor(self) -> TMonitor:
        return self._AsCollectionViewMonitor(self.__registryProvider)
    @final
    def _GetCollectionViewMonitor(self) -> ICollectionViewMonitor[TItem]: return self._AsMonitor(self._GetInnerCollectionViewMonitor())
class ManagedCollection[T](ManagedCollectionBase[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], DefaultGenericMutableCollection[T]):
    def __init__(self) -> None: super().__init__()

class _TupleCollectionBase[T](TupleAbstract[T], ITupleBase[T]):
    def __init__(self) -> None: super().__init__()
class _TupleCollection[TItem, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](ManagedTupleBase[TItem, TRegistryProvider, TMonitor], _TupleCollectionBase[TItem], IReadOnlyCursorProvider[TItem]):
    def __init__(self) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[TItem]]) -> None: self.__cursorProvider = func

        super().__init__()

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[TItem]] = self._CreateCursorProvider(update) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[TItem]]: return self.__cursorProvider

class TupleCollectionBase[T](_TupleCollectionBase[T], IReversedTupleViewProvider[T]):
    def __init__(self) -> None:
        def update(func: IFunction[ITuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[ITuple[T]] = self._CreateReversedView(update) # type: ignore[no-redef]
    
    @final
    def AsReversed(self) -> ITuple[T]: return self.__reversed.GetValue()

    @final
    def AsImmutable(self) -> ITuple[T]: return GetImmutableView(self, self._GetCollectionViewMonitor())
class EquatableTupleCollectionBase[T: EquatableProtocol](_TupleCollectionBase[T], IReversedEquatableTupleViewProvider[T], INotHashableValue):
    def __init__(self) -> None:
        def update(func: IFunction[IEquatableTuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[IEquatableTuple[T]] = self._CreateReversedView(update) # type: ignore[no-redef]
    
    @final
    def AsReversed(self) -> IEquatableTuple[T]: return self.__reversed.GetValue()

    @final
    def AsReadOnly(self) -> IEquatableTuple[T]: return self
class HashableTupleCollectionBase[T: HashableProtocol](TupleAbstract[T], IReversedHashableTupleViewProvider[T]):
    def __init__(self) -> None:
        def update(func: IFunction[IHashableTuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[IHashableTuple[T]] = self._CreateReversedView(update) # type: ignore[no-redef]
    
    @final
    def AsReversed(self) -> IHashableTuple[T]: return self.__reversed.GetValue()

    @final
    def AsReadOnly(self) -> IHashableTuple[T]: return self

class TupleCollection[T](_TupleCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IReversedTupleViewProvider[T], DefaultGenericManagedCollection[T]):
    def __init__(self) -> None:
        def update(func: IFunction[ITuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[ITuple[T]] = self._CreateReversedView(update) # type: ignore[no-redef]
    
    @final
    def AsReversed(self) -> ITuple[T]: return self.__reversed.GetValue()

class MutableTupleBase[T](TupleCollection[T], TupleBase[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsImmutable(self) -> ITuple[T]: return GetImmutableView(self, self._GetCollectionViewMonitor())

class Tuple[T](MutableTupleBase[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsReadOnly(self) -> ITuple[T]: return self

class _EquatableTupleCollection[T: EquatableProtocol](_TupleCollection[T, IEquatableCollectionRegistryProvider[T], IEquatableCollectionViewMonitor[T]], GenericManagedCollectionBase[T, IEquatableCollectionRegistryProvider[T], IEquatableCollectionViewMonitor[T]], IReversedEquatableTupleViewProvider[T], INotHashableValue):
    def __init__(self) -> None:
        def update(func: IFunction[IEquatableTuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[IEquatableTuple[T]] = self._CreateReversedView(update) # type: ignore[no-redef]

    @final
    def _AsRegistries(self, registryProvider: IEquatableCollectionRegistryProvider[T]) -> ICollectionRegistries: return registryProvider.GetRegistries()
    
    @final
    def _AsCollectionViewMonitor(self, registryProvider: IEquatableCollectionRegistryProvider[T]) -> IEquatableCollectionViewMonitor[T]: return registryProvider.GetMonitor()
    @final
    def _AsMonitor(self, monitor: ICollectionViewMonitor[T]) -> ICollectionViewMonitor[T]: return monitor

    @final
    def _CreateRegistryProvider(self) -> IEquatableCollectionRegistryProvider[T]: return EquatableCollectionRegistryProvider(self)
    
    @final
    def AsReversed(self) -> IEquatableTuple[T]: return self.__reversed.GetValue()

class EquatableTupleCollection[T: EquatableProtocol](_EquatableTupleCollection[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsReadOnly(self) -> IEquatableTuple[T]: return self
class MutableEquatableTupleCollection[T: EquatableProtocol](_EquatableTupleCollection[T], IReadOnlyEquatableTupleViewProvider[T]):
    def __init__(self) -> None: super().__init__()

class EquatableTupleBase[T: EquatableProtocol](_EquatableTupleCollection[T], TupleBase[T], IEquatableTuple[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsImmutable(self) -> IEquatableTuple[T]: return GetImmutableView(self, self._TryGetInnerCollectionViewMonitor())

class EquatableTuple[T: EquatableProtocol](EquatableTupleBase[T], EquatableTupleCollection[T]):
    def __init__(self) -> None: super().__init__()
class MutableEquatableTuple[T: EquatableProtocol](EquatableTupleBase[T], MutableEquatableTupleCollection[T]):
    def __init__(self) -> None: super().__init__()

class HashableTupleCollection[T: HashableProtocol](_TupleCollection[T, ICollectionRegistryProvider[T], ICollectionViewMonitor[T]], IReversedHashableTupleViewProvider[T]):
    def __init__(self) -> None:
        def update(func: IFunction[IHashableTuple[T]]) -> None: self.__reversed = func
        
        super().__init__()

        self.__reversed: IFunction[IHashableTuple[T]] = self._CreateReversedView(update) # type: ignore[no-redef]

    @final
    def _AsRegistries(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionRegistries: return registryProvider.GetRegistries()
    
    @final
    def _AsCollectionViewMonitor(self, registryProvider: ICollectionRegistryProvider[T]) -> ICollectionViewMonitor[T]: return registryProvider.GetMonitor()
    @final
    def _AsMonitor(self, monitor: ICollectionViewMonitor[T]) -> ICollectionViewMonitor[T]: return monitor

    @final
    def _CreateRegistryProvider(self) -> ICollectionRegistryProvider[T]: return CollectionRegistryProvider(self)
    
    @final
    def AsReversed(self) -> IHashableTuple[T]: return self.__reversed.GetValue()

    @final
    def AsReadOnly(self) -> IHashableTuple[T]: return self
class HashableTuple[T: HashableProtocol](HashableTupleCollection[T], TupleBase[T], IHashableTuple[T]):
    def __init__(self) -> None: super().__init__()

class ArrayAbstractBase[TItem, TCollection](TupleAbstractBase[TItem], GetterBase[int, TItem], IReversableTuple[TItem, TCollection]):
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
class _ManagedArrayCollection[TItem, TCollection, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](ManagedCollectionBase[TItem, TRegistryProvider, TMonitor], _ManagedArrayCollectionBase[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()

class _SortedArrayCollectionAbstract[TItem: SupportsEqualityAndRichComparison, TCollection](_ManagedArrayCollection[TItem, TCollection, ISortedCollectionRegistryProvider[TItem], ISortedCollectionViewMonitor[TItem]], _ManagedArrayCollectionBase[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()

class _ArrayCollectionAbstract[TItem, TCollection, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](ManagedCollectionBase[TItem, TRegistryProvider, TMonitor], _ManagedArrayCollectionBase[TItem, TCollection], IReversableTuple[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()
class _ArrayCollectionBase[TItem, TCollection](ManagedCollection[TItem], _ManagedArrayCollectionBase[TItem, TCollection], IReversableTuple[TItem, TCollection]):
    def __init__(self) -> None: super().__init__()

class ArrayCollectionAbstract[TItem, TCollection](_ArrayListBase[TItem, TCollection], ArrayListBase[TItem, TCollection], IReadOnlyTupleViewProvider[TItem]):
    def __init__(self) -> None: super().__init__()
class ArrayCollectionBase[TItem, TCollection](_ArrayCollectionBase[TItem, TCollection], ArrayAbstract[TItem, TCollection], IReadOnlyTupleViewProvider[TItem]):
    def __init__(self) -> None: super().__init__()

class _ArrayBaseAbstract[TItem, TCollection, TRegistryProvider: ICollectionRegistryProviderAbstract, TMonitor](_ArrayCollectionAbstract[TItem, TCollection, TRegistryProvider, TMonitor], _ArrayAbstract[TItem]):
    def __init__(self) -> None: super().__init__()
class _ArrayBase[TItem, TCollection](_ArrayCollectionBase[TItem, TCollection], _ArrayAbstract[TItem], IReadOnlyTupleViewProvider[TItem]):
    def __init__(self) -> None: super().__init__()

class ArrayBase[TItem, TCollection](_ArrayBase[TItem, TCollection], ArrayCollectionBase[TItem, TCollection], ArrayAbstractAbstract[TItem]):
    def __init__(self) -> None: super().__init__()

    @final
    def AsImmutable(self) -> ITuple[TItem]: return self._GetCollectionViewMonitor().GetImmutableView()

class ArrayList[T](_Array[T], ArrayCollectionAbstract[T, IArray[T]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def AsReversed(self) -> IArray[T]: return self._AsReversed()
class ArrayCollection[T](_Array[T], ArrayCollectionBase[T, IArray[T]], IReadOnlyCursorProvider[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def AsReversed(self) -> IArray[T]: return self._AsReversed()
class Array[T](ArrayBase[T, IArray[T]], ArrayCollection[T]):
    def __init__(self) -> None:
        def update(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func

        super().__init__()

        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(update) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider

class _CollectionBase[T](_List[T], IFixedSizeArrayViewProvider[T]):
    def __init__(self) -> None:
        def update(func: IFunction[IArray[T]]) -> None: self.__fixedSize = func
        
        super().__init__()

        self.__fixedSize: IFunction[IArray[T]] = self._CreateFixedSizeView(update) # type: ignore[no-redef]
    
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

class SortedCollection[T: SupportsEqualityAndRichComparison](_SortedList[T], _SortedArrayCollectionAbstract[T, ISortedList[T]], ISortedListCollection[T], IReadOnlySortedTupleViewProvider[T], IReadOnlyCursorProvider[T]):
    def __init__(self) -> None:
        def updateReadOnly(func: IFunction[ISortedTuple[T]]) -> None: self.__readOnly = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__()

        self.__readOnly: IFunction[ISortedTuple[T]] = self._CreateReadOnlyView(updateReadOnly) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    @final
    def AsImmutable(self) -> ISortedTuple[T]: return self._GetInnerCollectionViewMonitor().GetImmutableView()
    @final
    def AsReadOnly(self) -> ISortedTuple[T]: return self.__readOnly.GetValue()
    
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
    def _CreateRegistryProvider(self) -> ISortedCollectionRegistryProvider[T]: return SortedCollectionRegistryProvider(self)

class SortedList[T: SupportsEqualityAndRichComparison](_ArrayBaseAbstract[T, ISortedList[T], ISortedCollectionRegistryProvider[T], ISortedCollectionViewMonitor[T]], SortedCollection[T], DefaultSortedCollection[T], IReversedSortedListViewProvider[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.Mutable
    @final
    def TryGetSourceMutability(self) -> None: return None