from collections.abc import Iterable, Iterator, Collection
from typing import overload, Callable

from WinCopies import IsTrue, IsTruthy, Not
from WinCopies.Collections import Generator
from WinCopies.Collections.Enumeration import GetIterationContext
from WinCopies.Collections.Enumeration.Core import IEnumerable, ICountableEnumerable, IEnumerator, AsEnumerable, AsIterable
from WinCopies.Collections.Iteration.Enumeration import IZipInfo, Zip as __Zip, TryZip as __TryZip
from WinCopies.Collections.Iteration.Traversal import IExceptionGroupBuilderProvider, Loop as _Loop, Enumerate as _Enumerate, Iterate as _Iterate, ForEachItemUntil as _ForEachItemUntil, EnumerateSafe, IterateSafe
from WinCopies.Delegates import (GetBoolFuncAction, GetNotPredicate,
                                 GetIndexedValueComparison,
                                 GetIndexedValueIndexComparison, GetIndexedValueValueComparison)
from WinCopies.Typing import INullable, INullableItem, GetNullValue, GetNullable, GetNullableItem
from WinCopies.Typing.Delegate import Action, Method, Function, Predicate, NullablePredicate, IndexedValueAction, IndexedValueComparison
from WinCopies.Typing.Pairing import IKeyValuePair, DualResult, DualValueBool, CreateDualValueBool

@overload
def Loop[T](items: IEnumerable[T]|Iterable[T], action: Method[T]) -> bool: ...
@overload
def Loop[T](items: None, action: Method[T]) -> None: ...
@overload
def Loop[T](items: IEnumerable[T]|Iterable[T]|None, action: Method[T]) -> bool|None: ...

def Loop[T](items: IEnumerable[T]|Iterable[T]|None, action: Method[T]) -> bool|None:
    return _Loop(AsIterable(items), action)

@overload
def Enumerate[T](items: IEnumerable[T]|Iterable[T]) -> DualResult[Iterator[T], Function[bool]]: ...
@overload
def Enumerate(items: None) -> None: ...
@overload
def Enumerate[T](items: IEnumerable[T]|Iterable[T]|None) -> DualResult[Iterator[T], Function[bool]]|None: ...

def Enumerate[T](items: IEnumerable[T]|Iterable[T]|None) -> DualResult[Iterator[T], Function[bool]]|None:
    return _Enumerate(AsIterable(items))

@overload
def Iterate[T](items: Iterable[T], action: Method[Iterable[T]], firstAction: Predicate[T]|None = None) -> bool: ...
@overload
def Iterate[T](items: None, action: Method[Iterable[T]], firstAction: Predicate[T]|None = None) -> None: ...
@overload
def Iterate[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Predicate[T]|None = None) -> bool|None: ...

def Iterate[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Predicate[T]|None = None) -> bool|None:
    return _Iterate(items, action, firstAction)

@overload
def IterateFromAll[T](items: Iterable[T], action: Method[Iterable[T]], firstAction: Method[T]) -> bool: ...
@overload
def IterateFromAll[T](items: None, action: Method[Iterable[T]], firstAction: Method[T]) -> None: ...
@overload
def IterateFromAll[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Method[T]) -> bool|None: ...

def IterateFromAll[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Method[T]) -> bool|None:
    def predicate(item: T) -> bool:
        firstAction(item)

        return True
    
    return None if items is None else Iterate(items, action, predicate)

@overload
def IterateFromAllItems[T](items: Iterable[T], action: Method[Iterable[T]], firstAction: Action) -> bool: ...
@overload
def IterateFromAllItems[T](items: None, action: Method[Iterable[T]], firstAction: Action) -> None: ...
@overload
def IterateFromAllItems[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Action) -> bool|None: ...

def IterateFromAllItems[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Action) -> bool|None:
    def predicate(_: T) -> bool:
        firstAction()

        return True
    
    return None if items is None else Iterate(items, action, predicate)

@overload
def IterateItems[T](items: Iterable[T], action: Method[Iterable[T]], firstAction: Function[bool]) -> bool: ...
@overload
def IterateItems[T](items: None, action: Method[Iterable[T]], firstAction: Function[bool]) -> None: ...
@overload
def IterateItems[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Function[bool]) -> bool|None: ...

def IterateItems[T](items: Iterable[T]|None, action: Method[Iterable[T]], firstAction: Function[bool]) -> bool|None:
    def predicate(_: T) -> bool: return firstAction()
    
    return None if items is None else Iterate(items, action, predicate)

def While(func: Function[bool], action: Action, safe: bool|IExceptionGroupBuilderProvider|Method[bool] = False) -> bool:
    """
    Executes the given action while the given condition is True.

    Args:
        func: The condition function to evaluate.
        action: The action to execute on each iteration.
        safe: How the exceptions raised by the action are handled. False lets the first one propagate at once. True catches each Exception, goes on, and raises them once the iteration is over, the exception alone or an ExceptionGroup of them all. A method does the same, and is called once the iteration is over with whether an exception was caught; it is also called, with True, when an exception that is not caught interrupts the iteration. An IExceptionGroupBuilderProvider does the same as a method, through its Finalize method, except that the exceptions are collected by the builder it creates, which decides how they are raised.

    Returns:
        True if the loop executed at least once, False otherwise.
    """
    def iterate(action: Action) -> bool:
        nonlocal func

        if (func := GetBoolFuncAction(func, action))():
            while func(): pass
            
            return True

        return False
    
    return IterateSafe(iterate, action, safe)
def Until(func: Function[bool], action: Action, safe: bool|IExceptionGroupBuilderProvider|Method[bool] = False) -> bool:
    """
    Executes the given action until the given condition is True.

    Args:
        func: The condition function to evaluate.
        action: The action to execute on each iteration.
        safe: How the exceptions raised by the action are handled. False lets the first one propagate at once. True catches each Exception, goes on, and raises them once the iteration is over, the exception alone or an ExceptionGroup of them all. A method does the same, and is called once the iteration is over with whether an exception was caught; it is also called, with True, when an exception that is not caught interrupts the iteration. An IExceptionGroupBuilderProvider does the same as a method, through its Finalize method, except that the exceptions are collected by the builder it creates, which decides how they are raised.

    Returns:
        True if the loop executed at least once, False if the condition was already True.
    """
    def iterate(action: Action) -> bool:
        action()
        
        while not func(): action()

        return True
    
    return (not func()) and IterateSafe(iterate, action, safe)

def __Do(action: Action, func: Function[bool], loop: Callable[[Function[bool], Action], bool]) -> bool:
    action()

    return loop(func, action)
def DoWhile(action: Action, func: Function[bool]) -> bool:
    """
    Executes the given action at least once, then continues while the given condition is True.

    Args:
        action: The action to execute on each iteration.
        func: The condition function to evaluate.

    Returns:
        True if the loop executed at least once, False otherwise.
    """
    return __Do(action, func, While)
def DoUntil(action: Action, func: Function[bool]) -> bool:
    """
    Executes the given action at least once, then continues until the given condition is True.

    Args:
        action: The action to execute on each iteration.
        func: The condition function to evaluate.

    Returns:
        True if the loop executed at least once, False if the condition was already True after first execution.
    """
    return __Do(action, func, Until)

def ForEachUntilTrue[T](items: Iterable[T]|None, action: IndexedValueComparison[T]) -> DualValueBool[int]|None:
    """
    Iterates over items with index, executing the given action until it returns True.

    Args:
        items: The items to iterate over.
        action: A function taking index and item, returning True to stop iteration.

    Returns:
        - None if no items
        - DualValueBool with last index and False if stopped early, or DualValueBool with last index and True if completed all items.
    """
    if items is None: return None

    i: int = -1

    with GetIterationContext(items) as context:
        for item in context.AsIterator():
            i += 1

            if action(i, item): return CreateDualValueBool(i, False)
    
    return None if i == -1 else CreateDualValueBool(i, True)
def ForEachItemUntil[T](items: IEnumerable[T]|Iterable[T]|None, predicate: Predicate[T], safe: bool|IExceptionGroupBuilderProvider|Method[bool] = False) -> bool|None:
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
    return None if items is None else _ForEachItemUntil(AsIterable(items), predicate, safe)

def ForEach[T](items: Iterable[T]|None, action: IndexedValueComparison[T]) -> DualValueBool[int]|None:
    """
    Iterates over items with index, executing the given action while it returns True.

    Args:
        items: The items to iterate over.
        action: A function taking index and item, returning False to stop iteration.

    Returns:
        - None if no items
        - DualValueBool with last index and False if stopped early, or DualValueBool with last index and True if completed all items.
    """
    return None if items is None else ForEachUntilTrue(items, lambda index, item: not action(index, item))
def ForEachValue[T](action: IndexedValueComparison[T], *values: T) -> DualValueBool[int]|None:
    """
    Iterates over variadic values with index, executing the given action while it returns True.

    Args:
        action: A function taking index and value, returning False to stop iteration.
        *values: The values to iterate over.

    Returns:
        - None if no values
        - DualValueBool with last index and False if stopped early, or DualValueBool with last index and True if completed all values.
    """
    return ForEach(values, action)

def TryDoForEach[T](items: Iterable[T]|None, action: IndexedValueAction[T]) -> int|None:
    """
    Executes the given action for each item with its index.

    Args:
        items: The items to iterate over.
        action: A function taking index and item.

    Returns:
        - None if items is None.
        - The last index processed, or -1 if no items.
    """
    if items is None: return None

    i: int = -1

    with GetIterationContext(items) as context:
        for item in context.AsIterator():
            i += 1

            action(i, item)
    
    return i
def DoForEach[T](items: Iterable[T]|None, action: IndexedValueAction[T]) -> int:
    """
    Executes the given action for each item with its index.

    Args:
        items: The items to iterate over.
        action: A function taking index and item.

    Returns:
        - The last index processed, or -1 if no items.
    """
    result: int|None = TryDoForEach(items, action)

    return -1 if result is None else result

def DoForEachValue[T](action: IndexedValueAction[T], *values: T) -> int:
    """
    Executes the given action for each variadic value with its index.

    Args:
        action: A function taking index and value.
        *values: The values to iterate over.

    Returns:
        The last index processed, or -1 if no values.
    """
    return DoForEach(values, action)

def ForEachItem[T](items: IEnumerable[T]|Iterable[T]|None, predicate: Predicate[T], safe: bool|IExceptionGroupBuilderProvider|Method[bool] = False) -> bool|None:
    """
    Iterates over items while the given predicate returns True.

    Args:
        items: The items to iterate over.
        predicate: A function to test each item.
        safe: How the exceptions raised by the predicate are handled. False lets the first one propagate at once. True catches each Exception, goes on, and raises them once the iteration is over, the exception alone or an ExceptionGroup of them all. A method does the same, and is called once the iteration is over with whether an exception was caught; it is also called, with True, when an exception that is not caught interrupts the iteration. An IExceptionGroupBuilderProvider does the same as a method, through its Finalize method, except that the exceptions are collected by the builder it creates, which decides how they are raised.

    Returns:
        - None if no item processed
        - True if completed all items
        - False if stopped early.
    """
    return None if items is None else Not(ForEachItemUntil(items, GetNotPredicate(predicate), safe))
def ForEachArg[T](predicate: Predicate[T], *values: T) -> bool|None:
    """
    Iterates over variadic values while the given predicate returns True.

    Args:
        predicate: A function to test each value.
        *values: The values to iterate over.

    Returns:
        - None if no value processed
        - True if completed all values
        - False if stopped early.
    """
    return ForEachItem(values, predicate)

def TryDoForEachItem[T](items: IEnumerable[T]|Iterable[T]|None, action: Method[T], safe: bool|IExceptionGroupBuilderProvider|Method[bool] = False) -> bool|None:
    """
    Executes the given action for each item in items.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item.
        safe: How the exceptions raised by the action are handled. False lets the first one propagate at once. True catches each Exception, goes on, and raises them once the iteration is over, the exception alone or an ExceptionGroup of them all. A method does the same, and is called once the iteration is over with whether an exception was caught; it is also called, with True, when an exception that is not caught interrupts the iteration. An IExceptionGroupBuilderProvider does the same as a method, through its Finalize method, except that the exceptions are collected by the builder it creates, which decides how they are raised.

    Returns:
        - None if the source was None
        - True if completed all values
        - False if the source was empty.
    """
    return None if items is None else EnumerateSafe(AsIterable(items), action, safe)

def DoForEachItem[T](items: IEnumerable[T]|Iterable[T]|None, action: Method[T], safe: bool|IExceptionGroupBuilderProvider|Method[bool] = False) -> bool:
    """
    Executes the given action for each item in items.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item.
        safe: How the exceptions raised by the action are handled. False lets the first one propagate at once. True catches each Exception, goes on, and raises them once the iteration is over, the exception alone or an ExceptionGroup of them all. A method does the same, and is called once the iteration is over with whether an exception was caught; it is also called, with True, when an exception that is not caught interrupts the iteration. An IExceptionGroupBuilderProvider does the same as a method, through its Finalize method, except that the exceptions are collected by the builder it creates, which decides how they are raised.

    Returns:
        True if completed all values or False if the source was empty.
    """
    return IsTruthy(TryDoForEachItem(items, action, safe))
def DoForEachArg[T](action: Method[T], *values: T) -> bool:
    """
    Executes the given action for each variadic value.

    Args:
        action: A function to execute for each value.
        *values: The values to iterate over.

    Returns:
        True if completed all values or False if the source was empty.
    """
    return DoForEachItem(values, action)

def ForEachWhile[T](items: Iterable[T]|None, predicate: IndexedValueComparison[T], action: IndexedValueAction[T]) -> DualValueBool[int]|None:
    """
    Executes the given action for items while the given predicate is False.

    Args:
        items: The items to iterate over.
        predicate: A function to test each item with its index; iteration stops when True.
        action: A function to execute for each item before the predicate returns True.

    Returns:
        None if no items, DualValueBool with last index and status otherwise.
    """
    if items is None: return None

    def _action(i: int, value: T) -> bool:
        if (predicate(i, value)): return False

        action(i, value)
        
        return True

    return ForEachUntilTrue(items, _action)

def ForEachWhileIndex[T](items: Iterable[T]|None, action: IndexedValueAction[T], index: int) -> DualValueBool[int]|None:
    """
    Executes the given action for items until reaching a specific index.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item.
        index: The index at which to stop.

    Returns:
        None if no items, DualValueBool with last index and status otherwise.
    """
    return None if items is None else ForEachWhile(items, GetIndexedValueIndexComparison(index), action)
def ForEachWhileValue[T](items: Iterable[T]|None, action: IndexedValueAction[T], value: T) -> DualValueBool[int]|None:
    """
    Executes the given action for items until finding a specific value.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item.
        value: The value at which to stop.

    Returns:
        None if no items, DualValueBool with last index and status otherwise.
    """
    return None if items is None else ForEachWhile(items, GetIndexedValueValueComparison(value), action)
def ForEachWhileIndexAndValue[T](items: Iterable[T]|None, action: IndexedValueAction[T], index: int, value: T) -> DualValueBool[int]|None:
    """
    Executes the given action for items until reaching a specific index and value.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item.
        index: The index at which to check.
        value: The value at which to stop.

    Returns:
        None if no items, DualValueBool with last index and status otherwise.
    """
    return None if items is None else ForEachWhile(items, GetIndexedValueComparison(index, value), action)

def ForEachUntil[T](items: Iterable[T]|None, predicate: IndexedValueComparison[T], action: IndexedValueAction[T]) -> DualValueBool[int]|None:
    """
    Executes the given action for items until the given predicate is True.

    Args:
        items: The items to iterate over.
        predicate: A function to test each item with its index; iteration stops when True.
        action: A function to execute for each item including when the predicate returns True.

    Returns:
        None if no items, DualValueBool with last index and status otherwise.
    """
    if items is None: return None

    def _action(i: int, value: T) -> bool:
        if (predicate(i, value)):
            action(i, value)

            return True
        
        return False

    return ForEachUntilTrue(items, _action)

def ForEachUntilIndex[T](items: Iterable[T]|None, action: IndexedValueAction[T], index: int) -> DualValueBool[int]|None:
    """
    Executes the given action for items until reaching a specific index.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item.
        index: The index at which to stop (inclusive).

    Returns:
        None if no items, DualValueBool with last index and status otherwise.
    """
    return None if items is None else ForEachUntil(items, GetIndexedValueIndexComparison(index), action)
def ForEachUntilValue[T](items: Iterable[T]|None, action: IndexedValueAction[T], value: T) -> DualValueBool[int]|None:
    """
    Executes the given action for items until finding a specific value.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item.
        value: The value at which to stop (inclusive).

    Returns:
        None if no items, DualValueBool with last index and status otherwise.
    """
    return None if items is None else ForEachUntil(items, GetIndexedValueValueComparison(value), action)
def ForEachUntilIndexAndValue[T](items: Iterable[T]|None, action: IndexedValueAction[T], index: int, value: T) -> DualValueBool[int]|None:
    """
    Executes the given action for items until reaching a specific index and value.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item.
        index: The index at which to check.
        value: The value at which to stop (inclusive).

    Returns:
        None if no items, DualValueBool with last index and status otherwise.
    """
    return None if items is None else ForEachUntil(items, GetIndexedValueComparison(index, value), action)

def ScanItems[T](items: Iterable[T]|None, predicate: Predicate[T], action: Method[T]) -> bool|None:
    """
    Scans items and executes the given action only while all items match a predicate.

    Args:
        items: The items to scan.
        predicate: A function to test each item.
        action: A function to execute for matching items.

    Returns:
        - None if no items
        - True if all items matched
        - False if at least one did not match.
    """
    if items is None: return None

    result: bool|None = None
    func: Method[T]|None = None
    
    def scan(entry: T) -> None:
        if predicate(entry): action(entry)
    
    def tryScan(entry: T) -> None:
        nonlocal func
        nonlocal result

        if predicate(entry): action(entry)
        
        else:
            func = scan

            result = False

    def init(entry: T) -> None:
        nonlocal result
        nonlocal func

        result = True

        (func := tryScan)(entry)
    
    func = init

    with GetIterationContext(items) as context:
        for entry in context.AsIterator(): func(entry)
    
    return result

def __ForEachButFirst[T](items: IEnumerable[T]|Iterable[T], action: Predicate[T], func: Callable[[IEnumerable[T]|Iterable[T], Predicate[T]], bool|None], returnValue: bool) -> bool|None:
    _action: Predicate[T]
    
    def __action(_: T) -> bool:
        nonlocal _action

        _action = action

        return returnValue
    
    _action = __action
    
    return func(items, lambda item: _action(item))
def ForEachButFirst[T](items: IEnumerable[T]|Iterable[T]|None, action: Predicate[T]) -> bool|None:
    """
    Executes the given action for all items except the first, while the action returns True.

    Args:
        items: The items to iterate over.
        action: A predicate to execute for each item except the first.

    Returns:
        - None if no items processed
        - True if completed all items
        - False if stopped early.
    """
    return None if items is None else __ForEachButFirst(items, action, ForEachItem, True)
def ForEachUntilButFirst[T](items: IEnumerable[T]|Iterable[T]|None, action: Predicate[T]) -> bool|None:
    """
    Executes the given action for all items except the first, until the action returns True.

    Args:
        items: The items to iterate over.
        action: A predicate to execute for each item except the first.

    Returns:
        - None if no items processed
        - True if action matched
        - False if completed without match.
    """
    return None if items is None else __ForEachButFirst(items, action, ForEachItemUntil, False)

def __ForEachAndFirst[T](items: IEnumerable[T]|Iterable[T]|None, firstAction: Predicate[T], action: Predicate[T], func: Callable[[IEnumerable[T]|Iterable[T], Predicate[T]], bool|None], returnValue: bool) -> bool|None:
    if items is None: return None

    _action: Predicate[T]
    
    def __action(item: T) -> bool:
        nonlocal _action

        if firstAction(item):
            _action = action

            return returnValue
        
        else: return not returnValue
    
    _action = __action

    return func(items, lambda item: _action(item))
def ForEachAndFirst[T](items: IEnumerable[T]|Iterable[T]|None, firstAction: Predicate[T], action: Predicate[T]) -> bool|None:
    """
    Executes a special action for the first item, then a different one for the rest.

    Args:
        items: The items to iterate over.
        firstAction: A predicate to execute for the first item.
        action: A predicate to execute for subsequent items.

    Returns:
        - None if no items processed
        - True if completed all items
        - False if stopped early
    """
    return None if items is None else __ForEachAndFirst(items, firstAction, action, ForEachItem, True)
def ForEachUntilAndFirst[T](items: IEnumerable[T]|Iterable[T]|None, firstAction: Predicate[T], action: Predicate[T]) -> bool|None:
    """
    Executes a special action for the first item, then a different one until it returns True.

    Args:
        items: The items to iterate over.
        firstAction: A predicate to execute for the first item.
        action: A predicate to execute for subsequent items.

    Returns:
        - None if no items processed
        - True if action matched
        - False if completed without match or first action failed
    """
    return None if items is None else __ForEachAndFirst(items, firstAction, action, ForEachItemUntil, False)

def TryDoForEachButFirst[T](items: IEnumerable[T]|Iterable[T]|None, action: Method[T]) -> bool|None:
    """
    Executes the given action for all items except the first.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item except the first.

    Returns:
        - None if the source was None
        - True if completed all values
        - False if the source was empty.
    """
    _action: Method[T]
    
    def __action(_: T) -> None:
        nonlocal _action

        _action = action
    
    _action = __action
    
    return TryDoForEachItem(items, lambda item: _action(item))
def DoForEachButFirst[T](items: IEnumerable[T]|Iterable[T]|None, action: Method[T]) -> bool:
    """
    Executes the given action for all items except the first.

    Args:
        items: The items to iterate over.
        action: A function to execute for each item except the first.

    Returns:
        True if completed all values or False if the source was empty.
    """
    return IsTruthy(TryDoForEachButFirst(items, action))

def TryDoForEachAndFirst[T](items: IEnumerable[T]|Iterable[T]|None, firstAction: Method[T], action: Method[T]) -> bool|None:
    """
    Executes a special action for the first item, then a different one for the rest.

    Args:
        items: The items to iterate over.
        firstAction: A function to execute for the first item.
        action: A function to execute for subsequent items.

    Returns:
        - None if the source was None
        - True if completed all values
        - False if the source was empty.
    """
    _action: Method[T]
    
    def __action(item: T) -> None:
        nonlocal _action

        firstAction(item)

        _action = action
    
    _action = __action

    return DoForEachItem(items, lambda item: _action(item))
def DoForEachAndFirst[T](items: IEnumerable[T]|Iterable[T], firstAction: Method[T], action: Method[T]) -> bool:
    """
    Executes a special action for the first item, then a different one for the rest.

    Args:
        items: The items to iterate over.
        firstAction: A function to execute for the first item.
        action: A function to execute for subsequent items.

    Returns:
        True if completed all values or False if the source was empty.
    """
    return IsTruthy(TryDoForEachAndFirst(items, firstAction, action))

def ForEachAndPrependAction[T](items: IEnumerable[T]|Iterable[T]|None, firstAction: Function[bool], action: Predicate[T]) -> bool|None:
    return None if items is None else ForEachAndFirst(items, lambda item: firstAction() and action(item), action)

def DoForEachAndPrependAction[T](items: IEnumerable[T]|Iterable[T]|None, firstAction: Action, action: Method[T]) -> bool:
    _action: Method[T]
    
    def __action(item: T) -> None:
        nonlocal _action

        firstAction()
        action(item)

        _action = action
    
    _action = __action

    return False if items is None else DoForEachItem(items, lambda item: _action(item))
def DoForEachAndAppendAction[T](items: IEnumerable[T]|Iterable[T]|None, action: Method[T], lastAction: Action) -> bool:
    if DoForEachItem(items, action):
        lastAction()

        return True
    
    return False

def TryDoForEachAndPrependAction[T](items: IEnumerable[T]|Iterable[T]|None, firstAction: Function[bool], action: Method[T]) -> bool|None:
    return DoForEachItem(items, action) if firstAction() else None
def TryDoForEachAndAppendAction[T](items: IEnumerable[T]|Iterable[T]|None, action: Method[T], lastAction: Function[bool]) -> bool|None:
    return (True if lastAction() else None) if DoForEachItem(items, action) else False

def ForEachUntilThen[T](items: IEnumerable[T]|Iterable[T]|None, predicate: NullablePredicate[T], action: Predicate[T]) -> bool|None:
    if items is None: return None

    _action: Predicate[T]

    def process(item: T) -> bool:
        nonlocal _action

        match predicate(item):
            case None: return False
            case True: _action = action
            case _: pass

        return True
    
    _action = process

    return ForEachItem(items, lambda item: _action(item))
def DoForEachUntilThen[T](items: IEnumerable[T]|Iterable[T]|None, predicate: Predicate[T], action: Method[T]) -> bool:
    if items is None: return False

    _action: Method[T]

    def process(item: T) -> None:
        nonlocal _action

        if predicate(item): _action = action
    
    _action = process

    return DoForEachItem(items, lambda item: _action(item))

def ForEachUntilThenContinue[T](items: IEnumerable[T]|Iterable[T]|None, predicate: NullablePredicate[T], action: Method[T]) -> bool|None:
    if items is None: return None

    _action: Predicate[T]

    def process(item: T) -> bool:
        nonlocal _action

        match predicate(item):
            case None: return False
            case True:
                action(item)

                _action = lambda item: predicate(item) is not None
            case _: pass

        return True
    
    _action = process

    return ForEachItem(items, lambda item: _action(item))
def DoForEachUntilThenContinue[T](items: IEnumerable[T]|Iterable[T]|None, predicate: Predicate[T], action: Method[T]) -> bool:
    if items is None: return False

    _action: Method[T]

    def process(item: T) -> None:
        def process(item: T) -> None:
            predicate(item)

        nonlocal _action

        if predicate(item):
            action(item)

            _action = process
    
    _action = process

    return DoForEachItem(items, lambda item: _action(item))

def Scan[T](items: IEnumerable[T]|Iterable[T]|None, predicate: Predicate[T]) -> bool|None:
    if items is None: return None

    result: bool = False

    def action(_: T) -> None:
        nonlocal result

        result = True

    return result if DoForEachUntilThenContinue(items, predicate, action) else None
def CancellableScan[T](items: IEnumerable[T]|Iterable[T]|None, predicate: NullablePredicate[T]) -> INullable[bool]|None:
    if items is None: return None

    result: bool = False

    def action(_: T) -> None:
        nonlocal result

        result = True

    match ForEachUntilThenContinue(items, predicate, action):
        case True: return GetNullable(result)
        case False: return GetNullValue()
        
        case _: return None

def _Zip[T1, T2](items: Generator[IKeyValuePair[T1, T2]]|None, predicate: Predicate[IKeyValuePair[T1, T2]], zipper: Callable[[Iterable[IKeyValuePair[T1, T2]], Predicate[IKeyValuePair[T1, T2]]], bool|None]) -> bool|None:
    return None if items is None else zipper(items, predicate)

def ZipUntil[T1, T2](x: IEnumerable[T1]|Iterable[T1], y: IEnumerable[T2]|Iterable[T2], predicate: Predicate[IKeyValuePair[T1, T2]], info: Method[IZipInfo]|None = None) -> bool:
    return IsTrue(_Zip(__Zip(x, y, info), predicate, ForEachItemUntil))
def TryZipUntil[T1, T2](x: IEnumerable[T1]|Iterable[T1]|None, y: IEnumerable[T2]|Iterable[T2]|None, predicate: Predicate[IKeyValuePair[T1, T2]], info: Method[IZipInfo]|None = None) -> bool|None:
    return _Zip(__TryZip(x, y, info), predicate, ForEachItemUntil)

def ZipWhile[T1, T2](x: IEnumerable[T1]|Iterable[T1], y: IEnumerable[T2]|Iterable[T2], predicate: Predicate[IKeyValuePair[T1, T2]], info: Method[IZipInfo]|None = None) -> bool:
    return IsTrue(_Zip(__Zip(x, y, info), predicate, ForEachItem))
def TryZipWhile[T1, T2](x: IEnumerable[T1]|Iterable[T1]|None, y: IEnumerable[T2]|Iterable[T2]|None, predicate: Predicate[IKeyValuePair[T1, T2]], info: Method[IZipInfo]|None = None) -> bool|None:
    return _Zip(__TryZip(x, y, info), predicate, ForEachItem)

def TryAreEquals[T1, T2](x: IEnumerable[T1]|Iterable[T1]|None, y: IEnumerable[T2]|Iterable[T2]|None) -> bool|None:
    def loop[TX, TY](x: IEnumerable[TX]|Iterable[TX], y: IEnumerable[TY]|Iterable[TY], info: Method[IZipInfo]|None = None) -> bool:
        return ZipWhile(x, y, lambda item: item.GetKey() == item.GetValue(), info)
    
    def equals[TX, TY](x: Iterable[TX], y: Iterable[TY], xCount: int, yCount: int) -> bool: return xCount == yCount and loop(x, y)
    def sequenceEquals[TX, TY](x: ICountableEnumerable[TX], y: Collection[TY]) -> bool: return equals(x.AsIterable(), y, x.GetCount(), len(y))
    
    def iterableEquals(x: IEnumerable[T1]|Iterable[T1], y: IEnumerable[T2]|Iterable[T2]) -> bool:
        def tryGetEnumerator[T](items: IEnumerable[T]|Iterable[T]) -> IEnumerator[T]|None: return AsEnumerable(items).TryGetEnumerator()
        
        _x: IEnumerator[T1]|None = tryGetEnumerator(x)
        _y: IEnumerator[T2]|None = tryGetEnumerator(y)

        if _x is None: return _y is None
        if _y is None: return False

        info: INullableItem[IZipInfo] = GetNullableItem(None)
        
        return loop(_x.AsIterator(), _y.AsIterator(), info.SetValue) and info.GetValue().GetValue() is None

    if x is None: return None if y is None else False
    if y is None: return False

    if x is y: return True

    match x:
        case ICountableEnumerable() if isinstance(y, ICountableEnumerable): return equals(x.AsIterable(), y.AsIterable(), x.GetCount(), y.GetCount())
        case ICountableEnumerable() if isinstance(y, Collection): return sequenceEquals(x, y)

        case Collection() if isinstance(y, ICountableEnumerable): return sequenceEquals(y, x)
        case Collection() if isinstance(y, Collection): return equals(x, y, len(x), len(y))

        case _: return iterableEquals(x, y)
def AreEquals[T1, T2](x: IEnumerable[T1]|Iterable[T1]|None, y: IEnumerable[T2]|Iterable[T2]|None) -> bool:
    return IsTrue(TryAreEquals(x, y))