from __future__ import annotations

from typing import final

from WinCopies import Abstract
from WinCopies.Collections.Core import ITuple
from WinCopies.Collections.Enumeration.Core import IInvalidatableEnumerator, IDefaultInvalidatableEnumerator
from WinCopies.Collections.Enumeration.Extensions import IncrementalEnumerationOptions, IncrementalEnumerator
from WinCopies.Collections.Enumeration.Resumable import IInvalidatableResumableEnumerator, IDefaultInvalidatableResumableEnumeratorImplementation
from WinCopies.Collections.Enumeration.Resumable.Indexable import ResumableIncrementalEnumerator
from WinCopies.Collections.Registry.Collection import EnumeratorRegistry as _EnumeratorRegistry, EnumeratorMonitorUpdater
from WinCopies.Collections.Registry.Collection.Indexable import EnumeratorCreationOptions, IEnumeratorMonitor, IResumableEnumeratorMonitor, IEnumeratorRegistry, IResumableEnumeratorRegistry
from WinCopies.Enum import HasFlag
from WinCopies.Typing.Delegate import Method, IFunction
from WinCopies.Typing.Generic import GenericConstraint, IGenericConstraintImplementation

class TupleEnumeratorBase[TItem, TList](IncrementalEnumerator[TItem], IDefaultInvalidatableEnumerator[TItem], GenericConstraint[TList, ITuple[TItem]]):
    def __init__(self, items: TList, reverse: bool = False) -> None:
        super().__init__(IncrementalEnumerationOptions.Reversed if reverse else IncrementalEnumerationOptions.Null)

        self.__list: TList = items
    
    @final
    def _GetContainer(self) -> TList: return self.__list
    
    @final
    def _GetMaxValue(self) -> int: return self._GetInnerContainer().GetCount()
    
    @final
    def _GetCurrent(self) -> TItem: return self._GetInnerContainer().GetAt(self._GetValue())
class TupleEnumerator[T](TupleEnumeratorBase[T, ITuple[T]], IGenericConstraintImplementation[ITuple[T]]):
    def __init__(self, items: ITuple[T], reverse: bool = False) -> None: super().__init__(items, reverse)

class ResumableTupleEnumeratorBase[TItem, TList](ResumableIncrementalEnumerator[TItem], IDefaultInvalidatableResumableEnumeratorImplementation[TItem, int], GenericConstraint[TList, ITuple[TItem]]):
    def __init__(self, items: TList, reverse: bool = False) -> None:
        super().__init__(IncrementalEnumerationOptions.Reversed if reverse else IncrementalEnumerationOptions.Null)

        self.__list: TList = items
    
    @final
    def _GetContainer(self) -> TList: return self.__list
    
    @final
    def _GetMaxValue(self) -> int: return self._GetInnerContainer().GetCount()
    
    @final
    def _GetCurrent(self) -> TItem: return self._GetInnerContainer().GetAt(self._GetValue())
class ResumableTupleEnumerator[T](ResumableTupleEnumeratorBase[T, ITuple[T]], IGenericConstraintImplementation[ITuple[T]]):
    def __init__(self, items: ITuple[T], reverse: bool = False) -> None: super().__init__(items, reverse)

class EnumeratorMonitor[T](Abstract, IEnumeratorMonitor, GenericConstraint[T, IEnumeratorRegistry]):
    def __init__(self, registry: T) -> None:
        super().__init__()

        self.__registry: T = registry
    
    @final
    def _GetContainer(self) -> T: return self.__registry
    
    @final
    def CreateEnumerator[U](self, items: ITuple[U], options: EnumeratorCreationOptions = EnumeratorCreationOptions.Null) -> IInvalidatableEnumerator[U]: return self._GetInnerContainer().CreateEnumerator(items, options)

@final
class _EnumeratorMonitor(EnumeratorMonitor[IEnumeratorRegistry]):
    def __init__(self, registry: IEnumeratorRegistry) -> None: super().__init__(registry)
    
    def _AsContainer(self, container: IEnumeratorRegistry) -> IEnumeratorRegistry: return container
@final
class _EnumeratorMonitorUpdater(EnumeratorMonitorUpdater[IEnumeratorMonitor, IEnumeratorRegistry]):
    def __init__(self, registry: IEnumeratorRegistry, updater: Method[IFunction[IEnumeratorMonitor]]) -> None: super().__init__(registry, updater)
    
    def _GetValue(self) -> IEnumeratorMonitor: return _EnumeratorMonitor(self._GetRegistry())

@final
class _ResumableEnumeratorMonitor(EnumeratorMonitor[IResumableEnumeratorRegistry], IResumableEnumeratorMonitor):
    def __init__(self, registry: IResumableEnumeratorRegistry) -> None: super().__init__(registry)
    
    def _AsContainer(self, container: IResumableEnumeratorRegistry) -> IResumableEnumeratorRegistry: return container
    
    def CreateResumableEnumerator[U](self, items: ITuple[U], options: EnumeratorCreationOptions = EnumeratorCreationOptions.Null) -> IInvalidatableResumableEnumerator[U]: return self._GetContainer().CreateResumableEnumerator(items, options)
@final
class _ResumableEnumeratorMonitorUpdater(EnumeratorMonitorUpdater[IResumableEnumeratorMonitor, IResumableEnumeratorRegistry]):
    def __init__(self, registry: IResumableEnumeratorRegistry, updater: Method[IFunction[IResumableEnumeratorMonitor]]) -> None: super().__init__(registry, updater)
    
    def _GetValue(self) -> IResumableEnumeratorMonitor: return _ResumableEnumeratorMonitor(self._GetRegistry())

class EnumeratorRegistryBase[T: IEnumeratorMonitor](_EnumeratorRegistry[T, IEnumeratorRegistry], IEnumeratorRegistry):
    def __init__(self) -> None: super().__init__()

    @final
    def CreateEnumerator[U](self, items: ITuple[U], options: EnumeratorCreationOptions = EnumeratorCreationOptions.Null) -> IInvalidatableEnumerator[U]:
        enumerator: IInvalidatableEnumerator[U] = TupleEnumerator(items, HasFlag(options, EnumeratorCreationOptions.Reversed))

        self.RegisterEnumerator(enumerator, HasFlag(options, EnumeratorCreationOptions.Strict))

        return enumerator

class EnumeratorRegistry(EnumeratorRegistryBase[IEnumeratorMonitor]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _CreateUpdater(self, updater: Method[IFunction[IEnumeratorMonitor]]) -> EnumeratorMonitorUpdater[IEnumeratorMonitor, IEnumeratorRegistry]:
        return _EnumeratorMonitorUpdater(self, updater)
    
    @final
    def AsMonitor(self) -> IEnumeratorMonitor:
        return self._AsMonitor()
class ResumableEnumeratorRegistry(EnumeratorRegistryBase[IResumableEnumeratorMonitor], IResumableEnumeratorRegistry):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _CreateUpdater(self, updater: Method[IFunction[IResumableEnumeratorMonitor]]) -> EnumeratorMonitorUpdater[IResumableEnumeratorMonitor, IResumableEnumeratorRegistry]:
        return _ResumableEnumeratorMonitorUpdater(self, updater)
    
    @final
    def CreateResumableEnumerator[U](self, items: ITuple[U], options: EnumeratorCreationOptions = EnumeratorCreationOptions.Null) -> IInvalidatableResumableEnumerator[U]:
        enumerator: IInvalidatableResumableEnumerator[U] = ResumableTupleEnumerator(items, HasFlag(options, EnumeratorCreationOptions.Reversed))

        self.RegisterEnumerator(enumerator, HasFlag(options, EnumeratorCreationOptions.Strict))
        
        return enumerator
    
    @final
    def AsMonitor(self) -> IResumableEnumeratorMonitor:
        return self._AsMonitor()