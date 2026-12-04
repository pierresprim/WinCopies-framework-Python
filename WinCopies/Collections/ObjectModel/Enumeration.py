from abc import abstractmethod
from typing import final

from WinCopies import IInterface, Abstract, IsTrue
from WinCopies.Collections.Enumeration.Recursive import IRecursiveEnumerationHandlerBase, IRecursiveEnumerationHandler, IRecursiveStackedEnumerationHandler, RecursiveStackedEnumerationHandlerUpdater
from WinCopies.Collections.Generation import IRemovable

from WinCopies.Typing import InvalidOperationError
from WinCopies.Typing.Delegate import IFunction
from WinCopies.Typing.Delegate.Event import ICancellableEvent, INotifyableEvent, IEventManager, CancellableEventArgs, NotifyableEventArgs, EventHandler, EventManager, CancellableEventManager
from WinCopies.Typing.Monitoring import IMonitor, Monitor
from WinCopies.Typing.Pairing import DualValueNullableBool

class ILevelChangedEventArgs[T](IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetItem(self) -> T:
        ...

class LevelChangedEventArgs[T](Abstract, ILevelChangedEventArgs[T]):
    def __init__(self, item: T) -> None:
        super().__init__()

        self.__item: T = item
    
    @final
    def GetItem(self) -> T: return self.__item

class CancellableLevelChangedEventArgs[T](CancellableEventArgs, ILevelChangedEventArgs[T]):
    def __init__(self, item: T) -> None:
        super().__init__()

        self.__item: T = item
    
    @final
    def GetItem(self) -> T: return self.__item
class NotifyableLevelChangedEventArgs[T](NotifyableEventArgs, ILevelChangedEventArgs[T]):
    def __init__(self, item: T) -> None:
        super().__init__()

        self.__item: T = item
    
    @final
    def GetItem(self) -> T: return self.__item

class EnteringLevelEventArgs[T](LevelChangedEventArgs[T]):
    def __init__(self, item: T) -> None: super().__init__(item)
class NotifyableEnteringLevelEventArgs[T](NotifyableLevelChangedEventArgs[T]):
    def __init__(self, item: T) -> None: super().__init__(item)

class _IEventManagerAbstract[TSender, TArgs](IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def Invoke(self, sender: TSender, args: TArgs) -> bool|None:
        ...
class _EventManagerAbstract[TSender, TArgs](Abstract, _IEventManagerAbstract[TSender, TArgs]):
    def __init__(self) -> None:
        super().__init__()
        
        self.__eventManager: IEventManager[TSender, TArgs] = self._GetEventManager()
    
    @abstractmethod
    def _GetEventManager(self) -> IEventManager[TSender, TArgs]:
        ...
    
    @final
    def Add(self, handler: EventHandler[TSender, TArgs]) -> IRemovable: return self.__eventManager.Add(handler)
    
    @final
    def Invoke(self, sender: TSender, args: TArgs) -> bool|None: return self.__eventManager.Invoke(sender, args)

class _EventManagerBase[TSender, TArgs](_EventManagerAbstract[TSender, TArgs]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _GetEventManager(self) -> IEventManager[TSender, TArgs]: return EventManager[TSender, TArgs]()

class _CancellalbeEventManagerBase[TSender, TArgs: ICancellableEvent](_EventManagerAbstract[TSender, TArgs]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _GetEventManager(self) -> IEventManager[TSender, TArgs]: return CancellableEventManager[TSender, TArgs]()
class _NotifyableEventManagerBase[TSender, TArgs: INotifyableEvent](_CancellalbeEventManagerBase[TSender, TArgs]):
    def __init__(self) -> None: super().__init__()

class _StartingEventManager[T](_EventManagerBase[T, CancellableEventArgs]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def InvokeWithDefaultArgs(self, sender: T) -> bool|None:
        return self.Invoke(sender, CancellableEventArgs())
class _EventManager[T](_EventManagerBase[T, None]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def InvokeEvents(self, sender: T) -> bool|None:
        return self.Invoke(sender, None)

class _ILevelEventManagerAbstract[TSender, TCookie, TArgs](_IEventManagerAbstract[TSender, TArgs]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def _GetEventArgs(self, item: TCookie) -> TArgs:
        ...

    @final
    def InvokeFromCookie(self, sender: TSender, item: TCookie) -> DualValueNullableBool[TArgs]:
        args: TArgs = self._GetEventArgs(item)

        return DualValueNullableBool[TArgs](args, self.Invoke(sender, args))

class _LevelEventManagerBase[TSender, TCookie, TArgs](_EventManagerBase[TSender, TArgs], _ILevelEventManagerAbstract[TSender, TCookie, TArgs]):
    def __init__(self) -> None: super().__init__()

class _CancellableLevelEventManagerBase[TSender, TCookie, TArgs: ICancellableEvent](_CancellalbeEventManagerBase[TSender, TArgs], _ILevelEventManagerAbstract[TSender, TCookie, TArgs]):
    def __init__(self) -> None: super().__init__()
class _NotifyableLevelEventManagerBase[TSender, TCookie, TArgs: INotifyableEvent](_NotifyableEventManagerBase[TSender, TArgs], _ILevelEventManagerAbstract[TSender, TCookie, TArgs]):
    def __init__(self) -> None: super().__init__()

@final
class _LevelEventManager[TSender, TCookie](_LevelEventManagerBase[TSender, TCookie, LevelChangedEventArgs[TCookie]]):
    def __init__(self) -> None: super().__init__()
    
    def _GetEventArgs(self, item: TCookie) -> LevelChangedEventArgs[TCookie]: return LevelChangedEventArgs[TCookie](item)
@final
class _EnteringLevelEventManager[TSender, TItem](_LevelEventManagerBase[TSender, TItem, EnteringLevelEventArgs[TItem]]):
    def __init__(self) -> None: super().__init__()
    
    def _GetEventArgs(self, item: TItem) -> EnteringLevelEventArgs[TItem]: return EnteringLevelEventArgs[TItem](item)

@final
class _CancellableLevelEventManager[TSender, TCookie](_CancellableLevelEventManagerBase[TSender, TCookie, CancellableLevelChangedEventArgs[TCookie]]):
    def __init__(self) -> None: super().__init__()
    
    def _GetEventArgs(self, item: TCookie) -> CancellableLevelChangedEventArgs[TCookie]: return CancellableLevelChangedEventArgs[TCookie](item)

@final
class _NotifyableLevelEventManager[TSender, TCookie](_NotifyableLevelEventManagerBase[TSender, TCookie, NotifyableLevelChangedEventArgs[TCookie]]):
    def __init__(self) -> None: super().__init__()
    
    def _GetEventArgs(self, item: TCookie) -> NotifyableLevelChangedEventArgs[TCookie]: return NotifyableLevelChangedEventArgs[TCookie](item)
@final
class _NotifyableEnteringLevelEventManager[TSender, TItem](_NotifyableLevelEventManagerBase[TSender, TItem, NotifyableEnteringLevelEventArgs[TItem]]):
    def __init__(self) -> None: super().__init__()
    
    def _GetEventArgs(self, item: TItem) -> NotifyableEnteringLevelEventArgs[TItem]: return NotifyableEnteringLevelEventArgs[TItem](item)

class IDelegateRecursiveEnumerationHandlerBase[TSender, TItem, TCookie](IRecursiveEnumerationHandlerBase[TItem, TCookie]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def OnStarting(self, handler: EventHandler[TSender, CancellableEventArgs]) -> IRemovable:
        ...
    @abstractmethod
    def OnStopped(self, handler: EventHandler[TSender, None]) -> IRemovable:
        ...
    
    @abstractmethod
    def OnEnteringLevel(self, handler: EventHandler[TSender, EnteringLevelEventArgs[TItem]]) -> IRemovable:
        ...
    @abstractmethod
    def OnExitingLevel(self, handler: EventHandler[TSender, LevelChangedEventArgs[TCookie]]) -> IRemovable:
        ...
    
    @abstractmethod
    def OnEnteringMainLevel(self, handler: EventHandler[TSender, NotifyableEnteringLevelEventArgs[TItem]]) -> IRemovable:
        ...
    @abstractmethod
    def OnExitingMainLevel(self, handler: EventHandler[TSender, CancellableLevelChangedEventArgs[TCookie]]) -> IRemovable:
        ...
    
    @abstractmethod
    def OnEnteringSublevel(self, handler: EventHandler[TSender, NotifyableEnteringLevelEventArgs[TItem]]) -> IRemovable:
        ...
    @abstractmethod
    def OnExitingSublevel(self, handler: EventHandler[TSender, NotifyableLevelChangedEventArgs[TCookie]]) -> IRemovable:
        ...
class IDelegateRecursiveEnumerationHandler[TSender, TItem](IDelegateRecursiveEnumerationHandlerBase[TSender, TItem, None], IRecursiveEnumerationHandler[TItem]):
    def __init__(self) -> None: super().__init__()
class IDelegateRecursiveStackedEnumerationHandler[TSender, TItem](IDelegateRecursiveEnumerationHandlerBase[TSender, TItem, TItem], IRecursiveStackedEnumerationHandler[TItem]):
    def __init__(self) -> None: super().__init__()

class RecursiveEnumerationHandlerBase[TSender, TItem, TCookie](Abstract, IDelegateRecursiveEnumerationHandlerBase[TSender, TItem, TCookie]):
    def __init__(self, sender: TSender) -> None:
        def getEntranceLevelEventManager() -> _NotifyableEnteringLevelEventManager[TSender, TItem]: return _NotifyableEnteringLevelEventManager[TSender, TItem]()
        
        super().__init__()

        self.__starting: _StartingEventManager[TSender] = _StartingEventManager[TSender]()
        self.__stopped: _EventManager[TSender] = _EventManager[TSender]()

        self.__enteringLevel: _EnteringLevelEventManager[TSender, TItem] = _EnteringLevelEventManager[TSender, TItem]()
        self.__exitingLevel: _LevelEventManager[TSender, TCookie] = _LevelEventManager[TSender, TCookie]()

        self.__enteringMainLevel: _NotifyableEnteringLevelEventManager[TSender, TItem] = getEntranceLevelEventManager()
        self.__exitingMainLevel: _CancellableLevelEventManager[TSender, TCookie] = _CancellableLevelEventManager[TSender, TCookie]()

        self.__enteringSublevel: _NotifyableEnteringLevelEventManager[TSender, TItem] = getEntranceLevelEventManager()
        self.__exitingSublevel: _NotifyableLevelEventManager[TSender, TCookie] = _NotifyableLevelEventManager[TSender, TCookie]()
        
        self.__monitor: IMonitor = Monitor()

        self.__sender: TSender = sender
    
    @final
    def __AssertReentrancy(self) -> None:
        if self.__monitor.IsBusy(): raise InvalidOperationError("No reentrancy allowed.")
    
    @final
    def __OnEvent[TArgs](self, eventManager: _EventManagerAbstract[TSender, TArgs], handler: EventHandler[TSender, TArgs]) -> IRemovable:
        self.__AssertReentrancy()

        with self.__monitor: return eventManager.Add(handler)
        
        raise

    @final
    def __InvokeEvent[TArgsCookie, TArgs](self, item: TArgsCookie, eventManager: _ILevelEventManagerAbstract[TSender, TArgsCookie, TArgs]) -> DualValueNullableBool[TArgs]:
        self.__AssertReentrancy()
        
        return eventManager.InvokeFromCookie(self._GetSender(), item)
    @final
    def __InvokeNotifyableEvent[TArgsCookie, TArgs: INotifyableEvent](self, item: TArgsCookie, eventManager: _NotifyableLevelEventManagerBase[TSender, TArgsCookie, TArgs]) -> bool|None:
        return self.__InvokeEvent(item, eventManager).GetKey().GetValue()
    
    @final
    def _GetSender(self) -> TSender:
        return self.__sender
    
    @final
    def OnStarting(self, handler: EventHandler[TSender, CancellableEventArgs]) -> IRemovable: return self.__OnEvent(self.__starting, handler)
    @final
    def OnStopped(self, handler: EventHandler[TSender, None]) -> IRemovable: return self.__OnEvent(self.__stopped, handler)
    
    @final
    def OnEnteringLevel(self, handler: EventHandler[TSender, EnteringLevelEventArgs[TItem]]) -> IRemovable: return self.__OnEvent(self.__enteringLevel, handler)
    @final
    def OnExitingLevel(self, handler: EventHandler[TSender, LevelChangedEventArgs[TCookie]]) -> IRemovable: return self.__OnEvent(self.__exitingLevel, handler)
    
    @final
    def OnEnteringMainLevel(self, handler: EventHandler[TSender, NotifyableEnteringLevelEventArgs[TItem]]) -> IRemovable: return self.__OnEvent(self.__enteringMainLevel, handler)
    @final
    def OnExitingMainLevel(self, handler: EventHandler[TSender, CancellableLevelChangedEventArgs[TCookie]]) -> IRemovable: return self.__OnEvent(self.__exitingMainLevel, handler)
    
    @final
    def OnEnteringSublevel(self, handler: EventHandler[TSender, NotifyableEnteringLevelEventArgs[TItem]]) -> IRemovable: return self.__OnEvent(self.__enteringSublevel, handler)
    @final
    def OnExitingSublevel(self, handler: EventHandler[TSender, NotifyableLevelChangedEventArgs[TCookie]]) -> IRemovable: return self.__OnEvent(self.__exitingSublevel, handler)

    def OnStartingEnumeration(self) -> bool:
        self.__AssertReentrancy()

        return IsTrue(self.__starting.InvokeWithDefaultArgs(self._GetSender()))
    
    def OnEnteringEnumerationLevel(self, item: TItem) -> None:
        self.__InvokeEvent(item, self.__enteringLevel)
    def OnExitingEnumerationLevel(self, cookie: TCookie) -> None:
        self.__InvokeEvent(cookie, self.__exitingLevel)
    
    def OnEnteringMainEnumerationLevel(self, item: TItem) -> bool|None:
        return self.__InvokeNotifyableEvent(item, self.__enteringMainLevel)
    def OnExitingMainEnumerationLevel(self, cookie: TCookie) -> bool:
        return self.__InvokeEvent(cookie, self.__exitingMainLevel).GetKey().Processed()
    
    def OnEnteringSubenumerationLevel(self, item: TItem) -> bool|None:
        return self.__InvokeNotifyableEvent(item, self.__enteringSublevel)
    def OnExitingSubenumerationLevel(self, cookie: TCookie) -> bool|None:
        return self.__InvokeNotifyableEvent(cookie, self.__exitingSublevel)
    
    def OnStoppedEnumeration(self) -> None:
        self.__AssertReentrancy()
        
        self.__stopped.InvokeEvents(self._GetSender())

class RecursiveEnumerationHandler[TSender, TItem](RecursiveEnumerationHandlerBase[TSender, TItem, None], IDelegateRecursiveEnumerationHandler[TSender, TItem]):
    def __init__(self, sender: TSender) -> None:
        def update(func: IFunction[IRecursiveStackedEnumerationHandler[TItem]]) -> None: self.__handler = func

        super().__init__(sender)

        self.__handler: IFunction[IRecursiveStackedEnumerationHandler[TItem]] = RecursiveStackedEnumerationHandlerUpdater[TItem](self, update) # type: ignore[no-redef]
    
    @final
    def AsStackHandler(self) -> IRecursiveStackedEnumerationHandler[TItem]: return self.__handler.GetValue()
class RecursiveStackedEnumerationHandler[TSender, TItem](RecursiveEnumerationHandlerBase[TSender, TItem, TItem], IDelegateRecursiveStackedEnumerationHandler[TSender, TItem]):
    def __init__(self, sender: TSender) -> None: super().__init__(sender)