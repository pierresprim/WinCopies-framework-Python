from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterator
from enum import (_EnumDict, # pyright: ignore[reportPrivateUsage]
                  EnumMeta as _EnumMeta, FlagBoundary,
                  Enum, Flag,
                  IntEnum as _IntEnum, StrEnum as _StrEnum)
from types import DynamicClassAttribute
from typing import TYPE_CHECKING, final, Any, Generic, Self, Type, TypeVar, cast

from WinCopies import IInterface, IStringableBase
from WinCopies.Collections import ReadOnlyArray
from WinCopies.Typing import IEnum
from WinCopies.Typing.Operand.Arithmetic import IAdditionableItem
from WinCopies.Typing.Operand.Bitwise import IBasicBitwiseItem
from WinCopies.Typing.Operand.Comparison import IHashableOperand, IHashableComparableOperand
from WinCopies.Typing.Protocols import SupportsEqualityComparison, SupportsEqualityAndRichComparison

_T = TypeVar('_T')
_U = TypeVar('_U', bound=SupportsEqualityComparison)
_V = TypeVar('_V', bound=SupportsEqualityAndRichComparison)

# IntEnum, UnorderedIntEnum, IntFlag and StrEnum are all checked against EquatableProtocol in their own base classes. Whenever another module is analyzed before
# this one, pyright reports that cycle below, although it still enforces the bound; hence the ignore, which keeps the bound closed. EquatableProtocol lists these
# classes rather than aliasing TypedEnumProtocol: through that extra alias, pyright stops enforcing the bound whenever it reports the cycle.
type EquatableProtocol = IntEnum|UnorderedIntEnum|StrEnum|IntFlag
type ComparableProtocol = IntEnum

_TEquatableEnum = TypeVar('_TEquatableEnum', bound=EquatableProtocol) # pyright: ignore[reportGeneralTypeIssues]
_TComparableEnum = TypeVar('_TComparableEnum', bound=ComparableProtocol)

class IEquatableEnum[TEnum: EquatableProtocol, TValue: SupportsEqualityComparison](IEnum[TEnum], IHashableOperand[TValue]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetEnumType(self) -> Type[Enum]:
        ...

    def ToString(self) -> str:
        return self._GetEnumType().__str__(cast(Enum, self.GetEnumValue()))
class IComparableEnum[TEnum: ComparableProtocol, TValue: SupportsEqualityAndRichComparison](IEquatableEnum[TEnum, TValue], IHashableComparableOperand[TValue]):
    def __init__(self) -> None: super().__init__()

# Type checkers see a class of this metaclass as iterable: the functions of WinCopies.Enum and WinCopies.Typing.Reflection.Enum take an enumeration as
# Type[TypedEnum[T]] and iterate it. At runtime, an enumeration iterates through EnumMeta, from which _EnumType derives as well, and a class that only this
# metaclass makes, such as TypedEnum or EquatableEnum, has no member and is not iterable. Deriving from Iterable said the first thing at runtime too: it handed
# those classes the __iter__ of Iterable, which yields nothing, and put a metaclass among the subclasses of that ABC, whose isinstance then raised TypeError for
# every object that is not iterable, in the whole process, once this module was imported.
class _EnumTypeBase(type):
    def __init__(self, name: str, bases: ReadOnlyArray[type], dict: dict[str, Any], /, **kwds: Any) -> None: super().__init__(name, bases, dict, **kwds)
    def __new__(cls: type[_EnumTypeBase], name: str, bases: ReadOnlyArray[type], namespace: dict[str, Any], /, **kwds: Any) -> Any: return super().__new__(cls, name, bases, namespace, **kwds)

    if TYPE_CHECKING:
        def __iter__(cls) -> Iterator[Any]: ...
class _EnumType(_EnumTypeBase, _EnumMeta):
    def __init__(self, name: str, bases: ReadOnlyArray[type], dict: dict[str, Any], /, **kwds: Any) -> None: # pyright: ignore[reportInconsistentConstructor]
        super().__init__(name, bases, dict, **kwds)

    def __new__(metacls: type[_EnumType], cls: str, bases: ReadOnlyArray[type], classdict: _EnumDict, *, boundary: FlagBoundary|None = None, _simple: bool = False, **kwds: Any) -> Any:
        return super().__new__(metacls, cls, bases, classdict, boundary=boundary, _simple=_simple, **kwds)

# IInterface must precede Generic[_T]: classes declared with the PEP 695 syntax, such as IEquatableEnum, list Generic last, and EquatableEnumBase inherits from
# both; with Generic first, no consistent MRO exists and importing this module raises TypeError.
class ITypedEnum(IInterface, Generic[_T]):
    def __init__(self) -> None: super().__init__()

    @classmethod
    @abstractmethod
    def _GetValueType(cls) -> Type[_T]:
        ...

class TypedEnumBase(ITypedEnum[_T], metaclass=_EnumTypeBase):
    def __init__(self, value: _T|Self) -> None: super().__init__()

    @classmethod
    @final
    def ValidateValueType(cls, value: _T|object) -> bool:
        type: Type[_T] = cls._GetValueType()
        
        return isinstance(value, type)
    @classmethod
    @final
    def CheckValueType(cls, value: _T|object) -> None:
        if not cls.ValidateValueType(value): raise TypeError(f"{cls.__name__}: value {value!r} is not an instance of {cls._GetValueType().__name__}.")

    def __new__(cls, value: _T|Self) -> Self:
        if isinstance(value, cls): value = value.value
        
        cls.CheckValueType(value)
        
        member: Self = object.__new__(cls)
        member._value_ = cast(_T, value)

        return member

    _value_: _T

    @DynamicClassAttribute
    def value(self) -> _T:
        return self._value_

class TypedEnum(TypedEnumBase[_T]):
    def __init__(self, value: _T|Self) -> None: super().__init__(value)
    
    def __new__(cls, value: _T|Self) -> Self: return super().__new__(cls, value)

    _name_: str

    @DynamicClassAttribute
    def name(self) -> str:
        return self._name_
class TypedFlag(TypedEnumBase[_T]):
    def __init__(self, value: _T|Self) -> None: super().__init__(value)
    
    def __new__(cls, value: _T|Self) -> Self: return super().__new__(cls, value)

    _name_: str|None

    @DynamicClassAttribute
    def name(self) -> str|None:
        return self._name_

class EquatableEnumBase(Generic[_TEquatableEnum, _U], TypedEnumBase[_U], IEquatableEnum[_TEquatableEnum, _U]):
    def __init__(self, value: _U|Self) -> None: super().__init__(value)
    
    def __new__(cls, value: _U|Self) -> Self: return super().__new__(cls, value)

    @final
    def _GetUnderlyingValue(self) -> _U: return self.value
class EquatableEnum(EquatableEnumBase[_TEquatableEnum, _U], TypedEnum[_U]):
    def __init__(self, value: _U|Self) -> None: super().__init__(value)
    
    def __new__(cls, value: _U|Self) -> Self: return super().__new__(cls, value)

    @final
    def _GetEnumType(self) -> Type[Enum]: return Enum
class EquatableFlag(EquatableEnumBase[_TEquatableEnum, _U], TypedFlag[_U]):
    def __init__(self, value: _U|Self) -> None: super().__init__(value)
    
    def __new__(cls, value: _U|Self) -> Self: return super().__new__(cls, value)

    @final
    def _GetEnumType(self) -> Type[Enum]: return Flag

class OrderedEnumBase(EquatableEnumBase[_TComparableEnum, _V], IComparableEnum[_TComparableEnum, _V]):
    def __init__(self, value: _V|Self) -> None: super().__init__(value)
    
    def __new__(cls, value: _V|Self) -> Self: return super().__new__(cls, value)
class OrderedEnum(OrderedEnumBase[_TComparableEnum, _V], EquatableEnum[_TComparableEnum, _V]):
    def __init__(self, value: _V|Self) -> None: super().__init__(value)
    
    def __new__(cls, value: _V|Self) -> Self: return super().__new__(cls, value)

class _EnumBase(IStringableBase, Enum, metaclass=_EnumType):
    def __init__(self) -> None: super().__init__()

    def __str__(self) -> str:
        return self.ToString()
class _FlagBase(IStringableBase, Flag, metaclass=_EnumType):
    def __init__(self) -> None: super().__init__()

    def __str__(self) -> str:
        return self.ToString()

class IIntEnum(ITypedEnum[int]):
    def __init__(self) -> None: super().__init__()

    @classmethod
    @final
    def _GetValueType(cls) -> Type[int]: return int

class IntFlag(EquatableFlag["IntFlag", int], IBasicBitwiseItem["IntFlag", int], IIntEnum, _FlagBase): # type: ignore[misc]
    def __init__(self, value: int|Self) -> None: super().__init__(value)

    def __new__(cls, value: int|Self) -> Self: return super().__new__(cls, value)

    @final
    def GetEnumValue(self) -> IntFlag: return self

    @final
    def _GetInvertedValue(self) -> int:
        # Inverting a flag means complementing it within the flags this type defines, which ~self.value does not do: it yields a negative int.
        # enum.Flag's implementation is called explicitly rather than through ~self: type checkers resolve ~self to IBasicBitwiseItem.__invert__, which calls
        # Invert and then this method again; ~self only reaches enum.Flag.__invert__ because enum replaces __invert__ on every Flag subclass at runtime.
        return Flag.__invert__(self).value

    @final
    def _CreateNew(self, value: int) -> IntFlag: return type(self)(value)

class UnorderedIntEnum(EquatableEnum["UnorderedIntEnum", int], IIntEnum, _EnumBase):
    def __init__(self, value: int|Self) -> None: super().__init__(value)

    def __new__(cls, value: int|Self) -> Self: return super().__new__(cls, value)

    @final
    def GetEnumValue(self) -> UnorderedIntEnum: return self
class IntEnum(OrderedEnum["IntEnum", int], IAdditionableItem["IntEnum", int], IIntEnum, _EnumBase):
    def __init__(self, value: int|Self) -> None: super().__init__(value)

    def __new__(cls, value: int|Self) -> Self: return super().__new__(cls, value)

    @final
    def GetEnumValue(self) -> IntEnum: return self

    @final
    def _CreateNew(self, value: int) -> IntEnum: return type(self)(value)
class StrEnum(EquatableEnum["StrEnum", str], _EnumBase):
    def __init__(self, value: str|Self) -> None: super().__init__(value)
    
    def __new__(cls, value: str|Self) -> Self: return super().__new__(cls, value)

    @classmethod
    @final
    def _GetValueType(cls) -> Type[str]: return str

    @final
    def GetEnumValue(self) -> StrEnum: return self

    def ToString(self) -> str: return self.value

type IntegerEnum = IntEnum|_IntEnum
type StringEnum = StrEnum|_StrEnum

type TypedEnumProtocol = IntEnum|UnorderedIntEnum|StrEnum|IntFlag
type EnumProtocol = TypedEnumProtocol|IntegerEnum|StringEnum

type EquatableEnumProtocol = EnumProtocol
type ComparableEnumProtocol = IntegerEnum