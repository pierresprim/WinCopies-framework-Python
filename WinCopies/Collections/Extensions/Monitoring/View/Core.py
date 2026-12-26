from typing import final

from WinCopies.Collections.Extensions.Core import IRevocableViewMonitor, ITuple, IEquatableTuple, IHashableTuple, ISortedTuple
from WinCopies.Collections.Extensions.Kernel import ITuple as _ITuple, IEquatableTuple as _IEquatableTuple, IHashableTuple as _IHashableTuple, ISortedTuple as _ISortedTuple
from WinCopies.Collections.Extensions.Monitoring import GenericCollectionViewMonitor
from WinCopies.Collections.Extensions.Monitoring.Core import ICollectionViewMonitor, IEquatableCollectionViewMonitor, IHashableCollectionViewMonitor, ISortedCollectionViewMonitor
from WinCopies.Collections.Extensions.Monitoring.View import CollectionViewMonitor as _CollectionViewMonitor
from WinCopies.Typing.Delegate import Method
from WinCopies.Typing.Discard import DiscardReason
from WinCopies.Typing.Generic import IGenericSpecializedConstraint, IGenericSpecializedConstraintImplementation
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class IGenericCollectionViewMonitorImplementation[TCore, TKernel](GenericCollectionViewMonitor[TCore, TKernel], IGenericSpecializedConstraintImplementation[TKernel, TCore]):
    def __init__(self) -> None: super().__init__()

    @final
    def _AsReadOnly(self, collection: TCore) -> TCore: return collection

class CollectionViewMonitorAbstract[TItem, TCollection](_CollectionViewMonitor[TItem, TCollection, TCollection, IRevocableViewMonitor], ICollectionViewMonitor[TItem], IGenericSpecializedConstraint[TCollection, _ITuple[TItem], ITuple[TItem]]):
    def __init__(self, items: TCollection) -> None: super().__init__(items)

    @final
    def _AsMonitor(self, collection: TCollection) -> IRevocableViewMonitor: return self._AsSpecialized(collection).GetCollectionMonitors().GetRevocableViewMonitor()

class CollectionViewMonitorBase[T](CollectionViewMonitorAbstract[T, ITuple[T]], IGenericCollectionViewMonitorImplementation[ITuple[T], _ITuple[T]]):
    def __init__(self, items: ITuple[T]) -> None: super().__init__(items)

    @final
    def GetImmutableView(self) -> ITuple[T]: return self._GetImmutableView()
class CollectionViewMonitor[T](CollectionViewMonitorBase[T]):
    def __init__(self, items: ITuple[T]) -> None: super().__init__(items)

    @final
    def _CreateView(self, items: ITuple[T], onDisposed: Method[DiscardReason]) -> ITuple[T]: return self._GetMonitor().CreateRevocableView(items, onDisposed)

class EquatableCollectionViewMonitorBase[T](CollectionViewMonitorAbstract[T, IEquatableTuple[T]], IEquatableCollectionViewMonitor[T], IGenericCollectionViewMonitorImplementation[IEquatableTuple[T], _IEquatableTuple[T]]):
    def __init__(self, items: IEquatableTuple[T]) -> None: super().__init__(items)

    @final
    def GetImmutableView(self) -> IEquatableTuple[T]: return self._GetImmutableView()
class EquatableCollectionViewMonitor[T](EquatableCollectionViewMonitorBase[T]):
    def __init__(self, items: IEquatableTuple[T]) -> None: super().__init__(items)

    @final
    def _CreateView(self, items: IEquatableTuple[T], onDisposed: Method[DiscardReason]) -> IEquatableTuple[T]: return self._GetMonitor().CreateRevocableView(items, onDisposed)

class HashableCollectionViewMonitorBase[T](CollectionViewMonitorAbstract[T, IHashableTuple[T]], IHashableCollectionViewMonitor[T], IGenericCollectionViewMonitorImplementation[IHashableTuple[T], _IHashableTuple[T]]):
    def __init__(self, items: IHashableTuple[T]) -> None: super().__init__(items)

    @final
    def GetImmutableView(self) -> IHashableTuple[T]: return self._GetImmutableView()
# A HashableCollectionViewMonitor would not make sense as IHashableTuple always returns itself as its immutable view.

class SortedCollectionViewMonitorBase[T: SupportsEqualityAndRichComparison](CollectionViewMonitorAbstract[T, ISortedTuple[T]], ISortedCollectionViewMonitor[T], IGenericCollectionViewMonitorImplementation[ISortedTuple[T], _ISortedTuple[T]]):
    def __init__(self, items: ISortedTuple[T]) -> None: super().__init__(items)

    @final
    def GetImmutableView(self) -> ISortedTuple[T]: return self._GetImmutableView()
class SortedCollectionViewMonitor[T: SupportsEqualityAndRichComparison](SortedCollectionViewMonitorBase[T]):
    def __init__(self, items: ISortedTuple[T]) -> None: super().__init__(items)

    @final
    def _CreateView(self, items: ISortedTuple[T], onDisposed: Method[DiscardReason]) -> ISortedTuple[T]: return self._GetMonitor().CreateSortedRevocableView(items, onDisposed)