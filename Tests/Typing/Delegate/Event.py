"""
Unit tests for the event managers of WinCopies.Typing.Delegate.Event, and for the group in which they
raise the exceptions of their handlers.

The managers had no bench of their own: the ObjectModel benches reach them through an observable
collection, whose handlers each catch what they are refused. The fix of D-108 changed what an
invocation is (Enumeration 9.1 §4). A handler says by what it returns whether it stays, every handler
is called even after one of them raised, and the exceptions of the handlers are raised together once
the invocation is over, in an InvocationExceptionGroup, even when a single handler failed. A
cancellable manager still stops at the cancellation, and its return value says whether the event is
cancelled once the invocation is over.

These benches assert what is decided and implemented (92d6099d, 73c11a2c, b9d91626). Since d8543a35,
the first step of the second way of the fix, a manager refuses a subscription, an explicit removal
and a nested invocation during an invocation, before anything is written, and managers given the same
monitor refuse them for one another. Since 4b49a3fc and 3813fa50, an event monitor guards a group of
managers for the object that owns them, whether it gives them its monitor or not; the managers of an
observable collection share its monitor, which the ObjectModel benches assert.
"""

import copy
import pickle
import unittest

from collections.abc import Callable, Iterable, Sequence
from contextlib import ExitStack
from typing import cast, Any
from unittest import mock

import WinCopies.Collections.Iteration.Traversal as Traversal
import WinCopies.Typing.Delegate.Event as Event

from WinCopies.Collections import ReadOnlyArray
from WinCopies.Collections.Iteration.Traversal import IExceptionGroupBuilderProvider
from WinCopies.Collections.Generation import IRemovable
from WinCopies.Collections.Linked.Singly import Queue
from WinCopies.Collections.Loop import ForEachItem, DoForEachItem
from WinCopies.Collections.Enumeration.Recursive import IRecursiveEnumerationHandler, IRecursiveStackedEnumerationHandler
from WinCopies.Collections.ObjectModel.Enumeration import (EnteringLevelEventArgs, LevelChangedEventArgs, RecursiveEnumerationHandlerBase, RecursiveEnumerationHandler,
                                                        RecursiveStackedEnumerationHandler)
from WinCopies.Collections.Util import CreateSequence
from WinCopies.Enums import ErrorMessages
from WinCopies.Typing import InvalidOperationError
from WinCopies.Typing.Delegate import Function
from WinCopies.Typing.Delegate.Event import (CancellableEventArgs, CancellableEventManager, EventHandler, EventManager, IEventManager, EventMonitor, SharedEventMonitor,
                                             InvocationExceptionGroup, CreateInvocationExceptionGroup, GetEventHandler)
from WinCopies.Typing.Enum import IEquatableEnum, StrEnum
from WinCopies.Typing.Extensions import ExceptionGroupBuilder
from WinCopies.Typing.Monitoring import IMonitor, Monitor, Process

type _Behaviour = Callable[[CancellableEventArgs], bool]
type _Manager = IEventManager[object, CancellableEventArgs]
type _Outcome = tuple[str, object]

class _Interruption(BaseException):
    """Stands for KeyboardInterrupt or SystemExit, which the runner of the benches handles itself."""

def _stay(args: CancellableEventArgs) -> bool:
    return False
def _leave(args: CancellableEventArgs) -> bool:
    return True
def _cancel(args: CancellableEventArgs) -> bool:
    args.Cancel()

    return False
def _raise(exception: BaseException) -> _Behaviour:
    def behave(args: CancellableEventArgs) -> bool:
        raise exception

    return behave
def _cancelAndRaise(exception: Exception) -> _Behaviour:
    def behave(args: CancellableEventArgs) -> bool:
        args.Cancel()

        raise exception

    return behave

def _outcome(call: Function[object]) -> _Outcome:
    """Runs a call and returns how it ended: what it returned, or what it raised. A rebuilt defect may
    raise where the code raises nothing, or raise something else: the benches assert on the outcome
    rather than through assertRaises, so that they fall on their assertions rather than on an error."""

    try: return ("returned", call())
    except (Exception, _Interruption) as exception: return ("raised", exception)

# Both managers, built for arguments that can be cancelled: the plain manager receives them too, and
# ignores their cancellation.
_MANAGERS: ReadOnlyArray[tuple[str, Function[_Manager]]] = (
    ("EventManager", EventManager[object, CancellableEventArgs]),
    ("CancellableEventManager", CancellableEventManager[object, CancellableEventArgs]))

class _Handlers:
    """Subscribes to a manager one handler per behaviour, named h0, h1… in that order. Each handler
    records its call, then behaves as told during the first invocation, and stays during the next ones:
    a second invocation reads which handlers are left."""

    def __init__(self, manager: _Manager, behaviours: Sequence[_Behaviour]) -> None:
        self.__manager: _Manager = manager
        self.__calls: list[str] = []
        self.__first: bool = True

        for index, behaviour in enumerate(behaviours): manager.Add(self.__CreateHandler(f"h{index}", behaviour))

    def __CreateHandler(self, name: str, behaviour: _Behaviour) -> EventHandler[object, CancellableEventArgs]:
        def handle(sender: object, args: CancellableEventArgs) -> bool:
            self.__calls.append(name)

            return behaviour(args) if self.__first else False

        return handle

    def Invoke(self, args: CancellableEventArgs|None = None) -> tuple[_Outcome, ReadOnlyArray[str]]:
        """Invokes the manager and returns how the invocation ended, and the handlers it called."""

        self.__calls.clear()

        outcome: _Outcome = _outcome(lambda: self.__manager.Invoke(None, CancellableEventArgs() if args is None else args))

        self.__first = False

        return outcome, tuple(self.__calls)

    def GetRemaining(self) -> ReadOnlyArray[str]:
        """Invokes the manager once more, and returns the handlers it called."""

        return self.Invoke()[1]

def _behaviours(count: int, position: int, behaviour: _Behaviour) -> list[_Behaviour]:
    """count handlers that stay, but the one at position, which behaves as told."""

    behaviours: list[_Behaviour] = [_stay] * count

    behaviours[position] = behaviour

    return behaviours

def _names(*indices: int) -> ReadOnlyArray[str]:
    return tuple(f"h{index}" for index in indices)

class _EventBench(unittest.TestCase):
    """The assertions the benches below share."""

    def _assertReturned(self, outcome: _Outcome, value: object) -> None:
        self.assertEqual(outcome, ("returned", value), f"the invocation was expected to return {value}")

    def _assertGroup(self, outcome: _Outcome, exceptions: Sequence[BaseException]) -> None:
        """The invocation raised an InvocationExceptionGroup of exactly these exceptions, in this order:
        the instances themselves, not copies, and not flattened."""

        kind, raised = outcome

        self.assertEqual(kind, "raised", "the invocation was expected to raise")
        self.assertIs(type(raised), InvocationExceptionGroup, f"the invocation raised {raised!r} rather than an InvocationExceptionGroup")

        members: ReadOnlyArray[object] = cast(InvocationExceptionGroup[Exception], raised).exceptions

        self.assertEqual(len(members), len(exceptions), f"the group holds {members!r}")

        for member, exception in zip(members, exceptions): self.assertIs(member, exception, f"the group holds {member!r} rather than {exception!r}")

class TestAHandlerSaysWhetherItStays(_EventBench):
    """A handler returns True to be removed once the invocation is over, False to stay (92d6099d,
    Enumeration 9.1 §4). The removal is deferred: the handlers that follow the one that asked are called
    in the same invocation, and the subscriptions are removed once the last handler returned. Each bench
    runs on both managers."""

    def test_a_handler_that_returns_true_is_removed_once_the_invocation_is_over(self) -> None:
        for name, create in _MANAGERS:
            for position in range(3):
                with self.subTest(manager = name, leaving = position):
                    handlers: _Handlers = _Handlers(create(), _behaviours(3, position, _leave))
                    outcome, calls = handlers.Invoke()

                    self._assertReturned(outcome, True)
                    self.assertEqual(calls, _names(0, 1, 2), "a handler was skipped in the invocation where one asked to leave")
                    self.assertEqual(handlers.GetRemaining(), tuple(f"h{index}" for index in range(3) if index != position), "the handler that asked to leave was not the one removed")

    def test_a_handler_that_returns_false_stays(self) -> None:
        for name, create in _MANAGERS:
            with self.subTest(manager = name):
                handlers: _Handlers = _Handlers(create(), (_stay, _stay))

                handlers.Invoke()

                self.assertEqual(handlers.GetRemaining(), _names(0, 1))

    def test_every_handler_can_leave_in_the_same_invocation(self) -> None:
        for name, create in _MANAGERS:
            with self.subTest(manager = name):
                manager: _Manager = create()
                handlers: _Handlers = _Handlers(manager, (_leave, _leave, _leave))
                outcome, calls = handlers.Invoke()

                self._assertReturned(outcome, True)
                self.assertEqual(calls, _names(0, 1, 2))
                self.assertTrue(manager.IsEmpty(), "a handler that asked to leave is still subscribed")
                self._assertReturned(_outcome(lambda: manager.Invoke(None, CancellableEventArgs())), None)

    def test_a_handler_subscribed_twice_leaves_by_the_subscription_that_asked(self) -> None:
        """The managers queue the nodes of their list, not the handlers (92d6099d): a handler subscribed
        twice, which asks to leave at its second call, loses its second subscription, not its first.
        Subscribed a, b, then a again, it is left before b."""

        for name, create in _MANAGERS:
            with self.subTest(manager = name):
                manager: _Manager = create()
                calls: list[str] = []
                count: list[int] = [0]

                def twice(sender: object, args: CancellableEventArgs) -> bool:
                    calls.append("a")

                    count[0] += 1

                    return count[0] == 2
                def other(sender: object, args: CancellableEventArgs) -> bool:
                    calls.append("b")

                    return False

                for handler in (twice, other, twice): manager.Add(handler)

                manager.Invoke(None, CancellableEventArgs())

                self.assertEqual(calls, ["a", "b", "a"])

                calls.clear()

                manager.Invoke(None, CancellableEventArgs())

                self.assertEqual(calls, ["a", "b"], "the subscription removed is not the one that asked to leave")

    def test_an_adapted_handler_is_called_and_stays(self) -> None:
        """GetEventHandler() adapts a handler that returns nothing: it is called with the sender and the
        arguments, and stays."""

        for name, create in _MANAGERS:
            with self.subTest(manager = name):
                manager: _Manager = create()
                received: list[tuple[object, CancellableEventArgs]] = []
                sender: object = object()
                args: CancellableEventArgs = CancellableEventArgs()

                def handle(sender: object, args: CancellableEventArgs) -> None:
                    received.append((sender, args))

                manager.Add(GetEventHandler(handle))

                self._assertReturned(_outcome(lambda: manager.Invoke(sender, args)), True)
                self.assertEqual(len(received), 1)
                self.assertIs(received[0][0], sender)
                self.assertIs(received[0][1], args)

                manager.Invoke(sender, args)

                self.assertEqual(len(received), 2, "the adapted handler did not stay")

class TestEveryHandlerIsCalledAfterAFailure(_EventBench):
    """A notification announces something that has happened, and each handler is owed it whatever the
    others do (Enumeration 9.1 §3.2): an Exception raised by a handler does not stop the invocation."""

    def test_every_handler_is_called_after_one_raised(self) -> None:
        for name, create in _MANAGERS:
            for position in range(3):
                with self.subTest(manager = name, failing = position):
                    handlers: _Handlers = _Handlers(create(), _behaviours(3, position, _raise(ValueError(f"h{position}"))))

                    self.assertEqual(handlers.Invoke()[1], _names(0, 1, 2), "the invocation stopped at the failing handler")

class TestTheFailuresOfAnInvocationAreRaisedTogether(_EventBench):
    """The Exceptions of the handlers are raised once the invocation is over, in an
    InvocationExceptionGroup, even when a single handler failed, so that a consumer handles one type
    (Enumeration 9.1 §3.3 and §3.4, 73c11a2c). A handler that raises a group of its own is a member of
    the group, kept whole: built after the fact from what the loop raises, the group could not tell it
    from several failures (Enumeration 9.3)."""

    def test_a_single_failure_is_raised_in_a_group(self) -> None:
        for name, create in _MANAGERS:
            with self.subTest(manager = name):
                failure: ValueError = ValueError("h1")

                self._assertGroup(_Handlers(create(), (_stay, _raise(failure), _stay)).Invoke()[0], (failure,))

    def test_the_failures_are_in_the_order_of_their_handlers(self) -> None:
        for name, create in _MANAGERS:
            with self.subTest(manager = name):
                first: ValueError = ValueError("h0")
                last: TypeError = TypeError("h2")

                self._assertGroup(_Handlers(create(), (_raise(first), _stay, _raise(last))).Invoke()[0], (first, last))

    def test_a_group_raised_by_a_handler_is_kept_whole(self) -> None:
        for name, create in _MANAGERS:
            with self.subTest(manager = name):
                own: ExceptionGroup[Exception] = ExceptionGroup("own", [ValueError("a"), TypeError("b")])

                self._assertGroup(_Handlers(create(), (_stay, _raise(own))).Invoke()[0], (own,))

    def test_the_handlers_that_asked_to_leave_are_removed_despite_a_failure(self) -> None:
        """The removals are applied before the group is raised, those asked before the failure as well
        as after it (Enumeration 9.1 §3.3)."""

        for name, create in _MANAGERS:
            for behaviours, remaining in (((_leave, _raise(ValueError()), _stay), _names(1, 2)),
                                          ((_raise(ValueError()), _stay, _leave), _names(0, 1))):
                with self.subTest(manager = name, remaining = remaining):
                    handlers: _Handlers = _Handlers(create(), behaviours)

                    self.assertEqual(handlers.Invoke()[0][0], "raised")
                    self.assertEqual(handlers.GetRemaining(), remaining)

class TestAnInterruptionStopsTheInvocation(_EventBench):
    """A BaseException that is not an Exception announces that the program is interrupted: it is not
    aggregated, and stops the invocation at once. The handlers that asked to leave are removed all the
    same, since the loop runs its end on any exit (Enumeration 9.2 §3.3)."""

    def test_an_interruption_is_raised_as_it_is_and_stops_the_invocation(self) -> None:
        for name, create in _MANAGERS:
            with self.subTest(manager = name):
                interruption: _Interruption = _Interruption()
                outcome, calls = _Handlers(create(), (_stay, _raise(interruption), _stay)).Invoke()

                self.assertEqual(outcome, ("raised", interruption))
                self.assertIs(outcome[1], interruption)
                self.assertEqual(calls, _names(0, 1))

    def test_the_handlers_that_asked_to_leave_are_removed_despite_an_interruption(self) -> None:
        for name, create in _MANAGERS:
            with self.subTest(manager = name):
                handlers: _Handlers = _Handlers(create(), (_leave, _raise(_Interruption()), _stay))

                handlers.Invoke()

                self.assertEqual(handlers.GetRemaining(), _names(1, 2), "the handler that asked to leave stayed after the interruption")

class TestACancellableEventStopsAtItsCancellation(_EventBench):
    """A cancellable manager calls no handler once the event is cancelled, and returns False if the event
    is cancelled once the invocation is over, whoever cancelled it: before b9d91626, a cancellation by
    the last handler, or by the only one, returned True (Enumeration 9.3). A handler that wants to stop
    the event and report a failure cancels, then raises (Enumeration 9.1 §3.2). The plain manager is
    given the same arguments, and ignores their cancellation."""

    def test_the_handlers_after_the_cancellation_are_not_called(self) -> None:
        for position in range(3):
            with self.subTest(cancelling = position):
                handlers: _Handlers = _Handlers(CancellableEventManager[object, CancellableEventArgs](), _behaviours(3, position, _cancel))

                self.assertEqual(handlers.Invoke()[1], _names(*range(position + 1)))

    def test_the_return_value_says_whether_the_event_is_cancelled(self) -> None:
        cases: ReadOnlyArray[tuple[str, Sequence[_Behaviour], bool, bool|None, ReadOnlyArray[str]]] = (
            ("nobody cancels",                       (_stay, _stay, _stay),     False, True,  _names(0, 1, 2)),
            ("the first handler cancels",            (_cancel, _stay, _stay),   False, False, _names(0)),
            ("a handler in the middle cancels",      (_stay, _cancel, _stay),   False, False, _names(0, 1)),
            ("the last handler cancels",             (_stay, _stay, _cancel),   False, False, _names(0, 1, 2)),
            ("the only handler cancels",             (_cancel,),                False, False, _names(0)),
            ("the event is cancelled before",        (_stay, _stay, _stay),     True,  False, ()),
            ("there is no handler",                  (),                        False, None,  ()))

        for case, behaviours, cancelledBefore, returned, called in cases:
            with self.subTest(case = case):
                args: CancellableEventArgs = CancellableEventArgs()

                if cancelledBefore: args.Cancel()

                outcome, calls = _Handlers(CancellableEventManager[object, CancellableEventArgs](), behaviours).Invoke(args)

                self._assertReturned(outcome, returned)
                self.assertEqual(calls, called)

    def test_the_failures_before_the_cancellation_are_raised(self) -> None:
        failure: ValueError = ValueError("h0")
        outcome, calls = _Handlers(CancellableEventManager[object, CancellableEventArgs](), (_raise(failure), _cancel, _stay)).Invoke()

        self._assertGroup(outcome, (failure,))
        self.assertEqual(calls, _names(0, 1))

    def test_a_handler_can_cancel_and_fail(self) -> None:
        failure: ValueError = ValueError("h1")
        outcome, calls = _Handlers(CancellableEventManager[object, CancellableEventArgs](), (_stay, _cancelAndRaise(failure), _stay)).Invoke()

        self._assertGroup(outcome, (failure,))
        self.assertEqual(calls, _names(0, 1))

    def test_a_plain_manager_does_not_stop_at_the_cancellation(self) -> None:
        outcome, calls = _Handlers(EventManager[object, CancellableEventArgs](), (_cancel, _stay)).Invoke()

        self._assertReturned(outcome, True)
        self.assertEqual(calls, _names(0, 1))

class TestTheInvocationGroup(unittest.TestCase):
    """InvocationExceptionGroup keeps its type wherever Python derives a group from it: split() and
    subgroup(), and so except*, through derive(); copy and pickle, through args, which holds the
    exceptions alone, as __new__ takes them (Enumeration 9.3). Its message is fixed."""

    def test_the_group_is_an_exception_group_whose_message_does_not_change(self) -> None:
        one: InvocationExceptionGroup[Exception] = InvocationExceptionGroup[Exception]([ValueError()])
        two: InvocationExceptionGroup[Exception] = InvocationExceptionGroup[Exception]([ValueError(), TypeError()])

        self.assertIsInstance(one, ExceptionGroup)
        self.assertEqual(one.message, two.message)

    def test_splitting_the_group_keeps_its_type(self) -> None:
        value: ValueError = ValueError("a")
        inner: ValueError = ValueError("b")
        kind: TypeError = TypeError("c")
        group: InvocationExceptionGroup[Exception] = InvocationExceptionGroup[Exception]([value, InvocationExceptionGroup[Exception]([inner, kind])])
        match, rest = group.split(ValueError)
        sub: object = group.subgroup(TypeError)

        for part, label in ((match, "the part that matches"), (rest, "the rest"), (sub, "the subgroup")):
            with self.subTest(part = label): self.assertIs(type(part), InvocationExceptionGroup)

        self.assertIs(type(cast(InvocationExceptionGroup[Exception], match).exceptions[1]), InvocationExceptionGroup, "the nested group lost its type")

    def test_except_star_keeps_its_type(self) -> None:
        caught: list[object] = []

        def run() -> None:
            try: raise InvocationExceptionGroup[Exception]([ValueError(), TypeError()])
            except* ValueError as group: caught.append(group)

        outcome: _Outcome = _outcome(run)

        self.assertEqual(len(caught), 1)
        self.assertIs(type(caught[0]), InvocationExceptionGroup, "the part caught by except* lost its type")
        self.assertEqual(outcome[0], "raised")
        self.assertIs(type(outcome[1]), InvocationExceptionGroup, "the rest raised again lost its type")

    def test_copying_and_pickling_keep_the_group(self) -> None:
        group: InvocationExceptionGroup[Exception] = InvocationExceptionGroup[Exception]([ValueError("a"), TypeError("b")])

        for name, duplicate in (("copy", lambda: copy.copy(group)), ("pickle", lambda: pickle.loads(pickle.dumps(group)))):
            with self.subTest(by = name):
                outcome: _Outcome = _outcome(duplicate)

                self.assertEqual(outcome[0], "returned", f"the group could not be duplicated: {outcome[1]!r}")

                duplicated: InvocationExceptionGroup[Exception] = cast(InvocationExceptionGroup[Exception], outcome[1])

                self.assertIs(type(duplicated), InvocationExceptionGroup)
                self.assertEqual(duplicated.message, group.message)
                self.assertEqual([(type(member), str(member)) for member in duplicated.exceptions], [(ValueError, "a"), (TypeError, "b")])

    def test_a_group_raised_by_a_manager_can_be_copied_and_pickled(self) -> None:
        """The group of a manager is built from what the handlers raised, which the builder of the loop
        gives as a generator. Built from it as it was, the group kept the generator, spent, in args, and
        could be neither copied nor pickled (d7cc3603); subscripted by a type parameter, it kept the
        parameter in __orig_class__, which pickle cannot find again (Enumeration 9.5)."""

        def pickled(group: object) -> object:
            return pickle.loads(pickle.dumps(group))

        duplicates: ReadOnlyArray[tuple[str, Callable[[object], object]]] = (("copy", copy.copy), ("pickle", pickled))

        for name, create in _MANAGERS:
            for by, duplicate in duplicates:
                with self.subTest(manager = name, by = by):
                    outcome: _Outcome = _Handlers(create(), (_raise(ValueError("h0")), _stay)).Invoke()[0]

                    self.assertIs(type(outcome[1]), InvocationExceptionGroup)

                    duplicated: _Outcome = _outcome(lambda: duplicate(outcome[1]))

                    self.assertEqual(duplicated[0], "returned", f"the group could not be duplicated: {duplicated[1]!r}")
                    self.assertEqual([(type(member), str(member)) for member in cast(InvocationExceptionGroup[Exception], duplicated[1]).exceptions], [(ValueError, "h0")])

    def test_a_group_created_from_a_list_does_not_depend_on_it(self) -> None:
        """CreateInvocationExceptionGroup() reads into a tuple any iterable that is not one. Created from a
        list kept as it was, the group kept the list of the caller in args, from which copy and pickle
        build the duplicate: once the caller changed its list, the duplicate held other exceptions
        (d8543a35, Enumeration 9.5 §2)."""

        exceptions: list[Exception] = [ValueError("a"), TypeError("b")]
        group: InvocationExceptionGroup[Exception] = CreateInvocationExceptionGroup(exceptions)

        exceptions.append(KeyError("c"))

        for name, duplicate in (("copy", lambda: copy.copy(group)), ("pickle", lambda: pickle.loads(pickle.dumps(group)))):
            with self.subTest(by = name):
                outcome: _Outcome = _outcome(duplicate)

                self.assertEqual(outcome[0], "returned", f"the group could not be duplicated: {outcome[1]!r}")
                self.assertEqual([(type(member), str(member)) for member in cast(InvocationExceptionGroup[Exception], outcome[1]).exceptions], [(ValueError, "a"), (TypeError, "b")])

    def test_the_group_refuses_what_an_exception_group_refuses(self) -> None:
        for name, exceptions, refusal in (("no exception", [], ValueError), ("a BaseException", [_Interruption()], TypeError)):
            with self.subTest(given = name):
                outcome: _Outcome = _outcome(lambda: InvocationExceptionGroup[Exception](cast(Sequence[Exception], exceptions)))

                self.assertEqual(outcome[0], "raised")
                self.assertIs(type(outcome[1]), refusal)

def _stayHandler(sender: object, args: CancellableEventArgs) -> bool:
    return False

# Both managers, built with a monitor, or with their own when given None.
_SHAREABLE: ReadOnlyArray[tuple[str, Callable[[IMonitor|None], _Manager]]] = (
    ("EventManager", EventManager[object, CancellableEventArgs]),
    ("CancellableEventManager", CancellableEventManager[object, CancellableEventArgs]))

class TestAnInvocationRefusesChanges(_EventBench):
    """The first step of the second way of the fix of D-108 (d8543a35, Enumeration 9.1 §2, 9.3 §9).
    While a manager invokes its handlers, a subscription, an explicit removal and a nested invocation
    are refused with InvalidOperationError, before anything is written. A handler that tries one of
    them, and does not catch the refusal, fails as any other: every handler is still called, and the
    refusal is a member of the group. Before, such a change was made, and the invocation stopped on the
    InvalidatedError of the enumerator of the handlers (Enumeration 9.1 §1.2). The removals that the
    handlers ask by what they return still go through, since the manager applies them itself.

    Managers given the same monitor form one group: while one is invoked, the others refuse too, even a
    manager without handler, since the refusal comes before the manager looks whether it has any."""

    def _assertRefused(self, outcome: _Outcome) -> InvalidOperationError:
        """The invocation raised a group of a single refusal, which it returns."""

        self.assertEqual(outcome[0], "raised", "the change was not refused")
        self.assertIs(type(outcome[1]), InvocationExceptionGroup, f"the invocation raised {outcome[1]!r}")

        members: ReadOnlyArray[object] = cast(InvocationExceptionGroup[Exception], outcome[1]).exceptions

        self.assertEqual(len(members), 1, f"the group holds {members!r}")
        self.assertIs(type(members[0]), InvalidOperationError, f"the change was answered by {members[0]!r}")

        return cast(InvalidOperationError, members[0])

    def test_a_change_from_a_handler_is_refused_before_it_is_made(self) -> None:
        changes: ReadOnlyArray[tuple[str, Callable[[_Manager, dict[str, IRemovable]], object]]] = (
            ("a subscription",                   lambda manager, subscriptions: manager.Add(_stayHandler)),
            ("the removal of the handler itself", lambda manager, subscriptions: subscriptions["h1"].Remove()),
            ("the removal of another handler",   lambda manager, subscriptions: subscriptions["h2"].Remove()),
            ("a nested invocation",              lambda manager, subscriptions: manager.Invoke(None, CancellableEventArgs())))

        for name, create in _MANAGERS:
            for change, make in changes:
                with self.subTest(manager = name, change = change):
                    manager: _Manager = create()
                    subscriptions: dict[str, IRemovable] = {}
                    calls: list[str] = []
                    first: list[bool] = [True]

                    def handler(handlerName: str) -> EventHandler[object, CancellableEventArgs]:
                        def handle(sender: object, args: CancellableEventArgs) -> bool:
                            calls.append(handlerName)

                            if first[0] and handlerName == "h1": make(manager, subscriptions)

                            return False

                        return handle

                    for handlerName in ("h0", "h1", "h2"): subscriptions[handlerName] = manager.Add(handler(handlerName))

                    outcome: _Outcome = _outcome(lambda: manager.Invoke(None, CancellableEventArgs()))

                    self.assertEqual(calls, ["h0", "h1", "h2"], "a handler was not called")
                    self._assertRefused(outcome)

                    first[0] = False

                    calls.clear()
                    manager.Invoke(None, CancellableEventArgs())

                    self.assertEqual(calls, ["h0", "h1", "h2"], "the refused change was made")

    def test_the_refusal_says_that_reentrancy_is_not_allowed(self) -> None:
        """The text of the refusal is the message of ErrorMessages, not the name of its member: the enums
        of the framework converted to their name until 91b7ac07, and the monitors converted the member."""

        manager: _Manager = EventManager[object, CancellableEventArgs]()

        def handle(sender: object, args: CancellableEventArgs) -> bool:
            manager.Add(_stayHandler)

            return False

        manager.Add(handle)

        refusal: InvalidOperationError = self._assertRefused(_outcome(lambda: manager.Invoke(None, CancellableEventArgs())))

        self.assertEqual(str(refusal), ErrorMessages.ReentrancyNotAllowed.value)

    def test_the_manager_accepts_changes_again_once_the_invocation_is_over(self) -> None:
        for name, create in _MANAGERS:
            for case, behaviour in (("a normal end", _stay), ("a failure", _raise(ValueError())), ("an interruption", _raise(_Interruption()))):
                with self.subTest(manager = name, end = case):
                    manager: _Manager = create()

                    def handle(sender: object, args: CancellableEventArgs) -> bool:
                        return behaviour(args)

                    subscription: IRemovable = manager.Add(handle)

                    _outcome(lambda: manager.Invoke(None, CancellableEventArgs()))

                    added: _Outcome = _outcome(lambda: manager.Add(_stayHandler))

                    self.assertEqual(added[0], "returned", f"the subscription was refused after the invocation: {added[1]!r}")
                    self.assertEqual(_outcome(subscription.Remove), ("returned", None), "the removal was refused after the invocation")
                    self._assertReturned(_outcome(lambda: manager.Invoke(None, CancellableEventArgs())), True)

    def test_managers_that_share_a_monitor_refuse_each_other_during_an_invocation(self) -> None:
        for name, create in _SHAREABLE:
            with self.subTest(manager = name):
                monitor: IMonitor = Monitor()
                invoked: _Manager = create(monitor)
                other: _Manager = create(monitor)
                empty: _Manager = create(monitor)
                subscription: IRemovable = other.Add(_stayHandler)
                outcomes: dict[str, _Outcome] = {}

                def handle(sender: object, args: CancellableEventArgs) -> bool:
                    outcomes["a subscription to another manager"] = _outcome(lambda: other.Add(_stayHandler))
                    outcomes["a removal from another manager"] = _outcome(subscription.Remove)
                    outcomes["the invocation of another manager"] = _outcome(lambda: other.Invoke(None, CancellableEventArgs()))
                    outcomes["the invocation of a manager without handler"] = _outcome(lambda: empty.Invoke(None, CancellableEventArgs()))

                    return False

                invoked.Add(handle)
                invoked.Invoke(None, CancellableEventArgs())

                for change, outcome in outcomes.items():
                    with self.subTest(change = change):
                        self.assertEqual(outcome[0], "raised", f"{change} was not refused: it returned {outcome[1]!r}")
                        self.assertIs(type(outcome[1]), InvalidOperationError)

                self.assertEqual(len(outcomes), 4)
                self._assertReturned(_outcome(lambda: other.Invoke(None, CancellableEventArgs())), True)

    def test_managers_with_their_own_monitor_do_not_refuse_each_other(self) -> None:
        for name, create in _SHAREABLE:
            with self.subTest(manager = name):
                invoked: _Manager = create(None)
                other: _Manager = create(None)
                outcomes: list[_Outcome] = []

                def handle(sender: object, args: CancellableEventArgs) -> bool:
                    outcomes.append(_outcome(lambda: other.Add(_stayHandler)))
                    outcomes.append(_outcome(lambda: other.Invoke(None, CancellableEventArgs())))

                    return False

                invoked.Add(handle)

                self._assertReturned(_outcome(lambda: invoked.Invoke(None, CancellableEventArgs())), True)
                self.assertEqual([outcome[0] for outcome in outcomes], ["returned", "returned"], f"another manager refused: {outcomes!r}")

# Both handlers of the module: the one that does not stack, which the checkers build since D-149 is
# fixed, and the stacked one.
_RECURSIVE_HANDLERS: ReadOnlyArray[tuple[str, Callable[[object], RecursiveEnumerationHandlerBase[object, int, Any]]]] = (
    ("RecursiveEnumerationHandler", RecursiveEnumerationHandler[object, int]),
    ("RecursiveStackedEnumerationHandler", RecursiveStackedEnumerationHandler[object, int]))

class _EventMonitorOwner(EventMonitor):
    """Two managers with monitors of their own, which the owner subscribes to and invokes."""

    def __init__(self) -> None:
        super().__init__()

        self.first: _Manager = EventManager[object, CancellableEventArgs]()
        self.second: _Manager = EventManager[object, CancellableEventArgs]()

    def Subscribe(self, manager: _Manager, handler: EventHandler[object, CancellableEventArgs]) -> IRemovable: return self._AddHandler(manager, handler)
    def Fire(self, manager: _Manager) -> None: self._Invoke(manager, None, CancellableEventArgs())
class _SharedEventMonitorOwner(SharedEventMonitor):
    """Two managers given the monitor of the owner, which subscribes to them and invokes them."""

    def __init__(self) -> None:
        super().__init__()

        self.first: _Manager = EventManager[object, CancellableEventArgs](self._GetMonitor())
        self.second: _Manager = EventManager[object, CancellableEventArgs](self._GetMonitor())

    def Subscribe(self, manager: _Manager, handler: EventHandler[object, CancellableEventArgs]) -> IRemovable: return self._AddHandler(manager, handler)
    def Fire(self, manager: _Manager) -> None: self._Invoke(manager, None, CancellableEventArgs())

type _Owner = _EventMonitorOwner|_SharedEventMonitorOwner

_OWNERS: ReadOnlyArray[tuple[str, Function[_Owner]]] = (("EventMonitor", _EventMonitorOwner), ("SharedEventMonitor", _SharedEventMonitorOwner))

class TestAnEventMonitorGuardsTheGroupOfItsManagers(unittest.TestCase):
    """The second step of the second way of the fix of D-108 (4b49a3fc, 3813fa50, Enumeration 9.5 §9). An
    event monitor guards a group of managers for the object that owns them, which subscribes to them
    through _AddHandler and invokes them through _Invoke. While one manager of the group is invoked, a
    handler can neither subscribe to another, nor unsubscribe a handler of another, nor invoke another,
    and the owner is busy, so that it can refuse its own writes (D-107). Everything goes through again
    once the invocation is over.

    SharedEventMonitor gives its monitor to the managers, which refuse by themselves. EventMonitor, for
    managers that keep monitors of their own, takes its own around the invocation, and wraps the
    subscriptions, so that their removal asks it first. Before 3813fa50, EventMonitor let a handler
    unsubscribe a handler of another manager."""

    def test_a_handler_cannot_change_the_group_during_an_invocation(self) -> None:
        for kind, create in _OWNERS:
            with self.subTest(monitor = kind):
                owner: _Owner = create()
                heard: list[str] = []
                busy: list[bool] = []
                answers: dict[str, _Outcome] = {}

                def other(sender: object, args: CancellableEventArgs) -> bool:
                    heard.append("other")

                    return False

                subscription: IRemovable = owner.Subscribe(owner.second, other)
                changes: ReadOnlyArray[tuple[str, Function[object]]] = (
                    ("a subscription to another manager",           lambda: owner.Subscribe(owner.second, _stayHandler)),
                    ("the removal of a handler of another manager", subscription.Remove),
                    ("the invocation of another manager",           lambda: owner.Fire(owner.second)),
                    ("a write of the owner",                        owner.AssertReentrancy))

                def handle(sender: object, args: CancellableEventArgs) -> bool:
                    if not busy:
                        busy.append(owner.IsBusy())

                        for name, change in changes: answers[name] = _outcome(change)

                    return False

                owner.Subscribe(owner.first, handle)
                owner.Fire(owner.first)

                self.assertEqual(busy, [True], "the owner was not busy during the invocation")

                for name, _ in changes:
                    with self.subTest(during = name):
                        self.assertEqual(answers[name][0], "raised", f"{name} went through")
                        self.assertIs(type(answers[name][1]), InvalidOperationError, f"{name} was answered by {answers[name][1]!r}")

                heard.clear()
                owner.Fire(owner.second)

                self.assertEqual(heard, ["other"], "the refused removal was made")
                self.assertFalse(owner.IsBusy(), "the owner is still busy once the invocation is over")

                for name, change in changes:
                    with self.subTest(after = name):
                        outcome: _Outcome = _outcome(change)

                        self.assertEqual(outcome[0], "returned", f"{name} is still refused once the invocation is over: {outcome[1]!r}")

class TestTheRecursiveEnumerationHandlerRaisesItsEvents(unittest.TestCase):
    """WinCopies.Collections.ObjectModel.Enumeration had no bench: when IEvent was removed, the module
    kept importing it, and only a checker saw it (Enumeration 9.2 §3.2). Its handlers reach the same
    managers, through the stopped event here.

    Writing these benches showed that no subscription went through: the handler took its monitor, then
    handed it to a with statement, which took it again, and Monitor refuses a busy monitor since
    654492f1. The subscription raised, and left the monitor busy, so that the handler refused every
    later call (Enumeration 9.3, fixed by d1257303). It showed too that RecursiveEnumerationHandler, the
    handler of the module that does not stack, did not implement AsStackHandler(), so that the checkers
    refused to build it (D-149). Its stacked view is now the one of the handlers of
    Enumeration.Recursive, built by the same updater."""

    def test_subscribing_leaves_the_handler_usable(self) -> None:
        for name, create in _RECURSIVE_HANDLERS:
            with self.subTest(handler = name):
                handler: RecursiveEnumerationHandlerBase[object, int, Any] = create(object())

                for event, subscribe in (("OnStarting", lambda: handler.OnStarting(lambda sender, args: False)), ("OnStopped", lambda: handler.OnStopped(lambda sender, args: False))):
                    outcome: _Outcome = _outcome(subscribe)

                    self.assertEqual(outcome[0], "returned", f"the subscription to {event} was refused: {outcome[1]!r}")

                self.assertEqual(_outcome(handler.OnStartingEnumeration), ("returned", True), "the handler refused to start after the subscriptions")
                self.assertEqual(_outcome(handler.OnStoppedEnumeration), ("returned", None), "the handler refused to stop after the subscriptions")

    def test_a_handler_of_the_stopped_event_is_called_with_the_sender_and_can_leave(self) -> None:
        for name, create in _RECURSIVE_HANDLERS:
            with self.subTest(handler = name):
                sender: object = object()
                handler: RecursiveEnumerationHandlerBase[object, int, Any] = create(sender)
                received: list[object] = []

                def handle(sender: object, args: None) -> bool:
                    received.append(sender)

                    return True

                self.assertEqual(_outcome(lambda: handler.OnStopped(handle))[0], "returned", "the subscription was refused")

                for _ in range(2): self.assertEqual(_outcome(handler.OnStoppedEnumeration), ("returned", None))

                self.assertEqual(len(received), 1, "the handler was not called once, or did not leave")
                self.assertIs(received[0], sender)

    def test_a_failing_handler_of_the_stopped_event_raises_the_group(self) -> None:
        for name, create in _RECURSIVE_HANDLERS:
            with self.subTest(handler = name):
                handler: RecursiveEnumerationHandlerBase[object, int, Any] = create(object())
                failure: ValueError = ValueError()

                def handle(sender: object, args: None) -> bool:
                    raise failure

                self.assertEqual(_outcome(lambda: handler.OnStopped(handle))[0], "returned", "the subscription was refused")

                outcome: _Outcome = _outcome(handler.OnStoppedEnumeration)

                self.assertEqual(outcome[0], "raised")
                self.assertIs(type(outcome[1]), InvocationExceptionGroup)
                self.assertEqual(cast(InvocationExceptionGroup[Exception], outcome[1]).exceptions, (failure,))

    def test_the_stack_handler_raises_the_events_of_the_handler(self) -> None:
        """RecursiveEnumerationHandler.AsStackHandler() (D-149): the stacked view is built once, gives the
        items as they are, and passes None as the cookie of each exit, which is what the handler receives
        when it does not stack."""

        handler: RecursiveEnumerationHandler[object, int] = RecursiveEnumerationHandler[object, int](object())
        received: list[tuple[str, object]] = []

        def entering(sender: object, args: EnteringLevelEventArgs[int]) -> bool:
            received.append(("entering", args.GetItem()))

            return False
        def exiting(sender: object, args: LevelChangedEventArgs[None]) -> bool:
            received.append(("exiting", args.GetItem()))

            return False

        handler.OnEnteringLevel(entering)
        handler.OnExitingLevel(exiting)

        stacked: object = _outcome(handler.AsStackHandler)[1]

        self.assertIsInstance(stacked, IRecursiveStackedEnumerationHandler, f"the handler gave {stacked!r} as its stacked view")

        view: IRecursiveStackedEnumerationHandler[int] = cast(IRecursiveStackedEnumerationHandler[int], stacked)

        self.assertIs(handler.AsStackHandler(), view, "the stacked view was built again")

        view.OnEnteringEnumerationLevel(5)
        view.OnExitingEnumerationLevel(5)

        self.assertEqual(received, [("entering", 5), ("exiting", None)])

def _runBench(bench: type[unittest.TestCase], name: str) -> unittest.TestResult:
    result: unittest.TestResult = unittest.TestResult()

    bench(name).run(result)

    return result

class TestTheEventBenchesCanFail(unittest.TestCase):
    """Each bench above, run against its defect rebuilt: green on the intact tree, red on the rebuilt
    one, and red on its assertions rather than on an error. The private classes of the module are
    reached through its namespace."""

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, patches: ReadOnlyArray[tuple[Any, dict[str, Any]]]) -> None:
        self.assertTrue(_runBench(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

        with ExitStack() as stack:
            for target, members in patches: stack.enter_context(mock.patch.multiple(target, **members))

            broken: unittest.TestResult = _runBench(bench, name)

        self.assertFalse(broken.wasSuccessful(), f"{name} did not fall on the rebuilt defect")
        self.assertEqual(broken.errors, [], f"{name} fell on an error rather than on its assertions")

    def test_the_group_benches_fall_when_the_managers_raise_as_the_loops_do(self) -> None:
        """As before 73c11a2c: the exception alone, or a plain ExceptionGroup of them all."""

        def default(self: Any) -> Any: return ExceptionGroupBuilder()

        provider: Any = vars(Event)["_ExceptionGroupBuilderProvider"]

        for bench, name in ((TestTheFailuresOfAnInvocationAreRaisedTogether, "test_a_single_failure_is_raised_in_a_group"),
                            (TestTheFailuresOfAnInvocationAreRaisedTogether, "test_the_failures_are_in_the_order_of_their_handlers"),
                            (TestTheFailuresOfAnInvocationAreRaisedTogether, "test_a_group_raised_by_a_handler_is_kept_whole"),
                            (TestACancellableEventStopsAtItsCancellation, "test_the_failures_before_the_cancellation_are_raised"),
                            (TestTheRecursiveEnumerationHandlerRaisesItsEvents, "test_a_failing_handler_of_the_stopped_event_raises_the_group")):
            with self.subTest(bench = name): self.__assertFalls(bench, name, ((provider, {"CreateExceptionGroupBuilder": default}),))

    def test_the_nesting_bench_falls_when_the_group_is_told_from_its_members(self) -> None:
        """As in a proposal of the fix (Enumeration 9.3): a single exception raised alone is put in a group,
        unless it is already a group, which is then raised as the whole set of failures."""

        def told(self: Any) -> None:
            exception: Exception|None = self.TryBuildGroup().TryGetValue()

            if exception is not None: raise exception if isinstance(exception, ExceptionGroup) else InvocationExceptionGroup[Exception]([exception])

        self.__assertFalls(TestTheFailuresOfAnInvocationAreRaisedTogether, "test_a_group_raised_by_a_handler_is_kept_whole", ((vars(Event)["_ExceptionGroupBuilder"], {"TryThrow": told}),))

    def test_the_failure_benches_fall_when_the_managers_stop_at_the_first_failure(self) -> None:
        """As before 92d6099d: the loops of the managers are not safe, and the first failure stops them."""

        def unsafeDo(items: Any, action: Any, safe: Any = False) -> Any: return DoForEachItem(items, action)
        def unsafeFor(items: Any, predicate: Any, safe: Any = False) -> Any: return ForEachItem(items, predicate)

        for bench, name in ((TestEveryHandlerIsCalledAfterAFailure, "test_every_handler_is_called_after_one_raised"),
                            (TestTheFailuresOfAnInvocationAreRaisedTogether, "test_the_handlers_that_asked_to_leave_are_removed_despite_a_failure")):
            with self.subTest(bench = name): self.__assertFalls(bench, name, ((Event, {"DoForEachItem": unsafeDo, "ForEachItem": unsafeFor}),))

    def test_the_subscription_bench_falls_when_the_removal_targets_the_handler(self) -> None:
        """As a removal by value would do: the first subscription of the handler goes, not the one that
        asked."""

        def byValue(self: Any, errored: bool) -> None:
            for node in getattr(self, "_ExceptionGroupBuilderProvider__nodes").AsGenerator():
                first: Any = node

                while first.GetPrevious() is not None: first = first.GetPrevious()

                while first.GetValue() is not node.GetValue(): first = first.GetNext()

                first.Remove()

        self.__assertFalls(TestAHandlerSaysWhetherItStays, "test_a_handler_subscribed_twice_leaves_by_the_subscription_that_asked", ((vars(Event)["_ExceptionGroupBuilderProvider"], {"Finalize": byValue}),))

    def test_the_interruption_bench_falls_when_the_loop_ends_only_on_a_normal_exit(self) -> None:
        """As before the review of 92d6099d (Enumeration 9.2 §3.3): the end of the loop, and so the
        removals, ran only when the loop ended normally."""

        def processSafe(func: Any, finalizer: Any) -> Any:
            provider: bool = isinstance(finalizer, IExceptionGroupBuilderProvider)
            exceptions: Any = finalizer.CreateExceptionGroupBuilder() if provider else ExceptionGroupBuilder()
            end: Any = finalizer.Finalize if provider else finalizer
            result: Any = func(exceptions.Push)

            if end is not None: end(exceptions.HasItems())

            exceptions.TryThrow()

            return result

        self.__assertFalls(TestAnInterruptionStopsTheInvocation, "test_the_handlers_that_asked_to_leave_are_removed_despite_an_interruption", ((Traversal, {"__ProcessSafe": processSafe}),))

    def test_the_cancellation_benches_fall_on_the_cancellable_manager_as_it_was(self) -> None:
        """As before b9d91626, the return value is read from the loop, which a cancellation by the last
        handler does not stop; and, for the second bench, as a manager that would not stop at the
        cancellation."""

        provider: Any = vars(Event)["_ExceptionGroupBuilderProvider"]

        def returnedByTheLoop(self: Any, sender: Any, args: Any, events: Any) -> bool:
            def process(event: Any) -> bool:
                if args.Processed(): return False

                if event.GetValue()(sender, args): nodes.Push(event)

                return True

            nodes: Any = Queue[Any]()

            return ForEachItem(events.AsIterable(), process, provider(nodes)) is not False
        def unstopped(self: Any, sender: Any, args: Any, events: Any) -> bool:
            def process(event: Any) -> bool:
                if event.GetValue()(sender, args): nodes.Push(event)

                return True

            nodes: Any = Queue[Any]()

            ForEachItem(events.AsIterable(), process, provider(nodes))

            return not args.Processed()

        for name, rebuilt in (("test_the_return_value_says_whether_the_event_is_cancelled", returnedByTheLoop),
                              ("test_the_handlers_after_the_cancellation_are_not_called", unstopped)):
            with self.subTest(bench = name): self.__assertFalls(TestACancellableEventStopsAtItsCancellation, name, ((CancellableEventManager, {"_InvokeEvents": rebuilt}),))

    def test_the_group_benches_fall_when_the_group_does_not_keep_its_type(self) -> None:
        """Without derive(), split() and subgroup() make plain groups; with the message in args, copy and
        pickle call __new__ with two arguments."""

        def withMessage(self: Any, exceptions: Any) -> None: ExceptionGroup.__init__(self, self.message, exceptions)

        for name, members in (("test_splitting_the_group_keeps_its_type", {"derive": ExceptionGroup.derive}),
                              ("test_except_star_keeps_its_type", {"derive": ExceptionGroup.derive}),
                              ("test_copying_and_pickling_keep_the_group", {"__init__": withMessage})):
            with self.subTest(bench = name): self.__assertFalls(TestTheInvocationGroup, name, ((InvocationExceptionGroup, members),))


    def test_the_recursive_handler_benches_fall_when_a_subscription_takes_the_monitor_twice(self) -> None:
        """As before d1257303: the subscription took the monitor, then entered it."""

        def twice(self: Any, eventManager: Any, handler: Any) -> Any:
            monitor: Any = getattr(self, "_RecursiveEnumerationHandlerBase__monitor")

            monitor.Initialize()

            with monitor: return eventManager.Add(handler)

        for name in ("test_subscribing_leaves_the_handler_usable", "test_a_handler_of_the_stopped_event_is_called_with_the_sender_and_can_leave"):
            with self.subTest(bench = name): self.__assertFalls(TestTheRecursiveEnumerationHandlerRaisesItsEvents, name, ((RecursiveEnumerationHandlerBase, {"_RecursiveEnumerationHandlerBase__OnEvent": twice}),))


    def test_the_stack_handler_bench_falls_without_the_stacked_view(self) -> None:
        """As before D-149 was fixed: AsStackHandler() is the abstract method of the interface, which
        returns None."""

        abstract: Any = vars(IRecursiveEnumerationHandler)["AsStackHandler"]

        self.__assertFalls(TestTheRecursiveEnumerationHandlerRaisesItsEvents, "test_the_stack_handler_raises_the_events_of_the_handler", ((RecursiveEnumerationHandler, {"AsStackHandler": abstract}),))

    def test_the_refusal_benches_fall_when_the_manager_does_not_take_its_monitor(self) -> None:
        """As before d8543a35: nothing tells that an invocation is in progress, and nothing is refused."""

        def untaken(monitor: Any, worker: Any, errorMessage: Any = None) -> Any: return worker()

        for name in ("test_a_change_from_a_handler_is_refused_before_it_is_made", "test_the_refusal_says_that_reentrancy_is_not_allowed",
                     "test_managers_that_share_a_monitor_refuse_each_other_during_an_invocation"):
            with self.subTest(bench = name): self.__assertFalls(TestAnInvocationRefusesChanges, name, ((Event, {"Process": untaken}),))

    def test_the_group_bench_falls_when_a_manager_looks_whether_it_is_empty_first(self) -> None:
        """A manager without handler would answer None to an invocation within the invocation of another
        manager of its group, instead of refusing it."""

        def emptyFirst(self: Any, sender: Any, args: Any) -> Any:
            return None if self.IsEmpty() else Process(getattr(self, "_EventManager__monitor"), lambda: self._InvokeEvents(sender, args, self._GetEvents()), ErrorMessages.ReentrancyNotAllowed)

        self.__assertFalls(TestAnInvocationRefusesChanges, "test_managers_that_share_a_monitor_refuse_each_other_during_an_invocation", ((EventManager, {"Invoke": emptyFirst}),))

    def test_the_release_bench_falls_when_a_failure_leaves_the_monitor_taken(self) -> None:
        """As a manager that would take its monitor without a with statement."""

        def unreleased(monitor: Any, worker: Any, errorMessage: Any = None) -> Any:
            monitor.ThrowIfBusy(errorMessage)
            monitor.Initialize()

            result: Any = worker()

            monitor.Dispose()

            return result

        self.__assertFalls(TestAnInvocationRefusesChanges, "test_the_manager_accepts_changes_again_once_the_invocation_is_over", ((Event, {"Process": unreleased}),))

    def test_the_message_bench_falls_on_the_name_of_the_member(self) -> None:
        """As before 91b7ac07: a string enum converts as the other enums do, to its name."""

        nameOf: Any = vars(IEquatableEnum)["ToString"]

        self.__assertFalls(TestAnInvocationRefusesChanges, "test_the_refusal_says_that_reentrancy_is_not_allowed", ((StrEnum, {"ToString": nameOf}),))

    def test_the_copy_bench_falls_when_the_group_is_subscripted_by_a_type_parameter(self) -> None:
        """As before d8543a35: the group of a manager was built by InvocationExceptionGroup[T](…)."""

        def subscripted[T: Exception](self: Any, items: Iterable[T]) -> Any: return InvocationExceptionGroup[T](CreateSequence(items))

        self.__assertFalls(TestTheInvocationGroup, "test_a_group_raised_by_a_manager_can_be_copied_and_pickled", ((vars(Event)["_ExceptionGroupBuilder"], {"_CreateList": subscripted}),))

    def test_the_list_bench_falls_when_the_group_keeps_the_list_of_the_caller(self) -> None:
        """As d8543a35 left it: the group was created through CreateSequence(), which keeps a sequence as it is."""

        self.__assertFalls(TestTheInvocationGroup, "test_a_group_created_from_a_list_does_not_depend_on_it", ((Event, {"CreateTuple": CreateSequence}),))

    def test_the_group_bench_falls_when_the_event_monitor_returns_the_subscription_of_the_manager(self) -> None:
        """As before 3813fa50: EventMonitor._AddHandler returned the subscription of the manager, whose
        removal asks the monitor of the manager alone."""

        def bare(self: Any, eventManager: Any, handler: Any) -> Any:
            self.AssertReentrancy()

            with self._GetMonitor(): return eventManager.Add(handler)

        self.__assertFalls(TestAnEventMonitorGuardsTheGroupOfItsManagers, "test_a_handler_cannot_change_the_group_during_an_invocation", ((EventMonitor, {"_AddHandler": bare}),))

    def test_the_group_bench_falls_when_the_managers_do_not_check_their_monitor(self) -> None:
        """As before d8543a35: a subscription and its removal did not check the monitor of the manager.
        SharedEventMonitor leaves the check to the managers."""

        subscription: Any = vars(Event)["_Event"]

        def add(self: Any, handler: Any) -> Any: return subscription(getattr(self, "_EventManager__cookies").AddLast(handler), getattr(self, "_EventManager__monitor"))
        def remove(self: Any) -> None: getattr(self, "_Event__node").Remove()

        self.__assertFalls(TestAnEventMonitorGuardsTheGroupOfItsManagers, "test_a_handler_cannot_change_the_group_during_an_invocation", ((EventManager, {"Add": add}), (subscription, {"Remove": remove})))
if __name__ == "__main__": unittest.main()