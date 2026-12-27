from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Iterator, Collection, Sequence
from contextlib import AbstractContextManager
from typing import cast, overload, final

from WinCopies import IInterface, Abstract
from WinCopies.Bool import BooleanableEnum, NullableBoolean
from WinCopies.Collections.Core import IReadOnlyIndexable
from WinCopies.Collections.Enumeration import IterationContext, GetIterationContext
from WinCopies.Collections.Enumeration.Core import IEnumerable, IEnumerator, ICountableEnumerable, AsIterable, AsEnumerable, AsEnumerator
from WinCopies.Collections.Iteration import Concatenate, Select, Include, IterateWith
from WinCopies.Collections.Util import MakeGenerator
from WinCopies.Delegates import Self, GetNotPredicate, GetComparisonPredicate
from WinCopies.Typing import INullable, InvalidOperationError, GetNullValue, GetNullable
from WinCopies.Typing.Collection import Generator
from WinCopies.Typing.Delegate import Method, Function, Predicate, Converter, Selector, EqualityComparison
from WinCopies.Typing.Pairing import IKeyValuePair, CreateDualResult

class IterableScanResult(BooleanableEnum):
    DoesNotExist = -2
    Empty = -1
    Success = 0
    Error = 1
    
    def Not(self) -> IterableScanResult: return (IterableScanResult.Error if self == IterableScanResult.Success else IterableScanResult.Success) if self else self
class ScanResult(BooleanableEnum):
    Error = -1
    Success = 0
    Empty = 1
    Null = 2

    @final
    def IsSuccessful(self) -> bool:
        return self > ScanResult.Success
    
    @final
    def ToNullableBool(self) -> bool|None: return True if self == ScanResult.Success else (None if self.IsSuccessful() else False)
    
    @final
    def ToNullableBoolean(self) -> NullableBoolean: return NullableBoolean.BoolTrue if self == ScanResult.Success else (NullableBoolean.Null if self.IsSuccessful() else NullableBoolean.BoolFalse)

def TryAsIterables[T](collection: Iterable[IEnumerable[T]|None]|None) -> Generator[Iterable[T]|None]:
    return Select(collection, AsIterable)
def AsIterables[T](collection: Iterable[IEnumerable[T]]|None) -> Generator[Iterable[T]]:
    return Select(collection, lambda collection: collection.AsIterable())

def TryConcatenateItems[T](collection: Iterable[IEnumerable[T]|None]|None) -> Generator[T]:
    return Concatenate(TryAsIterables(collection))
def ConcatenateItems[T](collection: Iterable[IEnumerable[T]]|None) -> Generator[T]:
    return Concatenate(AsIterables(collection))

def TryConcatenateEnumerables[T](*collection: IEnumerable[T]|None) -> Generator[T]:
    return TryConcatenateItems(collection)
def ConcatenateEnumerables[T](*collection: IEnumerable[T]) -> Generator[T]:
    return ConcatenateItems(collection)

def ExcludeUntil[T](items: Iterable[T]|None, predicate: Predicate[T]) -> Generator[T]:
    """
    Excludes items until one matches a predicate, then includes the rest.

    Args:
        items: The items to process.
        predicate: The condition to stop excluding.

    Yields:
        Items starting from the first one that matches the predicate.
    """
    with GetIterationContext(items) as context:
        for item in (items := context):
            if predicate(item):
                yield item

                break
        
        for item in items: yield item
def ExcludeWhile[T](items: Iterable[T]|None, predicate: Predicate[T]) -> Generator[T]:
    """
    Excludes items while they match a predicate, then includes the rest.

    Args:
        items: The items to process.
        predicate: The condition to continue excluding.

    Yields:
        Items starting from the first one that doesn't match the predicate.
    """
    return ExcludeUntil(items, predicate if items is None else GetNotPredicate(predicate))

def _Any(length: int) -> bool: return length > 0

def _AnyValue[T](items: ICountableEnumerable[T]) -> bool: return _Any(items.GetCount())
def _AnyItem[T](items: Collection[T]) -> bool: return _Any(len(items))

@overload
def _Parse[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn], predicate: Predicate[TOut], selector: Converter[Iterable[TIn], Iterable[TOut]], itemSelector: None) -> bool: ...
@overload
def _Parse[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn], predicate: Predicate[TOut], selector: Converter[Iterable[TIn], Iterable[TOut]], itemSelector: Converter[TIn, TOut]) -> int: ...

def _Parse[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn], predicate: Predicate[TOut], selector: Converter[Iterable[TIn], Iterable[TOut]], itemSelector: Converter[TIn, TOut]|None) -> bool|int:
    def parse() -> bool:
        def parse(items: Iterable[TIn], predicate: Predicate[TOut]) -> bool:
            for _ in Include(selector(items), predicate): return True

            return False

        match items:
            case ICountableEnumerable(): return _AnyValue(items) and parse(items.AsIterable(), predicate)
            case Collection(): return _AnyItem(items) and parse(items, predicate)
            
            case IEnumerable(): return parse(items.AsIterable(), predicate)
            case Iterable(): return parse(items, predicate)
    def _count(itemSelector: Converter[TIn, TOut]) -> int:
        def getFirst(items: IReadOnlyIndexable[TIn]) -> TIn: return items.GetAt(0)

        def check(item: TIn) -> int: return 1 if predicate(itemSelector(item)) else 0

        def count(items: Iterable[TIn], predicate: Predicate[TOut]) -> int:
            count: int = 0

            for _ in Include(selector(items), predicate): count += 1

            return count

        match items:
            case ICountableEnumerable(): return (check(getFirst(items)) if items.GetCount() == 1 and isinstance(items, IReadOnlyIndexable) else count(items.AsIterable(), predicate)) if _AnyValue(items) else 0
            case Collection(): return (check(items[0]) if len(items) == 1 and isinstance(items, Sequence) else count(items, predicate)) if _AnyItem(items) else 0
            
            case IEnumerable(): return count(items.AsIterable(), predicate)
            case Iterable(): return count(items, predicate)

    return parse() if itemSelector is None else _count(itemSelector)

@overload
def Any[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T], predicate: Predicate[T]|None = None) -> bool: ...
@overload
def Any[T](items: None, predicate: Predicate[T]|None = None) -> None: ...
@overload
def Any[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, predicate: Predicate[T]|None = None) -> bool|None: ...

def Any[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, predicate: Predicate[T]|None = None) -> bool|None:
    """
    Checks if an iterable contains any items.

    Args:
        items: The items to check.

    Returns:
        - None: items is None,
        - True: any items exist,
        - False: otherwise.
    """
    def iterate(iterationContext: IterationContext[T]) -> bool:
        with iterationContext as context:
            for _ in context: return True

        return False
    
    if items is None: return None

    if predicate is None:
        match items:
            case ICountableEnumerable(): return _AnyValue(items)
            case Collection(): return _AnyItem(items)
            
            case IEnumerable(): return iterate(items.GetIterationContext())
            case Iterable(): return iterate(GetIterationContext(items))
    
    return _Parse(items, predicate, Self, None)
def CheckIfAny[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, predicate: Predicate[T]|None = None) -> bool:
    return Any(items, predicate) is True

@overload
def AnyItem[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T], item: T, predicate: EqualityComparison[T]|None = None) -> bool: ...
@overload
def AnyItem[T](items: None, item: T, predicate: EqualityComparison[T]|None = None) -> None: ...
@overload
def AnyItem[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, item: T, predicate: EqualityComparison[T]|None = None) -> bool|None: ...

def AnyItem[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, item: T, predicate: EqualityComparison[T]|None = None) -> bool|None:
    return None if items is None else Any(items, GetComparisonPredicate(item, predicate))
def CheckIfAnyItem[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, item: T, predicate: EqualityComparison[T]|None = None) -> bool:
    return AnyItem(items, item, predicate) is True

@overload
def Contains[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn], selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> bool: ...
@overload
def Contains[TIn, TOut](items: None, selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> None: ...
@overload
def Contains[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> bool|None: ...

def Contains[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> bool|None:
    return None if items is None else _Parse(items, predicate, lambda items: Select(items, selector), None)
def CheckIfContains[TIn, TOut](items: ICountableEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> bool:
    return Contains(items, selector, predicate) is True

@overload
def ContainsItem[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn], item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> bool: ...
@overload
def ContainsItem[TIn, TOut](items: None, item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> None: ...
@overload
def ContainsItem[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> bool|None: ...

def ContainsItem[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> bool|None:
    return None if items is None else Contains(items, selector, GetComparisonPredicate(item, predicate))
def CheckIfContainsItem[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> bool:
    return ContainsItem(items, item, selector, predicate) is True

@overload
def TryCount[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T], predicate: Predicate[T]) -> int: ...
@overload
def TryCount[T](items: None, predicate: Predicate[T]) -> None: ...
@overload
def TryCount[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, predicate: Predicate[T]) -> int|None: ...

def TryCount[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, predicate: Predicate[T]) -> int|None:
    return None if items is None else _Parse(items, predicate, Self, cast(Selector[T], Self))
def Count[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, predicate: Predicate[T]) -> int:
    result: int|None = TryCount(items, predicate)

    return 0 if result is None else result

@overload
def TryCountItems[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T], item: T, predicate: EqualityComparison[T]|None = None) -> int: ...
@overload
def TryCountItems[T](items: None, item: T, predicate: EqualityComparison[T]|None = None) -> None: ...
@overload
def TryCountItems[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, item: T, predicate: EqualityComparison[T]|None = None) -> int|None: ...

def TryCountItems[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, item: T, predicate: EqualityComparison[T]|None = None) -> int|None:
    return None if items is None else TryCount(items, GetComparisonPredicate(item, predicate))
def CountItems[T](items: ICountableEnumerable[T]|IEnumerable[T]|Collection[T]|Iterable[T]|None, item: T, predicate: EqualityComparison[T]|None = None) -> int:
    result: int|None = TryCountItems(items, item, predicate)

    return 0 if result is None else result

@overload
def TrySelectAndCount[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn], selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> int: ...
@overload
def TrySelectAndCount[TIn, TOut](items: None, selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> None: ...
@overload
def TrySelectAndCount[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> int|None: ...

def TrySelectAndCount[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> int|None:
    return None if items is None else _Parse(items, predicate, lambda items: Select(items, selector), selector)
def SelectAndCount[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, selector: Converter[TIn, TOut], predicate: Predicate[TOut]) -> int:
    result: int|None = TrySelectAndCount(items, selector, predicate)

    return 0 if result is None else result

@overload
def TrySelectAndCountItems[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn], item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> int: ...
@overload
def TrySelectAndCountItems[TIn, TOut](items: None, item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> None: ...
@overload
def TrySelectAndCountItems[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> int|None: ...

def TrySelectAndCountItems[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> int|None:
    return None if items is None else TrySelectAndCount(items, selector, GetComparisonPredicate(item, predicate))
def SelectAndCountItems[TIn, TOut](items: ICountableEnumerable[TIn]|IEnumerable[TIn]|Collection[TIn]|Iterable[TIn]|None, item: TOut, selector: Converter[TIn, TOut], predicate: EqualityComparison[TOut]|None = None) -> int:
    result: int|None = TrySelectAndCountItems(items, item, selector, predicate)

    return 0 if result is None else result

class IZipInfo(IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def TryGetValue(self) -> INullable[bool|None]:
        ...
    @final
    def GetValue(self) -> bool|None:
        value: INullable[bool|None] = self.TryGetValue()

        if value.HasValue(): return value.GetValue()

        raise InvalidOperationError("Iteration is still running.")

@final
class _ReadOnlyZipInfo(Abstract, IZipInfo):
    def __init__(self, func: Function[INullable[bool|None]]) -> None:
        super().__init__()

        self.__func: Function[INullable[bool|None]] = func

    def TryGetValue(self) -> INullable[bool|None]: return self.__func()
@final
class _ZipInfo(Abstract, IInterface):
    def __init__(self) -> None:
        super().__init__()

        self.__value: INullable[bool|None] = GetNullValue()
        self.__readOnly: _ReadOnlyZipInfo = _ReadOnlyZipInfo(lambda: self.__value)

    def SetValue(self, info: bool|None) -> None:
        self.__value = GetNullable(info)

    def AsReadOnly(self) -> IZipInfo:
        return self.__readOnly

def TryZip[T1, T2](x: Iterable[T1]|IEnumerable[T1]|None, y: Iterable[T2]|IEnumerable[T2]|None, info: Method[IZipInfo]|None = None) -> Generator[IKeyValuePair[T1, T2]]|None:
    def tryZip(x: Iterable[T1]|None, y: Iterable[T2]|IEnumerable[T2]) -> Generator[IKeyValuePair[T1, T2]]|None:
        def _zip(context: IterationContext[T2], y: IEnumerator[T2]) -> Generator[IKeyValuePair[T1, T2]]:
            def zip(info: _ZipInfo|None) -> Generator[IKeyValuePair[T1, T2]]:
                def setValue(value: bool|None) -> None:
                    if info is not None: info.SetValue(value)

                with context:
                    with GetIterationContext(x) as _x:
                        for item in _x:
                            if y.MoveNext(): yield CreateDualResult(item, y.GetCurrent())
                            
                            else:
                                setValue(True)

                                return

                    setValue(False if y.MoveNext() else None)

            if info is None: return zip(None)

            _info: _ZipInfo = _ZipInfo()

            info(_info.AsReadOnly())

            return zip(_info)
        def zip(y: IEnumerator[T2]) -> Generator[IKeyValuePair[T1, T2]]:
            return _zip(y.AsIterationContext(), y)
        
        match y:
            case Iterator(): return _zip(GetIterationContext(y), AsEnumerator(y))
            case IEnumerable(): return zip(y.GetEnumerator())
            case Iterable(): return zip(AsEnumerable(y).GetEnumerator())
    
    return None if x is None or y is None else tryZip(AsIterable(x), y)
def Zip[T1, T2](x: Iterable[T1]|IEnumerable[T1], y: Iterable[T2]|IEnumerable[T2], info: Method[IZipInfo]|None = None) -> Generator[IKeyValuePair[T1, T2]]:
    items: Generator[IKeyValuePair[T1, T2]]|None = TryZip(x, y, info)

    return MakeGenerator() if items is None else items

def TryIterateWith[T](checker: Function[bool], itemsProvider: Function[AbstractContextManager[Iterable[T]]], func: Converter[Iterable[T], bool|None]) -> IterableScanResult:
    if checker():
        result: bool|None = IterateWith(itemsProvider, func)

        return IterableScanResult.Empty if result == None else (IterableScanResult.Success if result else IterableScanResult.Error)
    
    return IterableScanResult.DoesNotExist
def TryIterateFrom[TIn, TOut](value: TIn, checker: Predicate[TIn], itemsProvider: Converter[TIn, AbstractContextManager[Iterable[TOut]]], func: Converter[Iterable[TOut], bool|None]) -> IterableScanResult:
    return TryIterateWith(lambda: checker(value), lambda: itemsProvider(value), func)