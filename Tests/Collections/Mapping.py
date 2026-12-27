"""
Unit tests for the mapping family (WinCopies.Collections.Abstraction.Mapping).

The ordered set is the subject these benches were written for. Five defects were found on
that one type in a single session -- D-41 to D-45 -- of which three let the collection reach
a state no ordered set may be in, and not one of them was caught by a bench, because the
harness held none. All five were found by hand, with a probe.

So these benches assert the invariant itself rather than the outcome of any one call. A
bench per defect catches that defect; a bench on the invariant catches the class. Whatever a
mutator returns, and whether it writes, refuses by return value or refuses by raising, the
collection it leaves behind must still be an ordered set.
"""

import unittest

import WinCopies.Collections.Range.Extensions as RangeExtensions

from collections.abc import Iterator, MutableSequence
from typing import Any, Callable
from unittest import mock

from WinCopies.Collections import DuplicateKeyError
from WinCopies.Collections.Abstraction.Collection import CreateList, TryCreateSizedList
from WinCopies.Collections.Abstraction.Mapping.Extensions import CreateOrderedSet
from WinCopies.Collections.Enumeration.Core import IEnumerator, AsEnumerator
from WinCopies.Collections.Extensions.Core import IList, IEquatableTuple
from WinCopies.Collections.Extensions.Mapping import IOrderedSet
from WinCopies.Collections.Linked.Singly import ICountableEnumerableList, IReadOnlyCountableEnumerableList
from WinCopies.Collections.Range.Extensions import SetOrderedValues
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Delegate import Action, Function, Converter
from WinCopies.Typing.Discard import InvalidatedError

type _Carrier = tuple[IOrderedSet[int], IList[int]]
type _Call = Callable[[IOrderedSet[int], IList[int]], Any]

_CONTENT: ReadOnlyArray[int] = (0, 1, 2)

_DOMAIN: ReadOnlyArray[int] = (-1, 0, 1, 2, 7, 8, 9, 99)
"""Every value these benches hand to a mutator, plus values none of them inserts.

The clause that catches a phantom -- something the set admits that the order does not carry
-- has to be a biconditional over a finite declared domain rather than a comparison of two
enumerations, because the set is reachable only as a membership oracle: no member of either
type returns an element taken from it. Verified by enumerating every use of the set in
Abstraction/Mapping/Extensions.py.
"""

_REFUSABLE: frozenset[str] = frozenset((
    "Add(0)", "AddRange([0])", "TryAddRange([0])", "TryAdd(0)", "TryAddRange([7, 0])",
    "AddRange([7, 7])", "TryAddRange([7, 7])", "AddValues(7, 7)", "TryAddValues(7, 7)", "extend([7, 7])",
    "Insert(4, 7)", "TryInsert(4, 7)", "Insert(1, 0)", "TryInsert(1, 0)",
    "InsertRange(1, [0])", "InsertRange(1, [7, 0])", "InsertRange(4, [7])", "TryInsertRange(1, [0])",
    "InsertRange(1, [7, 7])", "TryInsertRange(1, [7, 7])", "TryInsertRange(1, dup)",
    "InsertValues(1, 0)", "InsertValues(1, 7, 7)",
    "SetAt(1, 0)", "SetAt(9, 7)", "TrySetAt(1, 0)", "TrySetAt(9, 7)",
    "l[1] = 0", "l[9] = 7", "l[1:2] = [0]", "l[0:2] = [7, 7]",
    "RemoveAt(9)", "TryRemoveAt(-1)", "TryRemoveAt(9)", "TryRemoveRange(9, 1)",
    "Remove(7)", "TryRemove(7)", "TryMove(0, 9)", "TrySwap(0, 9)", "del l[9]",
    "rev.SetAt(1, 0)", "rev[1] = 0", "rev.Insert(1, 0)", "rev.InsertRange(1, [7, 7])"))
"""The calls these benches build that the subject may legitimately refuse: an index outside
its range, a value the set already holds elsewhere, or -- D-60 -- a range that carries the
same value twice, which no ordered set can take whole whatever its indices.

Everything else is legitimate on a (0, 1, 2) ordered set and must therefore succeed. That
line is what the invariant alone cannot draw: a call that refuses leaves a correct state
behind, so asserting the invariant passes over a member that does not work at all. D-52
lived there for a session, and D-51 for another.
"""

# Groups leave this table by closing. D-24's set-family calls succeed since the set answers its
# range add in three values; clear() since it is sealed on Clear(); pop() since it normalises a
# negative index itself before reading. D-53 kept pop() as its witness until then, and two of its
# own after it, l[-1] = 7 and del l[-1], until the Python path resolved a negative scalar index as
# Python does (3.7 §1); both are legitimate calls now, checked with the others. A defect whose
# witness closes is given another, not dropped. None is open today.
_BLOCKED: ReadOnlyArray[tuple[str, ReadOnlyArray[tuple[str, str]]]] = ()
"""Legitimate calls that an open defect still refuses, each named with its carrier and
grouped by the defect that refuses it, so every group signals on its own when its defect
closes. The carrier is part of the name because the list view and the collection share
labels: AddRange([]) succeeds on the first and fails on the second."""

def _carriers() -> ReadOnlyArray[tuple[str, dict[str, _Call]]]:
    return (("list", _listCalls()), ("set", _setCalls()), ("reversed", _reversedCalls()))

def _blocked() -> frozenset[tuple[str, str]]:
    return frozenset(call for _, calls in _BLOCKED for call in calls)

def _create() -> _Carrier:
    items: IOrderedSet[int] = CreateOrderedSet(_CONTENT)

    return (items, items.AsList())

def _snapshot(items: IOrderedSet[int]) -> ReadOnlyArray[int]:
    return tuple(items.AsIterable())

def _mutable[T](view: IList[T]) -> MutableSequence[T]:
    """The declared door to the Python protocol.

    IList is an interface and carries no dunder; the framework's way to the subscript is
    AsMutableSequence(), which is measured to be the view itself. So routing through it
    exercises the very object a consumer writes to, and keeps the sweep type-clean -- the
    lesson the read-path sweep of Registry.py already paid for.
    """

    return view.AsMutableSequence()

def _assertInvariant(test: unittest.TestCase, items: IOrderedSet[int], view: IList[int], label: str) -> None:
    """The four clauses that make a collection an ordered set.

    Order carries no duplicate; the count agrees with the order; the set admits exactly what
    the order carries, over the declared domain; and the list view reads the same order as
    the collection itself.
    """

    carried: ReadOnlyArray[int] = tuple(_snapshot(items))

    test.assertEqual(len(set(carried)), len(carried), f"{label}: duplicate in {carried}")
    test.assertEqual(items.GetCount(), len(carried), f"{label}: count {items.GetCount()} against {carried}")

    for value in _DOMAIN:
        test.assertEqual(items.Contains(value), value in carried,
                         f"{label}: Contains({value}) is {items.Contains(value)} while the order carries {carried}")

    test.assertEqual(tuple(view.AsSequence()), carried, f"{label}: the list view reads {tuple(view.AsSequence())}")

def _setElements(candidate: object) -> ReadOnlyArray[Any]:
    """The elements of `candidate` when it is a non-empty set, otherwise nothing.

    One signature holds the whole reflective step, so the single thing a strict checker
    cannot resolve -- the element type of a set reached by walking an object graph -- stays
    on one line instead of spreading through the walk that needs it.
    """

    return tuple[Any](candidate) if isinstance(candidate, set) and len(candidate) > 0 else () # pyright: ignore[reportUnknownArgumentType]

def _attempt(call: _Call, items: IOrderedSet[int], view: IList[int]) -> Any:
    """Runs a mutator and swallows whatever it answers, including an exception.

    The invariant is not conditional on success: a refusal must leave an ordered set behind
    just as a write must, and a refusal that raises is still a refusal.
    """

    try: return call(items, view)
    except Exception as exception: return exception

def _listCalls() -> dict[str, _Call]:
    """Every public mutator of the ordered set's list view, in every argument shape that
    the type distinguishes: a value it holds, one it does not, an index inside, the append
    position, an index outside, an empty range, and a one-pass iterable."""

    return {
        "Add(7)":                   lambda o, l: l.Add(7),
        "Add(0)":                   lambda o, l: l.Add(0),
        "AddRange([7, 8])":         lambda o, l: l.AddRange([7, 8]),
        "AddRange([])":             lambda o, l: l.AddRange([]),
        "AddRange([0])":            lambda o, l: l.AddRange([0]),
        "AddRange([7, 7])":         lambda o, l: l.AddRange([7, 7]),
        "AddRange(iter([7, 8]))":   lambda o, l: l.AddRange(iter([7, 8])),
        "TryAddRange([7, 8])":      lambda o, l: l.TryAddRange([7, 8]),
        "TryAddRange([])":          lambda o, l: l.TryAddRange([]),
        "TryAddRange([0])":         lambda o, l: l.TryAddRange([0]),

        "Insert(1, 7)":             lambda o, l: l.Insert(1, 7),
        "Insert(3, 7)":             lambda o, l: l.Insert(3, 7),
        "Insert(4, 7)":             lambda o, l: l.Insert(4, 7),
        "Insert(1, 0)":             lambda o, l: l.Insert(1, 0),
        "TryInsert(1, 7)":          lambda o, l: l.TryInsert(1, 7),
        "TryInsert(3, 7)":          lambda o, l: l.TryInsert(3, 7),
        "TryInsert(4, 7)":          lambda o, l: l.TryInsert(4, 7),
        "TryInsert(1, 0)":          lambda o, l: l.TryInsert(1, 0),

        "InsertRange(1, [7, 8])":   lambda o, l: l.InsertRange(1, [7, 8]),
        "InsertRange(1, [])":       lambda o, l: l.InsertRange(1, []),
        "InsertRange(1, [0])":      lambda o, l: l.InsertRange(1, [0]),
        "InsertRange(1, [7, 0])":   lambda o, l: l.InsertRange(1, [7, 0]),
        "InsertRange(1, [7, 7])":   lambda o, l: l.InsertRange(1, [7, 7]),
        "InsertRange(4, [7])":      lambda o, l: l.InsertRange(4, [7]),
        "InsertRange(1, iter)":     lambda o, l: l.InsertRange(1, iter([7, 8])),
        "TryInsertRange(1, [7])":   lambda o, l: l.TryInsertRange(1, [7]),
        "TryInsertRange(1, [])":    lambda o, l: l.TryInsertRange(1, []),
        "TryInsertRange(1, [0])":   lambda o, l: l.TryInsertRange(1, [0]),
        "TryInsertRange(1, [7, 7])":lambda o, l: l.TryInsertRange(1, [7, 7]),
        "TryInsertRange(1, iter)":  lambda o, l: l.TryInsertRange(1, iter([7, 8])),
        # The duplicate reaches the unicity pass through the buffer rather than from a
        # sequence it can re-read, which is the seam D-42's residual still sits on.
        "TryInsertRange(1, dup)":   lambda o, l: l.TryInsertRange(1, iter([7, 7])),

        "InsertValues(1, 7, 8)":    lambda o, l: l.InsertValues(1, 7, 8),
        "InsertValues(1)":          lambda o, l: l.InsertValues(1),
        "InsertValues(1, 0)":       lambda o, l: l.InsertValues(1, 0),
        "InsertValues(1, 7, 7)":    lambda o, l: l.InsertValues(1, 7, 7),
        "TryInsertValues(1, 7)":    lambda o, l: l.TryInsertValues(1, 7),
        "TryInsertValues(1)":       lambda o, l: l.TryInsertValues(1),

        "SetAt(1, 7)":              lambda o, l: l.SetAt(1, 7),
        "SetAt(1, 1)":              lambda o, l: l.SetAt(1, 1),
        "SetAt(1, 0)":              lambda o, l: l.SetAt(1, 0),
        "SetAt(9, 7)":              lambda o, l: l.SetAt(9, 7),
        "TrySetAt(1, 7)":           lambda o, l: l.TrySetAt(1, 7),
        "TrySetAt(1, 1)":           lambda o, l: l.TrySetAt(1, 1),
        "TrySetAt(1, 0)":           lambda o, l: l.TrySetAt(1, 0),
        "TrySetAt(9, 7)":           lambda o, l: l.TrySetAt(9, 7),

        "l[1] = 7":                 lambda o, l: _mutable(l).__setitem__(1, 7),
        "l[1] = 1":                 lambda o, l: _mutable(l).__setitem__(1, 1),
        "l[1] = 0":                 lambda o, l: _mutable(l).__setitem__(1, 0),
        "l[9] = 7":                 lambda o, l: _mutable(l).__setitem__(9, 7),
        "l[-1] = 7":                lambda o, l: _mutable(l).__setitem__(-1, 7),
        "l[0:2] = [7, 8]":          lambda o, l: _mutable(l).__setitem__(slice(0, 2), [7, 8]),
        "l[1:2] = [0]":             lambda o, l: _mutable(l).__setitem__(slice(1, 2), [0]),
        "l[0:2] = [1, 0]":          lambda o, l: _mutable(l).__setitem__(slice(0, 2), [1, 0]),
        "l[1:1] = [7]":             lambda o, l: _mutable(l).__setitem__(slice(1, 1), [7]),
        "l[1:1] = []":              lambda o, l: _mutable(l).__setitem__(slice(1, 1), []),
        "l[0:2] = [7, 7]":          lambda o, l: _mutable(l).__setitem__(slice(0, 2), [7, 7]),

        "RemoveAt(1)":              lambda o, l: l.RemoveAt(1),
        "RemoveAt(9)":              lambda o, l: l.RemoveAt(9),
        "TryRemoveAt(1)":           lambda o, l: l.TryRemoveAt(1),
        "TryRemoveAt(-1)":          lambda o, l: l.TryRemoveAt(-1),
        "TryRemoveAt(9)":           lambda o, l: l.TryRemoveAt(9),
        "RemoveRange(0, 2)":        lambda o, l: l.RemoveRange(0, 2),
        "TryRemoveRange(0, 2)":     lambda o, l: l.TryRemoveRange(0, 2),
        "TryRemoveRange(0, 99)":    lambda o, l: l.TryRemoveRange(0, 99),
        "TryRemoveRange(9, 1)":     lambda o, l: l.TryRemoveRange(9, 1),
        "Remove(0)":                lambda o, l: l.Remove(0),
        "Remove(7)":                lambda o, l: l.Remove(7),
        "TryRemove(0)":             lambda o, l: l.TryRemove(0),
        "TryRemove(7)":             lambda o, l: l.TryRemove(7),

        "Move(0, 2)":               lambda o, l: l.Move(0, 2),
        "TryMove(0, 2)":            lambda o, l: l.TryMove(0, 2),
        "TryMove(0, 9)":            lambda o, l: l.TryMove(0, 9),
        "Swap(0, 2)":               lambda o, l: l.Swap(0, 2),
        "TrySwap(0, 2)":            lambda o, l: l.TrySwap(0, 2),
        "TrySwap(0, 9)":            lambda o, l: l.TrySwap(0, 9),
        "Clear()":                  lambda o, l: l.Clear(),

        "insert(1, 7)":             lambda o, l: _mutable(l).insert(1, 7),
        "append(7)":                lambda o, l: _mutable(l).append(7),
        "extend([7, 8])":           lambda o, l: _mutable(l).extend([7, 8]),
        "extend([7, 7])":           lambda o, l: _mutable(l).extend([7, 7]),
        "pop()":                    lambda o, l: _mutable(l).pop(),
        "pop(0)":                   lambda o, l: _mutable(l).pop(0),
        "remove(0)":                lambda o, l: _mutable(l).remove(0),
        "reverse()":                lambda o, l: _mutable(l).reverse(),
        "clear()":                  lambda o, l: _mutable(l).clear(),
        "del l[1]":                 lambda o, l: _mutable(l).__delitem__(1),
        "del l[9]":                 lambda o, l: _mutable(l).__delitem__(9),
        "del l[-1]":                lambda o, l: _mutable(l).__delitem__(-1),
        "del l[0:2]":               lambda o, l: _mutable(l).__delitem__(slice(0, 2))}

def _setCalls() -> dict[str, _Call]:
    """Every public mutator of the ordered set itself."""

    return {
        "Add(7)":                   lambda o, l: o.Add(7),
        "Add(0)":                   lambda o, l: o.Add(0),
        "TryAdd(7)":                lambda o, l: o.TryAdd(7),
        "TryAdd(0)":                lambda o, l: o.TryAdd(0),
        "AddRange([7, 8])":         lambda o, l: o.AddRange([7, 8]),
        "AddRange([])":             lambda o, l: o.AddRange([]),
        "AddRange([0])":            lambda o, l: o.AddRange([0]),
        "TryAddRange([7, 8])":      lambda o, l: o.TryAddRange([7, 8]),
        "TryAddRange([])":          lambda o, l: o.TryAddRange([]),
        "TryAddRange([7, 0])":      lambda o, l: o.TryAddRange([7, 0]),
        "AddRange([7, 7])":         lambda o, l: o.AddRange([7, 7]),
        "TryAddRange([7, 7])":      lambda o, l: o.TryAddRange([7, 7]),
        "AddValues(7, 8)":          lambda o, l: o.AddValues(7, 8),
        "AddValues()":              lambda o, l: o.AddValues(),
        "TryAddValues(7, 8)":       lambda o, l: o.TryAddValues(7, 8),
        "TryAddValues()":           lambda o, l: o.TryAddValues(),
        "AddValues(7, 7)":          lambda o, l: o.AddValues(7, 7),
        "TryAddValues(7, 7)":       lambda o, l: o.TryAddValues(7, 7),
        "Remove(0)":                lambda o, l: o.Remove(0),
        "Remove(7)":                lambda o, l: o.Remove(7),
        "TryRemove(0)":             lambda o, l: o.TryRemove(0),
        "TryRemove(7)":             lambda o, l: o.TryRemove(7),
        "Clear()":                  lambda o, l: o.Clear()}

def _reversedCalls() -> dict[str, _Call]:
    """The same list surface, reached through the reversed view: it maps every index, so a
    mapping that forgets the set is a distinct way to break the same invariant."""

    def reversedView(l: IList[int]) -> IList[int]: return l.AsReversed()

    return {
        "rev.SetAt(1, 7)":          lambda o, l: reversedView(l).SetAt(1, 7),
        "rev.SetAt(1, 1)":          lambda o, l: reversedView(l).SetAt(1, 1),
        "rev.SetAt(1, 0)":          lambda o, l: reversedView(l).SetAt(1, 0),
        "rev.TrySetAt(1, 7)":       lambda o, l: reversedView(l).TrySetAt(1, 7),
        "rev[1] = 7":               lambda o, l: _mutable(reversedView(l)).__setitem__(1, 7),
        "rev[1] = 0":               lambda o, l: _mutable(reversedView(l)).__setitem__(1, 0),
        "rev[0:2] = [7, 8]":        lambda o, l: _mutable(reversedView(l)).__setitem__(slice(0, 2), [7, 8]),
        "rev.Insert(1, 7)":         lambda o, l: reversedView(l).Insert(1, 7),
        "rev.Insert(3, 7)":         lambda o, l: reversedView(l).Insert(3, 7),
        "rev.Insert(1, 0)":         lambda o, l: reversedView(l).Insert(1, 0),
        "rev.InsertRange(1, [7])":  lambda o, l: reversedView(l).InsertRange(1, [7]),
        "rev.InsertRange(1, [7, 7])": lambda o, l: reversedView(l).InsertRange(1, [7, 7]),
        "rev.Add(7)":               lambda o, l: reversedView(l).Add(7),
        "rev.AddRange([7, 8])":     lambda o, l: reversedView(l).AddRange([7, 8]),
        "rev.RemoveAt(1)":          lambda o, l: reversedView(l).RemoveAt(1),
        "rev.Remove(0)":            lambda o, l: reversedView(l).Remove(0),
        "rev.Move(0, 2)":           lambda o, l: reversedView(l).Move(0, 2),
        "rev.Swap(0, 2)":           lambda o, l: reversedView(l).Swap(0, 2),
        "rev.reverse()":            lambda o, l: _mutable(reversedView(l)).reverse(),
        "del rev[1]":               lambda o, l: _mutable(reversedView(l)).__delitem__(1),
        "del rev[0:2]":             lambda o, l: _mutable(reversedView(l)).__delitem__(slice(0, 2))}

class TestOrderedSetInvariant(unittest.TestCase):
    """What defines the type, asserted after every mutator of every carrier.

    D-41 and D-45 both reached a state where the set and the order disagreed, and D-42 left
    values the set admitted and the order did not carry. The three are distinct bugs with one
    shape, which is why the assertion is on the shape and not on the three.
    """

    def __run(self, calls: dict[str, _Call], carrier: str) -> None:
        for label, call in calls.items():
            with self.subTest(carrier = carrier, call = label):
                items, view = _create()

                _attempt(call, items, view)
                _assertInvariant(self, items, view, f"{carrier}.{label}")

    def test_the_list_view_leaves_an_ordered_set(self) -> None:
        self.__run(_listCalls(), "list")

    def test_the_ordered_set_leaves_an_ordered_set(self) -> None:
        self.__run(_setCalls(), "set")

    def test_the_reversed_view_leaves_an_ordered_set(self) -> None:
        self.__run(_reversedCalls(), "reversed")

class TestLegitimateCallsSucceed(unittest.TestCase):
    """The half the invariant cannot assert: a call that should work does work.

    A member that refuses leaves a correct state behind, so TestOrderedSetInvariant passes
    over it -- it asserts that the state stays correct whatever the answer, and a refusal
    that mutates nothing satisfies that. This asserts the other half, and it is the bench
    that would have caught D-52 the day it was introduced.
    """

    def test_every_legitimate_call_succeeds(self) -> None:
        blocked: frozenset[tuple[str, str]] = _blocked()

        for carrier, calls in _carriers():
            for label, call in calls.items():
                if label in _REFUSABLE or (carrier, label) in blocked: continue

                with self.subTest(carrier = carrier, call = label):
                    items, view = _create()
                    outcome: Any = _attempt(call, items, view)

                    self.assertNotIsInstance(outcome, Exception, f"{carrier}.{label} refused: {outcome!r}")
                    _assertInvariant(self, items, view, f"{carrier}.{label}")

class TestCallsBlockedByOpenDefects(unittest.TestCase):
    """Legitimate calls that an open defect still refuses, one bench per defect.

    expectedFailure rather than an exclusion, for the reason 4.1 §2.6 established: an
    exclusion that stays says nothing, while an expectedFailure becomes an unexpected
    success -- and so a red run -- the day its defect closes. One bench per group, so that
    closing one signals without waiting for the others: there were three, and the count is
    read off _BLOCKED rather than written here, a number in a docstring having already gone
    stale once when the third group closed.
    """

    def _assertGroupSucceeds(self, defect: str) -> None:
        calls: ReadOnlyArray[tuple[str, str]] = next(group for name, group in _BLOCKED if name.startswith(defect))
        tables: dict[str, dict[str, _Call]] = dict(_carriers())

        for carrier, label in calls:
            with self.subTest(defect = defect, carrier = carrier, call = label):
                items, view = _create()
                outcome: Any = _attempt(tables[carrier][label], items, view)

                self.assertNotIsInstance(outcome, Exception, f"{carrier}.{label} refused: {outcome!r}")

class TestRefusalLeavesNoTrace(unittest.TestCase):
    """A call that refuses must change nothing at all.

    Half of what the five defects did was to refuse and mutate anyway, or to report success
    and mutate half. Asserting the invariant catches an incoherent state; this catches a
    coherent state that is not the one the caller was promised.
    """

    def test_a_refused_call_changes_nothing(self) -> None:
        for label, call in ((name, call) for name, call in _listCalls().items() if name in _REFUSABLE):
            with self.subTest(call = label):
                items, view = _create()
                before: ReadOnlyArray[int] = _snapshot(items)

                _attempt(call, items, view)

                self.assertEqual(_snapshot(items), before, f"{label} changed the content")
                _assertInvariant(self, items, view, label)

class TestWriteRoutesAgree(unittest.TestCase):
    """D-45. One request, three routes, one outcome.

    A positional write is reachable by name, by subscript and by slice. The three went
    through three different implementations, two of which did not maintain the set, so the
    same request landed three different contents. The bench states the equality rather than
    the three behaviours, because that is the property that was missing.
    """

    def __write(self, route: str, key: int, value: int) -> tuple[Any, ReadOnlyArray[int]]:
        items, view = _create()

        match route:
            case "named": outcome: Any = _attempt(lambda o, l: l.SetAt(key, value), items, view)
            case "scalar": outcome = _attempt(lambda o, l: _mutable(l).__setitem__(key, value), items, view)

            case _: outcome = _attempt(lambda o, l: _mutable(l).__setitem__(slice(key, key + 1), [value]), items, view)

        return (outcome, _snapshot(items))

    def test_the_three_routes_land_the_same_content(self) -> None:
        def write(route: str, key: int, value: int) -> ReadOnlyArray[int]:
            return self.__write(route, key, value)[1]

        def assertEqual(route: str, key: int, value: int, named: ReadOnlyArray[int]) -> None:
            self.assertEqual(write(route, key, value), named)

        for key in range(0, len(_CONTENT)):
            for value in _DOMAIN:
                with self.subTest(key = key, value = value):
                    named: ReadOnlyArray[int] = write("named", key, value)

                    assertEqual("scalar", key, value, named)
                    assertEqual("slice", key, value, named)

    def test_every_route_refuses_a_value_the_set_keeps(self) -> None:
        """The refusal is what D-45 lost: the scalar route wrote the duplicate instead."""

        for route in ("named", "scalar", "slice"):
            with self.subTest(route = route):
                outcome, content = self.__write(route, 1, 0)

                self.assertIsInstance(outcome, Exception, f"{route} did not refuse")
                self.assertEqual(content, _CONTENT, f"{route} mutated while refusing")

class TestUnicityCriterion(unittest.TestCase):
    """D-44. The value a position gives up is out of the unicity test.

    It is leaving, so it cannot conflict with the value replacing it. The slice write already
    applied that criterion through the values of the range it overwrites; the scalar write
    refused instead, so setting a position to the value it already held failed.
    """

    def test_a_position_accepts_the_value_it_already_holds(self) -> None:
        for key in range(0, len(_CONTENT)):
            with self.subTest(key = key):
                items, view = _create()

                self.assertTrue(view.TrySetAt(key, view.GetAt(key)))
                _assertInvariant(self, items, view, f"TrySetAt({key}, GetAt({key}))")

    def test_a_position_refuses_a_value_another_position_holds(self) -> None:
        """The other half: the criterion excludes the value that leaves, not every value the
        set already admits. A bench on the first half alone would pass on a write that had no
        unicity test at all."""

        for key in range(0, len(_CONTENT)):
            for other in range(0, len(_CONTENT)):
                if other == key: continue

                with self.subTest(key = key, other = other):
                    items, view = _create()

                    self.assertFalse(view.TrySetAt(key, view.GetAt(other)))
                    self.assertEqual(_snapshot(items), _CONTENT)

    def test_the_criterion_excludes_by_identity_and_not_only_by_equality(self) -> None:
        """A value never equal to itself -- float('nan') is one, and it is hashable, so an
        ordered set may legitimately hold it -- is still the value the position gives up.
        An inequality test refuses it; a membership test, which carries an identity shortcut,
        does not."""

        nan: float = float("nan")
        items: IOrderedSet[float] = CreateOrderedSet((nan,))
        view: IList[float] = items.AsList()

        self.assertFalse(nan == nan)
        self.assertTrue(items.Contains(nan))
        self.assertTrue(view.TrySetAt(0, nan), "a position refused the very object it holds")
        self.assertEqual(items.GetCount(), 1)

class TestRangeUnicityCriterion(unittest.TestCase):
    """D-60. A range that carries the same value twice is refused, not deduplicated.

    The set the view maintains answered only that none of the values was already held, and a
    set given a duplicated range kept one of the two -- measured: TryAddRange((7, 7)) on the
    inner set answered True and grew it by one. The view read that boolean as permission to
    insert every value, so the order took two 7s where the set took one and the unicity clause
    fell on a True answer: TryInsertRange(1, (7, 7)) on CreateOrderedSet((1, 2, 3, 4)).AsList()
    answered True and left the order (1, 7, 7, 2, 3, 4) against a count of 6. Since D-68 the
    set refuses such a range itself, so the view now asks the question once, of the set.

    The slice route already refused the same range, through SetOrderedValues. So the two
    routes are asserted together rather than each on its own: what one type refuses by one
    door it cannot accept by another, and it was the disagreement between the doors that
    made the defect visible.
    """

    __DUPLICATED: ReadOnlyArray[int] = (7, 7)

    def test_the_range_route_refuses_a_duplicated_range(self) -> None:
        """None rather than False: the house mapping makes False an empty range, which is the
        one answer the non-Try form is bound to let pass, so answering it would put a refused
        range back in silently -- the shape D-57 closed on."""

        items, view = _create()

        self.assertIsNone(view.TryInsertRange(1, list(self.__DUPLICATED)))
        self.assertEqual(_snapshot(items), _CONTENT, "the refusal mutated the order")
        _assertInvariant(self, items, view, "TryInsertRange(1, [7, 7])")

    def test_the_throwing_range_route_raises(self) -> None:
        """InsertRange is final on IList and raises IndexError only for an index; a refused
        value is raised by the view's own _InsertRange, in the set's vocabulary, which is why
        the clause names KeyError."""

        items, view = _create()

        with self.assertRaises(KeyError): view.InsertRange(1, list(self.__DUPLICATED))

        self.assertEqual(_snapshot(items), _CONTENT)

    def test_the_slice_route_refuses_the_same_range(self) -> None:
        """The precedent the range route was made to match, asserted here so that the two
        cannot drift apart unnoticed."""

        items, view = _create()

        with self.assertRaises(ValueError): _mutable(view).__setitem__(slice(0, 2), list(self.__DUPLICATED))

        self.assertEqual(_snapshot(items), _CONTENT)

    def test_a_one_pass_range_carrying_a_duplicate_is_refused(self) -> None:
        """The unicity pass reads the buffer, not the caller's iterable. A pass that consumed
        the iterable instead would leave the set's own pass nothing to read, and the range
        would go in empty -- which is D-42's shape, not a refusal."""

        items, view = _create()

        self.assertIsNone(view.TryInsertRange(1, iter(self.__DUPLICATED)))
        self.assertEqual(_snapshot(items), _CONTENT)
        _assertInvariant(self, items, view, "TryInsertRange(1, iter([7, 7]))")

    def test_a_range_with_no_internal_duplicate_still_inserts(self) -> None:
        """The counter-example. A unicity pass that refused any range of more than one item
        would satisfy every clause above."""

        items, view = _create()

        self.assertTrue(view.TryInsertRange(1, [7, 8]))
        self.assertEqual(_snapshot(items), (0, 7, 8, 1, 2))
        _assertInvariant(self, items, view, "TryInsertRange(1, [7, 8])")

    def test_an_empty_range_is_not_a_refusal(self) -> None:
        """The other counter-example, and the reason the answer is trivalent: an empty range
        is nothing to do, which False says and None would not."""

        items, view = _create()

        self.assertIs(view.TryInsertRange(1, []), False)
        self.assertEqual(_snapshot(items), _CONTENT)

class TestOrderedSetRangeUnicityCriterion(unittest.TestCase):
    """D-60's second site: the same defect on the ordered set's own range add.

    TryAddRange read the set's boolean exactly as the list view did, 250 lines above in the
    same file: it handed `items` to the set, which kept one of the two 7s and reported that it
    grew, and then to the order, which took both. Measured before the fix on
    CreateOrderedSet((1, 2, 3, 4)): TryAddRange((7, 7)) answered True and left
    (1, 2, 3, 4, 7, 7) against a count of 6. AddRange, AddValues and TryAddValues reach it
    too, being final wrappers over it, so all four are asserted rather than the one.

    Both sites now hand the question to the set, which refuses the range since D-68, so the two
    cannot answer it differently. ISetBase.TryAddRange is trivalent since D-24 closed -- None
    refused, False an empty range -- and AddRange raises on None alone. TryAddValues stays
    bivalent by Pierre's arbitration: it is the shortcut for "complete success or not", so it
    answers False to a refusal and to an empty call alike.
    """

    def test_every_range_route_refuses_a_duplicated_range(self) -> None:
        calls: ReadOnlyArray[tuple[str, _Call, bool, bool|None]] = (
            ("TryAddRange([7, 7])", lambda o, l: o.TryAddRange([7, 7]), False, None),
            ("AddRange([7, 7])", lambda o, l: o.AddRange([7, 7]), True, None),
            ("TryAddValues(7, 7)", lambda o, l: o.TryAddValues(7, 7), False, False),
            ("AddValues(7, 7)", lambda o, l: o.AddValues(7, 7), True, None))

        for label, call, raises, expectedOutcome in calls:
            with self.subTest(call = label):
                items, view = _create()
                outcome: Any = _attempt(call, items, view)

                # KeyError is what ISetBase.AddRange raises on a None, so the throwing forms
                # are held to that one and not merely to "something was raised".
                if raises: self.assertIsInstance(outcome, KeyError, f"{label} did not refuse: {outcome!r}")
                else: self.assertIs(outcome, expectedOutcome, f"{label} answered {outcome!r}")

                self.assertEqual(_snapshot(items), _CONTENT, f"{label} mutated while refusing")
                _assertInvariant(self, items, view, f"set.{label}")

    def test_a_range_with_no_internal_duplicate_still_goes_in(self) -> None:
        """The counter-example. A pass that refused every range of more than one value, or
        every range at all, would satisfy the clause above."""

        items, view = _create()

        self.assertTrue(items.TryAddRange([7, 8]))
        self.assertEqual(_snapshot(items), (0, 1, 2, 7, 8))
        _assertInvariant(self, items, view, "set.TryAddRange([7, 8])")

    def test_the_two_sites_agree(self) -> None:
        """The disagreement between the doors is what made D-60 visible in the first place, so
        it is the agreement that is asserted, not the two behaviours. Neither route may take a
        range the other refuses."""

        for label, carry in (("[7, 7]", (7, 7)), ("[7, 8]", (7, 8)), ("[7, 0]", (7, 0))):
            with self.subTest(range = label):
                setItems, _ = _create()
                viewItems, view = _create()

                refusedBySet: bool = _attempt(lambda o, l: o.TryAddRange(list(carry)), setItems, _) is not True
                refusedByView: bool = _attempt(lambda o, l: l.TryInsertRange(1, list(carry)), viewItems, view) is not True

                self.assertEqual(refusedBySet, refusedByView,
                                 f"{label}: the set route refused {refusedBySet} where the view route refused {refusedByView}")

class TestWriteReplacesInBothContainers(unittest.TestCase):
    """The design decision D-44 and D-45 were closed on, which nothing else would catch.

    A positional write replaces the object in the order AND in the set, so the two hold the
    same object rather than two that merely compare equal. Every positional write in the
    framework writes, and the slice write of this very type replaces in both -- so the scalar
    write conforms. Replacing in the order alone passes every other bench in this module,
    which is why this one exists.

    The set is private and holds no public accessor to its elements, so it is reached by type
    rather than by name, the way the revocable-view benches count cookies.
    """

    class _Value:
        """Equal and hashable on `id`; `tag` is payload the equality ignores."""

        def __init__(self, id: int, tag: str) -> None:
            self.id: int = id
            self.tag: str = tag

        def __eq__(self, other: object) -> bool: return isinstance(other, TestWriteReplacesInBothContainers._Value) and other.id == self.id
        def __hash__(self) -> int: return hash(self.id)
        def __repr__(self) -> str: return f"{self.id}{self.tag}"

    def __heldBy(self, items: object, value: Any) -> Any:
        """The object the inner set holds for `value`, or None if it holds no such object.

        The set is private and no member of either type returns an element taken from it, so
        it is reached by type, the way the revocable-view benches reach cookies by name. The
        walk is reflective by necessity, so pyright cannot type what it traverses; only one
        element leaves this method, which keeps the unknown confined to the walk.
        """

        seen: set[int] = set[int]()
        stack: list[object] = [items]

        while len(stack) > 0:
            current: object = stack.pop()

            if id(current) in seen: continue

            seen.add(id(current))

            elements: ReadOnlyArray[Any] = _setElements(current)

            if len(elements) > 0:
                for element in elements:
                    if element == value: return element

                return None
            
            if hasattr(current, "__dict__"): stack.extend(vars(current).values())

        self.fail("the inner set was not reachable: this bench needs rewriting, not disabling")

    def test_a_write_replaces_the_object_in_the_set_too(self) -> None:
        routes: ReadOnlyArray[tuple[str, Callable[[IList[Any], Any], Any]]] = (
            ("named", lambda v, x: v.SetAt(1, x)),
            ("scalar", lambda v, x: _mutable(v).__setitem__(1, x)),
            ("slice", lambda v, x: _mutable(v).__setitem__(slice(1, 2), (x,))))

        for route, write in routes:
            with self.subTest(route = route):
                values: ReadOnlyArray[Any] = tuple(TestWriteReplacesInBothContainers._Value(i, "a") for i in range(3))
                replacement: Any = TestWriteReplacesInBothContainers._Value(1, "b")

                items: IOrderedSet[Any] = CreateOrderedSet(values)
                view: IList[Any] = items.AsList()

                # The write goes through _attempt: a route that refuses must read as this
                # bench failing with its reason, not as it erroring out on the exception.
                outcome: Any = _attempt(lambda o, l: write(view, replacement), items, view)

                self.assertNotIsInstance(outcome, Exception, f"{route}: the write was refused ({outcome!r})")
                self.assertIs(view.GetAt(1), replacement, f"{route}: the order kept the old object")

                held: Any = self.__heldBy(items, replacement)

                self.assertIsNotNone(held, f"{route}: the set no longer admits the value at all")
                self.assertIs(held, replacement, f"{route}: the set kept the old object")

class TestOrderedSetAddRangeIsSinglePass(unittest.TestCase):
    """A one-pass iterable reaches the order.

    This was the residual of D-42, and it outlived two fixes of its own family: the list
    view was given its buffer, the set was not, 250 lines above in the same file. D-60 then
    added a third reader to the set's method -- the duplicate pass -- without closing it,
    which changed the symptom from a phantom (the set admitting values the order did not
    carry) to a clean refusal, and left the range still not going in.

    What closed it is one buffered call, and the clause below is what holds it: the method
    reads its range three times, so nothing may assume one pass is enough.
    """

    def test_a_one_pass_iterable_reaches_the_order(self) -> None:
        def getCall(methodName: str, actionProvider: Converter[Iterator[int], Converter[IOrderedSet[int], Any]]) -> tuple[str, Converter[IOrderedSet[int], Any]]:
            return (methodName, actionProvider(iter([7, 8])))

        calls: ReadOnlyArray[tuple[str, Converter[IOrderedSet[int], Any]]] = (
            getCall("TryAddRange", lambda values: lambda o: o.TryAddRange(values)),
            getCall("AddRange", lambda values: lambda o: o.AddRange(values)))

        for label, call in calls:
            with self.subTest(call = label):
                items: IOrderedSet[int] = CreateOrderedSet(_CONTENT)

                call(items)

                self.assertEqual(_snapshot(items), (0, 1, 2, 7, 8), f"{label} lost the values")
                self.assertTrue(items.Contains(7))


# The key grid the two decomposers are compared on: bounds inside, outside and negative, the
# steps that resize and the steps that do not, and right-hand sides of every length around
# the span's. Written as a product rather than as a list of interesting keys, because the
# divergence it found was not at an interesting key -- it was wherever a bound needed
# normalising, which no hand-picked list would have covered.
_BOUNDS: ReadOnlyArray[int|None] = (None, -9, -4, -3, -1, 0, 1, 3, 4, 9)
_STEPS: ReadOnlyArray[int|None] = (None, 1, 2, -1, -2)
_VALUES: ReadOnlyArray[ReadOnlyArray[int]] = ((), (7,), (7, 8), (7, 8, 9))

def _keys() -> Iterator[slice]:
    for start in _BOUNDS:
        for stop in _BOUNDS:
            for step in _STEPS: yield slice(start, stop, step)

def _outcome(assign: Action, read: Function[ReadOnlyArray[int]]) -> tuple[str, ReadOnlyArray[int]]:
    """What a slice assignment did: the exception's name or "ok", and the content after.

    The content is read in both cases on purpose -- a refusal that changed it is the defect
    this module's span benches exist for, and a verdict on the exception alone would miss it.
    """

    try:
        assign()

        return ("ok", read())
    except Exception as exception: return (type(exception).__name__, read())

class TestTheTwoSpanDecomposersAgree(unittest.TestCase):
    """The ordered set resolves a slice key exactly as CPython does.

    D-65. Two functions decompose a span -- Range.SetValues and Range.Extensions's
    SetOrderedValues, which keeps a validation phase of its own for the unicity clause -- and
    SetOrderedValues resolved its key by `start or 0` and `stop or count`, normalising no
    negative index and clamping no bound. It had therefore received neither D-61 nor D-64.
    Measured before the fix, over a 4704-key grid: 3074 disagreements with the generic
    decomposer, 84 of them accepted and written with the wrong content and no exception at
    all (l[:-3] = (7,) gave (7, 1, 2, 3, 4) for CPython's (7, 2, 3, 4)), and l[::-1] = ()
    emptied the collection where CPython raises.

    CPython is the reference here rather than the generic decomposer, because the generic one
    refuses degenerate slices by arbitration -- a start past its stop raises IndexError where
    CPython treats the slice as empty. Measured after the fix, the ordered set agrees with
    CPython on every key of the grid, and the whole of its residual disagreement with the
    generic decomposer is that arbitration.
    """

    def test_the_ordered_set_resolves_a_key_as_cpython_does(self) -> None:
        for key in _keys():
            for values in _VALUES:
                with self.subTest(key = str(key), values = str(values)):
                    expected: list[int] = list(_CONTENT)
                    reference: tuple[str, ReadOnlyArray[int]] = _outcome(lambda: expected.__setitem__(key, values), lambda: tuple(expected))

                    items: IOrderedSet[int] = CreateOrderedSet(_CONTENT)
                    view: IList[int] = items.AsList()

                    self.assertEqual(_outcome(lambda: _mutable(view).__setitem__(key, values), lambda: _snapshot(items)), reference)

    def test_the_shared_resolution_is_what_makes_them_agree(self) -> None:
        """Non-vacuity, stated rather than assumed: the clause above passes only because both
        decomposers call Range.ResolveKey. This reads the resolution off one key the old
        private one got wrong, so that restoring `stop or count` falls here too and names
        itself, instead of falling as a hundred opaque subtests above."""

        items: IOrderedSet[int] = CreateOrderedSet(_CONTENT)

        _mutable(items.AsList())[:-2] = (7,)

        # (7, 1, 2) is CPython's answer and the fixed one; the private resolution gave
        # (7, 0, 1, 2), the negative stop resolving the span empty so that nothing was
        # removed and the 7 was merely inserted.
        self.assertEqual(_snapshot(items), (7, 1, 2), "a negative stop was not normalised: the span resolved empty and nothing was removed")

class TestASpanIsRefusedByTheContainerBeforeItIsWritten(unittest.TestCase):
    """SetOrderedValues asks the list, not only the set.

    Its validation phase covers the unicity clause, which is the set's invariant; a list that
    refuses for a reason of its own -- a fixed capacity -- was still met by the mutation
    phase, after the removal had freed the positions. Reachable by calling the function with
    a constrained list, which is what this bench does: the ordered set builds its own list
    and no consumer can hand it one.
    """

    @staticmethod
    def __sized() -> tuple[IList[int], set[int]]:
        items: IList[int]|None = TryCreateSizedList(4, [0, 1, 2, 3])

        assert items is not None

        return (items, {0, 1, 2, 3})

    def test_a_span_the_list_refuses_leaves_the_content_alone(self) -> None:
        items, mirror = self.__sized()

        # Any exception, not ValueError: what this clause measures is the content, and tying
        # it to one exception type would make it fall on the vocabulary instead -- which is
        # exactly what it did when the consult was perturbed away, the refusal arriving from
        # InsertRange as an IndexError before the content was ever read.
        with self.assertRaises(Exception): SetOrderedValues(items, mirror, slice(1, 3), (7, 8, 9))

        self.assertEqual(tuple(items.AsIterable()), (0, 1, 2, 3), "the removal ran before the list was asked")
        self.assertEqual(sorted(mirror), [0, 1, 2, 3], "the set was left out of step with the list")

    def test_a_span_the_list_accepts_is_written(self) -> None:
        """Without this one the clause above is vacuous: a consult that refused every span
        would satisfy it and leave the function unable to write at all."""

        items, mirror = self.__sized()

        SetOrderedValues(items, mirror, slice(1, 3), (7, 8))

        self.assertEqual(tuple(items.AsIterable()), (0, 7, 8, 3), "a span the list accepts was refused")
        self.assertEqual(sorted(mirror), [0, 3, 7, 8], "the set did not follow the list")

class TestAWriteByIndexRefusesAnIndexAsTheListDoes(unittest.TestCase):
    """SetOrderedValue answers a refused index with IndexError, as SetAt and l[i] = x do on every
    list since 88bf48d. It raised KeyError, "Key 9 does not exist.", under a comment that justified
    it by what SetAt used to raise. Reachable by calling the function only: its one caller,
    SetOrderedItems, resolves the index first and raises IndexError itself."""

    def test_a_refused_index_raises_index_error(self) -> None:
        for index in (9, 3, -1):
            with self.subTest(index = index):
                items: IList[int] = CreateList([0, 1, 2])
                mirror: set[int] = {0, 1, 2}

                with self.assertRaises(IndexError) as caught: RangeExtensions.SetOrderedValue(items, mirror, index, 7)

                self.assertEqual(caught.exception.args, (index,), f"SetOrderedValue named another index than {index}")
                self.assertEqual(tuple(items.AsIterable()), (0, 1, 2), "the refused write changed the list")
                self.assertEqual(sorted(mirror), [0, 1, 2], "the refused write changed the set")

class TestTheIndexBenchCanFail(unittest.TestCase):
    """The bench above is run against SetOrderedValue as it stood until D-47 closed its point 3:
    green on the intact tree, red on the rebuilt one."""

    def test_it_falls_when_a_refused_index_raises_a_key_error(self) -> None:
        def rebuilt(lst: Any, s: Any, index: Any, value: Any) -> None:
            match RangeExtensions.TrySetOrderedValue(lst, s, index, value):
                case None: raise KeyError(f"Key {index} does not exist.")
                case False: raise DuplicateKeyError(f"Item {value} already exists at another position.")

                case _: return None

        def run() -> unittest.TestResult:
            result: unittest.TestResult = unittest.TestResult()

            TestAWriteByIndexRefusesAnIndexAsTheListDoes("test_a_refused_index_raises_index_error").run(result)

            return result

        self.assertTrue(run().wasSuccessful(), "the bench is expected to pass on the intact tree")

        with mock.patch.object(RangeExtensions, "SetOrderedValue", rebuilt): broken: unittest.TestResult = run()

        self.assertFalse(broken.wasSuccessful(), "the bench did not fall with a refused index raising KeyError")

_REVERSED: ReadOnlyArray[int] = tuple(reversed(_CONTENT))

def _readOnlyTuples() -> ReadOnlyArray[tuple[str, IEquatableTuple[int], ReadOnlyArray[int]]]:
    """The two read-only tuples of a fresh ordered set, each with the order it renders."""

    items: IEquatableTuple[int] = CreateOrderedSet(_CONTENT).AsTuple()

    return (("AsTuple()", items, _CONTENT), ("AsTuple().AsReversed()", items.AsReversed(), _REVERSED))

def _cursors(items: IEquatableTuple[int]) -> ReadOnlyArray[tuple[str, IReadOnlyCountableEnumerableList[int]]]:
    return (("queued", items.AsQueuedCursor()), ("stacked", items.AsStackedCursor()))

def _head(cursor: IReadOnlyCountableEnumerableList[int]) -> int|None:
    head = cursor.TryPeek()

    return head.GetValue() if head.HasValue() else None

def _enumerate(enumerator: IEnumerator[int]|None) -> ReadOnlyArray[int]|None:
    return None if enumerator is None else tuple(enumerator.AsIterator())

def _run(bench: type[unittest.TestCase], name: str) -> unittest.TestResult:
    result: unittest.TestResult = unittest.TestResult()

    bench(name).run(result)

    return result

class TestTheReadOnlyTuplesProvideCursors(unittest.TestCase):
    """D-87. A read-only tuple of the ordered set looked for its cursors on the read-only side of
    its container, and that side is the tuple itself: AsTuple() recursed while building the tuple,
    and the cursors of the tuple and of its reverse recursed when asked for. The benches of
    Registry.py that fell on the construction cover it again; these cover the cursors, which no
    bench asked for."""

    def test_a_cursor_reads_the_tuple_it_was_asked_of(self) -> None:
        for form, items, expected in _readOnlyTuples():
            for kind, cursor in _cursors(items):
                with self.subTest(form = form, cursor = kind):
                    self.assertEqual(_head(cursor), expected[0], f"the {kind} cursor of {form} has another head")
                    self.assertEqual(cursor.GetCount(), len(expected), f"the {kind} cursor of {form} counts otherwise")
                    self.assertEqual(tuple(cursor.AsIterable()), expected, f"the {kind} cursor of {form} reads another order")

    def test_a_cursor_follows_the_set(self) -> None:
        """A cursor reads its tuple when it is read, not when it is asked for: an insertion at the
        front moves the head of the direct tuple, an addition at the end that of its reverse."""

        items: IOrderedSet[int] = CreateOrderedSet(_CONTENT)
        direct: IEquatableTuple[int] = items.AsTuple()
        taken: ReadOnlyArray[tuple[str, str, IReadOnlyCountableEnumerableList[int], int]] = tuple(
            (form, kind, cursor, head) for form, subject, head in (("AsTuple()", direct, 9), ("AsTuple().AsReversed()", direct.AsReversed(), 7))
                                       for kind, cursor in _cursors(subject))

        items.AsList().Insert(0, 9)
        items.Add(7)

        for form, kind, cursor, head in taken:
            with self.subTest(form = form, cursor = kind): self.assertEqual(_head(cursor), head, f"the {kind} cursor of {form} did not follow the set")

class TestTheReversedTupleReadsInReverse(unittest.TestCase):
    """D-94. The base of the two read-only tuples delegated both enumerators to the container under
    @final, so the reversed tuple, whose container is the direct one, indexed in reverse and iterated
    forward, and so did everything that iterates it. GetAt was right, which is why nothing saw it:
    the snapshots of Registry.py read by index. Every route is asked here on both tuples; the direct
    one is the control that a route answers at all."""

    def test_every_route_reads_in_the_order_the_tuple_renders(self) -> None:
        for form, items, expected in _readOnlyTuples():
            routes: dict[str, Function[ReadOnlyArray[int]|None]] = {
                "GetAt":                     lambda: tuple(items.GetAt(i) for i in range(items.GetCount())),
                "AsIterable":                lambda: tuple(items.AsIterable()),
                "AsSequence":                lambda: tuple(items.AsSequence()),
                "TryGetEnumerator":          lambda: _enumerate(items.TryGetEnumerator()),
                "TryGetResumableEnumerator": lambda: _enumerate(items.TryGetResumableEnumerator())}

            for route, read in routes.items():
                with self.subTest(form = form, route = route): self.assertEqual(read(), expected, f"{form}.{route} reads another order")

    def test_a_mutation_invalidates_the_enumerators_of_the_reversed_tuple(self) -> None:
        """The correction changed who builds those enumerators: the collection's enumerator monitor,
        as for every generic reversed view, rather than the direct tuple. The invalidation a mutation
        brings has to survive the change."""

        getters: ReadOnlyArray[tuple[str, Converter[IEquatableTuple[int], IEnumerator[int]|None]]] = (
            ("TryGetEnumerator",          lambda items: items.TryGetEnumerator()),
            ("TryGetResumableEnumerator", lambda items: items.TryGetResumableEnumerator()))

        for name, get in getters:
            with self.subTest(enumerator = name):
                items: IOrderedSet[int] = CreateOrderedSet(_CONTENT)
                enumerator: IEnumerator[int]|None = get(items.AsTuple().AsReversed())

                if enumerator is None: self.fail(f"{name} gave no enumerator")

                self.assertTrue(enumerator.MoveNext(), f"{name} gave an empty enumerator")
                self.assertEqual(enumerator.GetCurrent(), _REVERSED[0], f"{name} did not start from the end")

                items.Add(7)

                with self.assertRaises(InvalidatedError): enumerator.MoveNext()

class TestTheCursorAndOrderBenchesCanFail(unittest.TestCase):
    """The benches of D-87 and D-94, run against the code as it stood before each was closed: green
    on the intact tree, red on the rebuilt one. The tuple classes are reached through the objects,
    as Contract.py reaches them, rather than imported by their private names."""

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, target: Any, rebuilt: dict[str, Any]) -> None:
        self.assertTrue(_run(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, **rebuilt): broken: unittest.TestResult = _run(bench, name)

        self.assertFalse(broken.wasSuccessful(), f"{name} did not fall on the rebuilt defect")

    def test_the_cursor_bench_falls_when_a_tuple_asks_itself_for_its_cursors(self) -> None:
        """As at d6c7a8f: the direct tuple asked the read-only side of its container for its cursors,
        and the reversed one was handed the reverse of that side. Either way the tuple asks itself.
        Each half is rebuilt alone, so that each is shown to be caught."""

        def asking(provider: Converter[Any, Any]) -> dict[str, Any]:
            def queued(self: Any) -> Any: return provider(self).AsQueuedCursor()
            def stacked(self: Any) -> Any: return provider(self).AsStackedCursor()

            return {"AsQueuedCursor": queued, "AsStackedCursor": stacked}

        def directSide(self: Any) -> Any: return self._GetContainer().AsReadOnly()
        def reversedSide(self: Any) -> Any: return self._GetContainer()._GetContainer().AsReadOnly().AsReversed()

        items: IEquatableTuple[int] = CreateOrderedSet(_CONTENT).AsTuple()

        for form, target, provider in (("AsTuple()", type(items), directSide), ("AsTuple().AsReversed()", type(items.AsReversed()), reversedSide)):
            with self.subTest(form = form): self.__assertFalls(TestTheReadOnlyTuplesProvideCursors, "test_a_cursor_reads_the_tuple_it_was_asked_of", target, asking(provider))

    def test_the_order_bench_falls_when_the_reversed_tuple_enumerates_its_container(self) -> None:
        """As before 4ae1862: both enumerators delegated to the container, which for the reversed
        tuple is the direct one."""

        def enumerator(self: Any) -> Any: return self._GetInnerContainer().TryGetEnumerator()
        def resumable(self: Any) -> Any: return self._GetInnerContainer().TryGetResumableEnumerator()

        self.__assertFalls(TestTheReversedTupleReadsInReverse, "test_every_route_reads_in_the_order_the_tuple_renders",
                           type(CreateOrderedSet(_CONTENT).AsTuple().AsReversed()), {"TryGetEnumerator": enumerator, "TryGetResumableEnumerator": resumable})

    def test_the_invalidation_bench_falls_when_an_enumerator_reads_a_copy(self) -> None:
        """No commit broke this one; the defect rebuilt is the likeliest way to break it: an
        enumerator over a copy of the content, which no mutation reaches."""

        def copied(self: Any) -> Any: return AsEnumerator(iter(tuple(self.GetAt(i) for i in range(self.GetCount()))))

        self.__assertFalls(TestTheReversedTupleReadsInReverse, "test_a_mutation_invalidates_the_enumerators_of_the_reversed_tuple",
                           type(CreateOrderedSet(_CONTENT).AsTuple().AsReversed()), {"TryGetEnumerator": copied})

_SET_CURSORS: ReadOnlyArray[tuple[str, Converter[IList[int], ICountableEnumerableList[int]]]] = (
    ("queued", lambda view: view.AsQueuedCursor()), ("stacked", lambda view: view.AsStackedCursor()))
"""The two cursors of the ordered set's list view, the writable ones."""

class TestTheOrderedSetCursorsWriteThroughTheSet(unittest.TestCase):
    """D-93. The list view of the ordered set handed both its cursor requests on to the list inside
    it, so that a cursor wrote to the order without the set: TryPop left the set holding the item it
    took, which TryAdd then refused; Push left a new item out of the set and took one it held a
    second time; Clear emptied the order alone. The view now provides cursors over itself, whose
    writes go through its own routes. The benches above write through every route of the view but
    these: no bench asked the view for a cursor."""

    def test_every_write_keeps_the_order_and_the_set_together(self) -> None:
        writes: ReadOnlyArray[tuple[str, Converter[ICountableEnumerableList[int], Any], dict[str, ReadOnlyArray[int]]]] = (
            ("TryPop()",          lambda cursor: cursor.TryPop(),          {"queued": (1, 2),          "stacked": (1, 2)}),
            ("Push(7)",           lambda cursor: cursor.Push(7),           {"queued": (0, 1, 2, 7),    "stacked": (7, 0, 1, 2)}),
            ("PushItems([8, 7])", lambda cursor: cursor.PushItems([8, 7]), {"queued": (0, 1, 2, 8, 7), "stacked": (7, 8, 0, 1, 2)}),
            ("PushRange([8, 7])", lambda cursor: cursor.PushRange([8, 7]), {"queued": (0, 1, 2, 8, 7), "stacked": (8, 7, 0, 1, 2)}),
            ("Clear()",           lambda cursor: cursor.Clear(),           {"queued": (),              "stacked": ()}))

        for kind, cursorOf in _SET_CURSORS:
            for label, write, orders in writes:
                with self.subTest(cursor = kind, write = label):
                    items, view = _create()

                    write(cursorOf(view))

                    self.assertEqual(_snapshot(items), orders[kind], f"{label} on the {kind} cursor left another order")

                    _assertInvariant(self, items, view, f"{label} on the {kind} cursor")

    def test_a_duplicate_is_refused_and_changes_nothing(self) -> None:
        writes: ReadOnlyArray[tuple[str, Converter[ICountableEnumerableList[int], Any]]] = (
            ("Push(1)",           lambda cursor: cursor.Push(1)),
            ("PushItems([7, 1])", lambda cursor: cursor.PushItems([7, 1])),
            ("PushRange([7, 1])", lambda cursor: cursor.PushRange([7, 1])))

        for kind, cursorOf in _SET_CURSORS:
            for label, write in writes:
                with self.subTest(cursor = kind, write = label):
                    items, view = _create()
                    cursor: ICountableEnumerableList[int] = cursorOf(view)

                    with self.assertRaises(DuplicateKeyError, msg = f"{label} on the {kind} cursor admitted a duplicate"): write(cursor)

                    self.assertEqual(_snapshot(items), _CONTENT, f"{label} on the {kind} cursor changed the order while refusing")

                    _assertInvariant(self, items, view, f"{label} on the {kind} cursor")

class TestTheOrderedSetCursorBenchesCanFail(unittest.TestCase):
    """The benches of D-93, run against the code as it stood before e9ecac4: green on the intact tree,
    red on the rebuilt one. The view's class is reached through the object."""

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, target: Any, rebuilt: dict[str, Any]) -> None:
        self.assertTrue(_run(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, **rebuilt): broken: unittest.TestResult = _run(bench, name)

        self.assertFalse(broken.wasSuccessful(), f"{name} did not fall on the rebuilt defect")

    def test_the_cursor_benches_fall_when_the_view_hands_its_cursors_on_to_its_list(self) -> None:
        """As before e9ecac4: _OrderedSetList carried AsQueuedCursor and AsStackedCursor, which asked
        the list inside the view for its own. Both have been inherited from ICursorProvider since
        e9ecac4; the substitution gives them back to the view's class. That list is reachable only
        by the attribute the class mangles, _OrderedSetList__list, which is asserted first, so that
        a rename fails here rather than in the bench."""

        view: IList[int] = CreateOrderedSet(_CONTENT).AsList()

        self.assertIn("_OrderedSetList__list", vars(view), "the view no longer holds its list under the name the rebuilt cursors read")

        def queued(self: Any) -> Any: return self._OrderedSetList__list.AsQueuedCursor()
        def stacked(self: Any) -> Any: return self._OrderedSetList__list.AsStackedCursor()

        for name in ("test_every_write_keeps_the_order_and_the_set_together", "test_a_duplicate_is_refused_and_changes_nothing"):
            with self.subTest(bench = name): self.__assertFalls(TestTheOrderedSetCursorsWriteThroughTheSet, name, type(view), {"AsQueuedCursor": queued, "AsStackedCursor": stacked})

if __name__ == '__main__': unittest.main()
