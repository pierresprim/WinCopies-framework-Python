from collections.abc import Iterable, Sequence, MutableSequence, MutableSet
from operator import index as _index
from typing import overload, Callable, NoReturn, SupportsIndex

from WinCopies import Not
from WinCopies.Collections import DuplicateKeyError
from WinCopies.Delegates import Compare
from WinCopies.String import StringifyIfNone
from WinCopies.Typing import INullable, InvalidOperationError, GetNullable, GetNullValue
from WinCopies.Typing.Collection import ReadOnlyArray, Generator
from WinCopies.Typing.Comparison import HashableProtocol
from WinCopies.Typing.Delegate import Action, Converter, Function, EqualityComparison
from WinCopies.Typing.Pairing import DualValueBool, DualValueNullableBool, DualNullableValueInfo, CreateDualValueBool, CreateDualValueNullableBool, CreateDualNullableValueInfo
from WinCopies.Typing.Protocols import SupportsRichComparison, SupportsEqualityAndRichComparison

# One factory per cause of refusal, so that the type and the wording of each are decided here once
# and every route that refuses for that cause says it alike.

# An absence carries what is absent and nothing else, as Python raises it: the key, the index or the
# value is its args[0], where a reader of Python looks for it.
def GetKeyNotFoundError(key: HashableProtocol) -> KeyError: return KeyError(key)
def ThrowKeyNotFoundError(key: HashableProtocol) -> NoReturn: raise GetKeyNotFoundError(key)

def GetIndexError(index: SupportsIndex) -> IndexError: return IndexError(index)
def ThrowIndexError(index: SupportsIndex) -> NoReturn: raise GetIndexError(index)

def GetValueNotFoundError(item: object) -> ValueError: return ValueError(item)
def ThrowValueNotFoundError(item: object) -> NoReturn: raise GetValueNotFoundError(item)

def GetCapacityError() -> InvalidOperationError: return InvalidOperationError("The list is already full.")
def ThrowCapacityError() -> NoReturn: raise GetCapacityError()

def GetSliceLengthError(length: int, size: int) -> ValueError: return ValueError(f"Attempt to assign a sequence of size {length} to an extended slice of size {size}.")
def ThrowSliceLengthError(length: int, size: int) -> NoReturn: raise GetSliceLengthError(length, size)

def GetSpanRefusedError(length: int, indices: range) -> ValueError: return ValueError(f"The container refuses the assignment of {length} item(s) to the {len(indices)} position(s) of {indices}.")
def ThrowSpanRefusedError(length: int, indices: range) -> NoReturn: raise GetSpanRefusedError(length, indices)

def GetZeroStepError() -> ValueError: return ValueError("slice step cannot be zero")
def ThrowZeroStepError() -> NoReturn: raise GetZeroStepError()

# A duplicate is refused for one of three causes: a key a dictionary already holds; an item a set
# already holds, which every list over a set refuses too -- named an item, as the key of a list
# would read as its index; and an item that appears twice in what the caller gives. A range refused
# as a whole names neither the item nor which of the last two causes it is.
def GetDuplicateKeyError(key: HashableProtocol) -> DuplicateKeyError: return DuplicateKeyError(f"Key {key} already exists.", GetNullable(key))
def ThrowDuplicateKeyError(key: HashableProtocol) -> NoReturn: raise GetDuplicateKeyError(key)

def GetDuplicateItemError(item: HashableProtocol) -> DuplicateKeyError: return DuplicateKeyError(f"Item {item} already exists.", GetNullable(item))
def ThrowDuplicateItemError(item: HashableProtocol) -> NoReturn: raise GetDuplicateItemError(item)

def GetRepeatedItemError(item: HashableProtocol) -> DuplicateKeyError: return DuplicateKeyError(f"Item {item} appears more than once in the values given.", GetNullable(item))
def ThrowRepeatedItemError(item: HashableProtocol) -> NoReturn: raise GetRepeatedItemError(item)

def GetDuplicateRangeError() -> DuplicateKeyError: return DuplicateKeyError("At least one item appears more than once or already exists.")
def ThrowDuplicateRangeError() -> NoReturn: raise GetDuplicateRangeError()

type __BoundComparison = Callable[[SupportsRichComparison, SupportsRichComparison, SupportsRichComparison, bool, bool], bool]

def __Between(x: SupportsRichComparison, value: SupportsRichComparison, y: SupportsRichComparison, bx: bool, by: bool) -> bool:
    from WinCopies.Comparison import Between

    global __betweenComparisonDelegate

    __betweenComparisonDelegate = Between

    return Between(x, value, y, bx, by)
def __Outside(x: SupportsRichComparison, value: SupportsRichComparison, y: SupportsRichComparison, bx: bool, by: bool) -> bool:
    from WinCopies.Comparison import Outside

    global __outsideComparisonDelegate

    __outsideComparisonDelegate = Outside

    return Outside(x, value, y, bx, by)

__betweenComparisonDelegate: __BoundComparison = __Between
__outsideComparisonDelegate: __BoundComparison = __Outside

def _Between(x: SupportsRichComparison, value: SupportsRichComparison, y: SupportsRichComparison, bx: bool, by: bool) -> bool:
    return __betweenComparisonDelegate(x, value, y, bx, by)
def _Outside(x: SupportsRichComparison, value: SupportsRichComparison, y: SupportsRichComparison) -> bool:
    return __outsideComparisonDelegate(x, value, y, False, False)

def ValidateIndex(index: int, length: int, permissive: bool = False) -> bool:
    return _Between(0, index, length, True, permissive)

def TryGetRangeLength(index: int, length: int, count: int|None) -> int|None:
    if ValidateIndex(index, length):
        length -= index

        if count is None: return length
        elif _Between(0, count, length, False, True): return count

    return None

def GetOffset(inStart: int, outStart: int, length: int) -> int:
    _value: int = 0

    def check(value: int) -> bool:
        nonlocal _value

        return ValidateIndex((_value := value), length)
    
    if check(inStart) and check(outStart):
        if (inStart := outStart - inStart) < 0: inStart += length

        return -inStart if outStart < 0 else inStart
    
    ThrowIndexError(_value)

def GetIndex(start: int, totalLength: int, offset: int) -> tuple[int, int]:
    offset %= totalLength

    match offset:
        case 0: return (start, offset)
        case 1: return ((start + 1) % totalLength, offset)
        case -1: return (totalLength - 1 if start == 0 else start - 1, offset)
        
        case _: pass

    if offset > 0:
        if start == 0: return (offset, offset)

        tmp: int = totalLength - start

        return (0 if offset == tmp else ((start - (totalLength - offset)) if offset > tmp else start + offset), offset)

    return (totalLength + offset + start if abs(offset) > start else start + offset, offset)

def GetLastIndex[T](l: Sequence[T]) -> int:
    return len(l) - 1

def GetLastItem[T](l: Sequence[T]) -> T:
    return l[-1]
def TryGetLastItem[T](l: Sequence[T]) -> INullable[T]:
    index: int = GetLastIndex(l)

    return GetNullValue() if index < 0 else GetNullable(l[index])

def ReverseIndexFromLast(index: int, lastIndex: int) -> int:
    return lastIndex - index
def ReverseIndex(index: int, length: int) -> int:
    return ReverseIndexFromLast(index, length - 1)
def ReverseFoundIndex(index: int, length: int) -> int:
    """
    Brings the index that a search found in one order of a sequence into the other order.

    Args:
        index: The index found, or -1 if the search found nothing.
        length: The length of the sequence.

    Returns:
        - The index of the same item, counted from the other end.
        - -1: the search found nothing.
    """
    return index if index < 0 else ReverseIndex(index, length)

def GetSequenceIndex(index: SupportsIndex, length: int) -> int:
    """
    Resolves a scalar index the way a Python sequence does: a negative one counts from the end,
    and one outside the sequence raises IndexError. Only the Python protocol resolves an index this
    way; the framework's own methods take a position as it is, and count from the end only when
    asked to, through ReverseIndex.
    """
    result: int = _index(index)

    if result < 0: result += length

    if 0 <= result < length: return result

    ThrowIndexError(index)
def GetSequenceInsertionIndex(index: SupportsIndex, length: int) -> int:
    """
    Resolves the index of an insertion the way list.insert does: a negative one counts from the
    end, and one outside the sequence is brought back to its nearest end.
    """
    return min(max(index + length, 0) if (index := _index(index)) < 0 else index, length)

def ReverseRangeStartIndex(index: int, count: int, totalLength: int) -> int:
    return GetIndex(ReverseIndex(index, totalLength), totalLength, -(count - 1))[0]

@overload
def GetSlice[T](items: MutableSequence[T], key: slice, start: int) -> MutableSequence[T]: ...
@overload
def GetSlice[T](items: Sequence[T], key: slice, start: int) -> Sequence[T]: ...

def GetSlice[T](items: Sequence[T], key: slice, start: int) -> Sequence[T]:
    """
    Gets the items that the given slice selects in a sequence read from a position to its end, then from its beginning.

    Args:
        items: The sequence to read.
        key: The slice that selects the items, counted from start.
        start: The position in items from which key counts, reduced modulo the length of items.

    Returns:
        - The slice that items give, if the selection does not go past their end, or start is 0.
        - Otherwise, a new list of the selected items if items are a mutable sequence, or a tuple of them if not.

    Raises:
        ValueError: If the step of key is 0.
    """
    def getItems(indices: range) -> Sequence[T]:
        """Gets the slice of items for indices counted from start, which must not go past the end of items."""

        offset: int = start if indices[0] < end else -end
        stop: int = indices[-1] + offset + indices.step

        # A negative stop would count from the end, where None goes down to the first item.
        return items[indices[0] + offset:None if stop < 0 else stop:indices.step]

    length: int = len(items)

    if length == 0 or (start := start % length) == 0: return items[key]

    indices: range = range(*key.indices(length))

    if len(indices) == 0: return items[0:0]

    # The first index that is read from the beginning of items.
    end: int = length - start
    count: int = len(range(indices.start, end if indices.step > 0 else end - 1, indices.step))
    x, y = indices[:count], indices[count:]

    if len(x) == 0 or len(y) == 0: return getItems(indices)

    first, second = getItems(x), getItems(y)

    return [*first, *second] if isinstance(items, MutableSequence) else (*first, *second)

def TryGetAt[TValue, TDefault](l: Sequence[TValue], index: int, default: TDefault|None = None) -> TValue|TDefault|None:
    return l[index] if ValidateIndex(index, len(l)) else default
def TryGetValue[T](l: Sequence[T], index: int) -> INullable[T]:
    return GetNullable(l[index]) if ValidateIndex(index, len(l)) else GetNullValue()

def TryGetAtStr(l: Sequence[str], index: int) -> str:
    return StringifyIfNone(TryGetAt(l, index, ''))

def TrySetAt[T](l: MutableSequence[T], index: int, value: T) -> bool:
    if ValidateIndex(index, len(l)):
        l[index] = value

        return True
    
    return False

def _TryMove[T](l: MutableSequence[T], x: int, y: int) -> INullable[int]|None:
    def validateIndex(index: int) -> bool: return ValidateIndex(index, length)

    length: int = len(l)

    if x == y: return GetNullValue() if validateIndex(x) else GetNullable(x)

    for index in (x, y):
        if not validateIndex(index): return GetNullable(index)
    
    item: T = l.pop(x)

    if y == length - 1: l.append(item)
    else: l.insert(y, item)

    return None

def TryMove[T](l: MutableSequence[T], x: int, y: int) -> bool|None:
    result: INullable[int]|None = _TryMove(l, x, y)

    return True if result is None else (False if result.TryGetValue() is None else None)
def Move[T](l: MutableSequence[T], x: int, y: int) -> None:
    result: INullable[int]|None = _TryMove(l, x, y)

    if result is not None and result.HasValue(): ThrowIndexError(result.GetValue())

def TryGetIndex[T](l: Sequence[T], index: int, ifTrue: Converter[int, T], ifFalse: Function[T]) -> T:
    return ifTrue(index) if ValidateIndex(index, len(l)) else ifFalse()
def TryGetItem[TIn, TOut](l: Sequence[TIn], index: int, ifTrue: Converter[TIn, TOut], ifFalse: Function[TOut]) -> TOut:
    return ifTrue(l[index]) if ValidateIndex(index, len(l)) else ifFalse()

@overload
def SliceFromSecond[T](l: MutableSequence[T]) -> MutableSequence[T]: ...
@overload
def SliceFromSecond[T](l: Sequence[T]) -> Sequence[T]: ...

def SliceFromSecond[T](l: MutableSequence[T]|Sequence[T]) -> MutableSequence[T]|Sequence[T]:
    return l[1:]

@overload
def SliceToPenultimate[T](l: MutableSequence[T]) -> MutableSequence[T]: ...
@overload
def SliceToPenultimate[T](l: Sequence[T]) -> Sequence[T]: ...

def SliceToPenultimate[T](l: MutableSequence[T]|Sequence[T]) -> MutableSequence[T]|Sequence[T]:
    return l[:-1]

def GetIndexOf[T](l: Sequence[T], value: T, i: int = 0, length: int|None = None, predicate: EqualityComparison[T]|None = None) -> DualNullableValueInfo[int, int]|None:
    def getReturnValue(value: int|None, info: int) -> DualNullableValueInfo[int, int]: return CreateDualNullableValueInfo(value, info)
    def getNullValue(length: int) -> DualNullableValueInfo[int, int]: return getReturnValue(None, length)
    
    def validate(length: int|None, listLength: int) -> int|None: return listLength if length is None else (None if _Outside(0, length, listLength) else length)
    
    if (length := validate(length, len(l))) is None: return None
    
    if length == 0 or i < 0: return getNullValue(length)
    
    if predicate is None: predicate = Compare
    
    while i < length:
        if predicate(l[i], value): return getReturnValue(i, length)

        i += 1
    
    return getNullValue(length)

def IndexOf[T](l: Sequence[T], value: T, predicate: EqualityComparison[T]|None = None) -> int|None:
    result: DualNullableValueInfo[int, int]|None = GetIndexOf(l, value, predicate = predicate)
    
    if result is None: raise NotImplementedError() # Should not end up here
    
    return result.GetKey()

def GetIndexOfSequence[T](l: Sequence[T], values: Sequence[T], i: int = 0) -> tuple[int|None, int, int]:
    length: int = len(l)
    valuesLength: int = len(values)
    
    def getResult(result: int|None) -> tuple[int|None, int, int]: return (result, length, valuesLength)

    if length == 0 or valuesLength == 0 or valuesLength > length: return getResult(None)
    
    while i <= length - valuesLength:
        if all(Compare(l[i + j], values[j]) for j in range(valuesLength)): return getResult(i)

        i += 1
    
    return getResult(None)

def IndexOfSequence[T](l: Sequence[T], values: Sequence[T]) -> int|None: return GetIndexOfSequence(l, values)[0]

def ContainsMultipleTimes[T](l: Sequence[T], value: T, i: int = 0, length: int|None = None) -> tuple[bool|None, int|None, int]|None:
    result: DualNullableValueInfo[int, int]|None = GetIndexOf(l, value, i, length)

    if result is None: return None

    index: int|None = result.GetKey()
    length = result.GetValue()
    
    if index is None: return (None, None, length)
    
    result = GetIndexOf(l, value, index + 1, length)
    
    return None if result is None else (result.GetKey() is not None, result.GetKey(), result.GetValue())

def ContainsMultiple[T](l: Sequence[T], value: T) -> INullable[bool]|None:
    result: tuple[bool|None, int|None, int]|None = ContainsMultipleTimes(l, value)
    
    if result is None: return None
    
    _result: bool|None = result[0]

    return GetNullValue() if _result is None else GetNullable(_result)

def ContainsOnlyOne[T](l: Sequence[T], value: T, i: int = 0, length: int|None = None) -> tuple[bool|None, int|None, int]|None:
    result: tuple[bool|None, int|None, int]|None = ContainsMultipleTimes(l, value, i, length)

    return None if result is None else (Not(result[0]), result[1], result[2])
    
def ContainsOne[T](l: Sequence[T], value: T) -> INullable[bool]|None:
    result: INullable[bool]|None = ContainsMultiple(l, value)

    if result is None: return None
    
    _result: bool|None = Not(result.TryGetValue())
    
    return GetNullValue() if _result is None else GetNullable(_result)

def ContainsSequenceMultipleTimes[T](l: Sequence[T], values: Sequence[T], i: int = 0) -> tuple[bool|None, int|None, int, int]:
    initialResult, length, valuesLength = GetIndexOfSequence(l, values, i)
    
    if initialResult is None: return (None, None, length, valuesLength)
    
    result, length, valuesLength = GetIndexOfSequence(l, values, initialResult + valuesLength)
    
    return (result is not None, initialResult, length, valuesLength)
def ContainsMultipleSequences[T](l: Sequence[T], values: Sequence[T]) -> bool|None:
    return ContainsSequenceMultipleTimes(l, values)[0]

def ContainsOnlyOneSequence[T](l: Sequence[T], values: Sequence[T], i: int = 0) -> tuple[bool|None, int|None, int, int]:
    result: tuple[bool|None, int|None, int, int] = ContainsSequenceMultipleTimes(l, values, i)

    return (Not(result[0]), result[1], result[2], result[3])
    
def ContainsOneSequence[T](l: Sequence[T], values: Sequence[T]) -> bool|None:
    return Not(ContainsMultipleSequences(l, values))

def Enumerate[T](items: Iterable[T]) -> Generator[T]:
    yield from items

def MakeSequence[T](*items: T) -> ReadOnlyArray[T]:
    return items
def MakeGenerator[T](*items: T) -> Generator[T]:
    return Enumerate(items)

def MakeList[T](count: int, value: T|None = None) -> list[T|None]:
    return [value] * count
    
def FindIndex[T](sequence: Sequence[T], item: T, predicate: EqualityComparison[T]|None = None) -> int:
    result: int|None = IndexOf(sequence, item, predicate)

    return -1 if result is None else result
def FindLastIndex[T](sequence: Sequence[T], item: T, predicate: EqualityComparison[T]|None = None) -> int:
    """
    Finds the last occurrence of an item in a sequence, walking it from its end.

    Args:
        sequence: The sequence to search.
        item: The item to find.
        predicate: The comparison of each item of the sequence with item, or None to compare them by identity, then by equality.

    Returns:
        - The index of the last occurrence, counted from the start of the sequence.
        - -1: no item matches.
    """
    compare: EqualityComparison[T] = Compare if predicate is None else predicate

    for index in range(len(sequence) - 1, -1, -1):
        if compare(sequence[index], item): return index

    return -1

def __CreateReadOnlyArray[T](items: Sequence[T]|Iterable[T]) -> ReadOnlyArray[T]:
    return tuple(items)
def __CreateSequence[T](items: Sequence[T]|Iterable[T]) -> Sequence[T]:
    return items if isinstance(items, Sequence) else __CreateReadOnlyArray(items)
def __CreateTuple[T](items: Sequence[T]|Iterable[T]) -> ReadOnlyArray[T]:
    return items if isinstance(items, tuple) else __CreateReadOnlyArray(items)
def __CreateList[T](items: MutableSequence[T]|Iterable[T]) -> MutableSequence[T]:
    return items if isinstance(items, MutableSequence) else list(items)

def CreateSequence[T](items: Sequence[T]|Iterable[T]|None) -> Sequence[T]:
    return MakeSequence() if items is None else __CreateSequence(items)
def TryCreateSequence[T](items: Sequence[T]|Iterable[T]|None) -> Sequence[T]|None:
    return None if items is None else __CreateSequence(items)

def CreateTuple[T](items: Sequence[T]|Iterable[T]|None) -> ReadOnlyArray[T]:
    return MakeSequence() if items is None else __CreateTuple(items)
def TryCreateTuple[T](items: Sequence[T]|Iterable[T]|None) -> ReadOnlyArray[T]|None:
    return None if items is None else __CreateTuple(items)

def CreateList[T](items: MutableSequence[T]|Iterable[T]|None) -> MutableSequence[T]:
    return list() if items is None else __CreateList(items)
def TryCreateList[T](items: MutableSequence[T]|Iterable[T]|None) -> MutableSequence[T]|None:
    return None if items is None else __CreateList(items)

def MakeSet[T](*items: T) -> MutableSet[T]:
    return set(items)

def CreateSet[T](items: Iterable[T]|None) -> MutableSet[T]:
    return MakeSet() if items is None else set(items)
def TryCreateSet[T](items: Iterable[T]|None) -> MutableSet[T]|None:
    return None if items is None else set(items)

def TryInsert[T](l: MutableSequence[T], index: int, item: T) -> bool|None:
    length: int = len(l)
    
    if index == length:
        l.append(item)

        return False

    if _Outside(0, index, length): return None

    l.insert(index, item)

    return True

def __Bisect[TIn, TOut: SupportsRichComparison](l: Sequence[TIn], item: TOut, selector: Callable[[Sequence[TIn], int], TOut], right: bool, check: bool, low: int, high: int) -> DualValueNullableBool[int]|None:
    def getIndex() -> DualValueNullableBool[int]:
        def contains() -> bool:
            def equals(_item: TOut) -> bool:
                return (item == _item) if isinstance(item, SupportsEqualityAndRichComparison) else ((_item == item) if isinstance(_item, SupportsEqualityAndRichComparison) else item <= _item)
            
            index: int = low - 1 if right else low

            return ValidateIndex(index, length) and equals(selector(l, index))

        return CreateDualValueNullableBool(low, contains() if check else None)

    def setLow() -> None:
        nonlocal low

        low = middle + 1
    def setHigh() -> None:
        nonlocal high

        high = middle

    def moveLeft() -> None:
        if getItem() < item: setLow()
        else: setHigh()
    def moveRight() -> None:
        if item < getItem(): setHigh()
        else: setLow()

    def bisect(action: Action) -> DualValueNullableBool[int]:
        action()
        
        while low < high: action()

        return getIndex()

    if low < 0: raise ValueError(low)

    length: int = len(l)

    if high > length: raise ValueError(high)

    if low > ((high := length) if high < 0 else high): return None

    if length < 1: return CreateDualValueNullableBool(0, False)

    if low == high: return None

    middle: int = 0

    def getItem() -> TOut:
        nonlocal middle

        return selector(l, middle := (low + high) // 2)

    return bisect(moveRight) if right else bisect(moveLeft)

def __GetBisectionIndex(index: DualValueNullableBool[int]|None, low: int) -> int:
    return low if index is None else index.GetKey()

def __GetAt[T](items: Sequence[T], index: int) -> T:
    return items[index]
def __GetSelector[TIn, TOut](selector: Converter[TIn, TOut]) -> Callable[[Sequence[TIn], int], TOut]:
    return lambda items, index: selector(items[index])

def Bisect[T: SupportsRichComparison](l: Sequence[T], item: T, right: bool = False, low: int = 0, high: int = -1) -> int:
    return __GetBisectionIndex(__Bisect(l, item, __GetAt, right, False, low, high), low)
def BisectWithKey[TIn, TOut: SupportsRichComparison](l: Sequence[TIn], item: TOut, selector: Converter[TIn, TOut], right: bool = False, low: int = 0, high: int = -1) -> int:
    return __GetBisectionIndex(__Bisect(l, item, __GetSelector(selector), right, False, low, high), low)

def __TryBisect(index: DualValueNullableBool[int]|None) -> DualValueBool[int]|None:
    if index is None: return None

    info: bool|None = index.GetValue()

    assert info is not None

    return CreateDualValueBool(index.GetKey(), info)

def TryBisect[T: SupportsRichComparison](l: Sequence[T], item: T, right: bool = False, low: int = 0, high: int = -1) -> DualValueBool[int]|None:
    return __TryBisect(__Bisect(l, item, __GetAt, right, True, low, high))
def TryBisectWithKey[TIn, TOut: SupportsRichComparison](l: Sequence[TIn], item: TOut, selector: Converter[TIn, TOut], right: bool = False, low: int = 0, high: int = -1) -> DualValueBool[int]|None:
    return __TryBisect(__Bisect(l, item, __GetSelector(selector), right, True, low, high))

def __Insort[T](l: MutableSequence[T], index: DualValueBool[int]|None, item: T, low: int) -> bool|None:
    def insert(index: int) -> None: TryInsert(l, index, item)

    if index is None:
        insert(low)

        return None

    insert(index.GetKey())

    return index.GetValue()

def Insort[T: SupportsRichComparison](l: MutableSequence[T], item: T, right: bool = False, low: int = 0, high: int = -1) -> bool|None:
    return __Insort(l, TryBisect(l, item, right, low, high), item, low)
def InsortWithKey[TIn, TOut: SupportsRichComparison](l: MutableSequence[TIn], item: TIn, selector: Converter[TIn, TOut], right: bool = False, low: int = 0, high: int = -1) -> bool|None:
    return __Insort(l, TryBisectWithKey(l, selector(item), selector, right, low, high), item, low)

def ExtendAt[T](items: MutableSequence[T], index: int, values: Iterable[T]) -> None: items[index:index] = values