from typing import Any, Callable

from WinCopies.Typing.Delegate import Action, Converter, Function, Method, Predicate, NullablePredicate, EqualityComparison, IndexedValueComparison

def Self[T](value: T) -> T:
    return value

def BoolTrue() -> bool:
    return True
def BoolFalse() -> bool:
    return False
def FuncNone() -> None:
    return None

def NoAction() -> None:
    pass
def DoNothing(*values: Any) -> None:
    pass

def AlwaysTrue(*obj: Any) -> bool:
    return True
def AlwaysFalse(*obj: Any) -> bool:
    return False

def RetrieveValue[T](func: Function[T]) -> T:
    return func()

def GetActionAsMethod(action: Action) -> Method[Any]:
    return lambda _: action()

def GetMethodAsFunction[TIn, TOut](data: TIn, action: Converter[TIn, TOut]) -> Function[TOut]:
    return lambda: action(data)
def GetMethodAsAction[T](data: T, action: Method[T]) -> Action:
    return GetMethodAsFunction(data, action)



def PredicateAction[T](obj: T, predicate: Predicate[T], action: Method[T]) -> bool:
    if predicate(obj):
        action(obj)

        return True
    
    return False
def GetPredicateAction[T](predicate: Predicate[T], action: Method[T]) -> Predicate[T]:
    return lambda obj: PredicateAction(obj, predicate, action)

def BoolFuncAction(func: Function[bool], action: Action) -> bool:
    if func():
        action()

        return True
    
    return False
def GetBoolFuncAction(func: Function[bool], action: Action) -> Function[bool]:
    return lambda: BoolFuncAction(func, action)

def ActionBoolFunc(action: Action, func: Function[bool]) -> bool:
    action()
    
    return func()
def GetActionBoolFunc(action: Action, func: Function[bool]) -> Function[bool]:
    return lambda: ActionBoolFunc(action, func)



def ExecuteActions(*actions: Action) -> None:
    for action in actions: action()
def ConcatenateActions(*actions: Action) -> Action:
    return lambda: ExecuteActions(*actions)

def ExecuteMethods[T](arg: T, *actions: Method[T]) -> None:
    for action in actions: action(arg)
def ConcatenateMethods[T](*actions: Method[T]) -> Method[T]:
    return lambda arg: ExecuteMethods(arg, *actions)
def JoinMethods[T](arg: T, *actions: Method[T]) -> Action:
    return lambda: ExecuteMethods(arg, *actions)



def TryPredicate(predicate: Predicate[Exception], action: Action) -> bool|None:
    ok: bool = True
    _predicate: Predicate[Exception]

    def __predicate(e: Exception) -> bool:
        nonlocal ok
        nonlocal _predicate

        if predicate(e):
            ok = False
            _predicate = predicate

            return True
        
        return False
    
    _predicate = __predicate
    
    while True:
        try: action()

        except Exception as e:
            if _predicate(e): continue
            
            return None
        
        break

    return ok
def Try(action: Action, onError: Method[Exception], func: Function[bool]) -> bool|None:
    def _onError(e: Exception) -> bool:
        onError(e)
        
        return func()
    
    return TryPredicate(_onError, action)



def __CheckRepeat(n: int) -> None:
    if n < 1: raise ValueError()

def __RepeatAndAlso(n: int, func: Function[bool]) -> bool:
    i: int = 1

    while i < n:
        if not func(): return False
        
        i += 1

    return func()
def RepeatAndAlso(n: int, func: Function[bool]) -> bool:
    __CheckRepeat(n)

    match n:
        case 1: return func()
        case 2: return func() and func()

        case _: return __RepeatAndAlso(n, func)
def GetRepeatAndAlso(n: int, func: Function[bool]) -> Function[bool]:
    __CheckRepeat(n)

    match n:
        case 1: return func
        case 2: return lambda: func() and func()

        case _: return lambda: __RepeatAndAlso(n, func)

def __RepeatAnd(n: int, func: Function[bool]) -> bool:
    i: int = 1
    result: bool = True

    action: Action|None = None

    def loop() -> None:
        nonlocal action
        nonlocal result

        if not func():
            def doAction() -> None:
                func()
            
            result = False
            action = doAction
    
    action = loop

    while i < n:
        i += 1

        action()
    
    action()

    return result
def RepeatAnd(n: int, func: Function[bool]) -> bool:
    __CheckRepeat(n)

    match n:
        case 1: return func()
        case 2: return func() & func()

        case _: return __RepeatAnd(n, func)
def GetRepeatAnd(n: int, func: Function[bool]) -> Function[bool]:
    __CheckRepeat(n)

    match n:
        case 1: return func
        case 2: return lambda: func() & func()

        case _: return lambda: __RepeatAnd(n, func)

def __RepeatOrElse(n: int, func: Function[bool]) -> bool:
    i: int = 1

    while i < n:
        if func(): return True

        i += 1

    return func()
def RepeatOrElse(n: int, func: Function[bool]) -> bool:
    __CheckRepeat(n)

    match n:
        case 1: return func()
        case 2: return func() or func()

        case _: return __RepeatOrElse(n, func)
def GetRepeatOrElse(n: int, func: Function[bool]) -> Function[bool]:
    __CheckRepeat(n)

    match n:
        case 1: return func
        case 2: return lambda: func() or func()

        case _: return lambda: __RepeatOrElse(n, func)

def __RepeatOr(n: int, func: Function[bool]) -> bool:
    i: int = 1
    result: bool = False

    action: Action|None = None

    def loop() -> None:
        nonlocal action
        nonlocal result

        if func():
            def doAction() -> None: func()
            
            result = True
            action = doAction
    
    action = loop

    while i < n:
        i += 1

        action()
    
    action()

    return result
def RepeatOr(n: int, func: Function[bool]) -> bool:
    __CheckRepeat(n)

    match n:
        case 1: return func()
        case 2: return func() | func()

        case _: return __RepeatOr(n, func)
def GetRepeatOr(n: int, func: Function[bool]) -> Function[bool]:
    __CheckRepeat(n)

    match n:
        case 1: return func
        case 2: return lambda: func() | func()

        case _: return lambda: __RepeatOr(n, func)



def __GetPredicate[T](p1: Predicate[T], p2: Predicate[T], converter: Callable[[T, Predicate[T], Predicate[T]], bool]) -> Predicate[T]:
    return lambda obj: converter(obj, p1, p2)

def PredicateAndAlso[T](obj: T, p1: Predicate[T], p2: Predicate[T]) -> bool:
    return p1(obj) and p2(obj)
def GetAndAlsoPredicate[T](p1: Predicate[T], p2: Predicate[T]) -> Predicate[T]:
    return __GetPredicate(p1, p2, PredicateAndAlso)

def PredicateAnd[T](obj: T, p1: Predicate[T], p2: Predicate[T]) -> bool:
    return p1(obj) & p2(obj)
def GetAndPredicate[T](p1: Predicate[T], p2: Predicate[T]) -> Predicate[T]:
    return __GetPredicate(p1, p2, PredicateAnd)

def PredicateOrElse[T](obj: T, p1: Predicate[T], p2: Predicate[T]) -> bool:
    return p1(obj) or p2(obj)
def GetOrElsePredicate[T](p1: Predicate[T], p2: Predicate[T]) -> Predicate[T]:
    return __GetPredicate(p1, p2, PredicateOrElse)

def PredicateOr[T](obj: T, p1: Predicate[T], p2: Predicate[T]) -> bool:
    return p1(obj) | p2(obj)
def GetOrPredicate[T](p1: Predicate[T], p2: Predicate[T]) -> Predicate[T]:
    return __GetPredicate(p1, p2, PredicateOr)

def PredicateNotAndAlso[T](obj: T, p1: Predicate[T], p2: Predicate[T]) -> bool:
    return (not p1(obj)) and p2(obj)
def GetNotAndAlsoPredicate[T](p1: Predicate[T], p2: Predicate[T]) -> Predicate[T]:
    return __GetPredicate(p1, p2, PredicateNotAndAlso)

def PredicateNotAnd[T](obj: T, p1: Predicate[T], p2: Predicate[T]) -> bool:
    return (not p1(obj)) & p2(obj)
def GetNotAndPredicate[T](p1: Predicate[T], p2: Predicate[T]) -> Predicate[T]:
    return __GetPredicate(p1, p2, PredicateNotAnd)

def PredicateNot[T](obj: T, predicate: Predicate[T]) -> bool:
    return not predicate(obj)
def GetNotPredicate[T](predicate: Predicate[T]) -> Predicate[T]:
    return lambda obj: not predicate(obj)

def PredicateTruthy[T](obj: T, predicate: NullablePredicate[T]) -> bool:
    return predicate(obj) is True
def GetTruthyPredicate[T](predicate: NullablePredicate[T]) -> Predicate[T]:
    return lambda obj: PredicateTruthy(obj, predicate)

def PermissivePredicate[T](obj: T, predicate: NullablePredicate[T]) -> bool:
    return predicate(obj) is not False
def GetPermissivePredicate[T](predicate: NullablePredicate[T]) -> Predicate[T]:
    return lambda obj: PermissivePredicate(obj, predicate)

def PredicateFalsy[T](obj: T, predicate: NullablePredicate[T]) -> bool:
    return predicate(obj) is not True
def GetFalsyPredicate[T](predicate: NullablePredicate[T]) -> Predicate[T]:
    return lambda obj: PredicateFalsy(obj, predicate)

def __GetFunction(f1: Function[bool], f2: Function[bool], converter: EqualityComparison[Function[bool]]) -> Function[bool]:
    return lambda: converter(f1, f2)

def FuncAndAlso(f1: Function[bool], f2: Function[bool]) -> bool:
    return f1() and f2()
def GetAndAlsoFunc(f1: Function[bool], f2: Function[bool]) -> Function[bool]:
    return __GetFunction(f1, f2, FuncAndAlso)

def FuncAnd(f1: Function[bool], f2: Function[bool]) -> bool:
    return f1() & f2()
def GetAndFunc(f1: Function[bool], f2: Function[bool]) -> Function[bool]:
    return __GetFunction(f1, f2, FuncAnd)

def FuncOrElse(f1: Function[bool], f2: Function[bool]) -> bool:
    return f1() or f2()
def GetOrElseFunc(f1: Function[bool], f2: Function[bool]) -> Function[bool]:
    return __GetFunction(f1, f2, FuncOrElse)

def FuncOr(f1: Function[bool], f2: Function[bool]) -> bool:
    return f1() | f2()
def GetOrFunc(f1: Function[bool], f2: Function[bool]) -> Function[bool]:
    return __GetFunction(f1, f2, FuncOr)

def FuncNotAndAlso(f1: Function[bool], f2: Function[bool]) -> bool:
    return (not f1()) and f2()
def GetNotAndAlsoFunc(f1: Function[bool], f2: Function[bool]) -> Function[bool]:
    return __GetFunction(f1, f2, FuncNotAndAlso)

def FuncNotAnd(f1: Function[bool], f2: Function[bool]) -> bool:
    return (not f1()) & f2()
def GetNotAndFunc(f1: Function[bool], f2: Function[bool]) -> Function[bool]:
    return __GetFunction(f1, f2, FuncNotAnd)

def FuncNot(func: Function[bool]) -> bool:
    return not func()
def GetNotFunc(func: Function[bool]) -> Function[bool]:
    return lambda: not func()



def CompareIdentity[T](x: T, y: T) -> bool:
    """
    Compares two values by identity.

    Args:
        x: The first value to compare.
        y: The second value to compare.

    Returns:
        True if x and y are the same object, False otherwise.
    """
    return x is y
def CompareEquality[T](x: T, y: T) -> bool:
    """
    Compares two values by equality.

    Args:
        x: The first value to compare.
        y: The second value to compare.

    Returns:
        True if x equals y, False otherwise.
    """
    return x == y

def Compare[T](x: T, y: T) -> bool:
    """
    Compares two values by identity, then by equality, as list.index does.

    A value is thus found even where it does not equal itself, as a NaN does not. This is the comparison that the searches of the framework use when they are given no predicate, except the sorted collections, which bisect. It is a comparison of equality, not of order, unlike Comparison.CompareTo.

    Args:
        x: The first value to compare.
        y: The second value to compare.

    Returns:
        True if x and y are the same object or are equal, False otherwise.
    """
    return x is y or x == y

def GetIdentityComparison[T](value: T) -> Predicate[T]:
    return lambda _value: _value is value
def GetEqualityComparison[T](value: T) -> Predicate[T]:
    return lambda _value: _value == value

def GetComparison[T](value: T) -> Predicate[T]:
    return lambda _value: Compare(_value, value)
def GetValueComparison[T](value: T, predicate: EqualityComparison[T]) -> Predicate[T]:
    return lambda _value: predicate(_value, value)

def GetComparisonPredicate[T](value: T, predicate: EqualityComparison[T]|None) -> Predicate[T]:
    return GetComparison(value) if predicate is None else GetValueComparison(value, predicate)

def GetIndexedValueIndexComparison[T](index: int) -> IndexedValueComparison[T]:
    return lambda i, _: i == index

def GetIndexedValueValueComparison[T](value: T) -> IndexedValueComparison[T]:
    return lambda _, _value: value == _value

def GetIndexedValueComparison[T](index: int, value: T) -> IndexedValueComparison[T]:
    return lambda i, _value: i == index and value == _value

def GetSelectedEqualityComparison[TIn, TOut](predicate: EqualityComparison[TOut], converter: Converter[TIn, TOut]) -> EqualityComparison[TIn]:
    return lambda x, y: predicate(converter(x), converter(y))
def TryGetSelectedEqualityComparison[TIn, TOut](predicate: EqualityComparison[TOut]|None, converter: Converter[TIn, TOut]) -> EqualityComparison[TIn]|None:
    return None if predicate is None else GetSelectedEqualityComparison(predicate, converter)