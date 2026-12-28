from typing import final

from WinCopies.Collections.Abstraction.Enumeration import TryCreateEnumerator, TryCreateResumableEnumerator
from WinCopies.Collections.Core import Mutability
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider
from WinCopies.Collections.Enumeration.Core import IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions.Core import (ICollectionMonitors,
                                                   ITuple, IEquatableTuple, ISortedTuple,
                                                   ImmutableTuple, ImmutableEquatableTuple, ImmutableSortedTuple)
from WinCopies.Collections.Extensions.Kernel import AreTuplesEqual
from WinCopies.Collections.Extensions.View import IReversedTupleViewProvider, IReversedEquatableTupleViewProvider, IReversedSortedTupleViewProvider
from WinCopies.Collections.ObjectModel import ReadOnlyCollection, ReadOnlyEquatableCollection, SortedCollection as SortedCollectionBase
from WinCopies.Typing.Delegate import Converter, IFunction
from WinCopies.Typing.Generic import GenericConstraint, GenericSpecializedConstraint
from WinCopies.Typing.Pairing import DualValueBool
from WinCopies.Typing.Protocols import SupportsEqualityAndRichComparison

class _IReadOnlyTuple[TItem, TList](ITuple[TItem], GenericConstraint[TList, ITuple[TItem]]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def GetCollectionMonitors(self) -> ICollectionMonitors: return self._GetInnerContainer().GetCollectionMonitors()
    
    @final
    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
    @final
    def TryGetSourceMutability(self) -> Mutability: return self._GetInnerContainer().GetSourceMutability()
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]|None: return TryCreateEnumerator(self._GetInnerContainer().TryGetEnumerator())
    @final
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[TItem]|None: return TryCreateResumableEnumerator(self._GetInnerContainer().TryGetResumableEnumerator())

class _IReadOnlyEquatableTuple[TItem, TList](_IReadOnlyTuple[TItem, TList], IEquatableTuple[TItem], GenericSpecializedConstraint[TList, ITuple[TItem], IEquatableTuple[TItem]]):
    def __init__(self) -> None: super().__init__()

    @final
    def ToImmutable(self) -> ImmutableTuple[TItem]: return self._GetSpecializedContainer().ToImmutable()
    @final
    def ToImmutableEquatable(self) -> ImmutableEquatableTuple[TItem]: return self._GetSpecializedContainer().ToImmutableEquatable()

    @final
    def AsImmutable(self) -> IEquatableTuple[TItem]: return self._GetSpecializedContainer().AsImmutable()

class ReadOnlyTuple[T](ReadOnlyCollection[T], _IReadOnlyTuple[T, ITuple[T]], IReadOnlyCursorProvider[T], IReversedTupleViewProvider[T]):
    def __init__(self, items: ITuple[T]) -> None:
        def updateReversed(func: IFunction[ITuple[T]]) -> None: self.__reversed = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__reversed: IFunction[ITuple[T]] = self._CreateReversedView(updateReversed) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    def AsReversed(self) -> ITuple[T]: return self.__reversed.GetValue()
    
    def AsReadOnly(self) -> ITuple[T]: return self

    def AsImmutable(self) -> ITuple[T]: return self._GetInnerContainer().AsImmutable()
    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetInnerContainer().ToImmutable()
class ReadOnlyEquatableTuple[T](ReadOnlyEquatableCollection[T], _IReadOnlyEquatableTuple[T, IEquatableTuple[T]], IReadOnlyCursorProvider[T], IReversedEquatableTupleViewProvider[T]):
    def __init__(self, items: IEquatableTuple[T]) -> None:
        def updateReversed(func: IFunction[IEquatableTuple[T]]) -> None: self.__reversed = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__reversed: IFunction[IEquatableTuple[T]] = self._CreateReversedView(updateReversed) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider

    def _AsSpecialized(self, container: IEquatableTuple[T]) -> IEquatableTuple[T]: return container

    def Equals(self, item: object) -> bool: return AreTuplesEqual(self, item)
    
    def AsReversed(self) -> IEquatableTuple[T]: return self.__reversed.GetValue()
    
    def AsReadOnly(self) -> IEquatableTuple[T]: return self

class ReadOnlySortedTuple[T: SupportsEqualityAndRichComparison](SortedCollectionBase[T], _IReadOnlyTuple[T, ISortedTuple[T]], IReadOnlyCursorProvider[T], IReversedSortedTupleViewProvider[T]):
    def __init__(self, items: ISortedTuple[T]) -> None:
        def updateReversed(func: IFunction[ISortedTuple[T]]) -> None: self.__reversed = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__reversed: IFunction[ISortedTuple[T]] = self._CreateReversedView(updateReversed) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable()
    def ToImmutableSorted(self) -> ImmutableSortedTuple[T]: return self._GetContainer().ToImmutableSorted()
    
    def TryBisect(self, item: T, right: bool = False) -> DualValueBool[int]: return self._GetContainer().TryBisect(item, right)
    def TryBisectWithKey[U: SupportsEqualityAndRichComparison](self, item: U, converter: Converter[T, U], right: bool = False) -> DualValueBool[int]: return self._GetContainer().TryBisectWithKey(item, converter, right)
    
    def AsReversed(self) -> ISortedTuple[T]: return self.__reversed.GetValue()
    
    def AsReadOnly(self) -> ISortedTuple[T]: return self

    def AsImmutable(self) -> ISortedTuple[T]: return self._GetContainer().AsImmutable()