from abc import abstractmethod

from WinCopies.Collections.Extensions.Core import ITuple, IEquatableTuple, IHashableTuple, ISortedTuple
from WinCopies.Collections.Extensions.Monitoring import ICollectionViewMonitor as _ICollectionViewMonitor, IEquatableCollectionViewMonitor as _IEquatableCollectionViewMonitor, IHashableCollectionViewMonitor as _IHashableCollectionViewMonitor, ISortedCollectionViewMonitor as _ISortedCollectionViewMonitor
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class ICollectionViewMonitor[T](_ICollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> ITuple[T]:
        ...

class IEquatableCollectionViewMonitor[T](ICollectionViewMonitor[T], _IEquatableCollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> IEquatableTuple[T]:
        ...
class IHashableCollectionViewMonitor[T](ICollectionViewMonitor[T], _IHashableCollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> IHashableTuple[T]:
        ...

class ISortedCollectionViewMonitor[T: SupportsEqualityAndRichComparison](ICollectionViewMonitor[T], _ISortedCollectionViewMonitor[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetImmutableView(self) -> ISortedTuple[T]:
        ...