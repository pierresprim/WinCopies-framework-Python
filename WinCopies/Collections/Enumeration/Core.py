from abc import abstractmethod
from collections.abc import Iterable as SystemIterable, Iterator as SystemIterator, Sized, Collection, Sequence, Mapping
from types import TracebackType
from typing import overload, final, Any, NoReturn

from WinCopies import IInterface, IContextManager, Abstract
from WinCopies.Collections.Abstraction import CreateCountable
from WinCopies.Collections.Core import ICountable
from WinCopies.Collections.Enumeration import IterationState, IterationResult, IterationData, EnumerationAbortReason, IIterationStatus, IEnumerable as _IEnumerable, IStepMover, IIterationContext, IterationContext as _IterationContext, IterationStatus, EnumerationContext, GetIterationInactiveError, GetNoDataEnumerationStatus, GetIterationContext
from WinCopies.Collections.Enumeration.Notification import INotifyCallback, IInvalidationNotifier, IInvalidationNotifierProvider, InvalidationNotifier
from WinCopies.Collections.Generation import IRemovable
from WinCopies.Collections.Registry import IObjectRegistrar
from WinCopies.Collections.Registry.Invalidation import IInvalidationRegistrar, IManagedInvalidationRegistrar, ManagedInvalidationRegistrar
from WinCopies.Delegates import NoAction, BoolFalse, Self as SameValue
from WinCopies.Enum import HasFlag
from WinCopies.Enums import ErrorMessages
from WinCopies.Typing import INullable, InvalidOperationError, GetNullable, GetNullValue, GetUnexpectedError
from WinCopies.Typing.Collection import Generator as _Generator
from WinCopies.Typing.Comparison import IEquatableValue, IHashableValue, INotHashableValue, EquatableProtocol, HashableProtocol
from WinCopies.Typing.Delegate import Action, Method, Function, Selector as SelectorDelegate, IFunction, ValueFunctionUpdater
from WinCopies.Typing.Discard import DiscardReason, IInvalidatable
from WinCopies.Typing.Monitoring import IMonitor, Monitor, DoWork, Process, ProcessData

class _IInvalidationNotifierProvider(IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetSourceNotifier(self) -> IInvalidationNotifier|None:
        """
        Gets the notifier of this enumerator's invalidation and revocation.

        Only the invalidations and revocations to come are notified. A subscriber that needs to know whether the enumerator was already invalidated or revoked reads its status.

        Returns:
            The notifier of this enumerator's invalidation and revocation, or None if it has none."""
        ...

class _IEnumeratorInvalidation(_IInvalidationNotifierProvider):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def RegisterInvalidationRegistrar(self) -> None:
        ...
    @abstractmethod
    def UnregisterInvalidationRegistrar(self) -> None:
        ...

    @abstractmethod
    def AddRegistrar(self, invalidationRegistrar: IInvalidationRegistrar, monitor: IMonitor) -> IRemovable:
        ...
    @abstractmethod
    def Register(self, registry: IObjectRegistrar[IInvalidatable]) -> None:
        ...

    @abstractmethod
    def Notify(self, revoke: bool) -> None:
        ...

class IEnumeratorBase(_IInvalidationNotifierProvider, IContextManager):
    def __init__(self) -> None: super().__init__()
    
    @final
    def IsStarted(self) -> bool:
        return self.GetStatus().IsStarted()
    @abstractmethod
    def IsResetSupported(self) -> bool:
        ...

    @abstractmethod
    def GetStatus(self) -> IIterationStatus:
        ...

    def GetSourceNotifier(self) -> IInvalidationNotifier|None: return None
    
    @abstractmethod
    def TryMoveNext(self) -> bool:
        ...
    @final
    def MoveNext(self, raiseOnCompletion: bool = False) -> bool:
        if self.TryMoveNext(): return True

        self.GetStatus().ThrowIfErrored()

        if raiseOnCompletion: raise StopIteration()

        return False
    
    @abstractmethod
    def Stop(self) -> None:
        ...
    @abstractmethod
    def TryReset(self) -> bool|None:
        ...

    @final
    def _OnExiting(self, excType: type[Exception]|None, exc: Exception|None, traceback: TracebackType|None) -> bool|None:
        """
        Stops the enumerator at the exit of a with statement, and does nothing else.

        An enumerator is not a disposable object, since a for loop never exits it. A with statement only lets its consumer stop it as soon as the block ends, so that an enumerator that its source registers leaves its registry at once rather than at a later purge. This method cannot be overridden, so that no enumerator releases a resource there, nor suppresses an exception. A cursor, which holds a resource, releases it through IDisposable, once it is stopped.

        Args:
            excType: The type of the exception raised in the block, or None if the block ended without one.
            exc: The exception raised in the block, or None.
            traceback: The traceback of the exception raised in the block, or None.

        Returns:
            False, so that _OnExited runs and the exception raised in the block, if any, is not suppressed.
        """
        self.Stop()

        return super()._OnExiting(excType, exc, traceback)
class IInvalidatableEnumeratorBase(IEnumeratorBase):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def AddRegistrar(self, invalidationRegistrar: IInvalidationRegistrar) -> IRemovable:
        ...
    @abstractmethod
    def Register(self, registry: IObjectRegistrar[IInvalidatable]) -> None:
        ...

class IEnumerator[T](IEnumeratorBase, IIterationContext[T], IStepMover[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def __GetCurrent(self, succeeded: bool) -> INullable[T]:
        return GetNullable(self.GetCurrent()) if succeeded else GetNullValue()
    
    @abstractmethod
    def GetCurrent(self) -> T:
        ...
    @final
    def TryGetCurrent(self) -> INullable[T]:
        return self.__GetCurrent(self.IsStarted())

    @final
    def TryGetNext(self) -> INullable[T]:
        return self.__GetCurrent(self.TryMoveNext())
    @final
    def GetNext(self) -> T:
        self.MoveNext(True)
        
        return self.GetCurrent()
class IInvalidatableEnumerator[T](IEnumerator[T], IInvalidatableEnumeratorBase):
    def __init__(self) -> None: super().__init__()

class IterationContext[T](SystemIterator[T], IEnumerator[T]):
    """
    Provides an enumerator that is also a Python iterator, so that a for statement iterates over it directly. A function that creates an enumerator for a with statement returns this type, as GetNodeEnumerator of WinCopies.Serialization.JSON does, so that its caller iterates over it without AsIterator.

    Remarks:
        IterationContext of WinCopies.Collections.Enumeration, the iteration context of any iterable, has the same name but another role, and neither type derives from the other. AsIterationContext gives this enumerator as that type.
    """
    def __init__(self) -> None: super().__init__()

class IteratorBase[T](EnumerationContext[T], IterationContext[T]):
    def __init__(self) -> None: super().__init__()

class IEnumerableAbstract(IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def IsResumable(self) -> bool|None:
        ...
class IEnumerableBase[T](_IEnumerable[T], IEnumerableAbstract):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def TryGetEnumerator(self) -> IEnumerator[T]|None:
        ...
    @final
    def GetEnumerator(self) -> IEnumerator[T]:
        return GetEnumerator(self.TryGetEnumerator())
class IEnumerable[T](IEnumerableBase[T]):
    def __init__(self) -> None: super().__init__()

    def GetIterationContext(self) -> _IterationContext[T]:
        """
        Gets the enumerator of this object as its iteration context. A collection backed by a Python container or generator overrides this method to give a context over it, without building an enumerator.

        Returns:
            The enumerator of this object, which the exit of the with statement stops.
        """
        return self.GetEnumerator().AsIterationContext()
    
    @abstractmethod
    def AsIterable(self) -> SystemIterable[T]:
        ...

class IEquatableEnumerable[T: EquatableProtocol](IEnumerable[T], IEquatableValue):
    def __init__(self) -> None: super().__init__()
class IHashableEnumerable[T: HashableProtocol](IEquatableEnumerable[T], IHashableValue):
    def __init__(self) -> None: super().__init__()

class ICountableEnumerable[T](IEnumerable[T], ICountable):
    def __init__(self) -> None: super().__init__()

class IReversableEnumerable[T](IEnumerable[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReversed(self) -> IEnumerable[T]:
        ...
class IReversableCountableEnumerable[T](IReversableEnumerable[T], ICountableEnumerable[T]):
    def __init__(self) -> None: super().__init__()

class _SystemIterable[T](SystemIterable[T], IEnumerable[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def AsIterable(self) -> SystemIterable[T]: return self

class _IterableBase[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _TryGetIterator(self) -> SystemIterator[T]|None:
        ...

class Enumerable[T](_SystemIterable[T], _IterableBase[T]):
    def __init__(self) -> None: super().__init__()
    
    def _TryGetIterator(self) -> SystemIterator[T]|None: return self.GetEnumerator().AsIterator()
    
    @final
    def __iter__(self) -> SystemIterator[T]: return GetIterator(self._TryGetIterator())

class EquatableEnumerable[T: EquatableProtocol](Enumerable[T], IEquatableEnumerable[T], INotHashableValue):
    def __init__(self) -> None: super().__init__()
class HashableEnumerable[T: HashableProtocol](Enumerable[T], IHashableEnumerable[T]):
    def __init__(self) -> None: super().__init__()

@final
class _CountableEnumerableUpdater[T](ValueFunctionUpdater[ICountable]):
    def __init__(self, items: ICountableEnumerable[T], updater: Method[IFunction[ICountable]]) -> None:
        super().__init__(updater)

        self.__items: ICountableEnumerable[T] = items
    
    def _GetValue(self) -> ICountable: return CreateCountable(self.__items)

class CountableEnumerable[T](Enumerable[T], ICountableEnumerable[T]):
    def __init__(self) -> None:
        def update(func: IFunction[ICountable]) -> None: self.__countable = func
        
        super().__init__()
        
        self.__countable: IFunction[ICountable] = _CountableEnumerableUpdater(self, update) # type: ignore[no-redef]
    
    @final
    def AsSized(self) -> Sized: return self.__countable.GetValue().AsSized()

@final
class _EmptyEnumerator[T](IteratorBase[T]):
    def __init__(self) -> None: super().__init__()
    
    def GetCurrent(self) -> T: raise GetIterationInactiveError()
    def TryMoveNext(self) -> bool: return False
    def Stop(self) -> None: pass
    def TryReset(self) -> bool|None: return None
    def IsResetSupported(self) -> bool: return False
    
    def GetStatus(self) -> IIterationStatus: return GetNoDataEnumerationStatus()
@final
class _EmptyEnumerable[T](_SystemIterable[T]):
    def __init__(self) -> None: super().__init__()

    def IsResumable(self) -> bool|None: return None
    
    def TryGetEnumerator(self) -> None: return None

    def GetIterationContext(self) -> _IterationContext[T]: return GetIterationContext(None)
    
    def __iter__(self) -> SystemIterator[T]: return GetEmptyEnumerator().AsIterator() # pyright: ignore[reportUnknownVariableType]

@final
class _EnumeratorInvalidator(Abstract, IInvalidatable):
    def __init__(self, action: Action) -> None:
        super().__init__()

        self.__action: Action = action
        self.__processor: Action = NoAction

    def Initialize(self) -> None: self.__processor = self.__action

    def _Dispose(self, reason: DiscardReason) -> None:
        if reason == DiscardReason.Invalidated: self.__processor()

        self.__processor = NoAction
@final
class _EnumeratorRevocator(Abstract, IInvalidatable):
    def __init__(self, action: Action) -> None:
        super().__init__()

        self.__action: Action = action

    def _Dispose(self, reason: DiscardReason) -> None:
        if reason == DiscardReason.Invalidated: self.__action()

        self.__action = NoAction

def _GetCurrent[T](*_: T) -> T:
    raise GetIterationInactiveError()
def _GetCurrentValue() -> Any:
    raise GetIterationInactiveError()

def _ThrowNotInvalidatable() -> NoReturn:
    raise InvalidOperationError("This enumerator is not invalidatable.")

@final
class _InvalidationCallback(Abstract):
    def __init__(self, revocator: Action, invalidator: Action) -> None:
        super().__init__()

        self.__revocator: Action = revocator
        self.__invalidator: Action = invalidator

    def GetRevocator(self) -> Action:
        return self.__revocator
    def GetInvalidator(self) -> Action:
        return self.__invalidator

@final
class _NullEnumeratorInvalidation(Abstract, _IEnumeratorInvalidation):
    def __init__(self) -> None: super().__init__()

    def RegisterInvalidationRegistrar(self) -> None: pass
    def UnregisterInvalidationRegistrar(self) -> None: pass

    def AddRegistrar(self, invalidationRegistrar: IInvalidationRegistrar, monitor: IMonitor) -> IRemovable: _ThrowNotInvalidatable()
    def Register(self, registry: IObjectRegistrar[IInvalidatable]) -> None: _ThrowNotInvalidatable()

    def GetSourceNotifier(self) -> None: return None

    def Notify(self, revoke: bool) -> None: pass
@final
class _EnumeratorInvalidation(Abstract, _IEnumeratorInvalidation):
    def __init__(self, callback: _InvalidationCallback) -> None:
        super().__init__()

        self.__revocator: IInvalidatable = _EnumeratorRevocator(callback.GetRevocator())
        self.__invalidationRegistrar: IManagedInvalidationRegistrar = ManagedInvalidationRegistrar(_EnumeratorInvalidator(callback.GetInvalidator()))
        self.__notifier: IInvalidationNotifierProvider = InvalidationNotifier()

    def RegisterInvalidationRegistrar(self) -> None: self.__invalidationRegistrar.Register()
    def UnregisterInvalidationRegistrar(self) -> None: self.__invalidationRegistrar.Unregister()

    def AddRegistrar(self, invalidationRegistrar: IInvalidationRegistrar, monitor: IMonitor) -> IRemovable: return ProcessData(invalidationRegistrar, monitor, self.__invalidationRegistrar.Push, ErrorMessages.ReentrancyNotAllowed)
    def Register(self, registry: IObjectRegistrar[IInvalidatable]) -> None: registry.RegisterObject(self.__revocator)

    def GetSourceNotifier(self) -> IInvalidationNotifier: return self.__notifier.AsNotifier()

    def Notify(self, revoke: bool) -> None: self.__notifier.Notify(revoke)

__nullEnumeratorInvalidation: _IEnumeratorInvalidation = _NullEnumeratorInvalidation()

def _GetNullEnumeratorInvalidation() -> _IEnumeratorInvalidation:
    return __nullEnumeratorInvalidation

class _IInvalidatableEnumeratorBase(IEnumeratorBase):
    def __init__(self) -> None: super().__init__()

    def _CanInvalidate(self) -> bool:
        return False

    @abstractmethod
    def _AddRegistrar(self, invalidationRegistrar: IInvalidationRegistrar) -> IRemovable:
        ...
    @abstractmethod
    def _Register(self, registry: IObjectRegistrar[IInvalidatable]) -> None:
        ...

@final
class _NotifyCallback(Abstract, INotifyCallback):
    def __init__(self, callback: _InvalidationCallback) -> None:
        super().__init__()

        self.__callback: _InvalidationCallback = callback

    def Notify(self, revoke: bool) -> None:
        (self.__callback.GetRevocator() if revoke else self.__callback.GetInvalidator())()

class ISubscription(IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetCallback(self) -> INotifyCallback:
        ...
    @abstractmethod
    def GetNode(self) -> IRemovable:
        ...
class Subscription(Abstract, ISubscription):
    def __init__(self, callback: INotifyCallback, node: IRemovable) -> None:
        super().__init__()

        self.__callback: INotifyCallback = callback
        self.__node: IRemovable = node

    @final
    def GetCallback(self) -> INotifyCallback: return self.__callback
    @final
    def GetNode(self) -> IRemovable: return self.__node

class EnumeratorAbstract[T](IteratorBase[T], _IInvalidatableEnumeratorBase):
    def __init__(self) -> None:
        def getInvalidation() -> tuple[_IEnumeratorInvalidation, ISubscription|None]:
            def getInvalidationAction(revoke: bool) -> Action:
                return (lambda: self.__Abort(True)) if revoke else (lambda: self.__Abort(False))
            
            def subscribe(notifier: IInvalidationNotifier) -> ISubscription:
                callback: INotifyCallback = _NotifyCallback(invalidationCallback)
                
                return Subscription(callback, notifier.Add(callback))

            invalidationCallback: _InvalidationCallback = _InvalidationCallback(getInvalidationAction(True), getInvalidationAction(False))
            
            invalidation: _IEnumeratorInvalidation = _EnumeratorInvalidation(invalidationCallback) if self._CanInvalidate() else _GetNullEnumeratorInvalidation()

            notifier: IInvalidationNotifier|None = self._GetNotifier()

            return (invalidation, None) if notifier is None else (invalidation, subscribe(notifier))

        super().__init__()

        self.__getCurrentFunc: Function[T] = _GetCurrentValue
        self.__getCurrent: SelectorDelegate[T] = SameValue

        self.__moveNextFunc: Function[bool] = self.__MoveFirst
        self.__moveNext: SelectorDelegate[bool] = SameValue

        self.__status: IterationStatus = IterationStatus()
        self.__monitor: IMonitor = Monitor()

        invalidation, subscription = getInvalidation()

        self.__invalidation: _IEnumeratorInvalidation = invalidation
        self.__subscription: ISubscription|None = subscription
    
    @final
    def __Process[U](self, func: Function[U]) -> U:
        return Process(self.__monitor, func, ErrorMessages.ReentrancyNotAllowed)
    @final
    def __DoWork(self, action: Action) -> None:
        DoWork(self.__monitor, action, ErrorMessages.ReentrancyNotAllowed)

    @final
    def __TryAction(self, action: Action, notify: bool = True) -> None:
        try: action()

        except Exception:
            self.__status.Fault(notify)

            raise

    @final
    def __TryFunction[U](self, func: Function[U]) -> U:
        try: return func()

        except Exception:
            self.__status.Fault()

            raise
    
    @final
    def __SetCompletedMoveNext(self, completed: bool) -> None:
        def onCompleted() -> None:
            self._OnCompleted()
            self.__OnTerminated(completed)
        
        self.__SetMoveNext()

        if completed:
            try: self.__Clear(True)
            finally: self.__status.Complete()
        
        else: self.__status.Fail()

        self.__TryAction(onCompleted)

    @final
    def __UpdateMoveNext(self, func: Function[bool]) -> None:
        self.__getCurrent = _GetCurrent
        self.__getCurrentFunc = _GetCurrentValue

        self.__moveNextFunc = func
    
    @final
    def __SetMoveNext(self) -> None:
        self.__UpdateMoveNext(BoolFalse)
    @final
    def __ResetMoveNext(self) -> None:
        self.__UpdateMoveNext(self.__MoveFirst)

    @final
    def __GetCurrentValue(self, result: T) -> T: # Indirection needed to resolve calls in the right order.
        return self.__getCurrent(result)

    @final
    def __MoveNext(self, result: bool) -> bool: # Indirection needed to resolve calls in the right order.
        return self.__moveNext(result)
    @final
    def __MoveFirst(self) -> bool:
        def onCompleted(completed: bool) -> bool:
            self.__SetCompletedMoveNext(completed)

            return False

        def tryAction(func: Function[bool]) -> bool:
            try: return func()
            except StopIteration: return False

        def tryMove(func: Function[bool]) -> bool:
            try: return func()

            except Exception:
                self.__Terminate(EnumerationAbortReason.Errored)

                raise
        
        def setMoveNextFunc(func: Function[bool]) -> None:
            self.__moveNextFunc = lambda: tryMove(func)

        def _moveFirst() -> bool:
            def moveNext() -> bool:
                if tryAction(self._MoveNextOverride): return True
                
                self.__SetCompletedMoveNext(True)

                return False

            if tryAction(self._MoveNextOverride):
                setMoveNextFunc(moveNext)
                
                self.__status.NotifyItemProcessed()
                
                return True

            return onCompleted(True)

        def moveFirst() -> bool:
            if tryAction(self._OnStarting):
                self.__status.Start()
                self.__invalidation.RegisterInvalidationRegistrar()

                self.__getCurrentFunc = lambda: self.__TryFunction(self._GetCurrent)
                self.__getCurrent = SameValue
                
                return _moveFirst()

            return onCompleted(False)

        return tryMove(moveFirst)
    
    @final
    def __Terminate(self, reason: EnumerationAbortReason) -> None:
        def getDelegates() -> tuple[Action, Action|None]:
            match reason:
                case EnumerationAbortReason.Stopped: return self.__status.Stop, self._OnStopped
                case EnumerationAbortReason.Invalidated: return self.__status.Invalidate, None
                case EnumerationAbortReason.Revoked: return self.__status.Revoke, None
                case EnumerationAbortReason.Errored: return self.__status.Abort, self._OnErrored

                case _: raise GetUnexpectedError()
        
        def cancel() -> None:
            action: Action|None = delegates[1]

            if action is not None: action()

            self._OnAborted()
            self.__OnTerminated(False)

        status: IterationStatus = self.__status

        if status.GetState() >= IterationState.Ended:
            if reason == EnumerationAbortReason.Revoked: status.Revoke()

            return

        try: self.__Clear(self.IsStarted())
        finally:
            delegates: tuple[Action, Action|None] = getDelegates()

            delegates[0]()

            self.__SetMoveNext()

        self.__TryAction(cancel)
    @final
    def __Abort(self, revoke: bool) -> None:
        def invalidate(_: bool) -> bool:
            self.__moveNext = SameValue

            self.__Abort(revoke)

            return False

        if self.__monitor.IsBusy(): self.__moveNext = invalidate
        else:
            self.__DoWork(lambda: self.__Terminate(EnumerationAbortReason.Revoked if revoke else EnumerationAbortReason.Invalidated))
            
            self.__invalidation.Notify(revoke)
    
    @final
    def __Stop(self) -> None:
        self.__Terminate(EnumerationAbortReason.Stopped)
    
    @final
    def __OnTerminated(self, completed: bool) -> None:
        self._OnTerminated(completed)
        self._OnEnded()

    @final
    def _GetSubscription(self) -> ISubscription|None:
        return self.__subscription

    @abstractmethod
    def _GetNotifier(self) -> IInvalidationNotifier|None:
        ...
    @final
    def GetSourceNotifier(self) -> IInvalidationNotifier|None:
        notifier: IInvalidationNotifier|None = self._GetNotifier()

        return self.__invalidation.GetSourceNotifier() if notifier is None else notifier

    @abstractmethod
    def _GetCurrent(self) -> T:
        ...
    
    @abstractmethod
    def _MoveNextOverride(self) -> bool:
        ...
    @abstractmethod
    def _ResetOverride(self) -> bool:
        ...

    def _Clear(self) -> None:
        pass
    @final
    def __Clear(self, clear: bool) -> None:
        def _clear() -> None:
            self.__invalidation.UnregisterInvalidationRegistrar()
            
            self._Clear()

        if clear: self.__TryAction(_clear, False)

    def _OnStarting(self) -> bool:
        return True
    def _OnCompleted(self) -> None:
        pass
    def _OnAborted(self) -> None:
        pass
    def _OnErrored(self) -> None:
        pass
    def _OnStopped(self) -> None:
        pass
    def _OnTerminated(self, completed: bool) -> None:
        pass
    def _OnEnded(self) -> None:
        pass

    @final
    def _AddRegistrar(self, invalidationRegistrar: IInvalidationRegistrar) -> IRemovable: return self.__invalidation.AddRegistrar(invalidationRegistrar, self.__monitor)
    @final
    def _Register(self, registry: IObjectRegistrar[IInvalidatable]) -> None: self.__DoWork(lambda: self.__invalidation.Register(registry))
    
    @final
    def GetStatus(self) -> IIterationStatus: return self.__status.AsReadOnly()

    @final
    def GetCurrent(self) -> T:
        return self.__GetCurrentValue(self.__getCurrentFunc())

    @final
    def TryMoveNext(self) -> bool:
        def moveNext() -> bool:
            try: return self.__Process(self.__moveNextFunc)

            except Exception:
                self.__moveNext(False)

                raise
        
        return self.__MoveNext(moveNext())
    
    @final
    def Stop(self) -> None: self.__DoWork(self.__Stop)
    
    @final
    def TryReset(self) -> bool|None:
        def tryReset() -> bool|None:
            if self.IsResetSupported():
                status: IterationStatus = self.__status

                if status.GetState() == IterationState.Idle: return True
                if HasFlag(status.GetData(), IterationData.Revoked): return False

                self.__Stop()
                
                if self.__TryFunction(self._ResetOverride):
                    self.__ResetMoveNext()

                    status.Reset()
                    
                    return True
                
                return False
            
            self.__Stop()
            
            return None

        return self.__Process(tryReset)
class EnumeratorBase[T](EnumeratorAbstract[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _GetNotifier(self) -> IInvalidationNotifier|None: return None

class _EnumeratorBase[T](EnumeratorBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def _SetCurrentOverride(self, current: T) -> None:
        ...
    @abstractmethod
    def _UnsetCurrentOverride(self) -> None:
        ...

    @final
    def _SetCurrent(self, current: T) -> None:
        if not self.IsStarted(): raise GetIterationInactiveError()
        
        self._SetCurrentOverride(current)
    @final
    def _UnsetCurrent(self) -> None:
        if self.IsStarted(): self._UnsetCurrentOverride()

    def _Clear(self) -> None:
        self._UnsetCurrent()

        super()._Clear()

class Enumerator[T](_EnumeratorBase[T]):
    def __init__(self) -> None:
        super().__init__()

        self.__current: INullable[T] = GetNullValue()
    
    def _OnCurrentUpdating(self, old: INullable[T], new: T) -> None:
        pass
    def _OnCurrentReset(self, old: T) -> None:
        pass
    
    def _OnCurrentInvalidated(self, old: T) -> None:
        pass
    
    @final
    def _TryGetCurrent(self) -> INullable[T]: return self.__current
    @final
    def _GetCurrent(self) -> T: return self._TryGetCurrent().GetValue()
    
    @final
    def _SetCurrentOverride(self, current: T) -> None:
        old: INullable[T] = self._TryGetCurrent()

        self._OnCurrentUpdating(old, current)

        if old.HasValue(): self._OnCurrentInvalidated(old.GetValue())
        
        self.__current = GetNullable(current)
    @final
    def _UnsetCurrentOverride(self) -> None:
        def onCurrentReset(old: T) -> None:
            self._OnCurrentReset(old)
            self._OnCurrentInvalidated(old)
        
        old: INullable[T] = self._TryGetCurrent()
        
        if old.HasValue():
            onCurrentReset(old.GetValue())

            self.__current = GetNullValue()
class NullableEnumerator[T](_EnumeratorBase[T]):
    def __init__(self) -> None:
        super().__init__()

        self.__current: T|None = None
    
    def _OnCurrentUpdating(self, old: T|None, new: T) -> None:
        ...
    def _OnCurrentReset(self, old: T) -> None:
        ...
    
    def _OnCurrentInvalidated(self, old: T) -> None:
        ...
    
    @final
    def _TryGetCurrent(self) -> T|None: return self.__current
    @final
    def _GetCurrent(self) -> T:
        current: T|None = self.__current

        if current is None: raise ValueError()
        return current
    
    @final
    def _SetCurrentOverride(self, current: T) -> None:
        old: T|None = self._TryGetCurrent()

        self._OnCurrentUpdating(old, current)

        if old is not None: self._OnCurrentInvalidated(old)
        
        self.__current = current
    @final
    def _UnsetCurrentOverride(self) -> None:
        old: T|None = self._TryGetCurrent()

        if old is None: return

        self._OnCurrentReset(old)
        self._OnCurrentInvalidated(old)

        self.__current = None

class IDefaultInvalidatableEnumeratorBase(_IInvalidatableEnumeratorBase, IInvalidatableEnumeratorBase):
    def __init__(self) -> None: super().__init__()

    @final
    def _CanInvalidate(self) -> bool: return True

    @final
    def AddRegistrar(self, invalidationRegistrar: IInvalidationRegistrar) -> IRemovable: return self._AddRegistrar(invalidationRegistrar)
    @final
    def Register(self, registry: IObjectRegistrar[IInvalidatable]) -> None: self._Register(registry)
class IDefaultInvalidatableEnumerator[T](IInvalidatableEnumerator[T], IDefaultInvalidatableEnumeratorBase):
    def __init__(self) -> None: super().__init__()

class Iterator[T](Enumerator[T]):
    def __init__(self, iterator: SystemIterator[T]) -> None:
        super().__init__()

        self.__iterator: SystemIterator[T] = iterator
    
    @final
    def _GetIterator(self) -> SystemIterator[T]:
        return self.__iterator
    
    @final
    def IsResetSupported(self) -> bool: return False
    
    def _MoveNextOverride(self) -> bool:
        try:
            self._SetCurrent(self.__iterator.__next__())
            
            return True
        
        except StopIteration: return False
    
    def _ResetOverride(self) -> bool: return False

class _Iterable[T](_IterableBase[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetIterable(self) -> SystemIterable[T]:
        ...
    
    @final
    def _TryGetIterator(self) -> SystemIterator[T]: return iter(self._GetIterable())

    @final
    def GetIterationContext(self) -> _IterationContext[T]: return GetIterationContext(self._GetIterable())

class IterableAbstract[TItem, TIterable](Enumerable[TItem], _IterableBase[TItem]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _AsEnumerableItems(self, items: TIterable) -> SystemIterable[TItem]:
        ...
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[TItem]|None:
        """
        Tries to get an enumerator over the items of this iterable.

        Returns:
            An enumerator over the items, or None if there is nothing to enumerate, including when the iterable is an enumerator empty by design.
        """
        enumerator: IEnumerator[TItem]|None = AsEnumerator(self._TryGetIterator())

        return None if enumerator is None or enumerator.GetStatus().GetResult() == IterationResult.NoData else enumerator
class IterableBase[T](IterableAbstract[T, SystemIterable[T]]):
    def __init__(self) -> None: super().__init__()

    @final
    def _AsEnumerableItems(self, items: SystemIterable[T]) -> SystemIterable[T]: return items

class Iterable[T](Abstract, _Iterable[T], IterableBase[T]):
    def __init__(self, iterable: SystemIterable[T]) -> None:
        super().__init__()

        self.__iterable: SystemIterable[T] = iterable
    
    @final
    def _GetIterable(self) -> SystemIterable[T]: return self.__iterable

    @final
    def IsResumable(self) -> bool|None: return IsResumable(self.__iterable)
class CountableIterable[T](Abstract, _Iterable[T], CountableEnumerable[T], IterableAbstract[T, Collection[T]]):
    def __init__(self, items: Collection[T]) -> None:
        super().__init__()

        self.__items: Collection[T] = items
    
    @final
    def _GetIterable(self) -> Collection[T]: return self.__items

    def GetCount(self) -> int: return len(self.__items)

    @final
    def IsResumable(self) -> bool|None: return True

    @final
    def _AsEnumerableItems(self, items: Collection[T]) -> Collection[T]: return items

class GeneratorBase[T](Abstract, IterableBase[T]):
    """Provides the items of a generator that _TryGetIterator creates for each iteration, or no items when it returns None. Its iteration context is a context over this generator, so that a with statement builds no enumerator for it."""

    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def _TryGetIterator(self) -> _Generator[T]|None: ...

    @final
    def GetIterationContext(self) -> _IterationContext[T]: return GetIterationContext(self._TryGetIterator(), True)
class Generator[T](GeneratorBase[T]):
    """Provides the items of a generator that _TryGetIterator creates for each iteration, as GeneratorBase does, except that _TryGetIterator never returns None."""

    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def _TryGetIterator(self) -> _Generator[T]: ...

class IteratorProviderBase[T](Enumerable[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def IsResumable(self) -> bool|None: return None
class IteratorProvider[T](IteratorProviderBase[T]):
    def __init__(self, iteratorProvider: Function[SystemIterator[T]|None]) -> None:
        super().__init__()
        
        self.__iteratorProvider: Function[SystemIterator[T]|None] = iteratorProvider
    
    @final
    def _TryGetIterator(self) -> SystemIterator[T]|None: return self.__iteratorProvider()
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return AsEnumerator(self._TryGetIterator())

    @final
    def GetIterationContext(self) -> _IterationContext[T]: return GetIterationContext(self._TryGetIterator(), True)
class EnumeratorProvider[T](IteratorProviderBase[T]):
    def __init__(self, enumeratorProvider: Function[IEnumerator[T]|None]) -> None:
        super().__init__()
        
        self.__enumeratorProvider: Function[IEnumerator[T]|None] = enumeratorProvider
    
    @final
    def _TryGetIterator(self) -> SystemIterator[T]|None: return super()._TryGetIterator()
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return self.__enumeratorProvider()

__emptyEnumerable: IEnumerable[Any] = _EmptyEnumerable()
__emptyEnumerator: IEnumerator[Any] = _EmptyEnumerator()

def IsResumable[TKey, TValue](iterable: Sequence[TKey]|Mapping[TKey, TValue]|IEnumerable[TKey]|SystemIterable[TKey]|None) -> bool|None:
    match iterable:
        case Sequence()|Mapping(): return True
        case IEnumerable(): return iterable.IsResumable()
        
        case _: return None

def GetEmptyEnumerable[T]() -> IEnumerable[T]: # pyright: ignore[reportInvalidTypeVarUse]
    return __emptyEnumerable
def GetEmptyIterable[T]() -> SystemIterable[T]: # pyright: ignore[reportInvalidTypeVarUse]
    return GetEmptyEnumerable().AsIterable() # pyright: ignore[reportUnknownVariableType]

def GetEmptyEnumerator[T]() -> IEnumerator[T]: # pyright: ignore[reportInvalidTypeVarUse]
    return __emptyEnumerator

def GetEnumerable[T](enumerable: IEnumerable[T]|None) -> IEnumerable[T]:
    return GetEmptyEnumerable() if enumerable is None else enumerable
def GetIterable[T](iterable: SystemIterable[T]|None) -> SystemIterable[T]:
    return GetEmptyEnumerable().AsIterable() if iterable is None else iterable # pyright: ignore[reportUnknownVariableType]

def GetEnumerator[T](enumerator: IEnumerator[T]|None) -> IEnumerator[T]:
    return GetEmptyEnumerator() if enumerator is None else enumerator
def TryGetEnumerator[T](enumerable: IEnumerable[T]|None) -> IEnumerator[T]|None:
    return None if enumerable is None else enumerable.TryGetEnumerator()

def GetIterator[T](iterator: SystemIterator[T]|None) -> SystemIterator[T]:
    return GetEmptyEnumerator().AsIterator() if iterator is None else iterator # pyright: ignore[reportUnknownVariableType]

@overload
def AsEnumerable[T](iterable: IEnumerable[T]|SystemIterable[T]) -> IEnumerable[T]: ...
@overload
def AsEnumerable(iterable: None) -> None: ...
@overload
def AsEnumerable[T](iterable: IEnumerable[T]|SystemIterable[T]|None) -> IEnumerable[T]|None: ...

def AsEnumerable[T](iterable: IEnumerable[T]|SystemIterable[T]|None) -> IEnumerable[T]|None:
    match iterable:
        case None: return None
        case IEnumerable(): return iterable
        case _: return Iterable(iterable)

@overload
def AsIterable[T](enumerable: IEnumerable[T]|SystemIterable[T]) -> SystemIterable[T]: ...
@overload
def AsIterable(enumerable: None) -> None: ...
@overload
def AsIterable[T](enumerable: IEnumerable[T]|SystemIterable[T]|None) -> SystemIterable[T]|None: ...

def AsIterable[T](enumerable: IEnumerable[T]|SystemIterable[T]|None) -> SystemIterable[T]|None:
    match enumerable:
        case None: return None
        case SystemIterable(): return enumerable
        case _: return enumerable.AsIterable()

@overload
def AsEnumerator[T](iterator: IEnumerator[T]|SystemIterator[T]) -> IEnumerator[T]: ...
@overload
def AsEnumerator(iterator: None) -> None: ...
@overload
def AsEnumerator[T](iterator: IEnumerator[T]|SystemIterator[T]|None) -> IEnumerator[T]|None: ...

def AsEnumerator[T](iterator: IEnumerator[T]|SystemIterator[T]|None) -> IEnumerator[T]|None:
    match iterator:
        case None: return None
        case IEnumerator(): return iterator
        case _: return Iterator(iterator)

@overload
def AsIterator[T](enumerator: IEnumerator[T]|SystemIterator[T]) -> SystemIterator[T]: ...
@overload
def AsIterator(enumerator: None) -> None: ...
@overload
def AsIterator[T](enumerator: IEnumerator[T]|SystemIterator[T]|None) -> SystemIterator[T]|None: ...

def AsIterator[T](enumerator: IEnumerator[T]|SystemIterator[T]|None) -> SystemIterator[T]|None:
    match enumerator:
        case None: return None
        case SystemIterator(): return enumerator
        case _: return enumerator.AsIterator()

@overload
def CreateIteratorProvider[T](iteratorProvider: Function[SystemIterator[T]|None]) -> Enumerable[T]: ...
@overload
def CreateIteratorProvider(iteratorProvider: None) -> None: ...
@overload
def CreateIteratorProvider[T](iteratorProvider: Function[SystemIterator[T]|None]|None) -> Enumerable[T]|None: ...

def CreateIteratorProvider[T](iteratorProvider: Function[SystemIterator[T]|None]|None) -> Enumerable[T]|None:
    return None if iteratorProvider is None else IteratorProvider(iteratorProvider)

@overload
def CreateEnumeratorProvider[T](enumeratorProvider: Function[IEnumerator[T]|None]) -> Enumerable[T]: ...
@overload
def CreateEnumeratorProvider(enumeratorProvider: None) -> None: ...
@overload
def CreateEnumeratorProvider[T](enumeratorProvider: Function[IEnumerator[T]|None]|None) -> Enumerable[T]|None: ...

def CreateEnumeratorProvider[T](enumeratorProvider: Function[IEnumerator[T]|None]|None) -> Enumerable[T]|None:
    return None if enumeratorProvider is None else EnumeratorProvider(enumeratorProvider)

def CreateCountableIterable[T](items: Collection[T]) -> ICountableEnumerable[T]:
    return CountableIterable(items)