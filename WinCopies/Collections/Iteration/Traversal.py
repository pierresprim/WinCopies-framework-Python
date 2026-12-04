from abc import abstractmethod
from collections.abc import Iterable, Iterator
from typing import overload, Final

from WinCopies import IInterface, IsTrue
from WinCopies.Collections import Generator
from WinCopies.Collections.Enumeration import GetIterationContext
from WinCopies.Collections.Iteration import PrependItem, GetFirst
from WinCopies.Typing import INullable
from WinCopies.Typing.Delegate import Action, Method, Function, Predicate, NullablePredicate
from WinCopies.Typing.Extensions import IExceptionGroupBuilder, ExceptionGroupBuilder
from WinCopies.Typing.Pairing import DualResult, CreateDualResult

_NONE: Final = object()

@overload
def Loop[T](items: Iterable[T], action: Method[T]) -> bool: ...
@overload
def Loop[T](items: None, action: Method[T]) -> None: ...
@overload
def Loop[T](items: Iterable[T]|None, action: Method[T]) -> bool|None: ...

def Loop[T](items: Iterable[T]|None, action: Method[T]) -> bool|None:
    if items is None: return None

    item: object = _NONE

    with GetIterationContext(items) as context:
        for item in context.AsIterator(): action(item)

    return item is not _NONE

@overload
def Enumerate[T](items: Iterable[T]) -> DualResult[Iterator[T], Function[bool]]: ...
@overload
def Enumerate(items: None) -> None: ...
@overload
def Enumerate[T](items: Iterable[T]|None) -> DualResult[Iterator[T], Function[bool]]|None: ...

def Enumerate[T](items: Iterable[T]|None) -> DualResult[Iterator[T], Function[bool]]|None:
    if items is None: return None
    
    item: object = _NONE

    def loop() -> Generator[T]:
        nonlocal item

        with GetIterationContext(items) as context:
            for item in context.AsIterator(): yield item

    return CreateDualResult(loop(), lambda: item is not _NONE)

@overload
def Iterate[T](items: Iterable[T], action: Method[Iterable[T]], firstAction: Predicate[T]|None) -> bool: ...
@overload
def Iterate[T](items: None, action: Method[Iterable[T]], firstAction: Predicate[T]|None) -> None: ...
@overload
def Iterate[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Predicate[T]|None) -> bool|None: ...

def Iterate[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Predicate[T]|None) -> bool|None:
    def iterate(items: Iterable[T]) -> bool:
        def enumerate() -> bool:
            item: object = _NONE

            def loop() -> Generator[T]:
                nonlocal item

                with GetIterationContext(items) as context:
                    for item in context.AsIterator(): yield item

            action(loop())

            return item is not _NONE

        def iterate(firstAction: Predicate[T]) -> bool:
            def iterate(first: T) -> bool:
                if firstAction(first):
                    action(PrependItem(items, first))

                    return True

                return False

            nonlocal items

            first: INullable[T] = GetFirst(items := iter(items))
            
            return first.HasValue() and iterate(first.GetValue())

        return enumerate() if firstAction is None else iterate(firstAction)

    return None if items is None else iterate(items)

class IExceptionGroupBuilderProvider(IInterface):
    """
    Lets the caller of a safe loop choose how the exceptions caught during the iteration are collected and raised, and what is done once the iteration is over.

    The loop creates a builder for each iteration and pushes into it each Exception it catches. Once the iteration is over, it calls Finalize, then lets the builder raise the exceptions.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def CreateExceptionGroupBuilder(self) -> IExceptionGroupBuilder:
        """
        Creates the builder that collects the exceptions caught during one iteration.

        Returns:
            A new builder, whose TryThrow raises the collected exceptions, if any, once the iteration is over."""
        ...

    @abstractmethod
    def Finalize(self, errored: bool) -> None:
        """
        Ends an iteration, before the collected exceptions are raised.

        It is called once the iteration is over, and also, with True, when an exception that is not caught interrupts the iteration.

        Args:
            errored: Whether an exception was caught during the iteration, or interrupted it."""
        ...

def __ProcessSafe(func: NullablePredicate[Method[Exception]], finalizer: IExceptionGroupBuilderProvider|Method[bool]|None) -> bool|None:
    def process(exceptions: IExceptionGroupBuilder, finalizer: Method[bool]|None) -> bool|None:
        try: result: bool|None = func(exceptions.Push)
        
        except BaseException as e:
            try:
                if finalizer is not None: finalizer(True)
            finally: raise e
        
        if finalizer is not None: finalizer(exceptions.HasItems())

        exceptions.TryThrow()

        return result

    match finalizer:
        case None: return process(ExceptionGroupBuilder(), None)
        case IExceptionGroupBuilderProvider(): return process(finalizer.CreateExceptionGroupBuilder(), finalizer.Finalize)

        case _: return process(ExceptionGroupBuilder(), finalizer)
def __IterateSafe(func: Predicate[Method[Exception]], finalizer: IExceptionGroupBuilderProvider|Method[bool]|None) -> bool:
    return IsTrue(__ProcessSafe(func, finalizer))

def ForEachItemUntil[T](items: Iterable[T]|None, predicate: Predicate[T], safe: bool|IExceptionGroupBuilderProvider|Method[bool] = False) -> bool|None:
    """
    Iterates over items until the given predicate returns True.

    Args:
        items: The items to iterate over.
        predicate: A function to test each item.
        safe: How the exceptions raised by the predicate are handled. False lets the first one propagate at once. True catches each Exception, goes on, and raises them once the iteration is over, the exception alone or an ExceptionGroup of them all. A method does the same, and is called once the iteration is over with whether an exception was caught; it is also called, with True, when an exception that is not caught interrupts the iteration. An IExceptionGroupBuilderProvider does the same as a method, through its Finalize method, except that the exceptions are collected by the builder it creates, which decides how they are raised.

    Returns:
        - None if no items processed
        - True if predicate matched
        - False if completed without match.
    """
    def _enumerate(predicate: Predicate[T]) -> bool|None:
        item: object = _NONE

        with GetIterationContext(items) as context:
            for item in context.AsIterator():
                if predicate(item): return True
        
        return None if item is _NONE else False
    
    def enumerate() -> bool|None: return _enumerate(predicate)

    def iterate(finalizer: IExceptionGroupBuilderProvider|Method[bool]|None = None) -> bool|None:
        def process(item: T, onError: Method[Exception]) -> bool:
            try: return predicate(item)
            except Exception as e: onError(e)

            return False

        return __ProcessSafe(lambda onError: _enumerate(lambda item: process(item, onError)), finalizer)

    return None if items is None else ((iterate() if safe else enumerate()) if isinstance(safe, bool) else iterate(safe))

def IterateSafe(iterator: Predicate[Action], action: Action, safe: bool|IExceptionGroupBuilderProvider|Method[bool]) -> bool:
    def iterate(finalizer: IExceptionGroupBuilderProvider|Method[bool]|None = None) -> bool:
        def process(onError: Method[Exception]) -> None:
            try: action()
            except Exception as e: onError(e)
        
        return __IterateSafe(lambda onError: iterator(lambda: process(onError)), finalizer)
    
    return (iterate() if safe else iterator(action)) if isinstance(safe, bool) else iterate(safe)

@overload
def EnumerateSafe[T](items: Iterable[T], action: Method[T], safe: bool|IExceptionGroupBuilderProvider|Method[bool]) -> bool: ...
@overload
def EnumerateSafe[T](items: None, action: Method[T], safe: bool|IExceptionGroupBuilderProvider|Method[bool]) -> None: ...
@overload
def EnumerateSafe[T](items: Iterable[T]|None, action: Method[T], safe: bool|IExceptionGroupBuilderProvider|Method[bool]) -> bool|None: ...

def EnumerateSafe[T](items: Iterable[T]|None, action: Method[T], safe: bool|IExceptionGroupBuilderProvider|Method[bool]) -> bool|None:
    def iterate(items: Iterable[T], finalizer: IExceptionGroupBuilderProvider|Method[bool]|None = None) -> bool:
        def process(item: T, onError: Method[Exception]) -> None:
            try: action(item)
            except Exception as e: onError(e)

        return __IterateSafe(lambda onError: Loop(items, lambda item: process(item, onError)), finalizer)

    return None if items is None else ((iterate(items) if safe else Loop(items, action)) if isinstance(safe, bool) else iterate(items, safe))