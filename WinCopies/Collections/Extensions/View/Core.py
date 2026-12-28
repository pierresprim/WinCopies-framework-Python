from abc import abstractmethod
from typing import final

from WinCopies.Collections.Extensions.Core import ITuple, IEquatableTuple, ISortedTuple, IArray, IList, ISortedList
from WinCopies.Collections.Extensions.View import (IFixedSizeArrayViewProvider as _IFixedSizeArrayViewProvider,
                                                   IReadOnlyTupleViewProvider as _IReadOnlyTupleViewProvider, IReadOnlyEquatableTupleViewProvider as _IReadOnlyEquatableTupleViewProvider,
                                                   IReadOnlySortedTupleViewProvider as _IReadOnlySortedTupleViewProvider,
                                                   IReversedArrayViewProvider as _IReversedArrayViewProvider, IReversedListViewProvider as _IReversedListViewProvider,
                                                   IReversedSortedListViewProvider as _IReversedSortedListViewProvider)
from WinCopies.Collections.Extensions.View.FixedSize import FixedSizeArray
from WinCopies.Collections.Extensions.View.ReadOnly import ReadOnlyTuple, ReadOnlyEquatableTuple, ReadOnlySortedTuple
from WinCopies.Collections.Extensions.View.Reversed import (IReversedTupleViewProvider, IReversedEquatableTupleViewProvider, IReversedSortedTupleViewProvider,
                                                            ReversedArray, ReversedList, ReversedSortedList)
from WinCopies.Typing.Delegate import Method, IFunction, ValueFunctionUpdater
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class IReversedArrayViewProvider[T](_IReversedArrayViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReversedView(self, updater: Method[IFunction[IArray[T]]]) -> IFunction[IArray[T]]: return _ReversedArrayUpdater(self, updater)

class IReversedListViewProvider[T](_IReversedListViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReversedView(self, updater: Method[IFunction[IList[T]]]) -> IFunction[IList[T]]: return _ReversedListUpdater(self, updater)

class IReversedSortedListViewProvider[T: SupportsEqualityAndRichComparison](_IReversedSortedListViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReversedView(self, updater: Method[IFunction[ISortedList[T]]]) -> IFunction[ISortedList[T]]: return _ReversedSortedListUpdater(self, updater)

class IReadOnlyTupleViewProvider[T](_IReadOnlyTupleViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReadOnlyView(self, updater: Method[IFunction[ITuple[T]]]) -> IFunction[ITuple[T]]: return _ReadOnlyTupleUpdater(self, updater)
class IReadOnlyEquatableTupleViewProvider[T](_IReadOnlyEquatableTupleViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReadOnlyView(self, updater: Method[IFunction[IEquatableTuple[T]]]) -> IFunction[IEquatableTuple[T]]: return _ReadOnlyEquatableTupleUpdater(self, updater)

class IReadOnlySortedTupleViewProvider[T: SupportsEqualityAndRichComparison](_IReadOnlySortedTupleViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateReadOnlyView(self, updater: Method[IFunction[ISortedTuple[T]]]) -> IFunction[ISortedTuple[T]]: return _ReadOnlySortedTupleUpdater(self, updater)

class IFixedSizeArrayViewProvider[T](_IFixedSizeArrayViewProvider[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _CreateFixedSizeView(self, updater: Method[IFunction[IArray[T]]]) -> IFunction[IArray[T]]: return _FixedSizeArrayUpdater(self, updater)

class _ReadOnlyArrayUpdaterBase[T](ValueFunctionUpdater[T]):
    def __init__(self, array: T, updater: Method[IFunction[T]]) -> None:
        super().__init__(updater)

        self.__array: T = array

    @abstractmethod
    def _Convert(self, array: T) -> T:
        ...
    
    def _GetValue(self) -> T: return self._Convert(self.__array)

@final
class _ReadOnlyTuple[T](ReadOnlyTuple[T], IReversedTupleViewProvider[T]):
    def __init__(self, items: ITuple[T]) -> None: super().__init__(items)
@final
class _ReadOnlyTupleUpdater[T](_ReadOnlyArrayUpdaterBase[ITuple[T]]):
    def __init__(self, array: ITuple[T], updater: Method[IFunction[ITuple[T]]]) -> None: super().__init__(array, updater)

    def _Convert(self, array: ITuple[T]) -> ITuple[T]: return _ReadOnlyTuple(array)

@final
class _ReadOnlyEquatableTuple[T](ReadOnlyEquatableTuple[T], IReversedEquatableTupleViewProvider[T]):
    def __init__(self, items: IEquatableTuple[T]) -> None: super().__init__(items)
@final
class _ReadOnlyEquatableTupleUpdater[T](_ReadOnlyArrayUpdaterBase[IEquatableTuple[T]]):
    def __init__(self, array: IEquatableTuple[T], updater: Method[IFunction[IEquatableTuple[T]]]) -> None: super().__init__(array, updater)

    def _Convert(self, array: IEquatableTuple[T]) -> IEquatableTuple[T]: return _ReadOnlyEquatableTuple(array)

@final
class _ReadOnlySortedTuple[T: SupportsEqualityAndRichComparison](ReadOnlySortedTuple[T], IReversedSortedTupleViewProvider[T]):
    def __init__(self, items: ISortedTuple[T]) -> None: super().__init__(items)
@final
class _ReadOnlySortedTupleUpdater[T: SupportsEqualityAndRichComparison](ValueFunctionUpdater[ISortedTuple[T]]):
    def __init__(self, array: ISortedTuple[T], updater: Method[IFunction[ISortedTuple[T]]]) -> None:
        super().__init__(updater)

        self.__array: ISortedTuple[T] = array
    
    def _GetValue(self) -> ISortedTuple[T]: return _ReadOnlySortedTuple(self.__array)



@final
class _FixedSizeArray[T](FixedSizeArray[T], IReversedArrayViewProvider[T]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)
@final
class _FixedSizeArrayUpdater[T](ValueFunctionUpdater[IArray[T]]):
    def __init__(self, items: IList[T], updater: Method[IFunction[IArray[T]]]) -> None:
        super().__init__(updater)

        self.__items: IList[T] = items
    
    def _GetValue(self) -> IArray[T]: return _FixedSizeArray(self.__items)



@final
class _ReversedArray[T](ReversedArray[T], IReadOnlyTupleViewProvider[T]):
    def __init__(self, items: IArray[T]) -> None: super().__init__(items)
@final
class _ReversedArrayUpdater[T](ValueFunctionUpdater[IArray[T]]):
    def __init__(self, array: IArray[T], updater: Method[IFunction[IArray[T]]]) -> None:
        super().__init__(updater)

        self.__array: IArray[T] = array
    
    def _GetValue(self) -> IArray[T]: return _ReversedArray(self.__array)

@final
class _ReversedList[T](ReversedList[T], IReadOnlyTupleViewProvider[T], IFixedSizeArrayViewProvider[T]):
    def __init__(self, items: IList[T]) -> None: super().__init__(items)
@final
class _ReversedListUpdater[T](ValueFunctionUpdater[IList[T]]):
    def __init__(self, array: IList[T], updater: Method[IFunction[IList[T]]]) -> None:
        super().__init__(updater)

        self.__array: IList[T] = array
    
    def _GetValue(self) -> IList[T]: return _ReversedList(self.__array)

@final
class _ReversedSortedList[T: SupportsEqualityAndRichComparison](ReversedSortedList[T], IReadOnlySortedTupleViewProvider[T]):
    def __init__(self, items: ISortedList[T]) -> None: super().__init__(items)
@final
class _ReversedSortedListUpdater[T: SupportsEqualityAndRichComparison](ValueFunctionUpdater[ISortedList[T]]):
    def __init__(self, array: ISortedList[T], updater: Method[IFunction[ISortedList[T]]]) -> None:
        super().__init__(updater)

        self.__array: ISortedList[T] = array
    
    def _GetValue(self) -> ISortedList[T]: return _ReversedSortedList(self.__array)