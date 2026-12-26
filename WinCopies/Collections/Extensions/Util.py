from collections.abc import Sized, Iterable, Collection as _Collection
from typing import overload, Literal

from WinCopies import IStringable

from WinCopies.Collections.Core import Mutability, ICountable
from WinCopies.Collections.Core.Enumeration import TupleEnumerator, ResumableTupleEnumerator
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerator
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerator
from WinCopies.Collections.Extensions.Core import ITuple, IEquatableTuple
from WinCopies.Collections.Extensions.Monitoring.Core import ICollectionViewMonitor, IEquatableCollectionViewMonitor
from WinCopies.Collections.Loop import DoForEachAndFirst
from WinCopies.Collections.Registry.Collection.Indexable import IResumableEnumeratorMonitor
from WinCopies.Collections.Util import CreateSequence, CreateTuple

from WinCopies.IO.Stream import IMemoryTextStream, MemoryTextStream

from WinCopies.Typing import INullable, NotSupportedError, GetNullableValue
from WinCopies.Typing.Delegate import Method, Converter
from WinCopies.Typing.Discard import DiscardedError

def _GetCollectionString[T](items: Iterable[T], opening: str, closing: str, converter: Converter[T, str] = repr, preserveTuple: bool = False) -> str:
    def enumerate() -> None:
        action: Method[T]|None = None

        def __write(item: T) -> None:
            def ___write(item: T) -> None:
                nonlocal action
                
                stream.Write(' ')

                _write(item)

                action = write

            nonlocal action

            _write(item)
            
            stream.Write(',')

            action = ___write

        action = __write
        
        for item in items: action(item)

    def _write(item: T) -> None: stream.Write(converter(item))
    def write(item: T) -> None:
        stream.Write(", ")

        _write(item)

    stream: IMemoryTextStream = MemoryTextStream()
    result: str = ''

    with stream:
        stream.Open()

        stream.Write(opening)

        enumerate() if preserveTuple else DoForEachAndFirst(items, _write, write)

        stream.Write(closing)

        result = stream.ToString()

    return result

def GetCollectionString[T](items: Iterable[T], opening: str, closing: str, converter: Converter[T, str] = repr) -> str:
    return _GetCollectionString(items, opening, closing, converter)
def GetTupleString[T](items: Iterable[T], mutability: Mutability) -> str:
    return _GetCollectionString(items, '(', ')', preserveTuple=True) if mutability == Mutability.ReadOnly else _GetCollectionString(items, '[', ']')
# A view reads through its source, so a view standing on a revoked one cannot read what it would
# render. It answers with the representation of its source instead, which degrades without raising,
# as the representation of a view did when it was its source's.
def GetViewString[T](view: ITuple[T], source: IStringable) -> str:
    try: return GetTupleString(view.AsIterable(), view.GetMutability())
    except DiscardedError: return source.ToString()

@overload
def GetImmutableView[T](items: IEquatableTuple[T], monitor: IEquatableCollectionViewMonitor[T]|None) -> IEquatableTuple[T]: ...
@overload
def GetImmutableView[T](items: ITuple[T], monitor: ICollectionViewMonitor[T]|None) -> ITuple[T]: ...

def GetImmutableView[T](items: ITuple[T], monitor: ICollectionViewMonitor[T]|None) -> ITuple[T]:
    """
    Returns the immutable view of a tuple through its view monitor, as AsImmutable does.

    A tuple without a view monitor is its own immutable view, provided that it is immutable.

    Args:
        items: The tuple whose immutable view is requested.
        monitor: The view monitor of the tuple, or None if it has none.

    Returns:
        - The immutable view that the monitor returns.
        - items: it has no view monitor, and is immutable.

    Raises:
        NotSupportedError: If the tuple has no view monitor but is not immutable, which reveals an implementation error, described in ITupleBase._GetCollectionViewMonitor.
    """
    if monitor is None:
        if items.IsImmutable(): return items

        raise NotSupportedError()

    return monitor.GetImmutableView()

def GetTupleHash[T](items: Iterable[T]) -> int: return hash(CreateTuple(items)) # TODO: Results from this function should be cached for further use until the source change, like views.

def GetCount(items: ICountable|Sized) -> int:
    match items:
        case ICountable(): return items.GetCount()
        case Sized(): return len(items)
def TryGetCount(items: ICountable|Sized|None) -> int|None:
    return None if items is None else GetCount(items)

def CountIterable[T](items: ICountable|Sized|Iterable[T]) -> int|None:
    """
    Gets the count of the given items without iterating them, if it is known.

    Unlike Count and CountAsIterable, which materialize an iterable whose count is not known in order to count it, this function never iterates the items. It reads the count of an ICountable, or the length of a Sized, and gives up for any other iterable.

    Args:
        items: The items to count.

    Returns:
        - The count of items, if items is an ICountable or a Sized.
        - Otherwise, None.
    """
    match items:
        case ICountable(): return items.GetCount()
        case Sized(): return len(items)

        case _: return None
def TryCountIterable[T](items: ICountable|Sized|Iterable[T]|None) -> INullable[int]|None:
    """
    Gets the count of the given items without iterating them, if it is known, as CountIterable does, for items that can be None.

    The count is given in a nullable, so that None keeps meaning that items is None, whereas a nullable without a value means that the count of items is not known without iterating them.

    Args:
        items: The items to count, or None.

    Returns:
        - None, if items is None.
        - Otherwise, a nullable that holds the count of items if items is an ICountable or a Sized, and no value for any other iterable.
    """
    return None if items is None else GetNullableValue(CountIterable(items))

def __GetItems[T](items: _Collection[T]) -> tuple[_Collection[T], int]: return (items, len(items))
def __GetSelector[T](selector: Converter[Iterable[T], _Collection[T]]|None) -> Converter[Iterable[T], tuple[_Collection[T], int]]: return lambda items: __GetItems((CreateSequence if selector is None else selector)(items))

@overload
def TryCountFromContainer[TItem, TList](items: ICountableEnumerable[TItem], asIterable: Literal[True], selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> tuple[Iterable[TItem], int]: ...
@overload
def TryCountFromContainer[TItem, TList](items: ICountableEnumerable[TItem], asIterable: Literal[False], selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> tuple[ICountableEnumerable[TItem], int]: ...
@overload
def TryCountFromContainer[T](items: Iterable[T], asIterable: Literal[False] = False, selector: None = None) -> None: ...
@overload
def TryCountFromContainer[TItem, TList](items: Iterable[TItem], asIterable: bool, selector: Converter[Iterable[TItem], tuple[TList, int]]) -> tuple[TList, int]: ...
@overload
def TryCountFromContainer[TItem, TList](items: None, asIterable: bool = False, selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> None: ...
@overload
def TryCountFromContainer[TItem, TList](items: _Collection[TItem], asIterable: Literal[False] = False, selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> tuple[_Collection[TItem]|TList, int]|None: ...

def TryCountFromContainer[TItem, TList](items: ICountableEnumerable[TItem]|_Collection[TItem]|Iterable[TItem]|None, asIterable: bool = False, selector: Converter[Iterable[TItem], tuple[TList, int]]|None = None) -> tuple[ICountableEnumerable[TItem]|_Collection[TItem]|Iterable[TItem]|TList, int]|None:
    match items:
        case None: return None

        case ICountableEnumerable(): return (items.AsIterable() if asIterable else items, items.GetCount())
        case _Collection(): return __GetItems(items)
        
        case _: return None if selector is None else selector(items)

@overload
def Count[T](items: ICountableEnumerable[T], selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[ICountableEnumerable[T], int]: ...
@overload
def Count[T](items: _Collection[T]|Iterable[T], selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[_Collection[T], int]: ...
@overload
def Count[T](items: None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> None: ...
@overload
def Count[T](items: ICountableEnumerable[T]|_Collection[T]|Iterable[T]|None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[ICountableEnumerable[T]|_Collection[T], int]|None: ...

def Count[T](items: ICountableEnumerable[T]|_Collection[T]|Iterable[T]|None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[ICountableEnumerable[T]|_Collection[T], int]|None:
    """
    Gets the given items with their count, and materializes them first if their count is not known without iterating them.

    An ICountableEnumerable is given as it is, with its count, and a Collection, in the sense of collections.abc, as it is, with its length. Any other iterable is materialized by selector, and the result is given with its length.

    Args:
        items: The items to count, or None.
        selector: Materializes an iterable whose count is not known without iterating it. If None, the iterable is materialized in a tuple.

    Returns:
        - None, if items is None.
        - Otherwise, the items, or their materialization, with their count.
    """
    return TryCountFromContainer(items, False, __GetSelector(selector))

@overload
def CountAsIterable[T](items: ICountableEnumerable[T], selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[Iterable[T], int]: ...
@overload
def CountAsIterable[T](items: _Collection[T]|Iterable[T], selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[_Collection[T], int]: ...
@overload
def CountAsIterable[T](items: None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> None: ...
@overload
def CountAsIterable[T](items: ICountableEnumerable[T]|_Collection[T]|Iterable[T]|None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[_Collection[T]|Iterable[T], int]|None: ...

def CountAsIterable[T](items: ICountableEnumerable[T]|_Collection[T]|Iterable[T]|None, selector: Converter[Iterable[T], _Collection[T]]|None = None) -> tuple[_Collection[T]|Iterable[T], int]|None:
    """
    Gets the given items as an iterable with their count, and materializes them first if their count is not known without iterating them.

    It does what Count does, except that an ICountableEnumerable is given as its AsIterable method gives it.

    Args:
        items: The items to count, or None.
        selector: Materializes an iterable whose count is not known without iterating it. If None, the iterable is materialized in a tuple.

    Returns:
        - None, if items is None.
        - Otherwise, the items as an iterable, or their materialization, with their count.
    """
    return TryCountFromContainer(items, True, __GetSelector(selector))

@overload
def TryGetEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor, strict: bool = False) -> IEnumerator[T]: ...
@overload
def TryGetEnumerator[T](items: ITuple[T], enumeratorMonitor: None, strict: bool = False) -> None: ...
@overload
def TryGetEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IEnumerator[T]|None: ...

def TryGetEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IEnumerator[T]|None:
    return None if enumeratorMonitor is None else enumeratorMonitor.CreateEnumerator(items, strict)
def GetEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IEnumerator[T]:
    enumerator: IEnumerator[T]|None = TryGetEnumerator(items, enumeratorMonitor, strict)

    return TupleEnumerator[T](items) if enumerator is None else enumerator

@overload
def TryGetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor, strict: bool = False) -> IResumableEnumerator[T]: ...
@overload
def TryGetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: None, strict: bool = False) -> None: ...
@overload
def TryGetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IResumableEnumerator[T]|None: ...

def TryGetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IResumableEnumerator[T]|None:
    return None if enumeratorMonitor is None else enumeratorMonitor.CreateResumableEnumerator(items, strict)
def GetResumableEnumerator[T](items: ITuple[T], enumeratorMonitor: IResumableEnumeratorMonitor|None, strict: bool = False) -> IResumableEnumerator[T]:
    enumerator: IResumableEnumerator[T]|None = TryGetResumableEnumerator(items, enumeratorMonitor, strict)

    return ResumableTupleEnumerator[T](items) if enumerator is None else enumerator