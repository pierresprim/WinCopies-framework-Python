"""
Unit tests for the invalidation of the enumerators of the linked lists. They cover the eight
enumerable types of WinCopies.Collections.Linked.Singly, the four lists and the four buffers, and
three full doubly linked lists: List and CountableList, of Linked.Doubly.Welded, and Tree, for its
flat enumeration only, since whether a write to a subtree invalidates the recursive enumerators of
its parent is deferred (T-24). The doubly linked lists joined when the invalidation was ported to
them, which fixed D-136: 5ca3868a gave them their hooks, d6dd67e8 their registries and the
registration of their node enumerators, 21794cce, d58f5035 and 4e3ae1c4 the eight points that
invalidate (Enumeration 8.2 §4.3), and 919864e2 registered the enumerators of their reversed views
with the registries of their source.

A write that changes a collection invalidates the enumerators running over it, those delivered by
its read-only view included, and does so before it writes; a write that writes nothing invalidates
nothing. The lists invalidate since 27603402, before writing since 084798ce; the buffers
register their enumerators since 280c1d1b, and their Move(), which rotates them, is a write since
0fcb3eef. An enumerator registers when it starts: one not yet started reads what the collection
holds at its start, and one that has ended is no longer registered (Enumeration 6.4 §2, 6.5 §2.5).
Neither can be invalidated, so the benches start every enumerator they invalidate.

An invalidated enumerator answers False to TryMoveNext() and says Invalidated in its status;
MoveNext() raises InvalidatedError, and so does the Python protocol (N6, Enumeration 6.1). The
enumerators read here are wrappers, the value enumerator over its node enumerator and the
enumerator of the read-only view over it: they have told so since Q12, their source's invalidation
reaching them through its notifier, where they used to raise from TryMoveNext() and end Faulted
(Enumeration 6.10 §1.3, 6.14). The doubly linked lists deliver their node enumerators as well,
which are read as they are.
"""

import inspect
import unittest

from collections.abc import Callable, Iterable, Iterator
from contextlib import ExitStack
from types import CodeType, FrameType
from typing import Any, cast
from unittest import mock

import WinCopies.Collections.Linked.Doubly.Core as Core
import WinCopies.Collections.Linked.Doubly.Welded as Welded
import WinCopies.Collections.Linked.Singly as Singly
import WinCopies.Collections.Linked.Singly.Buffer as Buffer
import WinCopies.Collections.Linked.Tree as Tree
import WinCopies.Collections.Registry.Collection as RegistryCollection

from WinCopies.Collections import EnumerationOrder
from WinCopies.Collections.Core import ICountable
from WinCopies.Collections.Enumeration.Abstraction import AbstractEnumeratorBase
from WinCopies.Collections.Enumeration.Core import IEnumerator
from WinCopies.Collections.Generation.Iteration import IIterator
from WinCopies.Collections.Linked.Doubly.Node import INode, DoublyLinkedNodeAbstract, DoublyLinkedNodeBase
from WinCopies.Collections.Linked.Doubly.Welded import IList, ICountableList
from WinCopies.Collections.Linked.Enumeration import GetValueEnumeratorFromNode
from WinCopies.Collections.Linked.Node import LinkedNodeAbstract
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Delegate import Converter, Function
from WinCopies.Typing.Discard import InvalidatedError

type _List = Singly.IEnumerableList[int]
type _Buffer = Buffer.IEnumerableBuffer[int]
type _Path = Converter[_List, IEnumerator[int]|None]

_HELD: ReadOnlyArray[int] = (1, 2, 3)

_LISTS: ReadOnlyArray[tuple[str, Converter[Iterable[int], _List]]] = (
    ("EnumerableQueue", Singly.EnumerableQueue[int]),
    ("EnumerableStack", Singly.EnumerableStack[int]),
    ("CountableEnumerableQueue", Singly.CountableEnumerableQueue[int]),
    ("CountableEnumerableStack", Singly.CountableEnumerableStack[int]))
_BUFFERS: ReadOnlyArray[tuple[str, Converter[Iterable[int], _Buffer]]] = (
    ("EnumerableBufferedQueue", Buffer.EnumerableBufferedQueue[int]),
    ("EnumerableBufferedStack", Buffer.EnumerableBufferedStack[int]),
    ("CountableEnumerableBufferedQueue", Buffer.CountableEnumerableBufferedQueue[int]),
    ("CountableEnumerableBufferedStack", Buffer.CountableEnumerableBufferedStack[int]))
_ENUMERABLES: ReadOnlyArray[tuple[str, Converter[Iterable[int], _List]]] = _LISTS + _BUFFERS

_PATHS: ReadOnlyArray[tuple[str, _Path]] = (
    ("the collection", lambda items: items.TryGetEnumerator()),
    ("its read-only view", lambda items: items.AsReadOnly().TryGetEnumerator()))
"""The two ways of obtaining an enumerator: from the collection, and from its read-only view, which
delegates to the collection."""

_WRITES: ReadOnlyArray[tuple[str, Callable[[_List], object]]] = (
    ("Push", lambda items: items.Push(7)),
    ("PushItems", lambda items: items.PushItems((7, 8))),
    ("PushRange", lambda items: items.PushRange((7, 8))),
    ("TryPop", lambda items: items.TryPop()),
    ("Clear", lambda items: items.Clear()))
_MOVES: ReadOnlyArray[tuple[str, Callable[[_Buffer], object]]] = (
    ("Move", lambda items: items.Move()),
    ("Move through the read-only view", lambda items: items.AsReadOnly().Move()))

_SELF_READINGS: ReadOnlyArray[tuple[str, Callable[[_List], object]]] = (
    ("PushItems", lambda items: items.PushItems(items.AsIterable())),
    ("PushRange", lambda items: items.PushRange(items.AsIterable())))
_SOURCE_WRITES: ReadOnlyArray[tuple[str, Callable[[_List, Iterable[int]], object]]] = (
    ("PushItems", lambda items, source: items.PushItems(source)),
    ("PushRange", lambda items, source: items.PushRange(source)))

def _read(enumerator: IEnumerator[int]) -> ReadOnlyArray[int]:
    read: list[int] = []

    while enumerator.MoveNext(): read.append(enumerator.GetCurrent())

    return tuple(read)

def _outcome(f: Function[object]) -> str:
    """What a call answers, or the name of what it raises."""

    try: return repr(f())
    except Exception as ex: return type(ex).__name__

def _status(enumerator: IEnumerator[object]) -> str:
    return f"{enumerator.GetStatus().GetState().name}/{enumerator.GetStatus().GetResult().name}"

class TestAWriteInvalidatesTheRunningEnumerators(unittest.TestCase):
    def __started(self, path: _Path, items: _List, steps: int) -> IEnumerator[int]:
        enumerator: IEnumerator[int]|None = path(items)

        if enumerator is None: self.fail("the collection gave no enumerator")

        for _ in range(steps): self.assertTrue(enumerator.MoveNext(), f"the enumerator ended before step {steps}")

        return enumerator

    def __assertInvalidates[T: _List](self, rows: ReadOnlyArray[tuple[str, Converter[Iterable[int], T]]], writes: ReadOnlyArray[tuple[str, Callable[[T], object]]]) -> None:
        for name, create in rows:
            for path, obtain in _PATHS:
                for label, write in writes:
                    for steps in range(1, len(_HELD) + 1):
                        with self.subTest(collection = name, enumerator = path, write = label, steps = steps):
                            items: T = create(_HELD)
                            enumerator: IEnumerator[int] = self.__started(obtain, items, steps)

                            write(items)

                            answered: str = _outcome(enumerator.TryMoveNext)

                            self.assertEqual((answered, _status(enumerator)), ("False", "Ended/Invalidated"), f"after {label} on the {name}, an enumerator from {path} stepped {steps} time(s) did not tell its invalidation (N6)")

                            with self.assertRaises(InvalidatedError, msg = f"{label} on the {name} left an enumerator from {path} running after {steps} step(s)"): enumerator.MoveNext()

    def __assertLeavesRunning[T: _List](self, rows: ReadOnlyArray[tuple[str, Converter[Iterable[int], T]]], writes: ReadOnlyArray[tuple[str, ReadOnlyArray[int], Callable[[T], object]]]) -> None:
        for name, create in rows:
            for path, obtain in _PATHS:
                for label, held, write in writes:
                    with self.subTest(collection = name, enumerator = path, write = label):
                        items: T = create(held)
                        expected: ReadOnlyArray[int] = tuple(items.AsIterable())
                        enumerator: IEnumerator[int] = self.__started(obtain, items, 1)
                        first: int = enumerator.GetCurrent()

                        write(items)

                        try: read: ReadOnlyArray[int] = (first,) + _read(enumerator)
                        except InvalidatedError: self.fail(f"{label} on the {name} invalidated an enumerator from {path}")

                        self.assertEqual(read, expected, f"after {label} on the {name}, an enumerator from {path} reads another sequence")

    def test_every_write_raises_at_the_next_step(self) -> None:
        """At every position of a running enumerator: on the first item, inside, on the last. The
        enumerator first answers False to TryMoveNext() and says Invalidated, then raises from
        MoveNext()."""

        self.__assertInvalidates(_ENUMERABLES, _WRITES)

    def test_move_raises_at_the_next_step(self) -> None:
        """Until 0fcb3eef, Move() rotated a buffer under a running enumerator without invalidating it.
        Since D-119 closed, the rotation rewrites two links, which the enumerator follows: over
        A → B → C, one on the first item stopped there, without raising, and one further on read A,
        B, C, A (Enumeration 6.4 §6.2). Move() through the read-only view rotates the buffer just as
        well."""

        self.__assertInvalidates(_BUFFERS, _MOVES)

    def test_a_write_that_writes_nothing_leaves_them_running(self) -> None:
        """PushItems and PushRange of an empty source on a collection that holds items, and Move() on a
        buffer of a single item, which answers False: nothing is written, so an enumerator started
        on the first item reads on to the end. A write that writes nothing on an empty collection
        cannot be observed so: no enumerator runs over an empty collection."""

        nothing: ReadOnlyArray[tuple[str, ReadOnlyArray[int], Callable[[_List], object]]] = (
            ("PushItems of an empty source", _HELD, lambda items: items.PushItems(())),
            ("PushRange of an empty source", _HELD, lambda items: items.PushRange(())))
        moves: ReadOnlyArray[tuple[str, ReadOnlyArray[int], Callable[[_Buffer], object]]] = tuple((f"{label} on a single item", (1,), move) for label, move in _MOVES)

        self.__assertLeavesRunning(_ENUMERABLES, nothing)
        self.__assertLeavesRunning(_BUFFERS, moves)

    def test_an_enumerator_started_while_the_source_is_read_raises_at_its_next_step(self) -> None:
        """PushItems and PushRange read their source, which can run consumer code, before they weld
        the chain they built: they invalidate once the first item is read, so that a source that reads
        the collection itself raises, then again just before the weld (8c7386cd). An enumerator that
        the source starts after its first item is reached by the write; it escaped it until then: on
        c7b93cf9, the 32 subtests fall, by assertion."""

        for name, create in _ENUMERABLES:
            for path, obtain in _PATHS:
                for label, write in _SOURCE_WRITES:
                    with self.subTest(collection = name, enumerator = path, write = label):
                        items: _List = create(_HELD)
                        started: list[IEnumerator[int]] = []

                        def source() -> Iterator[int]:
                            yield 7

                            started.append(self.__started(obtain, items, 1))

                            yield 8

                        write(items, source())

                        self.assertEqual(sorted(items.AsIterable()), [1, 2, 3, 7, 8], f"{label} on the {name} did not write its source")
                        self.assertEqual(len(started), 1, f"{label} on the {name} did not read its source once")
                        self.assertEqual((_outcome(started[0].TryMoveNext), _status(started[0])), ("False", "Ended/Invalidated"), f"{label} on the {name} left running an enumerator from {path} that its source started")

class TestASourceThatReadsTheCollectionItselfFails(unittest.TestCase):
    """PushItems or PushRange given the collection's own content: the first item read is about to be
    written, which invalidates the enumerator reading the source, so the source raises at its next
    step, and the write, which welds the items as a block once the source is spent, never happens.
    The lists doubled before 27603402, and the buffers before 280c1d1b. The indexable lists raise as
    well; until 8c7386cd, List.AddRange kept the item it had added, and a sized list did not raise but
    doubled (Enumeration 6.5 §2.5; TestAWriteReachesWhatItsConsumerCodeCreates, in
    Tests/Collections/Registry.py)."""

    def test_it_raises_and_leaves_the_collection_as_it_was(self) -> None:
        for name, create in _ENUMERABLES:
            for label, write in _SELF_READINGS:
                with self.subTest(collection = name, write = label):
                    items: _List = create((1, 2))
                    held: ReadOnlyArray[int] = tuple(items.AsIterable())

                    with self.assertRaises(InvalidatedError, msg = f"{label} of its own content on the {name} did not raise"): write(items)

                    self.assertEqual(tuple(items.AsIterable()), held, f"{label} of its own content changed the {name}")

                    if isinstance(items, ICountable): self.assertEqual(items.GetCount(), len(held), f"{label} of its own content changed the count of the {name}")

def _run(bench: type[unittest.TestCase], name: str) -> unittest.TestResult:
    result: unittest.TestResult = unittest.TestResult()

    bench(name).run(result)

    return result

def _nothing(self: Any) -> None: pass
def _unregistered(self: Any) -> IEnumerator[Any]: return GetValueEnumeratorFromNode(self._GetLinkedListCookie())

class TestTheInvalidationBenchesCanFail(unittest.TestCase):
    """The benches above, run against the defects they are meant to catch: green on the intact tree,
    red on the rebuilt one. A class is reached through its public name, or by name when private,
    and is the one that carries the attribute rebuilt."""

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, target: Any, rebuilt: dict[str, Any], create: bool = False) -> None:
        self.assertTrue(_run(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, create = create, **rebuilt): broken: unittest.TestResult = _run(bench, name)

        self.assertFalse(broken.wasSuccessful(), f"{name} did not fall on the rebuilt defect")

    def test_the_move_bench_falls_when_move_does_not_invalidate(self) -> None:
        """As until 0fcb3eef: BufferBase.Move() rotated the buffer without invalidating anything."""

        def silent(self: Any) -> bool|None:
            result: Any = self._IsFirstAlsoLast()

            if result is None: return None
            if result[1] is None: return False

            self._OnSetFirst(result[1], result[0])

            return True

        self.__assertFalls(TestAWriteInvalidatesTheRunningEnumerators, "test_move_raises_at_the_next_step", Buffer.BufferBase, {"Move": silent})

    def test_the_source_bench_falls_when_the_weld_does_not_invalidate(self) -> None:
        """As until 8c7386cd: _PushRange invalidated once the first item was read, and not again before
        the weld, so that an enumerator that the source started after its first item escaped the write.
        The calls of the hook from the closure that welds the chain are swallowed."""

        welding: frozenset[CodeType] = frozenset(code for code in _codes(getattr(Singly, "_IAdder")._PushRange.__code__) if code.co_name.endswith("__weld"))

        self.assertEqual(len(welding), 1, "the closure that welds the chain was not found")

        hook: Callable[[Any], None] = getattr(RegistryCollection.IManagedCollectionBase, "_InvalidateViews")

        self.__assertFalls(TestAWriteInvalidatesTheRunningEnumerators, "test_an_enumerator_started_while_the_source_is_read_raises_at_its_next_step", RegistryCollection.IManagedCollectionBase, {"_InvalidateViews": _swallowing(hook, welding)})

    def test_the_benches_fall_when_a_class_ahead_of_the_managed_interface_shadows_it(self) -> None:
        """The condition of Enumeration 6.6 §2.3, held on behaviour rather than on the order of
        resolution: _InvalidateViews() and TryGetEnumerator() are provided by the managed interfaces,
        which come last among the bases of the concrete types, so a class ahead of them that
        defines either shadows them (the trap of _CanInvalidate, Enumeration 5). ListBase comes
        ahead in all eight types, BufferBase and EnumerableBufferAbstract in the four buffers.
        EnumerableBufferAbstract built its enumerators without registering them from 27603402
        until 280c1d1b. Each class is given each rebuilt member alone."""

        rebuilt: ReadOnlyArray[tuple[str, type, str, Any]] = (
            ("ListBase", Singly.ListBase, "_InvalidateViews", _nothing),
            ("BufferBase", Buffer.BufferBase, "_InvalidateViews", _nothing),
            ("ListBase", Singly.ListBase, "TryGetEnumerator", _unregistered),
            ("EnumerableBufferAbstract", Buffer.EnumerableBufferAbstract, "TryGetEnumerator", _unregistered))
        benches: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = (
            (TestAWriteInvalidatesTheRunningEnumerators, "test_every_write_raises_at_the_next_step"),
            (TestAWriteInvalidatesTheRunningEnumerators, "test_move_raises_at_the_next_step"),
            (TestASourceThatReadsTheCollectionItselfFails, "test_it_raises_and_leaves_the_collection_as_it_was"))

        for base, target, member, substitute in rebuilt:
            for bench, name in benches:
                with self.subTest(base = base, member = member, bench = name): self.__assertFalls(bench, name, target, {member: substitute}, create = not hasattr(target, member))

    def test_the_no_write_bench_falls_when_a_write_invalidates_before_knowing(self) -> None:
        """A write that invalidates before it knows whether it will write: _IAdder._PushRange(), which
        carries PushItems and PushRange in all eight types, invalidating before it reads its
        source, and BufferBase.Move() before it checks that the buffer holds two items."""

        adder: type = getattr(Singly, "_IAdder")
        pushRange: Callable[[Any, Iterable[Any], Any, bool], bool] = getattr(adder, "_PushRange")
        move: Callable[[Any], bool|None] = getattr(Buffer.BufferBase, "Move")

        def eagerPushRange(self: Any, items: Iterable[Any], weld: Any, range: bool) -> bool:
            self._InvalidateViews()

            return pushRange(self, items, weld, range)

        def eagerMove(self: Any) -> bool|None:
            self._InvalidateViews()

            return move(self)

        for name, target, member, substitute in (("_IAdder", adder, "_PushRange", eagerPushRange), ("BufferBase", Buffer.BufferBase, "Move", eagerMove)):
            with self.subTest(base = name, member = member): self.__assertFalls(TestAWriteInvalidatesTheRunningEnumerators, "test_a_write_that_writes_nothing_leaves_them_running", target, {member: substitute})

    def test_the_benches_fall_on_the_wrapper_before_q12(self) -> None:
        """Until Q12, a wrapper stepped with its source's MoveNext() and subscribed to nothing, so it
        raised InvalidatedError from TryMoveNext() rather than answering False (Enumeration 6.10
        §1.3). Both paths read a wrapper: the value enumerator, and the enumerator of the view."""

        def stepping(self: Any) -> bool: return cast(bool, self._GetContainer().MoveNext())
        def unsubscribed(self: Any) -> None: return None

        for name in ("test_every_write_raises_at_the_next_step", "test_move_raises_at_the_next_step"):
            with self.subTest(bench = name): self.__assertFalls(TestAWriteInvalidatesTheRunningEnumerators, name, AbstractEnumeratorBase, {"_MoveNextOverride": stepping, "_GetNotifier": unsubscribed})

type _Welded = IList[int]|ICountableList[int]
type _Doubly = _Welded|Tree.Tree[int]
type _Surface[T] = Converter[T, IEnumerator[object]|None]
type _Write[T] = tuple[str, ReadOnlyArray[int], ReadOnlyArray[int], Callable[[T], object]]
"""A write: its label, the invalidation points that it goes through (Enumeration 8.2 §4.3), as
measured, which only the controls read, what the collection holds before it, and the write."""

_WELDED: ReadOnlyArray[tuple[str, Converter[Iterable[int], _Welded]]] = (("List", Welded.List[int]), ("CountableList", Welded.CountableList[int]))
_TREES: ReadOnlyArray[tuple[str, Converter[Iterable[int], Tree.Tree[int]]]] = (("Tree", Tree.Tree[int]),)
_DOUBLY: ReadOnlyArray[tuple[str, Converter[Iterable[int], _Doubly]]] = _WELDED + _TREES

def _reversed(obtain: _Surface[_Welded]) -> _Surface[_Welded]:
    return lambda items: obtain(items.AsReversed())

_COMMON_PATHS: ReadOnlyArray[tuple[str, _Surface[_Doubly]]] = (
    ("TryGetEnumerator()", lambda items: items.TryGetEnumerator()),
    ("TryGetNodeEnumerator()", lambda items: items.TryGetNodeEnumerator()),
    ("TryGetResumableNodeEnumerator()", lambda items: items.TryGetResumableNodeEnumerator()),
    ("AsNodeEnumerable()", lambda items: items.AsNodeEnumerable().TryGetEnumerator()),
    ("AsReadOnly()", lambda items: items.AsReadOnly().TryGetEnumerator()))
"""The paths to an enumerator that the three types have, a view being asked for its enumerator."""
_CURSOR_PATHS: ReadOnlyArray[tuple[str, _Surface[_Welded]]] = (
    ("AsQueuedCursor()", lambda items: items.AsQueuedCursor().TryGetEnumerator()),
    ("AsStackedCursor()", lambda items: items.AsStackedCursor().TryGetEnumerator()))
_REVERSED_PATHS: ReadOnlyArray[tuple[str, _Surface[_Welded]]] = (*((f"AsReversed().{path}", _reversed(obtain)) for path, obtain in _COMMON_PATHS + _CURSOR_PATHS), ("AsReadOnly().AsReversed()", lambda items: items.AsReadOnly().AsReversed().TryGetEnumerator()))
_WELDED_PATHS: ReadOnlyArray[tuple[str, _Surface[_Welded]]] = _COMMON_PATHS + _CURSOR_PATHS + _REVERSED_PATHS
_WRITE_PATH: ReadOnlyArray[tuple[str, _Surface[_Doubly]]] = _COMMON_PATHS[:1]
"""The path that the write benches read; the paths are benched by test_every_path_is_invalidated."""

def _node(items: _Doubly, index: int) -> INode[int]:
    node: INode[int]|None = items.GetFirstNode()

    for _ in range(index): node = None if node is None else node.GetNext()

    if node is None: raise IndexError(f"the collection has no node {index}")

    return node
def _linked(items: _Doubly, index: int) -> DoublyLinkedNodeAbstract[int, Any, Any, Any]:
    """The node, as the class that carries SetPreviousItems() and SetNextItems(), which no interface
    declares."""

    return cast(DoublyLinkedNodeAbstract[int, Any, Any, Any], _node(items, index))

_CLEAR: _Write[_Doubly] = ("Clear()", (2,), _HELD, lambda items: items.Clear())
_SET_VALUE: _Write[_Doubly] = ("SetValue(9) on the second node", (8,), _HELD, lambda items: _node(items, 1).SetValue(9))

_LIST_WRITES: ReadOnlyArray[_Write[_Doubly]] = (
    ("AddFirst(9)", (3,), _HELD, lambda items: items.AddFirst(9)),
    ("AddLast(9)", (4,), _HELD, lambda items: items.AddLast(9)),
    ("AddLastItems((8, 9))", (4,), _HELD, lambda items: items.AddLastItems((8, 9))),
    ("AddFirstItems((8, 9))", (3, 4), _HELD, lambda items: items.AddFirstItems((8, 9))),
    ("TryRemoveFirst() on a single item", (2,), (1,), lambda items: items.TryRemoveFirst()),
    ("TryRemoveFirst()", (5,), _HELD, lambda items: items.TryRemoveFirst()),
    ("TryRemoveLast()", (5,), _HELD, lambda items: items.TryRemoveLast()),
    _CLEAR)
_NODE_WRITES: ReadOnlyArray[_Write[_Doubly]] = (
    ("SetPrevious(9) on the first node", (3,), _HELD, lambda items: _node(items, 0).SetPrevious(9)),
    ("SetPrevious(9) on the second node", (3,), _HELD, lambda items: _node(items, 1).SetPrevious(9)),
    ("SetNext(9) on the second node", (4,), _HELD, lambda items: _node(items, 1).SetNext(9)),
    ("SetNext(9) on the last node", (4,), _HELD, lambda items: _node(items, 2).SetNext(9)),
    ("SetPreviousItems((8, 9)) on the second node", (3, 4), _HELD, lambda items: _linked(items, 1).SetPreviousItems((8, 9))),
    ("SetNextItems((8, 9)) on the second node", (4,), _HELD, lambda items: _linked(items, 1).SetNextItems((8, 9))),
    _SET_VALUE,
    ("Remove() on the second node", (5,), _HELD, lambda items: _node(items, 1).Remove()),
    ("Remove() on a single node", (2,), (1,), lambda items: _node(items, 0).Remove()),
    ("TryMoveToTop() on the second node", (5,), _HELD, lambda items: _node(items, 1).TryMoveToTop()),
    ("TryMoveToTop() on the last node", (5,), _HELD, lambda items: _node(items, 2).TryMoveToTop()),
    ("TryMoveToBottom() on the second node", (5,), _HELD, lambda items: _node(items, 1).TryMoveToBottom()),
    ("RemoveRangeBefore(False) on the second node", (6,), _HELD, lambda items: _node(items, 1).RemoveRangeBefore(False)),
    ("RemoveRangeBefore(False) on the third of four nodes", (6,), (1, 2, 3, 4), lambda items: _node(items, 2).RemoveRangeBefore(False)),
    ("RemoveRangeBefore(True) on the second node", (6,), _HELD, lambda items: _node(items, 1).RemoveRangeBefore(True)),
    ("RemoveRangeBefore(True) on the first node", (5,), _HELD, lambda items: _node(items, 0).RemoveRangeBefore(True)),
    ("RemoveRangeAfter(False) on the second node", (7,), _HELD, lambda items: _node(items, 1).RemoveRangeAfter(False)),
    ("RemoveRangeAfter(True) on the second node", (7,), _HELD, lambda items: _node(items, 1).RemoveRangeAfter(True)),
    ("RemoveRangeAfter(True) on the last node", (5,), _HELD, lambda items: _node(items, 2).RemoveRangeAfter(True)))
def _twoSteps(generator: IIterator[Any]) -> object:
    """Two steps of AsGenerator() or AsNodeGenerator(), which remove the node they yielded when they are
    asked for the next one: the second step removes the first node."""

    steps: Iterator[Any] = generator.Include(lambda _: True)

    next(steps)

    return next(steps)

_CONSUMING_WRITES: ReadOnlyArray[_Write[_Doubly]] = (
    ("a step of AsQueuedGenerator()", (5,), _HELD, lambda items: next(items.AsQueuedGenerator())),
    ("a step of AsStackedGenerator()", (5,), _HELD, lambda items: next(items.AsStackedGenerator())),
    ("two steps of AsGenerator()", (5,), _HELD, lambda items: _twoSteps(items.AsGenerator())),
    ("two steps of AsNodeGenerator()", (5,), _HELD, lambda items: _twoSteps(items.AsNodeGenerator())))
_VIEW_WRITES: ReadOnlyArray[_Write[_Welded]] = (
    ("AsReversed().AddFirst(9)", (4,), _HELD, lambda items: items.AsReversed().AddFirst(9)),
    ("AsReversed().AddLast(9)", (3,), _HELD, lambda items: items.AsReversed().AddLast(9)),
    ("AsReversed().TryRemoveFirst()", (5,), _HELD, lambda items: items.AsReversed().TryRemoveFirst()),
    ("AsReversed().Clear()", (2,), _HELD, lambda items: items.AsReversed().Clear()),
    ("AsQueuedCursor().Push(9)", (4,), _HELD, lambda items: items.AsQueuedCursor().Push(9)),
    ("AsQueuedCursor().TryPop()", (5,), _HELD, lambda items: items.AsQueuedCursor().TryPop()),
    ("AsQueuedCursor().Clear()", (2,), _HELD, lambda items: items.AsQueuedCursor().Clear()),
    ("AsStackedCursor().Push(9)", (3,), _HELD, lambda items: items.AsStackedCursor().Push(9)),
    ("AsStackedCursor().TryPop()", (5,), _HELD, lambda items: items.AsStackedCursor().TryPop()))
_NO_WRITES: ReadOnlyArray[tuple[str, Callable[[_Doubly], object]]] = (
    ("AddLastItems(())", lambda items: items.AddLastItems(())),
    ("TryMoveToTop() on the first node", lambda items: _node(items, 0).TryMoveToTop()),
    ("TryMoveToBottom() on the last node", lambda items: _node(items, 2).TryMoveToBottom()),
    ("RemoveRangeBefore(False) on the first node", lambda items: _node(items, 0).RemoveRangeBefore(False)),
    ("RemoveRangeAfter(False) on the last node", lambda items: _node(items, 2).RemoveRangeAfter(False)))

_READS: ReadOnlyArray[tuple[str, Callable[[IEnumerator[object]], object], str]] = (
    ("TryMoveNext()", lambda enumerator: enumerator.TryMoveNext(), "False"),
    ("MoveNext()", lambda enumerator: enumerator.MoveNext(), "InvalidatedError"),
    ("the Python protocol", lambda enumerator: next(enumerator.AsIterator()), "InvalidatedError"))

def _value(current: object) -> object:
    """The value read: a node enumerator yields nodes, whose value is read."""

    return cast(INode[object], current).GetValue() if isinstance(current, INode) else current
def _values(enumerator: IEnumerator[object]) -> ReadOnlyArray[object]:
    read: list[object] = []

    while enumerator.MoveNext(): read.append(_value(enumerator.GetCurrent()))

    return tuple(read)

class TestAWriteInvalidatesTheRunningEnumeratorsOfADoublyLinkedList(unittest.TestCase):
    """List and CountableList, and Tree for its flat enumeration. The writes are those of the coverage
    probe of the port (Enumeration 8.5 §7), through the collection, its nodes, its reversed view and
    its cursors, and its consuming generators. The write benches read the value enumerator of the
    collection, and the paths are benched with two writes, which reach the registries one through
    the hook of the inner list, the other through the hook of the node. A node enumerator yields
    nodes, whose values are read."""

    def __started[T](self, obtain: _Surface[T], items: T, steps: int) -> IEnumerator[object]:
        enumerator: IEnumerator[object]|None = obtain(items)

        if enumerator is None: self.fail("the collection gave no enumerator")

        for _ in range(steps): self.assertTrue(enumerator.MoveNext(), f"the enumerator ended before step {steps}")

        return enumerator

    def __assertInvalidates[T: _Doubly](self, rows: ReadOnlyArray[tuple[str, Converter[Iterable[int], T]]], paths: ReadOnlyArray[tuple[str, _Surface[T]]], writes: ReadOnlyArray[_Write[T]]) -> None:
        for name, create in rows:
            for path, obtain in paths:
                for label, _, held, write in writes:
                    for steps in range(1, len(held) + 1):
                        with self.subTest(collection = name, enumerator = path, write = label, steps = steps):
                            items: T = create(held)
                            enumerator: IEnumerator[object] = self.__started(obtain, items, steps)

                            write(items)

                            answered: str = _outcome(enumerator.TryMoveNext)

                            self.assertEqual((answered, _status(enumerator)), ("False", "Ended/Invalidated"), f"after {label} on the {name}, an enumerator from {path} stepped {steps} time(s) did not tell its invalidation (N6)")

                            with self.assertRaises(InvalidatedError, msg = f"{label} on the {name} left an enumerator from {path} running after {steps} step(s)"): enumerator.MoveNext()

    def __assertTellsIt[T: _Doubly](self, rows: ReadOnlyArray[tuple[str, Converter[Iterable[int], T]]], paths: ReadOnlyArray[tuple[str, _Surface[T]]]) -> None:
        for name, create in rows:
            for path, obtain in paths:
                for read, call, outcome in _READS:
                    with self.subTest(collection = name, enumerator = path, read = read):
                        items: T = create(_HELD)
                        enumerator: IEnumerator[object] = self.__started(obtain, items, 1)

                        items.AddLast(9)

                        answered: str = _outcome(lambda: call(enumerator))

                        self.assertEqual((answered, _status(enumerator)), (outcome, "Ended/Invalidated"), f"after AddLast(9) on the {name}, {read} on an enumerator from {path} did not tell its invalidation (N6)")

    def __assertLeavesRunning[T: _Doubly](self, rows: ReadOnlyArray[tuple[str, Converter[Iterable[int], T]]], paths: ReadOnlyArray[tuple[str, _Surface[T]]]) -> None:
        for name, create in rows:
            for path, obtain in paths:
                for label, write in _NO_WRITES:
                    with self.subTest(collection = name, enumerator = path, write = label):
                        items: T = create(_HELD)
                        expected: ReadOnlyArray[object] = _values(self.__started(obtain, items, 0))
                        enumerator: IEnumerator[object] = self.__started(obtain, items, 1)
                        first: object = _value(enumerator.GetCurrent())

                        write(items)

                        try: read: ReadOnlyArray[object] = (first,) + _values(enumerator)
                        except InvalidatedError: self.fail(f"{label} on the {name} invalidated an enumerator from {path}")

                        self.assertEqual(read, expected, f"after {label} on the {name}, an enumerator from {path} reads another sequence")

    def test_every_effective_write_raises_at_the_next_step(self) -> None:
        """Every write that changes the collection, through the collection or through one of its nodes,
        at every position of a running enumerator: on the first item, inside, on the last. As on
        the singly linked lists, the enumerator first answers False to TryMoveNext() and says
        Invalidated, then raises from MoveNext(). An addition to an empty collection writes too, but
        cannot be observed so: no enumerator runs over an empty collection. So point 1,
        ListBase._AddNode(), which only adds to an empty list, is reached by none of the writes
        benched here."""

        self.__assertInvalidates(_DOUBLY, _WRITE_PATH, _LIST_WRITES + _NODE_WRITES)

    def test_a_write_through_a_reversed_view_or_a_cursor_raises_at_the_next_step(self) -> None:
        """The reversed view and the cursors write through the list, whose enumerators they thus
        invalidate. The writes through a node are benched with those of the collection."""

        self.__assertInvalidates(_WELDED, _WRITE_PATH, _VIEW_WRITES)

    def test_a_consuming_generator_raises_the_others_at_their_next_step(self) -> None:
        """A step of AsQueuedGenerator() or AsStackedGenerator() removes the head or the tail, and the
        second step of AsGenerator() or AsNodeGenerator() removes the node yielded by the first:
        each removal invalidates the enumerators running over the collection (Q5, Enumeration 8.2
        §2). Nothing is asserted about the generators themselves. The first two reread the head or
        the tail at each step, so that no write makes what they yield wrong, and are left
        uninvalidated until T-23 gives them an optional invalidation (Enumeration 8.2 §2.2); the
        other two keep a position, and whether they are invalidated is Q5bis, left to T-23 as well
        (Enumeration 8.2 §2.3)."""

        self.__assertInvalidates(_DOUBLY, _WRITE_PATH, _CONSUMING_WRITES)

    def test_every_path_is_invalidated(self) -> None:
        """Every path to an enumerator: from the collection, its node enumerable, its read-only view and
        its cursors; for the welded lists, the same from their reversed view, and the reversed view
        of their read-only view. Each either registers its enumerator with the registries of the
        collection, since d6dd67e8, or delegates to a path that does (Enumeration 8.2 §4.2). The
        reversed views register with the registries of their source since 919864e2: before, a
        write left their enumerators running. Clear() reaches the registries through the hook of
        the inner list, SetValue() through that of the node."""

        self.__assertInvalidates(_WELDED, _WELDED_PATHS, (_CLEAR, _SET_VALUE))
        self.__assertInvalidates(_TREES, _COMMON_PATHS, (_CLEAR, _SET_VALUE))

    def test_each_read_tells_the_invalidation(self) -> None:
        """N6 (Enumeration 6.1), each read made first after the write, on an enumerator of its own:
        TryMoveNext() answers False, MoveNext() raises InvalidatedError, and so does the Python
        protocol, next() on AsIterator(). The status says Invalidated after each."""

        self.__assertTellsIt(_WELDED, _WELDED_PATHS)
        self.__assertTellsIt(_TREES, _COMMON_PATHS)

    def test_a_write_that_writes_nothing_leaves_them_running(self) -> None:
        """AddLastItems() of an empty source, TryMoveToTop() on the first node and TryMoveToBottom() on
        the last, which answer None, RemoveRangeBefore(False) on the first node and
        RemoveRangeAfter(False) on the last: nothing is written, so an enumerator started on the
        first item reads on to the end, as an enumerator from the same path reads the collection.
        TryRemoveFirst() and Clear() on an empty collection write nothing either, but cannot be
        observed so."""

        self.__assertLeavesRunning(_WELDED, _WELDED_PATHS)
        self.__assertLeavesRunning(_TREES, _COMMON_PATHS)

_INNER_LISTS: ReadOnlyArray[type] = (getattr(Welded, "_List"), getattr(Welded, "_CountableInnerListBase"), getattr(Tree, "_Tree"))
_POINTS: dict[int, tuple[ReadOnlyArray[type], CodeType]] = {
    2: (_INNER_LISTS, getattr(Core.ListBase, "Clear").__code__),
    3: ((DoublyLinkedNodeBase,), getattr(DoublyLinkedNodeAbstract, "_SetPreviousNode").__code__),
    4: ((DoublyLinkedNodeBase,), getattr(DoublyLinkedNodeAbstract, "_SetNextNode").__code__),
    5: ((DoublyLinkedNodeBase,), getattr(DoublyLinkedNodeAbstract, "_Remove").__code__),
    6: ((DoublyLinkedNodeBase,), getattr(DoublyLinkedNodeAbstract, "RemoveRangeBefore").__code__),
    7: ((DoublyLinkedNodeBase,), getattr(DoublyLinkedNodeAbstract, "RemoveRangeAfter").__code__),
    8: ((DoublyLinkedNodeBase,), getattr(LinkedNodeAbstract, "SetValue").__code__)}
"""The points of Enumeration 8.2 §4.3 that the benched writes reach: the classes whose hook the
point calls, and the code of its method."""

def _codes(code: CodeType) -> frozenset[CodeType]:
    """A code, and those of the functions nested in it, which its constants hold."""

    return frozenset((code,)).union(*(_codes(constant) for constant in code.co_consts if isinstance(constant, CodeType)))

def _caller() -> CodeType|None:
    """The code of the function that called the one calling this, or None without stack frames."""

    frame: FrameType|None = inspect.currentframe()

    try:
        for _ in range(2): frame = None if frame is None else frame.f_back

        return None if frame is None else frame.f_code
    finally: del frame

def _swallowing(hook: Callable[[Any], None], codes: frozenset[CodeType]) -> Callable[[Any], None]:
    def swallowing(self: Any) -> None:
        if _caller() not in codes: hook(self)

    return swallowing

def _neutralized(points: ReadOnlyArray[int]) -> ReadOnlyArray[tuple[type, dict[str, Any]]]:
    """The hooks rebuilt to swallow the calls of the given points, and only theirs."""

    swallowed: dict[type, frozenset[CodeType]] = {}

    for point in points:
        owners, code = _POINTS[point]

        for owner in owners: swallowed[owner] = swallowed.get(owner, frozenset()) | _codes(code)

    return tuple((owner, {"_InvalidateViews": _swallowing(getattr(owner, "_InvalidateViews"), codes)}) for owner, codes in swallowed.items())

def _caught(rows: ReadOnlyArray[tuple[str, object]], writes: ReadOnlyArray[_Write[Any]], points: ReadOnlyArray[int]) -> frozenset[tuple[object, ...]]:
    """The subtests of a write bench that the given points neutralized must make fall: those of the
    writes that go through none but these points."""

    return frozenset((name, label, steps) for name, _ in rows for label, through, held, _ in writes if set(through) <= set(points) for steps in range(1, len(held) + 1))

def _fallen(result: unittest.TestResult, keys: ReadOnlyArray[str]) -> frozenset[tuple[object, ...]]:
    """The given parameters of the subtests that failed, which a subtest carries."""

    return frozenset(tuple(getattr(test, "params")[key] for key in keys) for test, _ in result.failures)

class TestTheDoublyLinkedInvalidationBenchesCanFail(unittest.TestCase):
    """The benches of the doubly linked lists, run against the defects they are meant to catch: green
    on the intact tree, red on the rebuilt one, on their assertions rather than on an error, and
    red only where the defect lies, as the parameters of their failed subtests tell. A class is
    reached by name when private."""

    def __assertFallsOn(self, name: str, keys: ReadOnlyArray[str], expected: frozenset[tuple[object, ...]], rebuilt: ReadOnlyArray[tuple[Any, dict[str, Any]]]) -> None:
        with ExitStack() as patches:
            for target, members in rebuilt: patches.enter_context(mock.patch.multiple(target, **members))

            broken: unittest.TestResult = _run(TestAWriteInvalidatesTheRunningEnumeratorsOfADoublyLinkedList, name)

        self.assertEqual(broken.errors, [], f"{name} fell on an error rather than on its assertions")
        self.assertEqual(_fallen(broken, keys), expected, f"{name} did not fall where the rebuilt defect lies, and only there")

    def __assertPasses(self, names: ReadOnlyArray[str]) -> None:
        for name in names: self.assertTrue(_run(TestAWriteInvalidatesTheRunningEnumeratorsOfADoublyLinkedList, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

    def test_each_invalidation_point_is_caught_by_the_writes_that_go_through_it(self) -> None:
        """Enumeration 8.2 §4.3, one point at a time: with a point neutralized, the write benches fall
        for the writes that go through it, at every position, and for them alone. Neutralizing the
        hooks outright would make them all fall at once, which would not show that each point is
        benched. So the hook stays, and swallows only the calls that come from the method of the
        point, told by the code object of its caller, a function nested in the method counting as
        the method: whenFirst() in _Remove(). The hook of the node serves points 3 to 8; those of
        the three inner lists serve point 2, and receive from the hook of the node the calls of the
        others, which they let through. AddFirstItems() and SetPreviousItems() write an element
        through point 3, then one through point 4, which still invalidates when point 3 is
        neutralized, and the reverse: neither falls under one point alone, and both fall under the
        two. Point 1, ListBase._AddNode(), only adds to an empty list, over which no enumerator
        runs: no benched write goes through it, and it has no control.

        The caller is read in its stack frame, which is a property of CPython: inspect.currentframe()
        returns None in an implementation without stack frames (Python documentation, inspect, The
        interpreter stack, CPython implementation detail), and co_consts, which holds the nested
        functions, belongs to the code objects, which the Language Reference lists among the
        internal types, whose definitions may change with the interpreter (3.2, The standard type
        hierarchy, Internal types). Without stack frames, the hooks swallow nothing, and the
        control falls."""

        benches: ReadOnlyArray[tuple[str, ReadOnlyArray[tuple[str, object]], ReadOnlyArray[_Write[Any]]]] = (
            ("test_every_effective_write_raises_at_the_next_step", _DOUBLY, _LIST_WRITES + _NODE_WRITES),
            ("test_a_write_through_a_reversed_view_or_a_cursor_raises_at_the_next_step", _WELDED, _VIEW_WRITES),
            ("test_a_consuming_generator_raises_the_others_at_their_next_step", _DOUBLY, _CONSUMING_WRITES))

        self.__assertPasses(tuple(name for name, _, _ in benches))

        for points in ((2,), (3,), (4,), (5,), (6,), (7,), (8,), (3, 4)):
            self.assertTrue(any(_caught(rows, writes, points) for _, rows, writes in benches), f"no benched write goes through point(s) {points} alone")

            for name, rows, writes in benches:
                with self.subTest(points = points, bench = name): self.__assertFallsOn(name, ("collection", "write", "steps"), _caught(rows, writes, points), _neutralized(points))

    def test_the_path_benches_fall_on_the_paths_that_do_not_register(self) -> None:
        """The lists, as before d6dd67e8, and the reversed views, as before 919864e2, building their
        enumerators without registering them: the path benches fall on the paths of the lists and
        of the tree in the first case, on the eight paths of the reversed views in the second, and
        only there. The methods that register are rebuilt, each where it is defined."""

        def values(self: Any) -> Any: return GetValueEnumeratorFromNode(self._GetNodeCookie().GetEnumerableLinkedListCookie(), EnumerationOrder.LIFO)
        def nodes(self: Any) -> Any: return self._GetNodeEnumerator(self._GetNodeCookie().GetLinkedListCookie())
        def resumable(self: Any) -> Any: return self._GetResumableNodeEnumerator(self._GetNodeCookie().GetLinkedListCookie())

        unregistered: dict[str, Any] = {"TryGetNodeEnumerator": nodes, "TryGetResumableNodeEnumerator": resumable}
        rebuilt: ReadOnlyArray[tuple[str, ReadOnlyArray[tuple[Any, dict[str, Any]]], frozenset[tuple[object, ...]]]] = (
            ("the lists", ((getattr(Welded, "_Enumerable"), unregistered),), frozenset((name, path) for name, _ in _WELDED for path, _ in _COMMON_PATHS + _CURSOR_PATHS) | frozenset((name, path) for name, _ in _TREES for path, _ in _COMMON_PATHS)),
            ("the reversed views", ((getattr(Welded, "_ReversedReadOnlyListAbstract"), {"TryGetEnumerator": values}), (getattr(Welded, "_ReversedListBase"), unregistered)), frozenset((name, path) for name, _ in _WELDED for path, _ in _REVERSED_PATHS)))
        benches: ReadOnlyArray[str] = ("test_every_path_is_invalidated", "test_each_read_tells_the_invalidation")

        self.__assertPasses(benches)

        for enumerators, members, expected in rebuilt:
            for name in benches:
                with self.subTest(enumerators = enumerators, bench = name): self.__assertFallsOn(name, ("collection", "enumerator"), expected, members)

    def test_the_no_write_bench_falls_when_a_node_invalidates_before_knowing(self) -> None:
        """A node that invalidates before it knows whether it will write: the moves before checking
        that the node is not already at the end, the range removals before checking that there is a
        range. The no-write bench falls for these writes, and for them alone. AddLastItems() of an
        empty source has no hook of its own that it could call early, since it writes through the
        points: it has no counterpart here."""

        def eager(write: Callable[..., Any]) -> Callable[..., Any]:
            def eager(self: Any, *args: Any) -> Any:
                self._InvalidateViews()

                return write(self, *args)

            return eager

        rebuilt: ReadOnlyArray[tuple[str, type, ReadOnlyArray[str], ReadOnlyArray[str]]] = (
            ("the moves", DoublyLinkedNodeBase, ("TryMoveToTop", "TryMoveToBottom"), ("TryMoveToTop() on the first node", "TryMoveToBottom() on the last node")),
            ("the range removals", DoublyLinkedNodeAbstract, ("RemoveRangeBefore", "RemoveRangeAfter"), ("RemoveRangeBefore(False) on the first node", "RemoveRangeAfter(False) on the last node")))
        name: str = "test_a_write_that_writes_nothing_leaves_them_running"

        self.__assertPasses((name,))

        for writes, target, members, labels in rebuilt:
            expected: frozenset[tuple[object, ...]] = frozenset((collection, path, label) for collection, _ in _WELDED for path, _ in _WELDED_PATHS for label in labels) | frozenset((collection, path, label) for collection, _ in _TREES for path, _ in _COMMON_PATHS for label in labels)

            with self.subTest(writes = writes): self.__assertFallsOn(name, ("collection", "enumerator", "write"), expected, ((target, {member: eager(getattr(target, member)) for member in members}),))

if __name__ == '__main__': unittest.main()
