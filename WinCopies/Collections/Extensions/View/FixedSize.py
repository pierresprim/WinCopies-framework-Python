from typing import final

from WinCopies.Collections.Abstraction.Enumeration import TryCreateEnumerator, TryCreateResumableEnumerator
from WinCopies.Collections.Core import Mutability, ISwappable
from WinCopies.Collections.Core.Buffering import IReadOnlyLinkedCursorProvider
from WinCopies.Collections.Core.Buffering.Collection import IReadOnlyCursorProvider
from WinCopies.Collections.Enumeration.Core import IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions.Core import ICollectionMonitors, ITuple, IArray, IList, ImmutableTuple
from WinCopies.Collections.Extensions.View import IReversedArrayViewProvider
from WinCopies.Collections.ObjectModel import FixedSizeCollection
from WinCopies.Typing.Delegate import IFunction

class FixedSizeArray[T](FixedSizeCollection[T], IReversedArrayViewProvider[T], ISwappable[int, T], IReadOnlyCursorProvider[T]):
    def __init__(self, items: IList[T]) -> None:
        def updateReversed(func: IFunction[IArray[T]]) -> None: self.__reversed = func
        def updateCursorProvider(func: IFunction[IReadOnlyLinkedCursorProvider[T]]) -> None: self.__cursorProvider = func
        
        super().__init__(items)

        self.__reversed: IFunction[IArray[T]] = self._CreateReversedView(updateReversed) # type: ignore[no-redef]
        self.__cursorProvider: IFunction[IReadOnlyLinkedCursorProvider[T]] = self._CreateCursorProvider(updateCursorProvider) # type: ignore[no-redef]

    @final
    def _GetCursorProvider(self) -> IFunction[IReadOnlyLinkedCursorProvider[T]]: return self.__cursorProvider
    
    def GetMutability(self) -> Mutability: return Mutability.FixedSize
    def TryGetSourceMutability(self) -> Mutability: return self._GetContainer().GetSourceMutability()
    
    def GetCollectionMonitors(self) -> ICollectionMonitors: return self._GetContainer().GetCollectionMonitors()
    
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return TryCreateEnumerator(self._GetContainer().TryGetEnumerator())
    def TryGetResumableEnumerator(self) -> IResumableEnumerator[T]|None: return TryCreateResumableEnumerator(self._GetContainer().TryGetResumableEnumerator())
    
    def AsReversed(self) -> IArray[T]: return self.__reversed.GetValue()

    def AsImmutable(self) -> ITuple[T]: return self._GetContainer().AsImmutable()
    def ToImmutable(self) -> ImmutableTuple[T]: return self._GetContainer().ToImmutable()