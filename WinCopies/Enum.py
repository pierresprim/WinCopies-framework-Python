from collections.abc import Iterable
from enum import Enum, Flag
from typing import overload, Any, Type

from WinCopies.Collections import Generator
from WinCopies.Typing import IEnumBase, IEnum, INullable, GetNullable, GetNullableValue
from WinCopies.Typing.Enum import TypedEnum, EnumProtocol, IntegerEnum, StringEnum
from WinCopies.Typing.Pairing import IKeyValuePair, CreateKeyValuePair

@overload
def ToKeyValuePair[T](e: TypedEnum[T]) -> IKeyValuePair[str, T]: ...
@overload
def ToKeyValuePair(e: Enum) -> IKeyValuePair[str, Any]: ...
@overload
def ToKeyValuePair[T](e: TypedEnum[T]|Enum) -> IKeyValuePair[str, T|Any]: ...

def ToKeyValuePair[T](e: TypedEnum[T]|Enum) -> IKeyValuePair[str, T|Any]:
    """
    Converts an enum member to a key-value pair.

    Args:
        e: The enum member to convert.

    Returns:
        A IKeyValuePair with the enum's name as key and value as value.
    """
    return CreateKeyValuePair(e.name, e.value)

@overload
def ToKeyValuePairs[T](e: Type[TypedEnum[T]]) -> Generator[IKeyValuePair[str, T]]: ...
@overload
def ToKeyValuePairs(e: Type[Enum]) -> Generator[IKeyValuePair[str, Any]]: ...
@overload
def ToKeyValuePairs[T](e: Type[TypedEnum[T]|Enum]) -> Generator[IKeyValuePair[str, T|Any]]: ...

def ToKeyValuePairs[T](e: Type[TypedEnum[T]|Enum]) -> Generator[IKeyValuePair[str, T|Any]]:
    """
    Converts all members of an enum to key-value pairs.

    Args:
        e: The enum type to convert.

    Yields:
        IKeyValuePair objects for each enum member.
    """
    for value in e: yield ToKeyValuePair(value)

@overload
def ToTuple[T](e: TypedEnum[T]) -> tuple[str, T]: ...
@overload
def ToTuple(e: Enum) -> tuple[str, Any]: ...
@overload
def ToTuple[T](e: TypedEnum[T]|Enum) -> tuple[str, T|Any]: ...

def ToTuple[T](e: TypedEnum[T]|Enum) -> tuple[str, T|Any]:
    """
    Converts an enum member to a tuple.

    Args:
        e: The enum member to convert.

    Returns:
        A tuple with the enum's name and value.
    """
    return (e.name, e.value)

def StringifyIfNone(e: StringEnum|None) -> str:
    return '' if e is None else (e if isinstance(e, str) else e.value)

def IsValue[T: Enum](e: T, value: T) -> bool:
    return e == value

def IsIn[T: Enum](e: T, values: Iterable[T]) -> bool:
    return e in values
def IsValueIn[T: Enum](e: T, *values: T) -> bool:
    return IsIn(e, values)

def EnumerateFlags[T: Flag](e: T) -> Generator[T]:
    yield from e

def HasFlag[T: Flag](e: T, v: T) -> bool:
    """
    Checks if a flag is set in a Flag enum.

    Args:
        e: The Flag enum to check.
        v: The flag value to check for.

    Returns:
        True if the flag is set, False otherwise.
    """
    return v in EnumerateFlags(e)
def EnsureHasFlag[T: Flag](e: T, v: T) -> None:
    """
    Ensures a flag is set in a Flag enum.

    Args:
        e: The Flag enum to check.
        v: The flag value to verify.

    Raises:
        ValueError: If the flag is not set in the enum.
    """
    if not HasFlag(e, v): raise ValueError(f"{v} is not in {e}.")

def AddFlag[T: Flag](e: T, v: T) -> T:
    return e | v
def RemoveFlag[T: Flag](e: T, v: T) -> T:
    return e & ~v

def __GetNormalizedFlag(value: int) -> int:
    return value & (value - 1)

def HasMultipleFlags(e: Flag) -> bool|None:
    value: int = e.value

    return None if value == 0 else __GetNormalizedFlag(value) != 0
def EnsureMultipleFlags(e: Flag) -> None:
    if HasMultipleFlags(e) is not True: raise ValueError(f"Multiple values were expected; got {e}.")

def HasOnlyOneFlag(e: Flag) -> bool|None:
    value: int = e.value

    return None if value == 0 else __GetNormalizedFlag(value) == 0
def EnsureOnlyOneFlag(e: Flag) -> None:
    if HasMultipleFlags(e) is True: raise ValueError(f"Only one value was expected; got {e}.")

def HasOneAndOnlyOneFlag(e: Flag) -> bool:
    return HasOnlyOneFlag(e) is True
def EnsureOneAndOnlyOneFlag(e: Flag) -> None:
    if not HasOneAndOnlyOneFlag(e): raise ValueError(f"One and only one value was expected; got {e}.")

@overload
def AsEnumValue[T](item: TypedEnum[T]) -> TypedEnum[T]: ...
@overload
def AsEnumValue[T: EnumProtocol|Enum](item: IEnum[T]|IEnumBase|Enum) -> Enum: ...
@overload
def AsEnumValue[TValue, TEnum: EnumProtocol|Enum](item: TypedEnum[TValue]|EnumProtocol|IEnum[TEnum]|IEnumBase|Enum) -> TypedEnum[TValue]|EnumProtocol|Enum: ...

def AsEnumValue[TValue, TEnum: EnumProtocol|Enum](item: TypedEnum[TValue]|EnumProtocol|IEnum[TEnum]|IEnumBase|Enum) -> TypedEnum[TValue]|EnumProtocol|Enum: return item.GetEnumValue() if isinstance(item, IEnumBase) else item

@overload
def AsUnderlyingEnumValue[T](item: TypedEnum[T]) -> T: ...
@overload
def AsUnderlyingEnumValue(item: IEnumBase|Enum) -> Any: ...
@overload
def AsUnderlyingEnumValue[T](item: TypedEnum[T]|IEnumBase|Enum) -> T|Any: ...

def AsUnderlyingEnumValue[T](item: TypedEnum[T]|IEnumBase|Enum) -> T|Any: return AsEnumValue(item).value

def AreEnumsEqual(x: IEnumBase|Enum, y: IEnumBase|Enum) -> bool: return AsEnumValue(x) == AsEnumValue(y)
def TryAreEnumsEqual(x: IEnumBase|Enum|None, y: IEnumBase|Enum|None) -> bool: return False if x is None or y is None else AreEnumsEqual(x, y)

def CompareEnums(x: IEnum[IntegerEnum]|IntegerEnum, y: IEnum[IntegerEnum]|IntegerEnum) -> bool|None:
    def compare(x: int, y: int) -> bool|None:
        return None if x == y else y > x
    
    return compare(AsUnderlyingEnumValue(x), AsUnderlyingEnumValue(y))
def TryCompare(x: IEnum[IntegerEnum]|IntegerEnum|None, y: IEnum[IntegerEnum]|IntegerEnum|None) -> INullable[bool|None]:
    return GetNullable(y is None) if x is None else (GetNullable(False) if y is None else GetNullableValue(CompareEnums(x, y)))