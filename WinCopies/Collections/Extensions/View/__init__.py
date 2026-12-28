from abc import abstractmethod
from typing import final

from WinCopies import IInterface
from WinCopies.Collections.Core import Tuple as _Tuple
from WinCopies.Collections.Extensions import MutableSequence
from WinCopies.Collections.Extensions.Core import ITuple, IEquatableTuple, IHashableTuple, ISortedTuple, IArray, IList, ISortedList
from WinCopies.Collections.Extensions.Kernel import GetterBase
from WinCopies.Collections.Util import FindIndex, FindLastIndex
from WinCopies.Typing.Comparison import EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Method, EqualityComparison, IFunction
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class TupleAbstractBase[T](GetterBase[int, T], _Tuple[T], ITuple[T]):
    def __init__(self) -> None: super().__init__()
class TupleAbstract[T](TupleAbstractBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def FindFirstIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return FindIndex(self.AsSequence(), item, predicate)
    @final
    def FindLastIndex(self, item: T, predicate: EqualityComparison[T]|None = None) -> int: return FindLastIndex(self.AsSequence(), item, predicate)

class _IReversedViewProvider[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _CreateReversedView(self, updater: Method[IFunction[T]]) -> IFunction[T]:
        ...

class _IReadOnlyViewProvider[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _CreateReadOnlyView(self, updater: Method[IFunction[T]]) -> IFunction[T]:
        ...

class IReversedTupleViewProvider[T](ITuple[T], _IReversedViewProvider[ITuple[T]]):
    def __init__(self) -> None: super().__init__()
class IReversedEquatableTupleViewProvider[T: EquatableProtocol](IEquatableTuple[T], _IReversedViewProvider[IEquatableTuple[T]]):
    def __init__(self) -> None: super().__init__()
class IReversedHashableTupleViewProvider[T: HashableProtocol](IHashableTuple[T], _IReversedViewProvider[IHashableTuple[T]]):
    def __init__(self) -> None: super().__init__()

class IReversedSortedTupleViewProvider[T: SupportsEqualityAndRichComparison](ISortedTuple[T], _IReversedViewProvider[ISortedTuple[T]]):
    def __init__(self) -> None: super().__init__()

class IReversedArrayViewProvider[T](IArray[T], _IReversedViewProvider[IArray[T]]):
    def __init__(self) -> None: super().__init__()

class IReversedListViewProvider[T](IList[T], _IReversedViewProvider[IList[T]]):
    def __init__(self) -> None: super().__init__()

class IReversedSortedListViewProvider[T: SupportsEqualityAndRichComparison](ISortedList[T], _IReversedViewProvider[ISortedList[T]]):
    def __init__(self) -> None: super().__init__()

class IReadOnlyTupleViewProvider[T](ITuple[T], _IReadOnlyViewProvider[ITuple[T]]):
    def __init__(self) -> None: super().__init__()
class IReadOnlyEquatableTupleViewProvider[T](IEquatableTuple[T], _IReadOnlyViewProvider[IEquatableTuple[T]]):
    def __init__(self) -> None: super().__init__()

class IReadOnlySortedTupleViewProvider[T: SupportsEqualityAndRichComparison](ISortedTuple[T], _IReadOnlyViewProvider[ISortedTuple[T]]):
    def __init__(self) -> None: super().__init__()

class IReadOnlyArrayViewProvider[T](IArray[T], _IReadOnlyViewProvider[ITuple[T]]):
    def __init__(self) -> None: super().__init__()

class IReadOnlySortedListViewProvider[T: SupportsEqualityAndRichComparison](ISortedList[T], _IReadOnlyViewProvider[ISortedTuple[T]]):
    def __init__(self) -> None: super().__init__()

class IFixedSizeArrayViewProvider[T](IList[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _CreateFixedSizeView(self, updater: Method[IFunction[IArray[T]]]) -> IFunction[IArray[T]]:
        ...

class MutableList[T](MutableSequence[T], IFixedSizeArrayViewProvider[T]):
    def __init__(self, ) -> None: super().__init__()