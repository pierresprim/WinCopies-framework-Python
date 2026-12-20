from typing import final

from WinCopies.Collections.Extensions.Core import (ICollectionMonitors, IRevocableViewMonitor, IEquatableCollectionViewMonitor, IHashableCollectionViewMonitor,
                                                   IGenericCollectionViewMonitorImplementation,
                                                   ITuple, IEquatableTuple, IHashableTuple,
                                                   CollectionViewMonitorAbstract as _CollectionViewMonitorAbstract)
from WinCopies.Typing.Delegate import Method
from WinCopies.Typing.Discard import DiscardReason

class CollectionViewMonitorAbstract[TIn, TOut, TCollection](_CollectionViewMonitorAbstract[TOut, TCollection]):
    def __init__(self, source: ITuple[TIn], items: TCollection) -> None:
        super().__init__(items)

        self.__source: ITuple[TIn] = source

    @final
    def _GetSource(self) -> ITuple[TIn]:
        return self.__source
class CollectionViewMonitorBase[TIn, TOut](CollectionViewMonitorAbstract[TIn, TOut, ITuple[TOut]], IGenericCollectionViewMonitorImplementation[ITuple[TOut]]):
    def __init__(self, source: ITuple[TIn], items: ITuple[TOut]) -> None: super().__init__(source, items)

    @final
    def GetImmutableView(self) -> ITuple[TOut]: return self._GetImmutableView()
class CollectionViewMonitor[TIn, TOut](CollectionViewMonitorBase[TIn, TOut]):
    def __init__(self, source: ITuple[TIn], items: ITuple[TOut]) -> None: super().__init__(source, items)

    @final
    def _CreateView(self, items: ITuple[TOut], onDisposed: Method[DiscardReason]) -> ITuple[TOut]:
        collectionMonitors: ICollectionMonitors|None = self._GetSource().TryGetCollectionMonitors()

        return self._GetContainer().ToImmutable() if collectionMonitors is None else collectionMonitors.GetRevocableViewMonitor().CreateRevocableView(items, onDisposed)

class EquatableCollectionViewMonitorBase[TIn, TOut](CollectionViewMonitorAbstract[TIn, TOut, IEquatableTuple[TOut]], IEquatableCollectionViewMonitor[TOut], IGenericCollectionViewMonitorImplementation[IEquatableTuple[TOut]]):
    def __init__(self, source: ITuple[TIn], items: IEquatableTuple[TOut]) -> None: super().__init__(source, items)

    @final
    def GetImmutableView(self) -> IEquatableTuple[TOut]: return self._GetImmutableView()
class EquatableCollectionViewMonitor[TIn, TOut](EquatableCollectionViewMonitorBase[TIn, TOut]):
    def __init__(self, source: ITuple[TIn], items: IEquatableTuple[TOut]) -> None: super().__init__(source, items)

    @final
    def _CreateView(self, items: IEquatableTuple[TOut], onDisposed: Method[DiscardReason]) -> IEquatableTuple[TOut]:
        monitor: IRevocableViewMonitor|None = self._TryGetMonitor()
        
        return self._GetContainer().ToImmutableEquatable() if monitor is None else monitor.CreateRevocableView(items, onDisposed)

class HashableCollectionViewMonitorBase[TIn, TOut](CollectionViewMonitorAbstract[TIn, TOut, IHashableTuple[TOut]], IHashableCollectionViewMonitor[TOut], IGenericCollectionViewMonitorImplementation[IHashableTuple[TOut]]):
    def __init__(self, source: ITuple[TIn], items: IHashableTuple[TOut]) -> None: super().__init__(source, items)

    @final
    def GetImmutableView(self) -> IHashableTuple[TOut]: return self._GetImmutableView()
# A HashableCollectionViewMonitor would not make sense as IHashableTuple always returns itself as its immutable view.