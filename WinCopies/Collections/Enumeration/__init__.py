from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Iterator, Generator as _Generator
from enum import Flag, auto
from types import TracebackType
from typing import final, Any, NoReturn, Self

from WinCopies import IInterface, IContextManager, Abstract
from WinCopies.Collections import Generator
from WinCopies.Collections.Util import _Outside # pyright: ignore[reportPrivateUsage]
from WinCopies.Enum import AddFlag, HasFlag
from WinCopies.Typing import InvalidOperationError
from WinCopies.Typing.Discard import InvalidatedError, BrokenObjectError
from WinCopies.Typing.Enum import IntEnum
from WinCopies.Typing.Generic import GenericConstraint, IGenericConstraintImplementation

def GetIterationInactiveError() -> InvalidOperationError:
    return InvalidOperationError("Iteration is not active.")
def ThrowIterationInactiveError() -> NoReturn:
    raise GetIterationInactiveError()

class IterationState(IntEnum):
    Idle = 0
    """Iteration has not yet started."""
    Started = 1
    """Iterator is in run state."""
    Ended = 2
    """Iteration has terminated."""

class IterationResult(IntEnum):
    Faulted = -6
    """Iteration terminated because an error occurred."""
    Revoked = -5
    Invalidated = -4
    """Iteration was invalidated because the source mutated."""
    Stopped = -3
    """Iteration was canceled."""
    Failed = -2
    """Iteration failed to start."""
    Idle = -1
    """Iteration has not yet started."""
    Running = 0
    """Iterator is in run state."""
    Completed = 1
    """Iteration was successfully completed, possibly without yielding any item. If the enumerator is empty by design, NoData should be reported."""
    NoData = 2
    """The enumerator is empty by design. An enumeration that completed without yielding any item should report Completed."""

    @final
    def HasCompleted(self) -> bool:
        return self > IterationResult.Running
    @final
    def HasTerminated(self) -> bool:
        return _Outside(IterationResult.Idle, self, IterationResult.Running)

class IterationData(Flag):
    Null = 0
    HasProcessedItems = auto()
    Revoked = auto()
    Faulted = auto()

class EnumerationAbortReason(IntEnum):
    Null = 0
    Stopped = 1
    Invalidated = 2
    Revoked = 3
    Errored = 4

class IIterationStatusBase(IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetState(self) -> IterationState:
        ...
    
    @final
    def IsStarted(self) -> bool:
        return self.GetState() == IterationState.Started
class IIterationStatus(IIterationStatusBase):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetResult(self) -> IterationResult:
        ...
    
    @abstractmethod
    def GetData(self) -> IterationData:
        ...
    
    @final
    def HasProcessedItems(self) -> bool:
        return HasFlag(self.GetData(), IterationData.HasProcessedItems)
    @final
    def HasFaulted(self, strict: bool|None = None) -> bool:
        def hasResult() -> bool: return self.GetResult() < IterationResult.Stopped
        def hasFlag() -> bool: return HasFlag(self.GetData(), IterationData.Faulted)

        match strict:
            case True: return hasResult()
            case False: return hasFlag()
            
            case _: return hasResult() or hasFlag()
    
    @final
    def IsErrored(self, strict: bool|None = None) -> bool:
        def getValue() -> IterationResult:
            match strict:
                case True: return IterationResult.Revoked
                case False: return IterationResult.Stopped

                case _: return IterationResult.Failed
        
        return self.GetResult() < getValue()
    @final
    def TryGetIterationError(self) -> InvalidOperationError|None:
        match self.GetResult():
            case IterationResult.Faulted: return BrokenObjectError("The iteration has faulted.")
            case IterationResult.Invalidated|IterationResult.Revoked: return InvalidatedError()
            case IterationResult.Stopped: return InvalidOperationError("The iteration has been stopped.")

            case _: return None
    @final
    def ThrowIfErrored(self) -> None:
        exception: InvalidOperationError|None = self.TryGetIterationError()

        if exception is not None: raise exception

@final
class _ReadOnlyIterationStatus(Abstract, IIterationStatus):
    def __init__(self, iterationStatus: IterationStatus) -> None:
        super().__init__()

        self.__iterationStatus: IterationStatus = iterationStatus

    def GetState(self) -> IterationState: return self.__iterationStatus.GetState()
    def GetResult(self) -> IterationResult: return self.__iterationStatus.GetResult()

    def GetData(self) -> IterationData: return self.__iterationStatus.GetData()
class IterationStatus(Abstract, IIterationStatusBase):
    def __init__(self) -> None:
        super().__init__()

        self.__state: IterationState = IterationState.Idle
        self.__result: IterationResult = IterationResult.Idle

        self.__data: IterationData = IterationData.Null

        self.__readOnly: IIterationStatus = _ReadOnlyIterationStatus(self)

    @final
    def __AddFlag(self, value: IterationData) -> None:
        self.__data = AddFlag(self.__data, value)

    @final
    def GetState(self) -> IterationState: return self.__state
    @final
    def GetResult(self) -> IterationResult: return self.__result
    
    @final
    def GetData(self) -> IterationData: return self.__data

    @final
    def NotifyItemProcessed(self) -> None:
        self.__AddFlag(IterationData.HasProcessedItems)

    @final
    def Reset(self) -> None:
        self.__state = IterationState.Idle
        self.__result = IterationResult.Idle

        self.__data = IterationData.Null

    @final
    def Start(self) -> None:
        self.__state = IterationState.Started
        self.__result = IterationResult.Running

    @final
    def __Terminate(self, result: IterationResult) -> None:
        self.__state = IterationState.Ended
        self.__result = result

    @final
    def Complete(self) -> None:
        self.__Terminate(IterationResult.Completed)

    @final
    def Fail(self) -> None:
        self.__Terminate(IterationResult.Failed)
    
    @final
    def Stop(self) -> None:
        self.__Terminate(IterationResult.Stopped)
    @final
    def Invalidate(self) -> None:
        self.__Terminate(IterationResult.Invalidated)
    @final
    def Revoke(self) -> None:
        if self.__state < IterationState.Ended: self.__Terminate(IterationResult.Revoked)

        self.__AddFlag(IterationData.Revoked)

    @final
    def Fault(self, notify: bool = True) -> bool:
        running: bool = self.IsStarted()

        if notify and running: self.__result = IterationResult.Faulted

        self.__AddFlag(IterationData.Faulted)

        return running
    @final
    def Unfault(self) -> None:
        if self.IsStarted(): self.__result = IterationResult.Running

    @final
    def Abort(self) -> None:
        self.__Terminate(IterationResult.Faulted)

        self.__AddFlag(IterationData.Faulted)

    @final
    def AsReadOnly(self) -> IIterationStatus:
        return self.__readOnly

@final
class _NoData(Abstract, IIterationStatus):
    def __init__(self) -> None: super().__init__()

    def GetState(self) -> IterationState: return IterationState.Ended
    def GetResult(self) -> IterationResult: return IterationResult.NoData

    def GetData(self) -> IterationData: return IterationData.Null

__noData: IIterationStatus = _NoData()

def GetNoDataEnumerationStatus() -> IIterationStatus:
    return __noData

class IStepMover[T](IInterface):
    """Provides items one at a time, each step moving to the next one."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetNext(self) -> T:
        """
        Moves to the next item and returns it.

        Returns:
            The next item.

        Raises:
            StopIteration: If there is no next item."""
        ...

class IIterationContext[T](IContextManager):
    """Provides an iterator over items, within a with statement whose exit ends what the context started."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AsIterator(self) -> Iterator[T]:
        """
        Gets an iterator over the items that this object provides.

        Returns:
            An iterator over the items."""
        ...
    @abstractmethod
    def AsIterationContext(self) -> IterationContext[T]:
        """
        Gets this object as an IterationContext, an iteration context that a for statement iterates over directly.

        Returns:
            An IterationContext over the same items, this object itself when it is one."""
        ...
class IterationContext[T](Abstract, Iterator[T], IIterationContext[T]):
    """
    Provides an iteration context that is its own iterator, so that a for statement iterates over it directly, within the with statement that the context manages.

    A context is iterated once. A second for statement over it resumes where the first one stopped, and reads nothing once the items are exhausted.

    Remarks:
        IterationContext of WinCopies.Collections.Enumeration.Core, an enumerator that is also a Python iterator, has the same name but another role, and neither type derives from the other. AsIterationContext gives an enumerator as this type.
    """
    def __init__(self) -> None: super().__init__()

    @final
    def AsIterator(self) -> Iterator[T]: return self
    @final
    def AsIterationContext(self) -> IterationContext[T]: return self
class EnumerationContext[T](IterationContext[T], IStepMover[T]):
    """Provides an iteration context whose items GetNext provides, such as an enumerator. Each step of a for statement calls GetNext, and the StopIteration that it raises after the last item ends the for statement."""

    def __init__(self) -> None: super().__init__()
    
    @final
    def __next__(self) -> T: return self.GetNext()
    @final
    def __iter__(self) -> Self: return self

class _IterationContextBase[TItem, TIterator](IterationContext[TItem], GenericConstraint[TIterator, Iterator[TItem]]):
    """
    Provides an iteration context over an iterator that it holds, which a for statement iterates over directly.

    Args:
        iterator: The iterator to iterate over.
    """
    def __init__(self, iterator: TIterator) -> None:
        super().__init__()

        self.__iterator: TIterator = iterator

    @final
    def _GetContainer(self) -> TIterator: return self.__iterator

    @final
    def __iter__(self) -> Iterator[TItem]: return self._GetInnerContainer()
    @final
    def __next__(self) -> TItem: return next(self._GetInnerContainer())

@final
class _IterationContext[T](_IterationContextBase[T, Iterator[T]], IGenericConstraintImplementation[Iterator[T]]):
    """
    Provides the iterator that GetIterationContext gets from a Python iterable. The exit of a with statement does nothing to it, so that an iterator that the caller passed is neither closed nor stopped, and stays to the caller.

    Args:
        iterator: The iterator to iterate over.
    """
    def __init__(self, iterator: Iterator[T]) -> None: super().__init__(iterator)
@final
class _GenerationContext[T](_IterationContextBase[T, Generator[T]], IGenericConstraintImplementation[Generator[T]]):
    """
    Provides the iterator of a generator that the caller created for this iteration. The exit of a with statement closes the generator, which runs its finally clauses and the exits of its own with statements, so that an enumerator that it holds is stopped at once.

    Args:
        generator: The generator to iterate over.
    """
    def __init__(self, generator: Generator[T]) -> None: super().__init__(generator)

    def _OnExiting(self, excType: type[Exception]|None, exc: Exception|None, traceback: TracebackType|None) -> bool|None:
        self._GetContainer().close()

        return super()._OnExiting(excType, exc, traceback)

class IEnumerable[T](IInterface):
    """Provides an iteration context over its own items, which GetIterationContext gives for this object, so that the object decides what the exit of the with statement ends."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetIterationContext(self) -> IterationContext[T]:
        """
        Gets an iteration context over the items of this object.

        Returns:
            An iteration context over the items."""
        ...

@final
class _EmptyIterationContext[T](IterationContext[T]):
    """Provides an iterator over no items. It is its own iterator and has no state, so that a single instance serves every with statement, nested ones included."""

    def __init__(self) -> None: super().__init__()

    def __iter__(self) -> Iterator[T]: return self

    def __next__(self) -> T: raise StopIteration()

__emptyIterationContext: _EmptyIterationContext[Any] = _EmptyIterationContext[Any]()

def _GetEmptyIterationContext[T]() -> IterationContext[T]: # pyright: ignore[reportInvalidTypeVarUse]
    return __emptyIterationContext

def _GetIterationContext[T](items: IEnumerable[T]|Iterable[T], disposeGenerator: bool = False) -> IterationContext[T]:
    match items:
        case IEnumerable(): return items.GetIterationContext()
        case _Generator() if disposeGenerator: return _GenerationContext[T](items)
        
        case _: return _IterationContext[T](iter(items))

def TryGetIterationContext[T](items: IEnumerable[T]|Iterable[T]|None, disposeGenerator: bool = False) -> IterationContext[T]|None:
    """
    Gets an iteration context over the given items, as GetIterationContext does, or None for None.

    Args:
        items: The items to iterate over, or None.
        disposeGenerator: Whether the exit of the with statement closes items when it is a generator, as for GetIterationContext.

    Returns:
        An iteration context over the items, or None if items is None.
    """
    return None if items is None else _GetIterationContext(items, disposeGenerator)
def GetIterationContext[T](items: IEnumerable[T]|Iterable[T]|None, disposeGenerator: bool = False) -> IterationContext[T]:
    """
    Gets an iteration context over the given items, to iterate over them within a with statement.

    For an IEnumerable, the context is the one that the object gives. For a collection of the framework, it is by default its enumerator, which the exit of the with statement stops, so that it leaves the registry of the collection at once. A collection backed by a Python container or generator gives a context over it instead, without building an enumerator, and an empty collection gives an empty context. For any other iterable, the exit does nothing, so that an iterator that the caller passed is neither closed nor stopped, and stays to the caller. A generator is the exception when disposeGenerator is True. The exit then closes it, so that an enumerator that it holds is stopped as well. A caller asks for it only for a generator that it created for this iteration.

    Args:
        items: The items to iterate over, or None.
        disposeGenerator: Whether the exit of the with statement closes items when it is a generator. It has no effect on an IEnumerable, which gives its own context, nor on an iterable that is not a generator.

    Returns:
        An iteration context over the items, or an empty iteration context if items is None.
    """
    return _GetEmptyIterationContext() if items is None else _GetIterationContext(items, disposeGenerator)