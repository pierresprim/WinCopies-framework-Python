from typing import overload, final

from WinCopies.Collections.Core import IAbstractionWriteOnlyIndexable
from WinCopies.Collections.Extensions.Core import ITuple, IEquatableTuple, ISortedTuple, IArray, IList, SequenceAbstract
from WinCopies.Collections.Extensions.Util import GetViewString
from WinCopies.Typing import INullable
from WinCopies.Typing.Delegate import EqualityComparison
from WinCopies.Typing.Generic import GenericConstraint, IGenericConstraintImplementation
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class ReadOnlyCollectionBase[TItem, TList](SequenceAbstract[TItem], GenericConstraint[TList, ITuple[TItem]]):
    def __init__(self, items: TList) -> None:
        super().__init__()

        self.__items: TList = items
    
    @final
    def _GetContainer(self) -> TList: return self.__items

    @final
    def IsTracked(self) -> bool: return self._GetInnerContainer().IsTracked()
    
    @final
    def GetCount(self) -> int: return self._GetInnerContainer().GetCount()
    
    @final
    def TryGetValue(self, key: int) -> INullable[TItem]: return self._GetInnerContainer().TryGetValue(key)
    
    @final
    def Contains(self, value: TItem|object) -> bool: return self._GetInnerContainer().Contains(value)
    
    @final
    def FindFirstIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._GetInnerContainer().FindFirstIndex(item, predicate)
    @final
    def FindLastIndex(self, item: TItem, predicate: EqualityComparison[TItem]|None = None) -> int: return self._GetInnerContainer().FindLastIndex(item, predicate)
    
    @final
    def ToString(self) -> str: return GetViewString(self, self._GetInnerContainer())

class ReadOnlyCollection[T](ReadOnlyCollectionBase[T, ITuple[T]], IGenericConstraintImplementation[ITuple[T]]):
    def __init__(self, items: ITuple[T]) -> None: super().__init__(items)
    
    @final
    def SliceAt(self, key: slice, start: int = 0) -> ITuple[T]: return self._GetContainer().SliceAt(key, start).AsReadOnly()
class ReadOnlyEquatableCollection[T](ReadOnlyCollectionBase[T, IEquatableTuple[T]], IGenericConstraintImplementation[IEquatableTuple[T]]):
    def __init__(self, items: IEquatableTuple[T]) -> None: super().__init__(items)
    
    @final
    def SliceAt(self, key: slice, start: int = 0) -> IEquatableTuple[T]: return self._GetContainer().SliceAt(key, start).AsReadOnly()

class SortedCollection[T: SupportsEqualityAndRichComparison](ReadOnlyCollectionBase[T, ISortedTuple[T]], ISortedTuple[T], IGenericConstraintImplementation[ISortedTuple[T]]):
    def __init__(self, items: ISortedTuple[T]) -> None: super().__init__(items)
    
    @overload
    def SliceAt(self, key: slice) -> ISortedTuple[T]: ...
    @overload
    def SliceAt(self, key: slice, start: int = 0) -> ITuple[T]: ...
    
    @final
    def SliceAt(self, key: slice, start: int = 0) -> ITuple[T]: return self._GetContainer().SliceAt(key, start).AsReadOnly()
class FixedSizeCollection[T](ReadOnlyCollectionBase[T, IList[T]], IAbstractionWriteOnlyIndexable[T], IGenericConstraintImplementation[IList[T]]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)
    
    @final
    def _Move(self, x: int, y: int) -> None: self._GetContainer().Move(x, y)
    
    @final
    def _TrySetAt(self, key: int, value: T, throwOnError: bool) -> bool|None: return self._TrySetItemAt(self._GetContainer(), key, value, throwOnError)
    
    @final
    def SliceAt(self, key: slice, start: int = 0) -> IArray[T]: return self._GetContainer().SliceAt(key, start).AsFixedSize()
    
    @final
    def AsReadOnly(self) -> ITuple[T]: return self._GetContainer().AsReadOnly()