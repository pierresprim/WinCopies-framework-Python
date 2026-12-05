from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterable, Sequence
from typing import final, Callable, Self

from WinCopies import IInterface, Abstract
from WinCopies.Collections.Core import IReadOnlyCollection
from WinCopies.Collections.Enumeration.Resumable import IResumableEnumerable
from WinCopies.Collections.Generation import IRemovable
from WinCopies.Collections.Iteration.Traversal import IExceptionGroupBuilderProvider
from WinCopies.Collections.Linked.Singly import IList as _IList, Queue
from WinCopies.Collections.Linked.Doubly.Node import INode
from WinCopies.Collections.Linked.Doubly.Welded import IList, List
from WinCopies.Collections.Loop import ForEachItem, DoForEachItem
from WinCopies.Collections.Util import CreateSequence
from WinCopies.Enums import ErrorMessages
from WinCopies.Typing.Extensions import IExceptionGroupBuilder, StrictExceptionGroupBuilder
from WinCopies.Typing.Monitoring import IWorker, IMonitor, Monitor, Process

type EventHandler[TSender, TArgs] = Callable[[TSender, TArgs], bool]
"""
A handler of an event, called with the sender of the event and the arguments of the invocation.

The handlers of an invocation are all called, in the order they were added, even after one of them raised, except those that follow the cancellation of a cancellable event. An Exception that a handler raises is raised once the invocation is over, in an InvocationExceptionGroup with those of the other handlers.

Returns:
    True to be removed from the event once the invocation is over, False to stay.
"""

def GetEventHandler[TSender, TArgs](handler: Callable[[TSender, TArgs], None]) -> EventHandler[TSender, TArgs]:
    """
    Adapts a handler that returns nothing into an event handler that stays subscribed.

    Args:
        handler: The handler to adapt.

    Returns:
        An event handler that calls handler and returns False, so that it is never removed by what it returns.
    """
    def process(sender: TSender, args: TArgs) -> bool:
        handler(sender, args)

        return False

    return process

class ICancellableEvent(IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def Processed(self) -> bool:
        ...

    @abstractmethod
    def Cancel(self) -> None:
        ...

class INotifyableEventBase[T](ICancellableEvent):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetValue(self) -> T:
        ...
    @abstractmethod
    def SetValue(self, value: T) -> None:
        ...
class INotifyableEvent(INotifyableEventBase[bool|None]):
    def __init__(self) -> None: super().__init__()

class ICancellableEventArgs(ICancellableEvent):
    def __init__(self) -> None: super().__init__()

class INotifyableEventArgsBase[T](ICancellableEventArgs, INotifyableEventBase[T]):
    def __init__(self) -> None: super().__init__()
class INotifyableEventArgs(INotifyableEventArgsBase[bool|None], INotifyableEvent):
    def __init__(self) -> None: super().__init__()

class IReadOnlyEventManager[TSender, TArgs](IReadOnlyCollection):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def Invoke(self, sender: TSender, args: TArgs) -> bool|None:
        """
        Calls the handlers of this event.

        Args:
            sender: The object that raises the event.
            args: The arguments of the event, passed to each handler.

        Returns:
            - None if this event has no handler.
            - False if the event is cancelled once the invocation is over, which only a cancellable event manager reports.
            - True otherwise.

        Raises:
            InvocationExceptionGroup: At least one handler raised an Exception. The handlers that asked to be removed are removed all the same."""
        ...
class IWriteOnlyEventManager[TSender, TArgs, TEvent](IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def Add(self, handler: EventHandler[TSender, TArgs]) -> TEvent:
        ...

class IEventManagerBase[TSender, TArgs, TEvent](IReadOnlyEventManager[TSender, TArgs], IWriteOnlyEventManager[TSender, TArgs, TEvent]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def Add(self, handler: EventHandler[TSender, TArgs]) -> TEvent:
        ...
class IEventManager[TSender, TArgs](IEventManagerBase[TSender, TArgs, IRemovable]):
    def __init__(self) -> None: super().__init__()

class CancellableEventArgsBase[T](Abstract, ICancellableEventArgs):
    def __init__(self) -> None:
        super().__init__()

        self.__processed: T = self._GetDefaultValue()
    
    @final
    def _GetValue(self) -> T:
        return self.__processed
    @final
    def _SetValue(self, value: T) -> None:
        self.__processed = value
    
    @abstractmethod
    def _GetDefaultValue(self) -> T:
        ...
    @abstractmethod
    def _GetProcessedValue(self) -> T:
        ...
    @abstractmethod
    def _IsProcessed(self, value: T) -> bool:
        ...
    
    @final
    def Processed(self) -> bool: return self._IsProcessed(self._GetValue())
    
    @final
    def Cancel(self) -> None: self.__processed = self._GetProcessedValue()
class CancellableEventArgs(CancellableEventArgsBase[bool], ICancellableEventArgs):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _GetDefaultValue(self) -> bool:
        return False
    @final
    def _GetProcessedValue(self) -> bool:
        return True
    @final
    def _IsProcessed(self, value: bool) -> bool:
        return value

class NotifyableEventArgsBase[T](CancellableEventArgsBase[T], INotifyableEventArgsBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def GetValue(self) -> T: return self._GetValue()
    @final
    def SetValue(self, value: T) -> None: self._SetValue(value)
class NotifyableEventArgs(NotifyableEventArgsBase[bool|None], INotifyableEventArgs):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _GetDefaultValue(self) -> bool|None:
        return False
    @final
    def _GetProcessedValue(self) -> bool|None:
        return None
    @final
    def _IsProcessed(self, value: bool|None) -> bool:
        return value is None

def _ThrowIfBusy(monitor: IMonitor) -> None:
    monitor.ThrowIfBusy(ErrorMessages.ReentrancyNotAllowed)

@final
class _Event[TSender, TArgs](Abstract, IRemovable):
    def __init__(self, node: INode[EventHandler[TSender, TArgs]], monitor: IMonitor) -> None:
        super().__init__()

        self.__node: INode[EventHandler[TSender, TArgs]] = node
        self.__monitor: IMonitor = monitor
    
    def Remove(self) -> None:
        _ThrowIfBusy(self.__monitor)

        self.__node.Remove()

@final
class InvocationExceptionGroup[T: Exception](ExceptionGroup[T]):
    """
    The exceptions raised by the handlers of an event during one invocation.

    An event manager goes on calling its handlers after one of them raised, and raises this group once the invocation is over if at least one handler raised an Exception, even if only one did. Its message is always the same, so it is built from the exceptions alone.
    """
    def __new__(cls, exceptions: Sequence[T]) -> Self:
        """
        Creates the group of the exceptions raised by the handlers of an event.

        Args:
            exceptions: The exceptions, in the order of the handlers that raised them.

        Raises:
            ValueError: exceptions is empty.
            TypeError: exceptions holds a BaseException that is not an Exception.
        """
        return super().__new__(cls, "One or more event handlers failed.", exceptions)

    # Only for the checkers, which read the signature of __init__ in ExceptionGroup. The exceptions are passed on alone, so that args matches the signature of __new__, which copy and pickle rely on.
    def __init__(self, exceptions: Sequence[T]) -> None: super().__init__(exceptions) # type: ignore[call-arg, arg-type]

    def derive(self, excs: Sequence[T]) -> InvocationExceptionGroup[T]: return InvocationExceptionGroup(excs) # type: ignore[override]

    def __repr__(self) -> str: return f"{type(self).__name__}({self.exceptions})"

@final
class _ExceptionGroupBuilder(StrictExceptionGroupBuilder):
    def __init__(self) -> None: super().__init__()

    def _CreateList(self, items: Iterable[Exception]) -> ExceptionGroup[Exception]: return CreateInvocationExceptionGroup(items)
@final
class _ExceptionGroupBuilderProvider(Abstract, IExceptionGroupBuilderProvider):
    def __init__(self, nodes: _IList[IRemovable]) -> None:
        super().__init__()

        self.__nodes: _IList[IRemovable] = nodes

    def CreateExceptionGroupBuilder(self) -> IExceptionGroupBuilder: return _ExceptionGroupBuilder()

    def Finalize(self, errored: bool) -> None:
        for node in self.__nodes.AsGenerator(): node.Remove()

class EventManager[TSender, TArgs](Abstract, IEventManager[TSender, TArgs]):
    def __init__(self, monitor: IMonitor|None = None) -> None:
        super().__init__()

        self.__cookies: IList[EventHandler[TSender, TArgs]] = List[EventHandler[TSender, TArgs]]()
        self.__events: IResumableEnumerable[INode[EventHandler[TSender, TArgs]]] = self.__cookies.AsNodeEnumerable()
        
        self.__monitor: IMonitor = Monitor() if monitor is None else monitor
    
    @final
    def _GetEvents(self) -> IResumableEnumerable[INode[EventHandler[TSender, TArgs]]]:
        return self.__events
    
    def _InvokeEvents(self, sender: TSender, args: TArgs, events: IResumableEnumerable[INode[EventHandler[TSender, TArgs]]]) -> bool:
        def process(event: INode[EventHandler[TSender, TArgs]]) -> None:
            if event.GetValue()(sender, args): nodes.Push(event)

        nodes: _IList[IRemovable] = Queue[IRemovable]()

        DoForEachItem(events.AsIterable(), process, _ExceptionGroupBuilderProvider(nodes))
        
        return True
    
    @final
    def IsEmpty(self) -> bool: return self.__cookies.IsEmpty()
    @final
    def HasItems(self) -> bool: return self.__cookies.HasItems()
    
    @final
    def Add(self, handler: EventHandler[TSender, TArgs]) -> IRemovable:
        _ThrowIfBusy(self.__monitor)

        return _Event(self.__cookies.AddLast(handler), self.__monitor)
    
    @final
    def Invoke(self, sender: TSender, args: TArgs) -> bool|None: return Process(self.__monitor, lambda: None if self.IsEmpty() else self._InvokeEvents(sender, args, self._GetEvents()), ErrorMessages.ReentrancyNotAllowed)
class CancellableEventManager[TSender, TArgs: ICancellableEvent](EventManager[TSender, TArgs]):
    def __init__(self, monitor: IMonitor|None = None) -> None: super().__init__(monitor)
    
    def _InvokeEvents(self, sender: TSender, args: TArgs, events: IResumableEnumerable[INode[EventHandler[TSender, TArgs]]]) -> bool:
        def process(event: INode[EventHandler[TSender, TArgs]]) -> bool:
            if args.Processed(): return False

            if event.GetValue()(sender, args): nodes.Push(event)

            return True

        nodes: _IList[IRemovable] = Queue[IRemovable]()

        ForEachItem(events.AsIterable(), process, _ExceptionGroupBuilderProvider(nodes))

        return not args.Processed()

class EventManagerAbstractor[TSender, TArgs, TEvent](Abstract):
    def __init__(self, manager: IEventManagerBase[TSender, TArgs, TEvent]) -> None:
        super().__init__()

        self.__manager = manager
    
    @final
    def _GetEventManager(self) -> IEventManagerBase[TSender, TArgs, TEvent]:
        return self.__manager

class ReadOnlyEventManager[TSender, TArgs, TEvent](EventManagerAbstractor[TSender, TArgs, TEvent], IReadOnlyEventManager[TSender, TArgs]):
    def __init__(self, manager: IEventManagerBase[TSender, TArgs, TEvent]) -> None: super().__init__(manager)
    
    @final
    def Invoke(self, sender: TSender, args: TArgs) -> bool|None: return self._GetEventManager().Invoke(sender, args)
class WriteOnlyEventManager[TSender, TArgs, TEvent](EventManagerAbstractor[TSender, TArgs, TEvent], IWriteOnlyEventManager[TSender, TArgs, TEvent]):
    def __init__(self, manager: IEventManagerBase[TSender, TArgs, TEvent]) -> None: super().__init__(manager)
    
    @final
    def Add(self, handler: EventHandler[TSender, TArgs]) -> TEvent: return self._GetEventManager().Add(handler)

class IEventInvoker(IWorker):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def Invoke[TSender, TArgs](self, eventManager: IEventManager[TSender, TArgs], sender: TSender, args: TArgs) -> None:
        ...

class IEventMonitor(IWorker):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AssertReentrancy(self) -> None:
        ...
class EventMonitor(Abstract, IEventMonitor):
    @final
    class _Invoker(Abstract, IEventInvoker):
        def __init__(self, monitor: EventMonitor) -> None:
            super().__init__()

            self.__monitor: EventMonitor = monitor

        def IsBusy(self) -> bool: return self.__monitor.IsBusy()

        def Invoke[TSender, TArgs](self, eventManager: IEventManager[TSender, TArgs], sender: TSender, args: TArgs) -> None: self.__monitor._Invoke(eventManager, sender, args)
    
    def __init__(self) -> None:
        super().__init__()
        
        self.__monitor: IMonitor = Monitor()
        self.__invoker: IEventInvoker = EventMonitor._Invoker(self)

    @final
    def IsBusy(self) -> bool: return self.__monitor.IsBusy()
    
    @final
    def AssertReentrancy(self) -> None: _ThrowIfBusy(self.__monitor)
    
    def _AddHandler[TSender, TArgs](self, eventManager: IEventManager[TSender, TArgs], handler: EventHandler[TSender, TArgs]) -> IRemovable:
        self.AssertReentrancy()

        with self.__monitor: return eventManager.Add(handler)
        
        raise

    def _Invoke[TSender, TArgs](self, eventManager: IEventManager[TSender, TArgs], sender: TSender, args: TArgs) -> None:
        self.AssertReentrancy()
        
        with self.__monitor: eventManager.Invoke(sender, args)

    @final
    def _AsInvoker(self) -> IEventInvoker:
        return self.__invoker

def CreateInvocationExceptionGroup[T: Exception](exceptions: Iterable[T]) -> InvocationExceptionGroup[T]:
    return InvocationExceptionGroup(CreateSequence(exceptions))