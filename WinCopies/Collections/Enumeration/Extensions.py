
from abc import abstractmethod
from enum import auto
from typing import final

from WinCopies.Collections.Enumeration import ThrowIterationInactiveError
from WinCopies.Collections.Enumeration.Core import EnumeratorBase
from WinCopies.Enum import HasFlag
from WinCopies.Typing.Delegate import Function, Predicate
from WinCopies.Typing.Enum import IntFlag

class DelegateEnumerator[T](EnumeratorBase[T]):
    def __init__(self) -> None:
        super().__init__()

        self.__moveNext: Function[bool]|None = None
    
    @abstractmethod
    def _OnMoveNext(self) -> Function[bool]|None:
        ...
    
    def _OnStarting(self) -> bool:
        def moveNext() -> bool:
            func: Function[bool]|None = self._OnMoveNext()

            if func is None: return False
            
            self.__moveNext = func

            return func()

        if super()._OnStarting():
            self.__moveNext = moveNext

            return True
        
        return False
    
    def _MoveNextOverride(self) -> bool:
        return False if self.__moveNext is None else self.__moveNext()
    
    def _OnEnded(self) -> None:
        self.__moveNext = None

        super()._OnEnded()

class IncrementalEnumerationOptions(IntFlag):
    """Tells how an incremental enumerator goes through its indices."""

    Null = 0
    """The indices go up from 0, and their number is read at each step."""
    FixedSize = auto()
    """The number of indices is read once, each time that the enumeration starts. It changes nothing to a reversed enumeration, which reads it once in any case."""
    Reversed = auto()
    """The indices go down from the last one to 0, and their number is read once, each time that the enumeration starts."""

class IncrementalEnumerator[T](EnumeratorBase[T]):
    """
    Goes through indices one by one, and lets its derived class give the item of each of them.

    The number of indices is read only between the start of an enumeration and its end. An enumerator that is not started, or that is reset, thus follows the changes made until it starts, and one whose source does not answer any more can still be stopped.

    Args:
        options: How to go through the indices.
    """
    def __init__(self, options: IncrementalEnumerationOptions = IncrementalEnumerationOptions.Null) -> None:
        def getDelegates() -> tuple[Function[int], Predicate[int]]:
            def getDelegates(func: Function[int]) -> tuple[Function[int], Predicate[int]]:
                def movePrevious(i: int) -> bool:
                    if i < 1: return False

                    self._SetValue(i - 1)

                    return True
                def moveNext(i: int) -> bool:
                    if (i := i + 1) < func():
                        self._SetValue(i)

                        return True

                    return False

                return (func, movePrevious) if HasFlag(options, IncrementalEnumerationOptions.Reversed) else (lambda: -1, moveNext)

            def getMaxValue() -> Function[int]:
                if HasFlag(options, IncrementalEnumerationOptions.FixedSize):
                    maxValue: int = self._GetMaxValue()

                    return lambda: maxValue

                return self._GetMaxValue
            
            return getDelegates(getMaxValue())
        
        super().__init__()

        self.__i: int = -1

        self.__start: Function[tuple[Function[int], Predicate[int]]] = getDelegates
        self.__moveNext: Predicate[int] = IncrementalEnumerator.__GetIterationInactiveErrorDelegate()

    @staticmethod
    def __GetIterationInactiveErrorDelegate() -> Predicate[int]: return lambda _: ThrowIterationInactiveError()
    
    @final
    def __Reset(self) -> None:
        self.__i = -1
        self.__moveNext = IncrementalEnumerator.__GetIterationInactiveErrorDelegate()
    
    @final
    def _GetValue(self) -> int:
        return self.__i
    @final
    def _SetValue(self, value: int) -> None:
        self.__i = value
    
    @abstractmethod
    def _GetMaxValue(self) -> int:
        """
        Gets the number of indices to go through, which is one more than the last of them.

        Returns:
            The number of indices."""
        ...

    def _OnStarting(self) -> bool:
        if super()._OnStarting():
            delegates: tuple[Function[int], Predicate[int]] = self.__start()

            self.__i = delegates[0]()
            self.__moveNext = delegates[1]

            return True

        return False
    
    def IsResetSupported(self) -> bool: return True
    
    def _MoveNextOverride(self) -> bool:
        if self.__moveNext(self.__i): return True
        
        self.__Reset()

        return False
    
    def _OnAborted(self) -> None: self.__Reset()
    
    def _ResetOverride(self) -> bool:
        self.__Reset()

        return True