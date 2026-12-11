from __future__ import annotations

from abc import abstractmethod
from typing import final, Callable

from WinCopies import IInterface, Abstract
from WinCopies.Typing.Generic import GenericConstraint

type Converter[TIn, TOut] = Callable[[TIn], TOut]
type Predicate[T] = Converter[T, bool]
type Selector[T] = Converter[T, T]

type Function[T] = Callable[[], T]
type Action = Function[None]
type Method[T] = Converter[T, None]

type ConverterCall[TIn, TOut] = Callable[[TIn, Converter[TIn, TOut]], TOut]
type PredicateCall[T] = ConverterCall[T, bool]
type SelectorCall[T] = ConverterCall[T, T]

type MethodCall[T] = ConverterCall[T, None]
type FunctionCall[T] = Converter[Function[T], T]

type NullableFunction[T] = Function[T|None]
type NullableConverter[TIn, TOut] = Converter[TIn, TOut|None]
type NullablePredicate[T] = Converter[T, bool|None]
type NullableSelector[T] = NullableConverter[T, T]

type GenericFunction[T] = Callable[..., T]
type GenericMethod = GenericFunction[None]

type ItemComparison[TItem, TResult] = Callable[[TItem, TItem], TResult]
type EqualityComparison[T] = ItemComparison[T, bool]
type Comparison[T] = ItemComparison[T, bool|None]

type IndexedValueFunction[TIn, TOut] = Callable[[int, TIn], TOut]
type IndexedValueAction[T] = IndexedValueFunction[T, None]
type IndexedValueComparison[T] = IndexedValueFunction[T, bool]

type Operator[T] = ItemComparison[T, T]
type RichOperator[T, U] = Callable[[T, U], T]

class IFunctionBase[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetValue(self) -> T:
        ...
class IFunction[T](IFunctionBase[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def __call__(self) -> T: return self.GetValue()
class IMethodBase[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def SetValue(self, value: T) -> None:
        ...
class IMethod[T](IMethodBase[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def __call__(self, value: T) -> None: self.SetValue(value)

class IConverter[TIn, TOut](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def Convert(self, value: TIn) -> TOut:
        ...
class IInitializableConverter[TIn, TOut](IConverter[TIn, TOut]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def Initialize(self, value: TIn) -> None:
        ...

class ValueFunction[T](Abstract, IFunction[T]):
    def __init__(self, value: T) -> None:
        super().__init__()

        self.__value: T = value

    @final
    def GetValue(self) -> T: return self.__value

@final
class _ValueConverter[TIn, TOut](Abstract, IInitializableConverter[TIn, TOut]):
    def __init__(self, value: TOut) -> None:
        super().__init__()

        self.__value: TOut = value
    
    def Convert(self, value: TIn) -> TOut: return self.__value
    
    def Initialize(self, value: TIn) -> None:
        ...
@final
class _UpdatableValueConverter[TIn, TOut](Abstract, IInitializableConverter[TIn, TOut]):
    def __init__(self, value: TIn, converter: IConverter[TIn, TOut]) -> None:
        super().__init__()

        self.__value: TOut = converter.Convert(value)
        self.__converter: IConverter[TIn, TOut] = converter
    
    def Convert(self, value: TIn) -> TOut: return self.__value
    
    def Initialize(self, value: TIn) -> None: self.__value = self.__converter.Convert(value)

@final
class _ValueConverterInitializer[TIn, TOut](Abstract, IInitializableConverter[TIn, TOut]):
    def __init__(self, converter: ValueConverterUpdater[TIn, TOut], updater: Method[IInitializableConverter[TIn, TOut]]) -> None:
        super().__init__()

        self.__converter: ValueConverterUpdater[TIn, TOut] = converter
        self.__updater: Method[IInitializableConverter[TIn, TOut]] = updater
    
    def __Convert(self, value: TIn) -> TOut:
        return self.__converter.ConvertValue(value)
    
    def __Update(self, value: TOut) -> None:
        self.__updater(_ValueConverter[TIn, TOut](value))

    @final
    def Convert(self, value: TIn) -> TOut:
        result: TOut = self.__Convert(value)

        self.__Update(result)

        return result
    
    @final
    def Initialize(self, value: TIn) -> None: self.__Update(self.__Convert(value))
@final
class _UpdatableValueConverterInitializer[TIn, TOut](Abstract, IInitializableConverter[TIn, TOut]):
    def __init__(self, converter: UpdatableValueConverterUpdater[TIn, TOut], updater: Method[IInitializableConverter[TIn, TOut]]) -> None:
        super().__init__()

        self.__converter: UpdatableValueConverterUpdater[TIn, TOut] = converter
        self.__updater: Method[IInitializableConverter[TIn, TOut]] = updater
    
    def __GetConverter(self) -> IConverter[TIn, TOut]:
        return self.__converter.GetValueConverter()
    
    def __Update(self, value: TIn) -> IInitializableConverter[TIn, TOut]:
        converter: IInitializableConverter[TIn, TOut] = _UpdatableValueConverter[TIn, TOut](value, self.__GetConverter())

        self.__updater(converter)

        return converter

    @final
    def Convert(self, value: TIn) -> TOut:
        return self.__Update(value).Convert(value)
    
    @final
    def Initialize(self, value: TIn) -> None:
        self.__Update(value).Initialize(value)

class FunctionUpdaterBase[TValue, TFunction](Abstract, IFunction[TValue]):
    def __init__(self, updater: Method[TFunction]) -> None:
        super().__init__()

        self.__updater: Method[TFunction] = updater

    @abstractmethod
    def _AsFunction(self, function: TFunction) -> IFunction[TValue]:
        ...
    
    @abstractmethod
    def _GetFunction(self) -> TFunction:
        ...
    
    @final
    def GetValue(self) -> TValue:
        function: TFunction = self._GetFunction()

        self.__updater(function)
        
        return self._AsFunction(function).GetValue()
class FunctionUpdater[T](FunctionUpdaterBase[T, IFunction[T]]):
    def __init__(self, updater: Method[IFunction[T]]) -> None: super().__init__(updater)

    @final
    def _AsFunction(self, function: IFunction[T]) -> IFunction[T]: return function

class ValueFunctionUpdaterBase[TValue, TFunction](FunctionUpdaterBase[TValue, TFunction]):
    def __init__(self, updater: Method[TFunction]) -> None: super().__init__(updater)
    
    @abstractmethod
    def _GetValue(self) -> TValue:
        ...

    @abstractmethod
    def _CreateFunction(self, value: TValue) -> TFunction:
        ...
    
    @final
    def _GetFunction(self) -> TFunction: return self._CreateFunction(self._GetValue())
class ValueFunctionUpdater[T](ValueFunctionUpdaterBase[T, IFunction[T]]):
    def __init__(self, updater: Method[IFunction[T]]) -> None: super().__init__(updater)

    @final
    def _AsFunction(self, function: IFunction[T]) -> IFunction[T]: return function
    
    @final
    def _CreateFunction(self, value: T) -> IFunction[T]: return ValueFunction[T](value)

class ConverterUpdater[TIn, TOut](Abstract, IInitializableConverter[TIn, TOut]):
    def __init__(self, updater: Method[IInitializableConverter[TIn, TOut]]) -> None:
        super().__init__()

        self.__updater: Method[IInitializableConverter[TIn, TOut]] = updater
    
    @final
    def __Initialize(self) -> IInitializableConverter[TIn, TOut]:
        return self._GetConverter(self.__updater)
    
    @abstractmethod
    def _GetConverter(self, updater: Method[IInitializableConverter[TIn, TOut]]) -> IInitializableConverter[TIn, TOut]:
        ...
    
    @final
    def Convert(self, value: TIn) -> TOut: return self.__Initialize().Convert(value)
    
    @final
    def Initialize(self, value: TIn) -> None: self.__Initialize().Initialize(value)

class ValueConverterUpdater[TIn, TOut](ConverterUpdater[TIn, TOut]):
    def __init__(self, updater: Method[IInitializableConverter[TIn, TOut]]) -> None: super().__init__(updater)
    
    @abstractmethod
    def ConvertValue(self, value: TIn) -> TOut:
        ...
    
    @final
    def _GetConverter(self, updater: Method[IInitializableConverter[TIn, TOut]]) -> IInitializableConverter[TIn, TOut]:
        return _ValueConverterInitializer[TIn, TOut](self, updater)
class UpdatableValueConverterUpdater[TIn, TOut](ConverterUpdater[TIn, TOut]):
    def __init__(self, updater: Method[IInitializableConverter[TIn, TOut]]) -> None: super().__init__(updater)
    
    @abstractmethod
    def GetValueConverter(self) -> IConverter[TIn, TOut]:
        ...
    
    @final
    def _GetConverter(self, updater: Method[IInitializableConverter[TIn, TOut]]) -> IInitializableConverter[TIn, TOut]:
        return _UpdatableValueConverterInitializer[TIn, TOut](self, updater)

class SelectionUpdater[TClass, TInterface](ValueFunctionUpdater[TInterface], GenericConstraint[TClass, TInterface]):
    def __init__(self, value: TClass, updater: Method[IFunction[TInterface]]) -> None:
        super().__init__(updater)

        self.__value: TClass = value
    
    @final
    def _GetContainer(self) -> TClass:
        return self.__value
    
    def _GetValue(self) -> TInterface:
        return self._AsContainer(self._GetContainer())

@final
class __DefaultFunction(Abstract, IFunction[None]):
    def __init__(self) -> None: super().__init__()
    
    def GetValue(self) -> None: return None

__getDefaultFunction: IFunction[None] = __DefaultFunction()

def GetDefaultFunction() -> IFunction[None]:
    return __getDefaultFunction

@final
class _ValueProviderUpdater[T](ValueFunctionUpdater[T]):
    def __init__(self, valueProvider: IFunction[T], updater: Method[IFunction[T]]) -> None:
        super().__init__(updater)

        self.__valueProvider: IFunction[T] = valueProvider
    
    def _GetValue(self) -> T:
        return self.__valueProvider.GetValue()

@final
class ValueProvider[T](Abstract, IFunction[T]):
    def __init__(self, valueProvider: IFunction[T]) -> None:
        def update(func: IFunction[T]) -> None: self.__valueProvider = func
        
        super().__init__()

        self.__valueProvider: IFunction[T] = _ValueProviderUpdater[T](valueProvider, update) # type: ignore[no-redef]
    
    def GetValue(self) -> T: return self.__valueProvider.GetValue()

class IStructBase[T](IFunctionBase[T], IMethodBase[T]):
    def __init__(self) -> None: super().__init__()
class IStruct[T](IStructBase[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def Copy(self) -> IStruct[T]:
        ...
    
    @abstractmethod
    def AsFunction(self) -> IFunction[T]:
        ...
    @abstractmethod
    def AsMethod(self) -> IMethod[T]:
        ...

@final
class _StructFunction[T](IFunction[T]):
    def __init__(self, struct: IStruct[T]) -> None:
        super().__init__()

        self.__struct: IStruct[T] = struct
    
    def GetValue(self) -> T: return self.__struct.GetValue()
@final
class _StructMethod[T](IMethod[T]):
    def __init__(self, struct: IStruct[T]) -> None:
        super().__init__()

        self.__struct: IStruct[T] = struct
    
    def SetValue(self, value: T) -> None: return self.__struct.SetValue(value)

@final
class _StructFunctionUpdater[T](ValueFunctionUpdater[IFunction[T]]):
    def __init__(self, struct: IStruct[T], updater: Method[IFunction[IFunction[T]]]) -> None:
        super().__init__(updater)

        self.__struct: IStruct[T] = struct
    
    def _GetValue(self) -> IFunction[T]: return _StructFunction[T](self.__struct)
@final
class _StructMethodUpdater[T](ValueFunctionUpdater[IMethod[T]]):
    def __init__(self, struct: IStruct[T], updater: Method[IFunction[IMethod[T]]]) -> None:
        super().__init__(updater)

        self.__struct: IStruct[T] = struct
    
    def _GetValue(self) -> IMethod[T]: return _StructMethod[T](self.__struct)

class StructBase[T](Abstract, IStruct[T]):
    def __init__(self) -> None:
        def updateFunction(func: IFunction[IFunction[T]]) -> None: self.__function = func
        def updateMethod(func: IFunction[IMethod[T]]) -> None: self.__method = func
        
        super().__init__()

        self.__function: IFunction[IFunction[T]] = _StructFunctionUpdater[T](self, updateFunction) # type: ignore[no-redef]
        self.__method: IFunction[IMethod[T]] = _StructMethodUpdater[T](self, updateMethod) # type: ignore[no-redef]

    @final
    def Copy(self) -> IStruct[T]: return Struct[T](self.GetValue())
    
    @final
    def AsFunction(self) -> IFunction[T]: return self.__function.GetValue()
    @final
    def AsMethod(self) -> IMethod[T]: return self.__method.GetValue()
@final
class Struct[T](StructBase[T]):
    def __init__(self, value: T) -> None:
        super().__init__()

        self.__value: T = value
    
    def GetValue(self) -> T: return self.__value
    def SetValue(self, value: T) -> None: self.__value = value

class StructUpdater[T](Abstract, IStructBase[T]):
    def __init__(self, updater: Method[IStruct[T]]) -> None:
        super().__init__()

        self.__updater: Method[IStruct[T]] = updater
    
    @abstractmethod
    def _GetStruct(self, value: T) -> IStruct[T]:
        ...
    @abstractmethod
    def _GetValue(self) -> T:
        ...
    
    @final
    def GetValue(self) -> T:
        struct: IStruct[T] = self._GetStruct(self._GetValue())

        self.__updater(struct)
        
        return struct.GetValue()
    @final
    def SetValue(self, value: T) -> None:
        struct: IStruct[T] = self._GetStruct(value)

        self.__updater(struct)
        
        return struct.SetValue(value)
class ValueStructUpdater[T](StructUpdater[T]):
    def __init__(self, updater: Method[IStruct[T]]) -> None: super().__init__(updater)
    
    @final
    def _GetStruct(self, value: T) -> IStruct[T]: return Struct[T](value)

@final
class _HandleUpdater[T](ValueStructUpdater[T]):
    def __init__(self, valueProvider: IFunctionBase[T], updater: Method[IStruct[T]]) -> None:
        super().__init__(updater)

        self.__valueProvider: IFunctionBase[T] = valueProvider
    
    def _GetValue(self) -> T: return self.__valueProvider.GetValue()

@final
class Handle[T](StructBase[T]):
    def __init__(self, valueProvider: IFunctionBase[T]) -> None:
        def update(struct: IStructBase[T]) -> None: self.__struct = struct
        
        super().__init__()

        self.__struct: IStructBase[T] = _HandleUpdater[T](valueProvider, update) # type: ignore[no-redef]
    
    def GetValue(self) -> T: return self.__struct.GetValue()
    def SetValue(self, value: T) -> None: self.__struct.SetValue(value)