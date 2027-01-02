"""
Unit tests for indexable collections (WinCopies.Collections.Abstraction.Collection), for the immutable
tuples and ToImmutable (WinCopies.Collections.Extensions), and for the searches of
WinCopies.Collections.Util.

These tests use CPython's own list as the oracle: for every operation they
compare the framework's result against the same operation applied to a plain
list. Expected values are therefore never spelled out by hand, which keeps the
suite honest about slice and index semantics as it grows. The immutable tuples
and the searches take the Python tuple for theirs.
"""

import gc
import unittest
import weakref

from collections.abc import Callable, Iterable, Iterator, Sequence, MutableSequence
from contextlib import ExitStack
from itertools import chain, product
from typing import cast, overload, Any, NamedTuple
from unittest import mock

import WinCopies.Collections.Abstraction.Collection as AbstractionCollection
import WinCopies.Collections.Abstraction.Mapping.Extensions as MappingExtensions
import WinCopies.Collections.Abstraction.Source as AbstractionSource
import WinCopies.Collections.Extensions.Core as ExtensionsCore
import WinCopies.Collections.Extensions.Immutable as Immutable
import WinCopies.Collections.Extensions.Immutable.Projection as ImmutableProjection
import WinCopies.Collections.Extensions.Kernel as Kernel
import WinCopies.Collections.Extensions.View as View
import WinCopies.Collections.Extensions.View.Reversed as ViewReversed
import WinCopies.Collections.Util as Util
import WinCopies.Typing.Weak as TypingWeak

from WinCopies.Collections import EmptyException
from WinCopies.Collections.Abstraction.Collection import Tuple, EquatableTuple, HashableTuple, Array, List, SortedList, SizedArray, CreateTuple, CreateEquatableTuple, CreateHashableTuple, MakeHashableTuple, GetEmptyHashableTuple, GetTuple, GetEquatableTuple, CreateArray, CreateArrayList, CreateList, CreateListBuilder, CreateEquatableListBuilder, CreateSortedListBuilder, MakeList, MakeArray, MakeSizedList, CreateSizedList, TryCreateSizedList, CreateSortedList
from WinCopies.Collections.Abstraction.Mapping.Extensions import CreateOrderedSet
from WinCopies.Collections.Abstraction.Selection import Converters
from WinCopies.Collections.Abstraction.Selection.Collection import Tuple as SelectionTuple, EquatableTuple as SelectionEquatableTuple, HashableTuple as SelectionHashableTuple, Array as SelectionArray, List as SelectionList
from WinCopies.Collections.Core import Mutability
from WinCopies.Collections.Circular import (CircularList, CircularTuple, CircularEquatableTuple, CircularHashableTuple, CircularArray,
                                            RotatableList, RotatableTuple, RotatableEquatableTuple, RotatableArray)
from WinCopies.Collections.Extensions.Core import (ITuple, IHashableTuple, IList, ISortedTuple,
                                                   _ImmutableTuple, _ImmutableEquatableTuple, _ImmutableSortedTuple, _BuiltTuple, _BuiltEquatableTuple, _BuiltSortedTuple, _ReversedImmutableTuple, _ReversedImmutableEquatableTuple, _ReversedImmutableSortedTuple, #pyright: ignore[reportPrivateUsage]
                                                   ImmutableTuple, ImmutableEquatableTuple, ImmutableSortedTuple, CreateImmutableTuple, CreateImmutableEquatableTuple,
                                                   GetEmptyImmutableTuple, GetEmptyImmutableEquatableTuple, GetEmptyImmutableSortedTuple)
from WinCopies.Collections.Extensions.Immutable.Builder import BuilderStorage, ImmutableBuilderBase
from WinCopies.Collections.Extensions.Immutable.Reversed import ReversedImmutableTuple
from WinCopies.Collections.Extensions.Kernel import AreTuplesEqual
from WinCopies.Collections.Extensions.Reversed import IReversedSortedTuple
from WinCopies.Collections.Extensions.View.Reversed import _ReversedTuple, _ReversedEquatableTuple, _ReversedSortedTuple #pyright: ignore[reportPrivateUsage]
from WinCopies.Collections.Iteration import Select
from WinCopies.Collections.ObjectModel.Collection import ObservableCollection
from WinCopies.Collections.Range import SetValues
from WinCopies.Collections.Registry.Core import ActivatableMonitor
from WinCopies.Collections.Util import MakeSequence, CreateSequence, CreateTuple as CreatePyTuple, CreateList as CreatePyList
from WinCopies.Delegates import Compare
from WinCopies.String import StringifyIfNone
from WinCopies.Typing import INullable, InvalidOperationError
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Delegate import Method, Function, Converter, Selector, GenericMethod, GenericFunction, IndexedValueAction, ValueFunction
from WinCopies.Typing.Discard import InvalidatedError
from WinCopies.Typing.Pairing import DualNullableValueInfo

_SOURCE: Sequence[int] = (0, 1, 2, 3, 4)

def _fill(builder: Any, items: Iterable[int]) -> Any:
    """Adds items to a builder, which receives none when it is created."""

    builder.AddRange(items)

    return builder

def _create(items: ReadOnlyArray[int]|None = None) -> IList[int]:
    return CreateList(_SOURCE if items is None else items)

def _dump[T](items: ITuple[T]) -> ReadOnlyArray[T]:
    return CreatePyTuple(Select(range(items.GetCount()), items.GetAt))

def _format(key: slice) -> str:
    return f"[{StringifyIfNone(key.start)}:{StringifyIfNone(key.stop)}{StringifyIfNone(key.step, ':')}]"

def _GetSlices(*values: tuple[int|None, int|None]|tuple[int|None, int|None, int|None]) -> Sequence[slice]:
    return CreateSequence(Select(values, lambda value: slice(*value)))
def _GetSliceTuples(*values: tuple[tuple[int|None, int|None]|tuple[int|None, int|None, int|None], Sequence[int]]) -> Sequence[tuple[slice, Sequence[int]]]:
    return CreateSequence(Select(values, lambda value: (slice(*(value[0])), value[1])))

def _Iterate() -> Iterable[int]:
    return range(len(_SOURCE))

def _AssertEqual(testCase: unittest.TestCase, actual: ReadOnlyArray[int], expected: Sequence[int]) -> None:
    testCase.assertEqual(len(actual), len(expected))

    for _actual, _expected in zip(actual, expected): testCase.assertEqual(_actual, _expected)

_KEYS: Sequence[slice] = _GetSlices(
    (1, 3), (0, 2), (2, 5), (0, 5), (None, None),
    (3, 1), (2, 2), (10, 20),
    (0, 5, 2), (1, None, 2), (None, None, 3),
    (4, 1, -1), (4, 0, -2), (4, None, -1), (None, 1, -1),
    (None, None, -1), (None, None, -2), (None, None, -3), (1, 4, -1),
    (4, -1, -1), (None, -1), (-3, None), (-4, -1), (-1, None),
    (-2, -1), (None, -6), (-6, None), (-1, -1), (-5, None),
    # D-64. A bound past either end resolved to itself, where slice.indices clamps it, so the
    # slice deleted was not the slice asked for: [5:1:-1] was measured to delete nothing
    # against CPython's (0, 1), and [None:7:-1] to delete all but the first against CPython's
    # nothing at all. (10, 20) above reaches none of this -- RemoveValues clamps its own stop
    # to the count on the resizable path -- so an out-of-range bound needs a step to show.
    (5, 1, -1), (5, None, -1), (7, None, -1), (None, 7, -1), (7, 5, -1),
    (7, 2, -2), (None, 6, -2), (6, None, -3), (-9, 7, 1), (None, 7, 2))

class TestReversedView(unittest.TestCase):
    """A reversed view must satisfy reversed[k] == source[n - 1 - k] on every path."""

    def test_indexing_mirrors_the_source(self) -> None:
        collection: IList[int] = _create()
        reversed_: ITuple[int] = collection.AsReversed()
        count: int = collection.GetCount()

        for i in range(count):
            with self.subTest(index = i): self.assertEqual(reversed_.GetAt(i), collection.GetAt(count - 1 - i))

    def test_enumeration_yields_the_reversed_source(self) -> None:
        self.assertEqual(_dump(_create().AsReversed()), CreateSequence(reversed(_SOURCE)))

    def test_a_reversed_tuple_over_an_immutable_source_is_its_own_immutable_view(self) -> None:
        """A reversed tuple over an immutable source has nothing to revoke: it is immutable, and is its own
        immutable view, in each of its three kinds (Immuabilité Roadmap §4). No public path builds the
        sorted one over an immutable source, so it is built directly. Until 23c49c86, it asked a view
        monitor, which found no collection monitors on the source and gave its immutable copy: the
        reversed form of the source, which reads the same items but is another object. The two others are built
        through their constructors, since CreateTuple and CreateEquatableTuple give an immutable tuple over a Python
        tuple, whose reversed form is of another class."""

        for name, items, kind in (("Tuple", Tuple[int]((0, 1, 2)).AsReversed(), _ReversedTuple),
                                  ("EquatableTuple", EquatableTuple[int]((0, 1, 2)).AsReversed(), _ReversedEquatableTuple),
                                  ("ImmutableSortedTuple", _ReversedSortedTuple[int](_sorted((0, 1, 2))), _ReversedSortedTuple)):
            with self.subTest(carrier = name):
                self.assertIs(_kind(items), kind)
                self.assertTrue(items.IsImmutable())
                self.assertIs(items.AsImmutable(), items)

    def test_midpoint_is_a_fixed_point(self) -> None:
        """The middle index maps to itself, so it is the cheapest tell that the mapping is sound."""

        collection: IList[int] = _create()

        self.assertEqual(collection.AsReversed().GetAt(2), collection.GetAt(2))

    def __assertInserted(self, count: int, action: IndexedValueAction[IList[int]], expected: IndexedValueAction[MutableSequence[int]]) -> None:
        for size in (0, 1, 3, 5):
            source: ReadOnlyArray[int] = CreatePyTuple(range(size))

            for index in range(size + 1):
                with self.subTest(size = size, index = index, count = count):
                    collection: IList[int] = _create(source)

                    action(index, collection.AsReversed())

                    reference: MutableSequence[int] = CreatePyList(reversed(source))

                    expected(index, reference)

                    self.assertEqual(_dump(collection), CreatePyTuple(reversed(reference)))

    def test_try_insert_at_every_position(self) -> None:
        def insert(index: int, reference: MutableSequence[int]) -> None: reference.insert(index, 99)

        self.__assertInserted(1, lambda index, items: self.assertTrue(items.TryInsert(index, 99)), insert)

    def test_insert_at_every_position(self) -> None:
        def insert(index: int, reference: MutableSequence[int]) -> None: reference.insert(index, 99)

        self.__assertInserted(1, lambda index, items: items.AsMutableSequence().insert(index, 99), insert)

    def test_try_insert_range_at_every_position(self) -> None:
        """A single item hides a double reversal, so the range must carry several."""

        def check(values: Sequence[int]) -> None:
            def action(index: int, items: IList[int]) -> None: items.TryInsertRange(index, CreatePyList(values))
            def insert(index: int, reference: MutableSequence[int]) -> None: reference[index:index] = values

            self.__assertInserted(len(values), action, insert)
        def makeSequence(*values: ReadOnlyArray[int]) -> Sequence[ReadOnlyArray[int]]: return values

        for values in makeSequence((7, 8, 9), (9,), MakeSequence()): check(values)

    def test_add_appends_to_the_reversed_tail(self) -> None:
        collection: IList[int] = _create((0, 1, 2))

        collection.AsReversed().Add(99)

        self.assertEqual(_dump(collection), (99, 0, 1, 2))

    def test_add_range_appends_to_the_reversed_tail(self) -> None:
        collection: IList[int] = _create((0, 1, 2))

        collection.AsReversed().AddRange((7, 8, 9))

        self.assertEqual(_dump(collection), (9, 8, 7, 0, 1, 2))

    def test_removal_mirrors_the_source(self) -> None:
        for index in _Iterate():
            with self.subTest(index = index):
                collection: IList[int] = _create()

                self.assertTrue(collection.AsReversed().TryRemoveAt(index))

                reference: MutableSequence[int] = CreatePyList(reversed(_SOURCE))

                del reference[index]

                _AssertEqual(self, _dump(collection), CreateSequence(reversed(reference)))

class TestRemoveRange(unittest.TestCase):
    """TryRemoveRange must report what it did, and do exactly what it reports."""

    def test_valid_ranges_remove_and_report_true(self) -> None:
        for index in _Iterate():
            for count in range(1, len(_SOURCE) - index + 1):
                with self.subTest(index = index, count = count):
                    collection: IList[int] = _create()

                    self.assertTrue(collection.TryRemoveRange(index, count))

                    reference: MutableSequence[int] = CreatePyList(_SOURCE)

                    del reference[index:index + count]

                    _AssertEqual(self, _dump(collection), reference)

    def test_a_none_count_removes_to_the_end(self) -> None:
        for index in _Iterate():
            with self.subTest(index = index):
                collection: IList[int] = _create()

                self.assertTrue(collection.TryRemoveRange(index, None))
                self.assertEqual(_dump(collection), _SOURCE[:index])

    def test_rejected_ranges_report_false_and_change_nothing(self) -> None:
        for index, count in ((0, 0), (2, 0), (0, 99), (2, 4), (4, 2), (5, 1), (-1, 2)):
            with self.subTest(index = index, count = count):
                collection: IList[int] = _create()

                self.assertFalse(collection.TryRemoveRange(index, count))
                self.assertEqual(_dump(collection), _SOURCE)

class TestSliceSemantics(unittest.TestCase):
    """Slice deletion and assignment must agree with CPython on every form."""

    def test_deletion_matches_python(self) -> None:
        for key in _KEYS:
            with self.subTest(key = _format(key)):
                collection: IList[int] = _create()

                del collection.AsMutableSequence()[key]

                reference: MutableSequence[int] = CreatePyList(_SOURCE)

                del reference[key]

                _AssertEqual(self, _dump(collection), reference)

    def test_assignment_matches_python(self) -> None:
        cases: Sequence[tuple[slice, Sequence[int]]] = _GetSliceTuples(
            ((1, 3), (9, 9)), ((1, 3), (7, 8, 9)), ((1, 3), ()),
            ((0, 5), ()), ((2, 2), (9,)),
            ((0, 5, 2), (7, 8, 9)), ((None, None, 2), (7, 8, 9)),
            ((4, 1, -1), (7, 8, 9)), ((None, 1, -1), (7, 8, 9)),
            ((None, None, -1), (5, 6, 7, 8, 9)), ((4, None, -1), (5, 6, 7, 8, 9)),
            ((4, 0, -2), (7, 8)), ((None, None, -2), (7, 8, 9)),
            # D-64, on the keys CPython accepts: a start or a stop past an end, which
            # resolved to itself and addressed a slice the caller never asked for. Measured
            # before the clamp: [7:2:-1] = (7, 8) left (0, 1, 2, 8, 7, 3, 4), two items longer
            # than the list it was given, and [7:1:-3] = (7,) wrote at index 2 where CPython
            # writes at 4.
            ((7, 2, -1), (7, 8)), ((5, None, -1), (7, 8, 9, 10, 11)),
            ((4, 7, -1), ()), ((7, 1, -3), (7,)),
            ((-6, 7, 1), (7, 8)), ((None, 7), (9,)), ((9, None), (9,)),
            ((-3, None), (9,)), ((None, -1), (9,)))

        for key, values in cases:
            with self.subTest(key = _format(key), values = values):
                collection: IList[int] = _create()

                SetValues(collection, key, CreatePyList(values))

                reference: MutableSequence[int] = CreatePyList(_SOURCE)
                reference[key] = values

                _AssertEqual(self, _dump(collection), reference)

    def test_assignment_refuses_what_python_refuses(self) -> None:
        """D-61. The oracle's other half: the sizes CPython will not take.

        test_assignment_matches_python compares two contents, so it can only carry keys
        CPython accepts -- and every negative-step row it held happened to be exact-size,
        which is how D-61 passed through it. CPython treats every step but 1 as an extended
        slice, whose assignment must be exactly the slice's length. A step of -1 reversed into
        the resizable step of 1 and resized the list instead: measured on (0, 1, 2, 3, 4),
        [::-1] = (7, 8) left (8, 7), [4:1:-1] = () left (0, 1), and [4:-1:-1] = (7, 8, 9)
        left eight elements where it found five.

        The oracle is asserted first on every row, so that a row which stops being a refusal
        in CPython reads as this bench needing rewriting rather than as the framework passing.
        """

        cases: Sequence[tuple[slice, Sequence[int]]] = _GetSliceTuples(
            # Step -1, which is where the divergence was: short, long, and empty against a
            # non-empty slice. The last two keys resolve to an empty slice, so any assignment
            # at all is one item too many.
            ((None, None, -1), (7, 8)), ((4, 1, -1), (7, 8)),
            ((4, 1, -1), (1, 2, 3, 4)), ((4, 1, -1), ()), ((None, None, -1), ()),
            ((1, 4, -1), (7,)), ((4, -1, -1), (7, 8, 9)),
            # A bound past an end, which is D-64's ground: the rule has to be applied to the
            # clamped length, or it refuses by a length no slice ever had.
            ((None, 9, -1), (7, 8, 9, 10, 11)), ((9, None, -1), (7, 8)),
            # The steps that already refused, so that the one rule is seen to hold for all of
            # them rather than only for the step it was added at.
            ((None, None, -2), (7, 8)), ((None, None, -3), (7, 8, 9, 9)),
            ((None, None, 2), (7, 8)), ((0, 5, 2), (7, 8)))

        for key, values in cases:
            with self.subTest(key = _format(key), values = values):
                with self.assertRaises(ValueError, msg = "CPython accepts this: the row, not the framework, is wrong"): CreatePyList(_SOURCE)[key] = values

                collection: IList[int] = _create()

                with self.assertRaises(ValueError): SetValues(collection, key, CreatePyList(values))

                # A refusal that had already written part of the slice would satisfy the raise
                # above, which is half of what D-61 did on the resizable branch.
                _AssertEqual(self, _dump(collection), _SOURCE)

    def test_assignment_accepts_a_single_pass_iterable(self) -> None:
        collection: IList[int] = _create()

        SetValues(collection, slice(1, 3), (value for value in (9, 9)))

        reference: MutableSequence[int] = CreatePyList(_SOURCE)
        reference[1:3] = [9, 9]

        _AssertEqual(self, _dump(collection), reference)

    def test_a_stepped_slice_accepts_a_single_pass_iterable(self) -> None:
        """Every stepped slice measures the values before writing, and measuring a one-pass
        iterable consumes it.

        The case above covers the step of 1, which resizes and never counts. A step that
        counts went through a queue whose GetCount() was measured at 0 before the iterable is
        drained, so every one of these raised "a sequence of size 0" against a slice that
        wanted three. The negative steps carry the second half of the same seam: the count is
        taken before the reversal, so what the reversal receives has to be the counted items
        and not the caller's exhausted iterable.
        """

        cases: Sequence[tuple[slice, Sequence[int]]] = _GetSliceTuples(
            ((0, 5, 2), (7, 8, 9)), ((None, None, 2), (7, 8, 9)),
            ((4, 1, -1), (7, 8, 9)), ((None, None, -1), (5, 6, 7, 8, 9)),
            ((4, 0, -2), (7, 8)), ((None, None, -2), (7, 8, 9)))

        for key, values in cases:
            with self.subTest(key = _format(key), values = values):
                collection: IList[int] = _create()

                SetValues(collection, key, (value for value in values))

                reference: MutableSequence[int] = CreatePyList(_SOURCE)
                reference[key] = values

                _AssertEqual(self, _dump(collection), reference)

class TestTryMembersDoNotRaise(unittest.TestCase):
    """A Try* member reports a refusal; only its throwing counterpart raises."""

    def __createFull(self) -> IList[int]:
        return CreateSizedList([0, 1, 2])

    def test_try_insert_refuses_at_every_bound(self) -> None:
        for index in (0, 3):
            with self.subTest(index = index):
                collection: IList[int] = self.__createFull()

                self.assertIsNot(collection.AsReversed().TryInsert(index, 9), True)
                self.assertEqual(_dump(collection), (0, 1, 2))

    def test_try_insert_range_refuses_at_every_bound(self) -> None:
        for index in (0, 3):
            with self.subTest(index = index):
                collection: IList[int] = self.__createFull()

                self.assertIsNot(collection.AsReversed().TryInsertRange(index, [9]), True)
                self.assertEqual(_dump(collection), (0, 1, 2))

class TestEmptyRange(unittest.TestCase):
    """Inserting nothing is a trivial success, not a failure."""

    def test_insert_range_accepts_an_empty_range(self) -> None:
        collection: IList[int] = _create()

        collection.InsertRange(0, [])

        self.assertEqual(_dump(collection), _SOURCE)

    def test_insert_values_accepts_no_value(self) -> None:
        collection: IList[int] = _create()

        collection.InsertValues(0)

        self.assertEqual(_dump(collection), _SOURCE)

_TUPLE_CONTENTS: Sequence[ReadOnlyArray[int]] = ((), (1,), (1, 2), (1, 2, 1, 3), (1, 1, 2, 3), (0, 1, 2, 3, 4))
"""The items of the immutable tuples: none, one and several, with an item that comes back, so that its
first and last occurrences differ."""
_SORTED_CONTENTS: Sequence[ReadOnlyArray[int]] = ((), (1,), (1, 1), (1, 1, 2, 3), (1, 2, 2, 2, 3), (0, 1, 2, 3, 4))
"""The items of the sorted immutable tuples, ties included."""
_VALUES: range = range(-1, 6)
"""The values sought in the immutable tuples: each of their items, and one beyond each end."""

type _Immutable = tuple[str, Any, ReadOnlyArray[int], bool|None]

def _sorted(items: ReadOnlyArray[int]) -> ISortedTuple[int]:
    return CreateSortedList(items).ToImmutableSorted()

def _immutableTuples() -> Iterator[_Immutable]:
    """Every immutable tuple at hand, with the items that it reads and, for a sorted one, whether they
    descend: each type built on its items, and as the reversed form of a tuple built on them backwards.
    The built tuples hold a list. The reversed form of a sorted tuple descends."""

    def build(kind: Converter[Sequence[int], Any]) -> Converter[ReadOnlyArray[int], Any]: return lambda items: kind(CreatePyList(items))

    for name, create in (("ImmutableTuple", CreateImmutableTuple), ("ImmutableEquatableTuple", CreateImmutableEquatableTuple),
                         ("BuiltTuple", build(_BuiltTuple)), ("BuiltEquatableTuple", build(_BuiltEquatableTuple))):
        for items in _TUPLE_CONTENTS:
            yield (f"{name}{items}", create(items), items, None)
            yield (f"{name}{items[::-1]}.AsReversed()", create(items[::-1]).AsReversed(), items, None)

    for items in _SORTED_CONTENTS:
        for name, create in (("ImmutableSortedTuple", _sorted), ("BuiltSortedTuple", build(_BuiltSortedTuple))):
            yield (f"{name}{items}", create(items), items, False)
            yield (f"{name}{items}.AsReversed()", create(items).AsReversed(), items[::-1], True)

def _slices(tuples: Iterable[_Immutable]) -> Iterator[_Immutable]:
    """The slices of the given tuples by every key of _KEYS, each with the items of Python's slice. A
    negative step runs the other way: it turns an ascending sorted tuple into a descending one, and the
    reverse."""

    for name, items, expected, descending in tuples:
        for key in _KEYS:
            yield (f"{name}{_format(key)}", items.SliceAt(key), expected[key], None if descending is None else descending != (key.step is not None and key.step < 0))

def _everyImmutableTuple() -> Iterator[_Immutable]:
    return chain(_immutableTuples(), _slices(_immutableTuples()))

def _kind(items: object) -> type[object]:
    return type(items)

_REVERSED: dict[type[object], type[object]] = {_ReversedImmutableTuple: _ImmutableTuple, _ReversedImmutableEquatableTuple: _ImmutableEquatableTuple, _ReversedImmutableSortedTuple: _ImmutableSortedTuple}
_BUILT: dict[type[object], type[object]] = {_BuiltTuple: _ImmutableTuple, _BuiltEquatableTuple: _ImmutableEquatableTuple, _BuiltSortedTuple: _ImmutableSortedTuple}

def _family(items: object) -> type[object]:
    """The type of an immutable tuple that holds a Python tuple, for each of the types that share its kind: the
    built tuple, which holds a list, and the reversed view."""

    return (_REVERSED|_BUILT).get(_kind(items), _kind(items))

def _container(items: Any) -> Any:
    """The container that an immutable tuple holds, or, for a reversed view, that of the tuple that it reads."""

    return (items.AsReversed() if _kind(items) in _REVERSED else items)._GetItems()

def _equal(x: int, y: int) -> bool:
    return x == y

def _tenfold(item: int) -> int:
    return item * 10

def _assertBisects(testCase: unittest.TestCase, name: str, items: Any, expected: ReadOnlyArray[int], descending: bool) -> None:
    """Checks that a sorted carrier bisects each of _VALUES in the order in which it reads its items. An
    ascending carrier bounds a value by the items below it on the left, and by the items not above it on
    the right; a descending one, by the items above it, then by the items not below it. TryBisectWithKey
    runs with a key that keeps the order."""

    for value in _VALUES:
        left: int = sum(1 for item in expected if (item > value if descending else item < value))
        right: int = sum(1 for item in expected if (item >= value if descending else item <= value))

        for isRight, bound in ((False, left), (True, right)):
            with testCase.subTest(carrier = name, value = value, right = isRight):
                for result in (items.TryBisect(value, isRight), items.TryBisectWithKey(value * 10, _tenfold, isRight)):
                    testCase.assertEqual((result.GetKey(), result.GetValue()), (bound, value in expected))

def _run(bench: type[unittest.TestCase], name: str, failfast: bool = False) -> unittest.TestResult:
    """Runs a bench into a result of its own. A run that only has to show the bench falls stops at its
    first failure."""

    result: unittest.TestResult = unittest.TestResult()

    result.failfast = failfast

    bench(name).run(result)

    return result

def _newEmptyTuples() -> Iterator[Any]:
    """Patches that give each form of immutable tuple an empty tuple of its own. The shared ones keep the forms
    derived from them, so that those built on a rebuilt defect would outlive it, and reach the next benches."""

    for name, empty in (("__emptyTuple", _ImmutableTuple(())), ("__emptyEquatableTuple", _ImmutableEquatableTuple(())), ("__emptySortedTuple", _ImmutableSortedTuple(()))):
        yield mock.patch.object(ExtensionsCore, name, empty)

    yield mock.patch.object(AbstractionCollection, "__emptyHashableTuple", HashableTuple[int](()))

def _assertFalls(testCase: unittest.TestCase, bench: type[unittest.TestCase], name: str, *patches: Any) -> None:
    """Checks that a bench passes on the intact tree, and fails on the tree that the patches rebuild. It
    must fail by an assertion: an error could come from the rebuilding rather than from the bench."""

    testCase.assertTrue(_run(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

    with ExitStack() as stack:
        for patch in chain(patches, _newEmptyTuples()): stack.enter_context(patch)

        broken: unittest.TestResult = _run(bench, name, True)

    testCase.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
    testCase.assertGreater(len(broken.failures), 0, f"{name} did not fall on the rebuilt defect")

class TestAnImmutableTupleReadsLikeAPythonTuple(unittest.TestCase):
    """The immutable tuples, on the oracle of the Python tuple that each should read: the three types, in
    both orders, and their slices by every key of _KEYS.

    D-150 lived in the reversed form, which shared the items of its source and translated the index only
    in TryGetValue (Immuabilité 6.1 §6.2). Enumeration and GetAt were right; indexing, slicing, the
    string, the searches, the equality and the immutable copy read the order of the source, and the
    reversed form of a slice was its whole parent. From 4c18c502 on, each tuple held its items in its own
    order (Immuabilité 6.2 §2). The reversed form is now a view again, of a type of its own, whose every
    member translates what it reads.

    D-151, the reversed form and the plain copy built before anyone asks for them, has no bench: only a
    count of the tuples built would show it, and these benches count no internal work."""

    def __assertReads(self, items: Any, expected: ReadOnlyArray[int]) -> None:
        count: int = len(expected)

        self.assertEqual(items.GetCount(), count)
        self.assertEqual(CreatePyTuple(items), expected)
        self.assertEqual(CreatePyTuple(reversed(items)), expected[::-1])
        self.assertEqual(_dump(items), expected)

        for name in ("TryGetEnumerator", "TryGetResumableEnumerator"): self.assertEqual(CreatePyTuple(getattr(items, name)().AsIterator()), expected, name)

        for index in range(-count, count): self.assertEqual(items[index], expected[index], f"[{index}]")
        for key in _KEYS: self.assertEqual(CreatePyTuple(items[key]), expected[key], _format(key))
        for value in _VALUES: self.assertEqual(items.Contains(value), value in expected, f"Contains({value})")

    def test_indexing_enumeration_and_slicing_match_python(self) -> None:
        for name, items, expected, _ in _everyImmutableTuple():
            with self.subTest(carrier = name): self.__assertReads(items, expected)

    def test_iterating_an_immutable_tuple_iterates_its_python_tuple(self) -> None:
        """Nothing can change an immutable tuple during a loop, so that Python iterates its items directly, and
        not through the enumerator of the framework, which TryGetEnumerator still gives. So does a built tuple
        with its list. A reversed view
        copies nothing: Python iterates the items of its source, from the last one. Each iteration starts
        afresh."""

        for name, items, expected, _ in _everyImmutableTuple():
            with self.subTest(carrier = name):
                first: Iterator[int] = iter(items)

                self.assertIs(_kind(first), _kind(reversed(_container(items)) if _kind(items) in _REVERSED else iter(_container(items))))
                self.assertIsNot(iter(items), first)

                self.assertEqual(CreatePyTuple(first), expected)
                self.assertEqual(CreatePyTuple(items), expected)

    def test_a_slice_is_a_tuple_of_the_same_type(self) -> None:
        for name, items, _, _ in _immutableTuples():
            for key in _KEYS:
                with self.subTest(carrier = name, key = _format(key)): self.assertIs(_family(items.SliceAt(key)), _family(items))

    def test_the_reversed_form_reads_backwards_and_has_this_tuple_for_its_own(self) -> None:
        for name, items, expected, _ in _everyImmutableTuple():
            with self.subTest(carrier = name):
                reversedForm: Any = items.AsReversed()

                self.assertIs(_family(reversedForm), _family(items))
                self.assertIs(items.AsReversed(), reversedForm)
                self.assertIs(reversedForm.AsReversed(), items)

                self.__assertReads(reversedForm, expected[::-1])

    def test_the_string_is_that_of_the_python_tuple(self) -> None:
        """The string of an immutable tuple is that of the Python tuple of its items, (1,) for a single one,
        since (1) reads in Python as a number between parentheses. Every read-only sequence follows it since
        144d0a51 (Immuabilité 6.1 §4.5)."""

        for name, items, expected, _ in _everyImmutableTuple():
            with self.subTest(carrier = name): self.assertEqual(items.ToString(), str(expected))

    def test_a_search_answers_the_index_that_GetAt_reads(self) -> None:
        """FindLastIndex counts from the start in every family (D-152), so that GetAt(FindLastIndex(x))
        reads x. A sorted tuple searches by bisection when no predicate is given, and item by item otherwise:
        both ways are run."""

        for name, items, expected, _ in _everyImmutableTuple():
            for value in _VALUES:
                first, last = (expected.index(value), len(expected) - 1 - expected[::-1].index(value)) if value in expected else (-1, -1)

                for predicate in (None, _equal):
                    with self.subTest(carrier = name, value = value, predicate = predicate is not None):
                        self.assertEqual(items.FindFirstIndex(value, predicate), first)
                        self.assertEqual(items.FindLastIndex(value, predicate), last)

    def test_a_sorted_tuple_bisects_in_its_own_order(self) -> None:
        """The reversed form of an ascending tuple descends, and its slices by a negative step run the other
        way."""

        for name, items, expected, descending in _everyImmutableTuple():
            if descending is not None: _assertBisects(self, name, items, expected, descending)

    def test_an_equatable_tuple_equals_the_same_items_in_the_same_order(self) -> None:
        for name, items, expected, _ in _everyImmutableTuple():
            if _family(items) is not _ImmutableEquatableTuple: continue

            for label, other, equal in (("ImmutableEquatableTuple", CreateImmutableEquatableTuple(expected), True),
                                 ("BuiltEquatableTuple", _BuiltEquatableTuple(CreatePyList(expected)), True),
                                 ("BuiltEquatableTuple, one item more", _BuiltEquatableTuple(CreatePyList(expected + (9,))), False),
                                 ("EquatableTuple", EquatableTuple[int](expected), True),
                                 ("EquatableTuple over a list", EquatableTuple[int](CreatePyList(expected)), True),
                                 ("HashableTuple", CreateHashableTuple(expected), True),
                                 ("the reversed form of the items backwards", CreateImmutableEquatableTuple(expected[::-1]).AsReversed(), True),
                                 ("the items backwards", CreateImmutableEquatableTuple(expected[::-1]), expected == expected[::-1]),
                                 ("the reversed form of the items", CreateImmutableEquatableTuple(expected).AsReversed(), expected == expected[::-1]),
                                 ("one item more", CreateImmutableEquatableTuple(expected + (9,)), False)):
                with self.subTest(carrier = name, other = label):
                    self.assertEqual(items.Equals(other), equal)
                    self.assertEqual(other.Equals(items), equal)

    def test_equatable_tuples_over_the_same_python_tuple_are_equal_whatever_their_family(self) -> None:
        """Python holds an item equal to itself when it compares two tuples, and not when two items are compared: a
        NaN, which differs from itself, tells which of the two a family does. An immutable tuple and a tuple of the
        abstraction each compared their Python tuples with their own family only, and compared the items one by one
        with the other: on a thousand items, 5 ms in place of 0.8 µs, and another answer here."""

        items: ReadOnlyArray[float] = (float("nan"), 1.0)
        tuples: ReadOnlyArray[tuple[str, Any]] = (
            ("EquatableTuple", EquatableTuple[float](items)),
            ("HashableTuple", CreateHashableTuple(items)),
            ("ImmutableEquatableTuple", CreateImmutableEquatableTuple(items)),
            ("the tuple that CreateEquatableTuple gives", CreateEquatableTuple(items)))

        for (xName, x), (yName, y) in product(tuples, tuples):
            with self.subTest(x = xName, y = yName): self.assertTrue(x.Equals(y))

    def test_a_built_tuple_shares_its_list_without_exposing_it(self) -> None:
        """A built tuple holds the list that it receives, and copies nothing: its reversed form and its plain form
        read the same list. Nothing that it gives as a Python object is that list, whose holder could change
        the tuple. Its slices are tuples of the other family, which hold a Python tuple; for a sorted one, a
        negative step gives the reversed form of such a tuple, unless it selects nothing."""

        for kind in _BUILT:
            with self.subTest(carrier = kind.__name__):
                items: list[int] = [0, 1, 2]
                built: Any = cast(Converter[list[int], Any], kind)(items)

                for form in (built, built.AsReversed(), built.ToImmutable(), built.AsReversed().ToImmutable()): self.assertIs(_container(form), items)
                for method in ("AsSequence", "AsCollection", "AsIterable", "AsSized", "AsContainer"): self.assertIs(getattr(built, method)(), built, method)

                for key in _KEYS:
                    self.assertIs(_kind(built[key]), tuple, _format(key))

                    isDescending: bool = kind is _BuiltSortedTuple and key.step is not None and key.step < 0 and len(items[key]) > 0

                    self.assertIs(_kind(built.SliceAt(key)), _ReversedImmutableSortedTuple if isDescending else _BUILT[kind], _format(key))

    def test_every_immutable_tuple_without_items_is_the_empty_one(self) -> None:
        """Nothing can tell two immutable tuples without items apart, so that each form has one, which the
        factories, the copies, the slices and the reversed forms all give back. Its reversed form is itself."""

        nothing: slice = slice(0, 0)
        backwards: slice = slice(0, 0, -1)
        hashableTuple: IHashableTuple[int] = MakeHashableTuple(1, 2)

        plain: ImmutableTuple[int] = GetEmptyImmutableTuple()
        equatable: ImmutableEquatableTuple[int] = GetEmptyImmutableEquatableTuple()
        sortedTuple: ImmutableSortedTuple[int] = GetEmptyImmutableSortedTuple()
        hashable: IHashableTuple[int] = GetEmptyHashableTuple()

        def create(factory: Function[Any]) -> Any: return factory()

        answers: ReadOnlyArray[tuple[str, Any, Any]] = (
            ("the immutable tuple of ()", CreateImmutableTuple(tuple[int]()), plain),
            ("that of a generator", CreateImmutableTuple(item for item in tuple[int]()), plain),
            ("the copy of a list", create(MakeList).ToImmutable(), plain),
            ("the copy of a tuple", Tuple[int](tuple[int]()).ToImmutable(), plain),
            ("the tuple of ()", CreateTuple(tuple[int]()), plain),
            ("that of a generator", CreateTuple(item for item in tuple[int]()), plain),
            ("a slice of a tuple over a tuple", Tuple[int]((1, 2)).SliceAt(nothing), plain),
            ("a slice of a tuple over a list", CreateTuple([1, 2]).SliceAt(nothing), plain),
            ("the copy of a list builder", create(CreateListBuilder).ToImmutable(), plain),
            ("the copy of a sorted list", CreateSortedList(tuple[int]()).ToImmutable(), plain),
            ("the reversed form of the plain one", plain.AsReversed(), plain),
            ("the plain form of the equatable one", equatable.ToImmutable(), plain),
            ("the plain form of the sorted one", sortedTuple.ToImmutable(), plain),
            ("the plain form of the hashable one", hashable.ToImmutable(), plain),

            ("the immutable equatable tuple of ()", CreateImmutableEquatableTuple(tuple[int]()), equatable),
            ("the equatable copy of an equatable tuple", EquatableTuple[int](tuple[int]()).ToImmutableEquatable(), equatable),
            ("the equatable tuple of ()", CreateEquatableTuple(tuple[int]()), equatable),
            ("that of a list that it copies", CreateEquatableTuple(list[int](), True), equatable),
            ("a slice of an equatable tuple over a tuple", EquatableTuple[int]((1, 2)).SliceAt(nothing), equatable),
            ("a slice of an equatable tuple over a list", CreateEquatableTuple([1, 2]).SliceAt(nothing), equatable),
            ("the reversed form of the equatable one", equatable.AsReversed(), equatable),
            ("the equatable form of the hashable one", hashable.ToImmutableEquatable(), equatable),

            ("the sorted copy of a sorted list", CreateSortedList(tuple[int]()).ToImmutableSorted(), sortedTuple),
            ("the reversed form of the sorted one", sortedTuple.AsReversed(), sortedTuple),

            ("the hashable tuple of ()", CreateHashableTuple(tuple[int]()), hashable),
            ("the reversed form of the hashable one", hashable.AsReversed(), hashable),
            ("a slice of a hashable tuple", hashableTuple.SliceAt(nothing), hashable),
            ("a slice of the reversed form of a hashable tuple", hashableTuple.AsReversed().SliceAt(nothing), hashable),

            *((f"the slice of {name} by {_format(key)}", items.SliceAt(key), empty) for name, items, empty in (
                ("ImmutableTuple", CreateImmutableTuple((1, 2)), plain), ("BuiltTuple", _BuiltTuple([1, 2]), plain),
                ("ImmutableEquatableTuple", CreateImmutableEquatableTuple((1, 2)), equatable), ("BuiltEquatableTuple", _BuiltEquatableTuple([1, 2]), equatable),
                ("ImmutableSortedTuple", _sorted((1, 2)), sortedTuple), ("BuiltSortedTuple", _BuiltSortedTuple([1, 2]), sortedTuple),
                ("ImmutableTuple.AsReversed()", CreateImmutableTuple((1, 2)).AsReversed(), plain)) for key in (nothing, backwards)))

        for name, items, empty in answers:
            with self.subTest(source = name): self.assertIs(items, empty)

    def test_an_immutable_tuple_is_its_own_immutable_form(self) -> None:
        """An immutable tuple is its own read-only and immutable views. An equatable or a sorted one is
        also its own immutable form of its kind, through ToImmutableEquatable or ToImmutableSorted, and
        builds its plain ImmutableTuple, in its own order, at the first ToImmutable, then gives it back
        every time (Immuabilité 6.2 §2)."""

        for name, items, expected, descending in _everyImmutableTuple():
            with self.subTest(carrier = name):
                self.assertIs(items.AsReadOnly(), items)
                self.assertIs(items.AsImmutable(), items)

                if _family(items) is _ImmutableTuple: self.assertIs(items.ToImmutable(), items)
                else:
                    self.assertIs(items.ToImmutableEquatable() if descending is None else items.ToImmutableSorted(), items)

                    immutable: Any = items.ToImmutable()

                    self.assertIs(_family(immutable), _ImmutableTuple)
                    self.assertEqual(CreatePyTuple(immutable), expected)
                    self.assertIs(items.ToImmutable(), immutable)

def _families() -> Iterator[tuple[str, Any, Method[Any]|None]]:
    """A collection of each indexable family at hand, with a change that its immutable copy must not see,
    or None if it cannot change. A tuple over a Python list sees the list change."""

    source: list[int] = [0, 1, 2]

    yield ("a tuple over a list", CreateTuple(source), lambda _: source.append(3))
    yield ("a tuple over a tuple", Tuple[int]((0, 1, 2)), None)
    yield ("the tuple that CreateTuple gives over a tuple", CreateTuple((0, 1, 2)), None)
    yield ("an equatable tuple", EquatableTuple[int]((0, 1, 2)), None)
    yield ("the tuple that CreateEquatableTuple gives over a tuple", CreateEquatableTuple((0, 1, 2)), None)
    yield ("a hashable tuple", CreateHashableTuple((0, 1, 2)), None)
    yield ("an array", CreateArray([0, 1, 2]), lambda array: array.SetAt(0, 9))
    yield ("a list", CreateList([0, 1, 2]), lambda items: items.Add(3))
    yield ("a sized list", CreateSizedList([0, 1, 2]), lambda items: items.SetAt(0, 9))
    yield ("a sorted list", CreateSortedList([2, 0, 1]), lambda items: items.Add(3))
    yield ("the reversed form of an array", CreateArray([0, 1, 2]).AsReversed(), lambda array: array.SetAt(0, 9))
    yield ("the reversed form of a list", CreateList([0, 1, 2]).AsReversed(), lambda items: items.Add(3))
    yield ("the reversed form of a sorted list", CreateSortedList([0, 1, 2]).AsReversed(), lambda items: items.Add(3))

type _Kept = tuple[str, Any, str, Function[object]|None]

def _then[T](items: T, change: Converter[T, object]) -> Function[object]: return lambda: change(items)

def _keptWeakly() -> Iterator[_Kept]:
    """The collections whose immutable copies are projections, kept weakly (fa519e5e, 0a37ae3b), each with the
    method that returns a copy, and a change that must drop the copy kept, or None for one that cannot change. The
    changes go through every kind of write: the collection's own, its source's, and the rotation. Each collection is
    tracked: one that encapsulates a Python sequence copies at each call (6d4e2b7f), so the lists, the arrays and the
    sized lists are built through MakeList, MakeArray and MakeSizedList, or over a tuple, rather than over a list. A
    sized list built over a sequence that is not mutable copies it into a list of its own, and so is tracked (4c4c2408).
    A tuple over a list of the framework gives the copy of that list (6d4e2b7f), and the tuples that read a modifiable
    container keep their copy if it is tracked. The slice that a list or an array creates over a list, and the list of a
    sized array, are handed over to the collection that holds them, which is tracked (3e121a4d); the slice of a sorted
    list by a negative step is the reversed form of a new sorted list (fa5a2318)."""

    changes: ReadOnlyArray[tuple[str, Converter[IList[int], object]]] = (
        ("Add", lambda items: items.Add(3)),
        ("SetAt", lambda items: items.SetAt(0, 9)),
        ("TryRemoveAt", lambda items: items.TryRemoveAt(0)),
        ("Clear", lambda items: items.Clear()))

    for name, change in changes:
        aList: IList[int] = MakeList(0, 1, 2)

        yield (f"a list, {name}", aList, "ToImmutable", _then(aList, change))

    array: Any = MakeArray(0, 1, 2)
    sized: Any = MakeSizedList(0, 1, 2)
    sizedOverATuple: Any = CreateSizedList((0, 1, 2))
    arrayList: Any = CreateArrayList(3, ValueFunction[int](7))
    reversedSource: IList[int] = MakeList(0, 1, 2)

    yield ("an array", array, "ToImmutable", _then(array, lambda items: items.SetAt(0, 9)))
    yield ("a sized list", sized, "ToImmutable", _then(sized, lambda items: items.SetAt(0, 9)))
    yield ("a sized list over a tuple", sizedOverATuple, "ToImmutable", _then(sizedOverATuple, lambda items: items.SetAt(0, 9)))

    listSlice: Any = MakeList(0, 1, 2, 3).SliceAt(slice(1, 4))
    arraySlice: Any = MakeArray(0, 1, 2, 3).SliceAt(slice(1, 4))
    pythonListSlice: Any = CreateList([0, 1, 2, 3]).SliceAt(slice(1, 4))
    sizedArray: Any = SizedArray[int](3, 7)

    yield ("the slice of a list", listSlice, "ToImmutable", _then(listSlice, lambda items: items.SetAt(0, 9)))
    yield ("the slice of an array", arraySlice, "ToImmutable", _then(arraySlice, lambda items: items.SetAt(0, 9)))
    yield ("the slice of a list over a Python list", pythonListSlice, "ToImmutable", _then(pythonListSlice, lambda items: items.SetAt(0, 9)))
    yield ("a sized array", sizedArray, "ToImmutable", _then(sizedArray, lambda items: items.SetAt(0, 9)))
    yield ("an array list", arrayList, "ToImmutable", _then(arrayList, lambda items: items.SetAt(0, 8)))
    yield ("the reversed form of a list", reversedSource.AsReversed(), "ToImmutable", _then(reversedSource, lambda items: items.Add(3)))

    for method in ("ToImmutable", "ToImmutableSorted"):
        sortedList: Any = CreateSortedList([2, 0, 1])
        descendingSlice: Any = CreateSortedList([2, 0, 1, 3]).SliceAt(slice(None, None, -1))

        yield ("a sorted list", sortedList, method, _then(sortedList, lambda items: items.Add(3)))
        yield ("the slice of a sorted list by a negative step", descendingSlice, method, _then(descendingSlice, lambda items: items.Add(4)))

    source: IList[int] = MakeList(0, 1, 2)
    circular: CircularList[int] = CircularList[int](source, 1)
    ownWrite: CircularList[int] = CircularList[int](MakeList(0, 1, 2), 1)
    rotatableList: RotatableList[int] = RotatableList[int](MakeList(0, 1, 2), 1)
    arraySource: Any = MakeArray(0, 1, 2)
    circularArray: CircularArray[int] = CircularArray[int](arraySource, 1)
    rotatableArray: RotatableArray[int] = RotatableArray[int](MakeArray(0, 1, 2), 1)
    rotatableTuple: RotatableTuple[int] = RotatableTuple[int](CreateTuple((0, 1, 2)), 1)

    yield ("a circular list, a write of its source", circular, "ToImmutable", _then(source, lambda items: items.Add(3)))
    yield ("a circular list, its own write", ownWrite, "ToImmutable", _then(ownWrite, lambda items: items.Add(3)))
    yield ("a rotatable list, SetStart", rotatableList, "ToImmutable", _then(rotatableList, lambda items: items.SetStart(2)))
    yield ("a circular array, a write of its source", circularArray, "ToImmutable", _then(arraySource, lambda items: items.SetAt(0, 9)))
    yield ("a rotatable array, SetStart", rotatableArray, "ToImmutable", _then(rotatableArray, lambda items: items.SetStart(2)))
    yield ("a rotatable tuple over a tuple, SetStart", rotatableTuple, "ToImmutable", _then(rotatableTuple, lambda items: items.SetStart(2)))
    yield ("a circular tuple over a tuple", CircularTuple[int](CreateTuple((0, 1, 2)), 1), "ToImmutable", None)

    for method in ("ToImmutable", "ToImmutableEquatable"):
        rotatableEquatable: RotatableEquatableTuple[int] = RotatableEquatableTuple[int](CircularEquatableTuple[int](CreateEquatableTuple((0, 1, 2)), 0), 1)
        orderedSet: Any = CreateOrderedSet((0, 1, 2))

        yield ("a rotatable equatable tuple over a tuple, SetStart", rotatableEquatable, method, _then(rotatableEquatable, lambda items: items.SetStart(2)))
        yield ("a circular equatable tuple over a tuple", CircularEquatableTuple[int](CreateEquatableTuple((0, 1, 2)), 1), method, None)
        yield ("a circular hashable tuple", CircularHashableTuple[int](CreateHashableTuple((0, 1, 2)), 1), method, None)
        yield ("a selection equatable tuple over a tuple", SelectionEquatableTuple[int, int](CreateEquatableTuple((0, 1, 2)), _tenfold), method, None)
        yield ("a selection hashable tuple", SelectionHashableTuple[int, int](CreateHashableTuple((0, 1, 2)), _tenfold), method, None)
        yield ("the tuple of an ordered set, a write of the set", orderedSet.AsTuple(), method, _then(orderedSet, lambda items: items.Add(3)))

    selectionSource: IList[int] = MakeList(0, 1, 2)
    selection: SelectionList[int, int] = SelectionList[int, int](selectionSource, Converters[int, int](_tenfold, lambda item: item // 10))
    ownSelection: SelectionList[int, int] = SelectionList[int, int](MakeList(0, 1, 2), Converters[int, int](_tenfold, lambda item: item // 10))

    yield ("a selection tuple over a tuple", SelectionTuple[int, int](CreateTuple((0, 1, 2)), _tenfold), "ToImmutable", None)
    yield ("a selection list, a write of its source", selection, "ToImmutable", _then(selectionSource, lambda items: items.Add(3)))
    yield ("a selection list, its own write", ownSelection, "ToImmutable", _then(ownSelection, lambda items: items.Add(30)))

    readers: ReadOnlyArray[tuple[str, Converter[IList[int], Any]]] = (
        ("a tuple", lambda items: Tuple[int](items.AsSequence())),
        ("a circular tuple", lambda items: CircularTuple[int](items, 1)),
        ("a rotatable tuple", lambda items: RotatableTuple[int](items, 1)),
        ("a selection tuple", lambda items: SelectionTuple[int, int](items, _tenfold)))
    equatableReaders: ReadOnlyArray[tuple[str, Converter[IList[int], Any]]] = (
        ("an equatable tuple", lambda items: EquatableTuple[int](items.AsSequence())),
        ("a circular equatable tuple", lambda items: CircularEquatableTuple[int](EquatableTuple[int](items.AsSequence()), 1)),
        ("a rotatable equatable tuple", lambda items: RotatableEquatableTuple[int](CircularEquatableTuple[int](EquatableTuple[int](items.AsSequence()), 0), 1)),
        ("a selection equatable tuple", lambda items: SelectionEquatableTuple[int, int](EquatableTuple[int](items.AsSequence()), _tenfold)))

    for name, read in readers:
        listRead: IList[int] = MakeList(0, 1, 2)

        yield (f"{name} over a list of the framework, a write of the list", read(listRead), "ToImmutable", _then(listRead, lambda items: items.Add(3)))

    for method in ("ToImmutable", "ToImmutableEquatable"):
        for name, read in equatableReaders:
            listRead = MakeList(0, 1, 2)

            yield (f"{name} over a list of the framework, a write of the list", read(listRead), method, _then(listRead, lambda items: items.Add(3)))

class _Point(NamedTuple):
    """A named tuple, whose class is a subclass of tuple."""

    x: int
    y: int
    z: int

def _keptStrongly() -> Iterator[tuple[str, Any, str]]:
    """The tuples immutable in fact, which share their tuple with their immutable copies and keep these as views. A
    tuple or an equatable tuple over a named tuple holds it as a tuple (5a9e57ac). They are built through their
    constructors: what the factories give over a Python tuple, and the slices of a tuple over a list, are immutable
    tuples, which are their own copies."""

    for method in ("ToImmutable", "ToImmutableEquatable"):
        yield ("an equatable tuple over a tuple", EquatableTuple[int]((0, 1, 2)), method)
        yield ("a hashable tuple", CreateHashableTuple((0, 1, 2)), method)
        yield ("the slice of an equatable tuple over a list", CreateEquatableTuple([0, 1, 2, 3]).SliceAt(slice(1, 4)), method)
        yield ("an equatable tuple over a named tuple", EquatableTuple[int](_Point(0, 1, 2)), method)

    yield ("a tuple over a tuple", Tuple[int]((0, 1, 2)), "ToImmutable")
    yield ("the slice of a tuple over a list", CreateTuple([0, 1, 2, 3]).SliceAt(slice(1, 4)), "ToImmutable")
    yield ("a tuple over a named tuple", Tuple[int](_Point(0, 1, 2)), "ToImmutable")

def _readersOfAnAbstractor() -> Iterator[tuple[str, Function[Any], str, list[int]]]:
    """The tuples that read a modifiable container, each over an abstractor of a Python list, whose collection
    monitors do not see a write made directly to the list, with the method that returns a copy, and the list. Over a
    list of the framework, the abstractor would follow the list (D-157)."""

    equatableReaders: ReadOnlyArray[tuple[str, Converter[EquatableTuple[int], Any]]] = (
        ("a circular equatable tuple", lambda items: CircularEquatableTuple[int](items, 1)),
        ("a rotatable equatable tuple", lambda items: RotatableEquatableTuple[int](CircularEquatableTuple[int](items, 0), 1)),
        ("a selection equatable tuple", lambda items: SelectionEquatableTuple[int, int](items, _tenfold)))
    readers: ReadOnlyArray[tuple[str, Converter[Tuple[int], Any]]] = (
        ("a circular tuple", lambda items: CircularTuple[int](items, 1)),
        ("a rotatable tuple", lambda items: RotatableTuple[int](items, 1)),
        ("a selection tuple", lambda items: SelectionTuple[int, int](items, _tenfold)))

    for method in ("ToImmutable", "ToImmutableEquatable"):
        for name, readEquatable in equatableReaders:
            equatableSource: list[int] = [0, 1, 2]

            yield (name, _then(EquatableTuple[int](equatableSource), readEquatable), method, equatableSource)

    for name, read in readers:
        source: list[int] = [0, 1, 2]

        yield (name, _then(Tuple[int](source), read), "ToImmutable", source)

def _encapsulations() -> Iterator[tuple[str, IList[int], ITuple[int]]]:
    """Every collection of the framework that encapsulates a MutableSequence without copying it, over each collection of
    the framework that is one, and the forms built on an encapsulating list and array, each over (0, 1, 2): the name, the
    collection read, and the collection that reads it (D-157). The collections read are tracked, built through MakeList:
    over one that encapsulates a Python list, the collection that reads it would copy at each call (6d4e2b7f). The forms
    built on an encapsulating list or array keep their copy, which only the subscription empties."""

    def asMutableSequence(items: IList[int]) -> MutableSequence[int]:
        if isinstance(items, MutableSequence): return cast(MutableSequence[int], items)

        raise AssertionError("a collection read is not a MutableSequence")
    def sized(items: MutableSequence[int]) -> ITuple[int]:
        result: ITuple[int]|None = TryCreateSizedList(8, items)

        if result is None: raise AssertionError("the sized list could not be created")

        return result

    converters: Converters[int, int] = Converters[int, int](int, int)
    inners: ReadOnlyArray[tuple[str, Function[IList[int]]]] = (
        ("a list", lambda: MakeList(0, 1, 2)),
        ("a sized list", lambda: MakeSizedList(0, 1, 2)),
        ("the reversed form of a list", lambda: MakeList(2, 1, 0).AsReversed()),
        ("a circular list", lambda: CircularList[int](MakeList(2, 0, 1), 1)),
        ("a rotatable list", lambda: RotatableList[int](MakeList(2, 0, 1), 1)),
        ("a selection list", lambda: SelectionList[int, int](MakeList(0, 1, 2), converters)),
        ("an observable collection", lambda: ObservableCollection[int](MakeList(0, 1, 2))))
    outers: ReadOnlyArray[tuple[str, Converter[MutableSequence[int], ITuple[int]]]] = (
        ("List", lambda items: List[int](items)),
        ("CreateList", CreateList),
        ("Array", lambda items: Array[int](items)),
        ("CreateArray", CreateArray),
        ("CreateSizedList", CreateSizedList),
        ("TryCreateSizedList", sized))

    for innerName, createInner in inners:
        for outerName, encapsulate in outers:
            inner: IList[int] = createInner()

            yield (f"{outerName} over {innerName}", inner, encapsulate(asMutableSequence(inner)))

        inner = createInner()

        yield (f"a circular list over CreateList over {innerName}", inner, CircularList[int](CreateList(asMutableSequence(inner)), 1))

        inner = createInner()

        yield (f"a selection array over CreateArray over {innerName}", inner, SelectionArray[int, int](CreateArray(asMutableSequence(inner)), converters))

def _encapsulationsOfAPythonList() -> Iterator[tuple[str, Any, list[int]]]:
    """Every collection of the abstraction that encapsulates a Python list without copying it, and the forms built on
    an encapsulating list or array, each over its own list [0, 1, 2]: the name, the collection, and the list. None of
    them is tracked: a write made directly to the list reaches none of their collection monitors (6d4e2b7f)."""

    def sized(items: MutableSequence[int]) -> Any:
        result: ITuple[int]|None = TryCreateSizedList(8, items)

        if result is None: raise AssertionError("the sized list could not be created")

        return result

    converters: Converters[int, int] = Converters[int, int](int, int)
    encapsulations: ReadOnlyArray[tuple[str, Converter[list[int], Any]]] = (
        ("List", lambda items: List[int](items)),
        ("CreateList", CreateList),
        ("Array", lambda items: Array[int](items)),
        ("CreateArray", CreateArray),
        ("CreateSizedList", CreateSizedList),
        ("TryCreateSizedList", sized),
        ("the reversed form of CreateList", lambda items: CreateList(items).AsReversed()),
        ("a circular list over CreateList", lambda items: CircularList[int](CreateList(items), 1)),
        ("a rotatable array over CreateArray", lambda items: RotatableArray[int](CreateArray(items), 1)),
        ("a selection list over CreateList", lambda items: SelectionList[int, int](CreateList(items), converters)),
        ("a tuple over CreateList", lambda items: Tuple[int](CreateList(items).AsSequence())))

    for name, encapsulate in encapsulations:
        source: list[int] = [0, 1, 2]

        yield (name, encapsulate(source), source)

class _Window(MutableSequence[int]):
    """A mutable sequence whose slices are views over the same storage, as a sequence of a third party may slice: the
    slice of a collection over it is not a new list that nothing else holds."""

    def __init__(self, storage: list[int], indices: range|None = None) -> None:
        super().__init__()

        self.__storage: list[int] = storage
        self.__indices: range = range(len(storage)) if indices is None else indices

    def __len__(self) -> int: return len(self.__indices)

    @overload
    def __getitem__(self, index: int) -> int: ...
    @overload
    def __getitem__(self, index: slice) -> "_Window": ...
    def __getitem__(self, index: int|slice) -> "int|_Window": return _Window(self.__storage, self.__indices[index]) if isinstance(index, slice) else self.__storage[self.__indices[index]]

    @overload
    def __setitem__(self, index: int, value: int) -> None: ...
    @overload
    def __setitem__(self, index: slice, value: Iterable[int]) -> None: ...
    def __setitem__(self, index: int|slice, value: int|Iterable[int]) -> None:
        if isinstance(index, slice) or not isinstance(value, int): raise NotImplementedError("a window writes one item at a time")

        self.__storage[self.__indices[index]] = value

    def __delitem__(self, index: int|slice) -> None: raise NotImplementedError("a window does not change its length")

    def insert(self, index: int, value: int) -> None: raise NotImplementedError("a window does not change its length")

def _trackingAnswers() -> Iterator[tuple[str, Function[Any], bool, Mutability|None]]:
    """Every way to build a collection of the abstraction, with the answers that it must give: whether it is tracked,
    and its source mutability. Each outer collection reads each inner sequence; a collection of the framework is passed
    through AsSequence or AsMutableSequence, as typed code passes it. An immutable tuple, which is a sequence for the
    checkers, is also passed as it is: through AsSequence, it gives the Python tuple that it holds."""

    inners: ReadOnlyArray[tuple[str, Function[Any], tuple[bool, Mutability|None], tuple[bool, Mutability|None]]] = (
        ("a tuple", lambda: (0, 1, 2), (True, None), (True, None)),
        ("a named tuple", lambda: _Point(0, 1, 2), (True, None), (True, None)),
        ("a Python list", lambda: [0, 1, 2], (False, Mutability.Mutable), (False, Mutability.Mutable)),
        ("a generator", lambda: (item for item in range(3)), (True, None), (True, None)),
        ("a tracked list", lambda: MakeList(0, 1, 2).AsMutableSequence(), (True, Mutability.Mutable), (True, Mutability.Mutable)),
        ("an untracked list", lambda: CreateList([0, 1, 2]).AsMutableSequence(), (False, Mutability.Mutable), (False, Mutability.Mutable)),
        ("a sized list", lambda: MakeSizedList(0, 1, 2).AsMutableSequence(), (True, Mutability.FixedSize), (True, Mutability.FixedSize)),
        ("an array", lambda: MakeArray(0, 1, 2).AsSequence(), (True, Mutability.FixedSize), (True, None)),
        ("the Python tuple of an immutable tuple", lambda: MakeList(0, 1, 2).ToImmutable().AsSequence(), (True, None), (True, None)),
        ("an immutable tuple", lambda: MakeList(0, 1, 2).ToImmutable(), (True, Mutability.ReadOnly), (True, None)),
        ("an immutable equatable tuple", lambda: CreateImmutableEquatableTuple((0, 1, 2)), (True, Mutability.ReadOnly), (True, None)),
        ("an immutable sorted tuple", lambda: _sorted((0, 1, 2)), (True, Mutability.ReadOnly), (True, None)))
    outers: ReadOnlyArray[tuple[str, Selector[Any], bool]] = (
        ("Tuple", lambda items: Tuple[int](items), True),
        ("EquatableTuple", lambda items: EquatableTuple[int](items), True),
        ("Array", lambda items: Array[int](items), False),
        ("List", lambda items: List[int](items), False))

    def compose(outer: Selector[Any], inner: Function[Any]) -> Function[Any]: return lambda: outer(inner())

    for (outerName, outer, isTuple), (innerName, inner, overTuple, overList) in product(outers, inners):
        answers: tuple[bool, Mutability|None] = overTuple if isTuple else overList

        yield (f"{outerName} over {innerName}", compose(outer, inner), answers[0], answers[1])

    yield ("List()", lambda: List[int](), True, None)
    yield ("a list builder", lambda: _fill(CreateListBuilder(), (0, 1, 2)), True, None)
    yield ("a sorted list builder", lambda: _fill(CreateSortedListBuilder(), (0, 1, 2)), True, None)
    yield ("a sized array", lambda: SizedArray[int](3, 0), True, None)
    yield ("MakeSizedList", lambda: MakeSizedList(0, 1, 2), True, None)
    yield ("CreateSizedList over a Python list", lambda: CreateSizedList([0, 1, 2]), False, Mutability.Mutable)
    yield ("a sorted list", lambda: CreateSortedList([2, 0, 1]), True, None)
    yield ("the slice of a list", lambda: MakeList(0, 1, 2).SliceAt(slice(1, 3)), True, None)
    yield ("the slice of a tuple over a Python list", lambda: Tuple[int]([0, 1, 2]).SliceAt(slice(1, 3)), True, None)
    yield ("the slice of a sorted list by a negative step", lambda: CreateSortedList([2, 0, 1]).SliceAt(slice(None, None, -1)), True, Mutability.Mutable)

class _Copying(ActivatableMonitor):
    """A monitor of a collection, always active, that takes an immutable copy of the collection when it is
    invalidated, as consumer code may."""

    def __init__(self, items: ITuple[int]) -> None:
        super().__init__()

        self.__items: ITuple[int] = items
        self.__copies: list[Any] = []

    def GetCopies(self) -> ReadOnlyArray[Any]: return tuple(self.__copies)

    def IsActive(self) -> bool: return True
    def InvalidateObjects(self) -> None: self.__copies.append(self.__items.ToImmutable())

class TestToImmutableCopiesWhatTheCollectionReads(unittest.TestCase):
    """ToImmutable on the indexable families (dc89efa3): an ImmutableTuple of what the collection reads, in
    the order in which it reads it, that a later change of the collection does not reach, while a new
    ToImmutable sees it (Immuabilité Roadmap §3 and §4)."""

    def test_on_every_family(self) -> None:
        for name, collection, change in _families():
            with self.subTest(collection = name):
                expected: ReadOnlyArray[int] = CreatePyTuple(collection)
                immutable: Any = collection.ToImmutable()

                self.assertIs(_family(immutable), _ImmutableTuple)
                self.assertEqual(CreatePyTuple(immutable), expected)

                if change is None: continue

                change(collection)

                self.assertNotEqual(CreatePyTuple(collection), expected)
                self.assertEqual(CreatePyTuple(immutable), expected)
                self.assertEqual(CreatePyTuple(collection.ToImmutable()), CreatePyTuple(collection))

    def test_the_reversed_form_and_the_plain_copy_of_a_copy_keep_its_items(self) -> None:
        """An immutable tuple builds its reversed form and its plain copy when they are first asked for, from the
        items that it holds: a change of its source in between does not reach them, and a generator, which the
        copy drained, is not read again. The first version of the diff of e59fc2da built them from what the
        constructor had received: the reversed form of a list's copy read the list as it had grown, that of a
        circular list's copy raised IndexError, and the forms of a copy built on a generator were empty."""

        def copies() -> Iterator[tuple[str, Any, Function[object]|None, ReadOnlyArray[int]]]:
            items: list[int] = [0, 1, 2]
            aList: IList[int] = CreateList([0, 1, 2])
            circular: CircularList[int] = CircularList[int](CreateList([0, 1, 2]), 1)
            orderedSet: Any = CreateOrderedSet((0, 1, 2))
            sortedList: Any = CreateSortedList((0, 1, 2))

            yield ("a tuple over a list", CreateTuple(items).ToImmutable(), lambda: items.append(3), (0, 1, 2))
            yield ("a list", aList.ToImmutable(), lambda: aList.Add(3), (0, 1, 2))
            yield ("a circular list", circular.ToImmutable(), lambda: circular.Add(3), (1, 2, 0))
            yield ("an array list", CreateArrayList(3, ValueFunction[int](7)).ToImmutable(), None, (7, 7, 7))
            yield ("the equatable copy of the tuple of an ordered set", orderedSet.AsTuple().ToImmutableEquatable(), lambda: orderedSet.Add(3), (0, 1, 2))
            yield ("the sorted copy of a sorted list", sortedList.ToImmutableSorted(), lambda: sortedList.Add(5), (0, 1, 2))
            yield ("an immutable tuple built on a generator", CreateImmutableTuple(item for item in (0, 1, 2)), None, (0, 1, 2))
            yield ("an immutable equatable tuple built on a generator", CreateImmutableEquatableTuple(item for item in (0, 1, 2)), None, (0, 1, 2))

        for name, copy, change, expected in copies():
            with self.subTest(copy = name):
                if change is not None: change()

                self.assertEqual(CreatePyTuple(copy), expected)
                self.assertEqual(CreatePyTuple(copy.AsReversed()), expected[::-1])
                self.assertEqual(CreatePyTuple(copy.ToImmutable()), expected)

    def test_an_equatable_collection_also_gives_an_immutable_equatable_tuple(self) -> None:
        for name, collection in (("an equatable tuple", EquatableTuple[int]((0, 1, 2))), ("a hashable tuple", CreateHashableTuple((0, 1, 2)))):
            with self.subTest(collection = name):
                immutable: Any = collection.ToImmutableEquatable()

                self.assertIs(_kind(immutable), _ImmutableEquatableTuple)
                self.assertEqual(CreatePyTuple(immutable), (0, 1, 2))
                self.assertTrue(immutable.Equals(collection))

    def test_a_sorted_list_also_gives_a_sorted_immutable_tuple_in_its_own_order(self) -> None:
        """The reversed form of a sorted list descends, and so does its sorted copy, which bisects in its
        own order: the left and right bounds of 0, 1 and 2."""

        for name, collection, expected, bounds in (("a sorted list", CreateSortedList([2, 0, 1]), (0, 1, 2), (0, 1, 1, 2, 2, 3)),
                                                   ("the reversed form of a sorted list", CreateSortedList([2, 0, 1]).AsReversed(), (2, 1, 0), (2, 3, 1, 2, 0, 1))):
            with self.subTest(collection = name):
                immutable: Any = collection.ToImmutableSorted()

                self.assertIsInstance(immutable, ISortedTuple)
                self.assertIs(immutable.ToImmutableSorted(), immutable)
                self.assertEqual(CreatePyTuple(immutable), expected)
                self.assertEqual(CreatePyTuple(immutable.TryBisect(value, right).GetKey() for value in (0, 1, 2) for right in (False, True)), bounds)

    def test_a_tuple_over_a_python_tuple_shares_it(self) -> None:
        """A tuple of the framework over a Python tuple is immutable in fact: its immutable copy is built
        on the same tuple (Immuabilité Roadmap §4), and the factories give such an immutable tuple at once."""

        items: ReadOnlyArray[int] = (0, 1, 2)

        for name, collection in (("Tuple", Tuple[int](items)), ("EquatableTuple", EquatableTuple[int](items)), ("CreateTuple", CreateTuple(items)), ("CreateEquatableTuple", CreateEquatableTuple(items))):
            with self.subTest(carrier = name): self.assertIs(collection.ToImmutable().AsSequence(), items)

    def test_the_factories_give_an_immutable_tuple_when_the_items_cannot_change(self) -> None:
        """A Python tuple cannot change, nor can the copy of items that are not a sequence: an immutable tuple answers
        as a tuple over them would, and iterates faster. Over any other sequence, the tuple reads the sequence where it
        is, so that it follows its changes, unless CreateEquatableTuple is asked to copy it."""

        def generate() -> Iterator[int]: yield from (0, 1, 2)

        fixed: ReadOnlyArray[tuple[str, Function[Any]]] = (
            ("a tuple", lambda: (0, 1, 2)), ("a named tuple", lambda: _Point(0, 1, 2)), ("a generator", generate), ("the keys of a dictionary", lambda: {0: 0, 1: 0, 2: 0}.keys()))
        readInPlace: ReadOnlyArray[tuple[str, Function[Any]]] = (
            ("a list", lambda: [0, 1, 2]), ("a range", lambda: range(3)), ("a list of the framework", lambda: MakeList(0, 1, 2).AsSequence()), ("an array of the framework", lambda: MakeArray(0, 1, 2).AsSequence()))

        for factory, direct, immutable in ((CreateTuple, Tuple, _ImmutableTuple), (CreateEquatableTuple, EquatableTuple, _ImmutableEquatableTuple)):
            create: Any = factory

            for sources, kind in ((fixed, immutable), (readInPlace, direct)):
                for name, getSource in sources:
                    with self.subTest(factory = create.__name__, source = name):
                        items: Any = create(getSource())

                        self.assertIs(_kind(items), kind)
                        self.assertEqual(CreatePyTuple(items), (0, 1, 2))
                        self.assertEqual(items.IsImmutable(), kind is immutable)

            with self.subTest(factory = create.__name__, source = "a list that grows"):
                source: list[int] = []
                follower: Any = create(source)

                source.append(3)

                self.assertEqual(CreatePyTuple(follower), (3,))

            with self.subTest(factory = create.__name__, source = "the slice of a tuple over a list"): self.assertIs(_kind(create([0, 1, 2]).SliceAt(slice(1, 3))), immutable)

        for name, getSource in chain(fixed, readInPlace):
            with self.subTest(factory = "CreateEquatableTuple, which copies", source = name): self.assertIs(_kind(CreateEquatableTuple(getSource(), True)), _ImmutableEquatableTuple)

    def test_an_immutable_tuple_is_read_as_a_collection_of_the_framework(self) -> None:
        """An immutable tuple is a tuple of the framework: GetTuple and GetEquatableTuple give it back, and a tuple that
        reads it is immutable, is its own immutable view, and gives its immutable copy. The first version of the
        diff of c16b5eb2 had taken the interfaces of Core away from the immutable tuples: GetTuple built a tuple over
        them, and a tuple that read one was untracked and copied it at each call, which no bench told."""

        equatable: Any = CreateImmutableEquatableTuple((0, 1, 2))
        built: Any = _BuiltEquatableTuple([0, 1, 2])

        self.assertIs(GetEquatableTuple(equatable), equatable)
        self.assertIs(GetEquatableTuple(built), built)

        for name, immutable in (("ImmutableTuple", CreateImmutableTuple((0, 1, 2))), ("ImmutableEquatableTuple", equatable), ("ImmutableSortedTuple", _sorted((0, 1, 2))),
                                ("BuiltTuple", _BuiltTuple([0, 1, 2])), ("BuiltEquatableTuple", built), ("BuiltSortedTuple", _BuiltSortedTuple([0, 1, 2]))):
            with self.subTest(carrier = name):
                items: Any = immutable

                self.assertIs(GetTuple(items), items)

                reader: ITuple[int] = Tuple[int](items)

                self.assertTrue(reader.IsImmutable())
                self.assertIs(reader.AsImmutable(), reader)
                self.assertIs(reader.ToImmutable(), items.ToImmutable())

    def test_a_projection_is_given_back_until_its_collection_changes(self) -> None:
        """A collection keeps the immutable copy that it returned, and gives it back for as long as it does not change
        and the copy is held (fa519e5e, 0a37ae3b): every write that its registry sees drops it, the cascade from a
        source and the rotation included, and the next call returns a new copy of what the collection reads. Each
        subtest falls on 1f2404a9, which copied at each call. The slices of a list or an array, and the sized array,
        fall on 845a864c, where they encapsulated a list that nobody else held, and so copied at each call."""

        for name, collection, method, change in _keptWeakly():
            with self.subTest(collection = name, method = method):
                get: Function[Any] = getattr(collection, method)
                copy: Any = get()

                self.assertIs(get(), copy, f"{method} of {name} did not give back its copy")

                if change is None: continue

                change()

                fresh: Any = get()

                self.assertIsNot(fresh, copy, f"{method} of {name} gave back its copy after a change")
                self.assertEqual(CreatePyTuple(fresh), CreatePyTuple(collection), f"{method} of {name} does not copy what it reads after a change")
                self.assertIs(get(), fresh, f"{method} of {name} did not give back its new copy")

    def test_a_projection_that_nobody_holds_is_not_kept(self) -> None:
        """A projection is kept weakly: once nobody holds it, the collection does not keep it alive. The copies sit in
        a cycle through their lazy updaters, so their release goes through the cyclic collector."""

        for name, collection, method, _ in _keptWeakly():
            with self.subTest(collection = name, method = method):
                copy: weakref.ref[Any] = weakref.ref(getattr(collection, method)())

                gc.collect()

                self.assertIsNone(copy(), f"{name} kept the copy that {method} returned")

    def test_a_tuple_immutable_in_fact_keeps_its_copies_as_views(self) -> None:
        """A tuple over a Python tuple, an equatable tuple over a tuple and a hashable tuple share their tuple with
        their immutable copies, which are comparable to views, and keep them (Immuabilité 6.11 §2). Each subtest falls
        on 1f2404a9, which built a new copy at each call. The slices of tuples over a list fall on 845a864c, where they
        encapsulated a list, and so copied at each call; the tuples over a named tuple fall on 4bbea456, where they held
        it in an untracked source."""

        for name, collection, method in _keptStrongly():
            with self.subTest(collection = name, method = method):
                get: Function[Any] = getattr(collection, method)
                copy: weakref.ref[Any] = weakref.ref(get())

                gc.collect()

                self.assertIsNotNone(copy(), f"{name} did not keep the copy that {method} returned")
                self.assertIs(get(), copy(), f"{method} of {name} did not give back its copy")

    def test_a_copy_is_never_outdated_behind_an_abstractor(self) -> None:
        """A tuple that reads an abstractor over a Python sequence, such as Tuple over a list, is not tracked: the
        abstractor does not follow the list, and a write made directly to the list reaches none of its collection
        monitors. Such a tuple keeps no copy, and gives the content that it reads after that write (Immuabilité 6.12 §2,
        then IsTracked, 6d4e2b7f). Since D-157, an abstractor follows a collection of the framework that it reads: the
        source is a Python list."""

        for name, read, method, source in _readersOfAnAbstractor():
            with self.subTest(collection = name, method = method):
                reader: Any = read()
                before: Any = getattr(reader, method)()

                source.append(3)

                self.assertEqual(CreatePyTuple(getattr(reader, method)()), CreatePyTuple(reader), f"{method} of {name} over an abstractor gave an outdated copy")
                self.assertNotEqual(CreatePyTuple(before), CreatePyTuple(reader), f"the write of the list did not reach {name}")

    def test_a_copy_is_never_outdated_behind_a_python_list_that_it_encapsulates(self) -> None:
        """A collection that encapsulates a Python list is not tracked: a write made directly to the list reaches none
        of its collection monitors, nor those of the forms built on it. Such a collection keeps no copy, and gives the
        content that it reads after that write (6d4e2b7f). Every subtest but the tuple's falls on c40e57e1, where the
        lists and the arrays kept their copy whatever they read; the tuple copied at each call there."""

        for name, collection, source in _encapsulationsOfAPythonList():
            with self.subTest(collection = name):
                before: Any = collection.ToImmutable()

                source[0] = 9

                self.assertEqual(CreatePyTuple(collection.ToImmutable()), CreatePyTuple(collection), f"ToImmutable of {name} gave an outdated copy")
                self.assertNotEqual(CreatePyTuple(before), CreatePyTuple(collection), f"the write of the list did not reach {name}")

    def test_a_collection_tells_whether_every_write_of_what_it_reads_goes_through_the_framework(self) -> None:
        """IsTracked says whether every write of what a collection reads goes through the framework, so that its
        collection monitors see it, and TryGetSourceMutability how what it reads can change: None if it cannot change,
        or changes only through the collection itself (07dd16d3). Over a collection of the framework, a collection
        answers as that collection does (292954e0); over a sequence received from outside, it is untracked and Mutable;
        over a tuple, or a new list that it creates or receives from a slice, it is tracked (3e121a4d, 5a9e57ac). The
        slices, the sized array and the tuples over a named tuple fall on 845a864c."""

        for name, create, tracked, mutability in _trackingAnswers():
            with self.subTest(collection = name):
                collection: Any = create()

                self.assertEqual(collection.IsTracked(), tracked, f"IsTracked of {name}")
                self.assertEqual(collection.TryGetSourceMutability(), mutability, f"TryGetSourceMutability of {name}")

    def test_the_slice_of_a_sequence_that_may_share_its_items_is_never_outdated(self) -> None:
        """A slice is handed over as owned only if the collection sliced reads a list of exactly that class, whose
        slices are new lists (3e121a4d). The slices of another sequence may share their items with it, as views do:
        the collection that holds such a slice is not tracked, and gives the content that it reads after a write made
        directly to the storage of the sequence."""

        slicers: ReadOnlyArray[tuple[str, Converter[_Window, Any]]] = (
            ("List", lambda window: List[int](window)),
            ("Array", lambda window: Array[int](window)),
            ("CreateSizedList", CreateSizedList))

        for name, create in slicers:
            with self.subTest(collection = name):
                storage: list[int] = [0, 1, 2, 3]
                taken: Any = create(_Window(storage)).SliceAt(slice(1, 3))
                before: Any = taken.ToImmutable()

                storage[1] = 9

                self.assertFalse(taken.IsTracked(), f"the slice of {name} over a window is tracked")
                self.assertEqual(CreatePyTuple(taken.ToImmutable()), CreatePyTuple(taken), f"ToImmutable of the slice of {name} gave an outdated copy")
                self.assertNotEqual(CreatePyTuple(before), CreatePyTuple(taken), f"the write of the storage did not reach the slice of {name}")

    def test_a_tuple_over_a_collection_of_the_framework_gives_its_copy(self) -> None:
        """A tuple or an equatable tuple over a collection of the framework returns, from ToImmutable, the copy of that
        collection, which that collection keeps if it is tracked, rather than a copy of its own (6d4e2b7f). Every
        subtest falls on c40e57e1, where such a tuple copied at each call. An immutable tuple is left out: its
        AsSequence returns its Python tuple, which the tuple over it shares as a Python tuple."""

        collections: ReadOnlyArray[tuple[str, Function[ITuple[int]]]] = (
            ("a list", lambda: MakeList(0, 1, 2)),
            ("an array", lambda: MakeArray(0, 1, 2)),
            ("a sorted list", lambda: CreateSortedList((0, 1, 2))))
        readers: ReadOnlyArray[tuple[str, Selector[ITuple[int]]]] = (
            ("a tuple", lambda items: Tuple[int](items.AsSequence())),
            ("an equatable tuple", lambda items: EquatableTuple[int](items.AsSequence())))

        for (collectionName, create), (readerName, read) in product(collections, readers):
            with self.subTest(collection = collectionName, reader = readerName):
                items: ITuple[int] = create()

                self.assertIs(read(items).ToImmutable(), items.ToImmutable(), f"{readerName} over {collectionName} did not give its copy")

    def test_a_list_or_an_array_over_a_list_of_the_framework_gives_its_copy(self) -> None:
        """A list, an array or a sized list over a list of the framework returns, from ToImmutable, the copy of that list,
        which every write of theirs reaches through it, rather than a copy of their own (78e5fdad). Every subtest falls on
        9e5df14a, where each kept a copy of its own."""

        def sized(items: MutableSequence[int]) -> ITuple[int]:
            result: ITuple[int]|None = TryCreateSizedList(8, items)

            if result is None: raise AssertionError("the sized list could not be created")

            return result

        inners: ReadOnlyArray[tuple[str, Function[IList[int]]]] = (
            ("a list", lambda: MakeList(0, 1, 2)),
            ("a sized list", lambda: MakeSizedList(0, 1, 2)),
            ("the reversed form of a list", lambda: MakeList(2, 1, 0).AsReversed()),
            ("a circular list", lambda: CircularList[int](MakeList(2, 0, 1), 1)),
            ("an observable collection", lambda: ObservableCollection[int](MakeList(0, 1, 2))))
        outers: ReadOnlyArray[tuple[str, Converter[MutableSequence[int], ITuple[int]]]] = (
            ("List", lambda items: List[int](items)),
            ("CreateList", CreateList),
            ("Array", lambda items: Array[int](items)),
            ("CreateArray", CreateArray),
            ("CreateSizedList", CreateSizedList),
            ("TryCreateSizedList", sized))

        for (innerName, createInner), (outerName, encapsulate) in product(inners, outers):
            with self.subTest(collection = f"{outerName} over {innerName}"):
                inner: IList[int] = createInner()

                self.assertIs(encapsulate(inner.AsMutableSequence()).ToImmutable(), inner.ToImmutable(), f"{outerName} over {innerName} did not give its copy")

    def test_a_copy_is_never_outdated_behind_a_collection_of_the_framework_that_it_encapsulates(self) -> None:
        """D-157: a list, an array or a sized list encapsulates without copying a MutableSequence that it receives,
        collections of the framework included, and a write made through the framework on such a collection reached none
        of the collection monitors of the one that encapsulates it, which then gave back the copy of before. It now
        subscribes to the collection of the framework that it reads, so that the write empties the cache of the forms
        built on it. Since 78e5fdad, the list, the array and the sized list themselves give the copy of the collection
        that they read, which the write renews."""

        for name, inner, outer in _encapsulations():
            with self.subTest(collection = name):
                before: ImmutableTuple[int] = outer.ToImmutable()

                inner.SetAt(0, 9)

                self.assertEqual(CreatePyTuple(outer.ToImmutable().AsIterable()), CreatePyTuple(outer.AsIterable()), f"ToImmutable of {name} gave an outdated copy")
                self.assertNotEqual(CreatePyTuple(before.AsIterable()), CreatePyTuple(outer.AsIterable()), f"the write of the collection read did not reach {name}")

    def test_a_copy_taken_while_a_write_invalidates_does_not_outlive_it(self) -> None:
        """A monitor that takes a copy when it is invalidated fills the cache again, with the content before the write,
        during the invalidation that precedes the write. The cache then makes itself active again, so that the same
        invalidation reaches it, whether it was invalidated before that monitor or not yet (Immuabilité 6.9 §4)."""

        for first in ("the cache", "the monitor"):
            with self.subTest(registered = first):
                items: IList[int] = MakeList(0, 1, 2)
                monitor: _Copying = _Copying(items)
                monitors: Any = items.GetCollectionMonitors()

                if first == "the cache":
                    items.ToImmutable()
                    monitors.RegisterMonitor(monitor)
                else:
                    monitors.RegisterMonitor(monitor)
                    items.ToImmutable()

                items.Add(3)

                self.assertEqual(tuple(CreatePyTuple(copy) for copy in monitor.GetCopies()), ((0, 1, 2),), "the monitor did not take one copy during the write")
                self.assertEqual(CreatePyTuple(items.ToImmutable()), (0, 1, 2, 3), "a copy taken while the write invalidated outlived it")

_BUILDERS: ReadOnlyArray[tuple[str, Function[Any], type[object]]] = (
    ("CreateListBuilder", CreateListBuilder, _BuiltTuple),
    ("CreateEquatableListBuilder", CreateEquatableListBuilder, _BuiltEquatableTuple),
    ("CreateSortedListBuilder", CreateSortedListBuilder, _BuiltSortedTuple))
"""The factories of the list builders, with the type that each builds."""

_BUILDS: ReadOnlyArray[tuple[str, Selector[Any], bool, bool]] = (
    ("Build()", lambda builder: builder.Build(), True, True),
    ("Build(False)", lambda builder: builder.Build(False), False, True),
    ("TryBuild()", lambda builder: builder.TryBuild(), True, False),
    ("TryBuild(False)", lambda builder: builder.TryBuild(False), False, False))
"""Each call that builds, whether it revokes the builder, and whether it raises when there is nothing to build."""

_BUILT_ITEMS: ReadOnlyArray[int] = (1, 2, 3)

_BUILDER_READS: dict[str, Selector[Any]] = {
    "GetCount": lambda items: items.GetCount(),
    "IsEmpty":  lambda items: items.IsEmpty(),
    "GetAt":    lambda items: items.GetAt(0),
    "TryGetAt": lambda items: items.TryGetAt(0, None),
    "Contains": lambda items: items.Contains(1),
    "SliceAt":  lambda items: items.SliceAt(slice(0, 2)),
    "ToString": lambda items: items.ToString(),
    "iter":     lambda items: [*items.AsIterable()],
    "reversed": lambda items: [*reversed(items.AsSequence())]}
_BUILDER_WRITES: dict[str, Selector[Any]] = {
    "Add":            lambda items: items.Add(9),
    "TryAdd":         lambda items: items.TryAdd(9),
    "AddRange":       lambda items: items.AddRange((7, 8)),
    "Insert":         lambda items: items.Insert(0, 9),
    "InsertRange":    lambda items: items.InsertRange(0, (7, 8)),
    "SetAt":          lambda items: items.SetAt(0, 9),
    "RemoveAt":       lambda items: items.RemoveAt(0),
    "RemoveRange":    lambda items: items.RemoveRange(0, 2),
    "Move":           lambda items: items.Move(0, 2),
    "Swap":           lambda items: items.Swap(0, 1),
    "Clear":          lambda items: items.Clear(),
    "append":         lambda items: items.AsMutableSequence().append(9),
    "insert":         lambda items: items.AsMutableSequence().insert(0, 9),
    "reverse":        lambda items: items.AsMutableSequence().reverse(),
    "a slice by []":  lambda items: items.AsMutableSequence().__setitem__(slice(0, 2), (7, 8, 9)),
    "del []":         lambda items: items.AsMutableSequence().__delitem__(0)}
_SORTED_WRITES: dict[str, Selector[Any]] = {
    **{name: _BUILDER_WRITES[name] for name in ("Add", "TryAdd", "AddRange", "RemoveAt", "RemoveRange", "Clear")},
    "AddLeft":        lambda items: items.AddLeft(9)}

_SORTING_WRITES: dict[str, Callable[[Any, ReadOnlyArray[int]], object]] = {
    "AddRange":       lambda items, values: items.AddRange(values),
    "Add":            lambda items, values: [items.Add(value) for value in values],
    "AddLeft":        lambda items, values: [items.AddLeft(value) for value in values],
    "AddRange twice": lambda items, values: [items.AddRange(half) for half in (values[::2], values[1::2])]}
"""Every way to add the given values to a sorted list, all of them in each."""

def _builderForms() -> Iterator[tuple[str, Function[Any], str, Selector[Any], dict[str, Selector[Any]]]]:
    """Each builder with itself and with each form that can write to it in its place, and the writes that the
    form takes: a sorted list has no positional write, and is no Python mutable sequence."""

    for name, create, _ in _BUILDERS:
        writes: dict[str, Selector[Any]] = _SORTED_WRITES if create is CreateSortedListBuilder else _BUILDER_WRITES

        yield (name, create, "the builder", lambda builder: builder, writes)
        yield (name, create, "its reversed form", lambda builder: builder.AsReversed(), writes)

        if writes is _BUILDER_WRITES: yield (name, create, "a list over it", lambda builder: CreateList(builder.AsMutableSequence()), writes)

def _builderMembers(reads: dict[str, Selector[Any]]) -> Iterator[tuple[str, Function[Any], str, Selector[Any], str, Selector[Any]]]:
    """Each form of each builder, with the given reads, and with each write that it takes."""

    for name, create, formName, getForm, writes in _builderForms():
        for member, act in (reads|writes).items(): yield (name, create, formName, getForm, member, act)

def _answerOf(act: Function[Any]) -> Any:
    """What a call answers, or the exact type of what it raises."""

    try: return act()
    except Exception as exception: return type(exception)

class TestAListBuilderGivesItsItemsToAnImmutableTuple(unittest.TestCase):
    """The contract of the list builders (Immuabilité 7.5 §1). Build and TryBuild give the list of the
    builder to an immutable tuple, without a copy. Then the builder is revoked, or, when False is passed,
    empty and usable again.

    Revoking is the default because of what each mistake costs: reusing a revoked builder raises at once,
    while forgetting that a builder was emptied gives a wrong result without a word. It follows the call and
    not its result, or a write made by mistake after the call would raise or be lost depending on the data.
    TryBuild answers None on a revoked builder, as TryMoveNext answers False on a stopped enumerator."""

    @staticmethod
    def __create(create: Function[Any], state: str) -> Any:
        builder: Any = create()

        if state != "empty": _fill(builder, _BUILT_ITEMS)
        if state == "revoked": builder.Build()

        return builder

    def test_each_call_answers_and_leaves_the_builder_as_the_contract_says(self) -> None:
        for (name, create, built), (call, build, revokes, raises), state in product(_BUILDERS, _BUILDS, ("items", "empty", "revoked")):
            with self.subTest(builder = name, call = call, state = state):
                builder: Any = self.__create(create, state)
                answer: Any = _answerOf(lambda: build(builder))

                if state == "items":
                    self.assertIs(_kind(answer), built)
                    self.assertEqual(CreatePyTuple(answer), _BUILT_ITEMS)
                else: self.assertIs(answer, (EmptyException if state == "empty" else InvalidOperationError) if raises else None)

                self.assertEqual(_answerOf(builder.GetCount), InvalidOperationError if revokes or state == "revoked" else 0, "the state of the builder after the call")

                if not revokes and state != "revoked": self.assertEqual(CreatePyTuple(_fill(builder, (5, 6)).Build()), (5, 6), "the builder is not usable again")

    def test_a_call_revokes_the_views_and_invalidates_the_enumerators_when_it_changes_the_builder(self) -> None:
        """As any write does. Nothing changes when an empty builder is asked to build without being revoked:
        its views stay live, as they do when an empty list is cleared."""

        for (name, create, _), (call, build, revokes, _), state in product(_BUILDERS, _BUILDS, ("items", "empty")):
            with self.subTest(builder = name, call = call, state = state):
                builder: Any = self.__create(create, state)
                view: Any = builder.AsImmutable()
                iterators: ReadOnlyArray[Iterator[int]] = (iter(builder.AsIterable()), reversed(builder.AsSequence()), builder.TryGetResumableEnumerator().AsIterator()) if state == "items" else ()

                for iterator in iterators: next(iterator)

                _answerOf(lambda: build(builder))

                self.assertEqual(_answerOf(view.GetCount), InvalidatedError if revokes or state == "items" else 0, "the immutable view")

                for iterator in iterators: self.assertIs(_answerOf(lambda: next(iterator)), InvalidatedError, "an enumerator went on")

    def test_the_tuple_holds_the_list_of_the_builder(self) -> None:
        """What a builder is for: a copy would make it a list, its ToImmutable and its Clear."""

        for (name, create, _), (call, build, _, _) in product(_BUILDERS, _BUILDS):
            with self.subTest(builder = name, call = call):
                builder: Any = self.__create(create, "items")
                items: Any = builder._GetStorage().GetItems()

                self.assertIs(_container(build(builder)), items)

    def test_no_write_reaches_a_tuple_once_it_is_built(self) -> None:
        """The forms are taken before the tuple is built, so that they would write to its list if the builder
        had kept it."""

        for name, create, formName, getForm, write, act in _builderMembers({}):
            with self.subTest(builder = name, form = formName, write = write):
                builder: Any = self.__create(create, "items")
                form: Any = getForm(builder)
                built: Any = builder.Build(False)

                _fill(builder, (4, 5, 6))

                act(form)

                self.assertNotEqual(CreatePyTuple(builder.AsIterable()), (4, 5, 6), "the write did nothing, so that it shows nothing")
                self.assertEqual(CreatePyTuple(built), _BUILT_ITEMS)

    def test_a_revoked_builder_refuses_every_read_and_every_write(self) -> None:
        for name, create, formName, getForm, member, act in _builderMembers(_BUILDER_READS):
            with self.subTest(builder = name, form = formName, member = member):
                builder: Any = self.__create(create, "items")
                form: Any = getForm(builder)
                built: Any = builder.Build()

                self.assertIs(_answerOf(lambda: act(form)), InvalidOperationError)
                self.assertEqual(CreatePyTuple(built), _BUILT_ITEMS)

    def test_a_copy_leaves_the_builder_as_it_is(self) -> None:
        """ToImmutable keeps on a builder the contract that it has on every collection: a copy, that no write
        changes, kept until the next one, a build being one."""

        for name, create, _ in _BUILDERS:
            with self.subTest(builder = name):
                builder: Any = self.__create(create, "items")
                view: Any = builder.AsImmutable()
                copy: Any = builder.ToImmutable()

                self.assertIs(_kind(copy), _ImmutableTuple)
                self.assertIs(builder.ToImmutable(), copy)
                self.assertEqual(CreatePyTuple(view), _BUILT_ITEMS, "the copy revoked the view")

                builder.Add(4)

                self.assertEqual(CreatePyTuple(copy), _BUILT_ITEMS)
                self.assertEqual(CreatePyTuple(builder.Build(False)), _BUILT_ITEMS + (4,))
                self.assertEqual(CreatePyTuple(builder.ToImmutable()), (), "the copy taken before the build outlived it")
                self.assertIsNone(builder.TryBuild())
                self.assertIs(_answerOf(builder.ToImmutable), InvalidOperationError)

    def test_a_sorted_builder_builds_a_sorted_tuple_whatever_wrote_to_it(self) -> None:
        """Nothing checks the order of a tuple that is built: it holds because the sorted list alone writes to
        its storage, through its reversed form as well, and after a first tuple was built."""

        contents: ReadOnlyArray[ReadOnlyArray[int]] = ((3, 1, 2), (2, 2, 1, 2), (5, 4, 3, 2, 1), (1,))

        for (name, create, formName, getForm, _), items, (write, act) in product(_builderForms(), contents, _SORTING_WRITES.items()):
            if create is not CreateSortedListBuilder: continue

            builder: Any = create()
            form: Any = getForm(builder)
            expected: ReadOnlyArray[int] = CreatePyTuple(sorted(items))

            for step in ("first", "second"):
                with self.subTest(builder = name, form = formName, items = items, write = write, tuple = step):
                    act(form, items)

                    built: Any = builder.Build(False)

                    self.assertEqual(CreatePyTuple(built), expected)
                    self.assertEqual(CreatePyTuple(built.AsReversed()), expected[::-1])

                    _assertBisects(self, "the built tuple", built, expected, False)
                    _assertBisects(self, "its reversed form", built.AsReversed(), expected[::-1], True)

_INDEXED: ReadOnlyArray[int] = (1, 2, 1, 3)

def _indexables() -> Iterator[tuple[str, Any]]:
    """Every indexable carrier at hand, built on (1, 2, 1, 3), where 1 comes back, or on (3, 1, 2) for an
    ordered set, which holds each item once, or on (1, 1, 2, 3) for a sorted list; each with its reversed
    view, its read-only view, and the immutable view of its reversed view. The circular types start at
    their second item."""

    factories: ReadOnlyArray[tuple[str, Function[Any]]] = (
        ("Tuple", lambda: Tuple[int](_INDEXED)),
        ("EquatableTuple", lambda: EquatableTuple[int](_INDEXED)),
        ("HashableTuple", lambda: CreateHashableTuple(_INDEXED)),
        ("Array", lambda: CreateArray(CreatePyList(_INDEXED))),
        ("List", lambda: CreateList(CreatePyList(_INDEXED))),
        ("ListBuilder", lambda: _fill(CreateListBuilder(), _INDEXED)),
        ("SortedList", lambda: CreateSortedList((1, 1, 2, 3))),
        ("SortedListBuilder", lambda: _fill(CreateSortedListBuilder(), (1, 1, 2, 3))),
        ("ImmutableTuple", lambda: CreateImmutableTuple(_INDEXED)),
        ("ImmutableEquatableTuple", lambda: CreateImmutableEquatableTuple(_INDEXED)),
        ("ObservableCollection", lambda: ObservableCollection[int](CreateList(CreatePyList(_INDEXED)))),
        ("SelectionList", lambda: SelectionList[int, int](CreateList(CreatePyList(_INDEXED)), Converters[int, int](int, int))),
        ("OrderedSet.AsList()", lambda: CreateOrderedSet((3, 1, 2)).AsList()),
        ("OrderedSet.AsTuple()", lambda: CreateOrderedSet((3, 1, 2)).AsTuple()),
        ("CircularList", lambda: CircularList[int](CreateList(CreatePyList(_INDEXED)), 1)),
        ("CircularTuple", lambda: CircularTuple[int](CreateList(CreatePyList(_INDEXED)).AsImmutable(), 1)),
        ("RotatableList", lambda: RotatableList[int](CreateList(CreatePyList(_INDEXED)), 1)),
        ("RotatableTuple", lambda: RotatableTuple[int](CreateTuple(_INDEXED), 1)),
        ("RotatableList.AsCircular()", lambda: RotatableList[int](CreateList(CreatePyList(_INDEXED)), 1).AsCircular()))

    for name, create in factories:
        yield (name, create())
        yield (f"{name}.AsReversed()", create().AsReversed())
        yield (f"{name}.AsReadOnly()", create().AsReadOnly())
        yield (f"{name}.AsReversed().AsImmutable()", create().AsReversed().AsImmutable())

def _sortedViews() -> Iterator[tuple[str, Any, ReadOnlyArray[int], bool]]:
    """Every view of a sorted list built on each of _SORTED_CONTENTS, by every chain of up to three calls to
    AsReversed, AsReadOnly and AsImmutable, with the items that it reads and whether they descend: each
    AsReversed turns the order."""

    for items in _SORTED_CONTENTS:
        for length in range(4):
            for chain in product(("AsReversed", "AsReadOnly", "AsImmutable"), repeat = length):
                view: Any = CreateSortedList(items)

                for method in chain: view = getattr(view, method)()

                descending: bool = chain.count("AsReversed") % 2 == 1

                yield (f"SortedList{items}{''.join(f'.{method}()' for method in chain)}", view, items[::-1] if descending else items, descending)

class TestASearchAnswersTheIndexThatGetAtReads(unittest.TestCase):
    """D-152: FindFirstIndex and FindLastIndex answer the index counted from the start, the one that GetAt
    reads, so that GetAt(FindLastIndex(x)) reads x (Immuabilité 6.2 §3). Until b09207ae,
    FindLastIndex answered the index that it found in the reversed view, counted from the end, on every
    carrier but ImmutableTuple and the bisection of a sorted list, and the reversed views answered the
    index of their source: their FindFirstIndex was right only through that error. Each search runs
    without a predicate, which a sorted list answers by bisection, and with one."""

    def test_on_every_carrier(self) -> None:
        for name, items in _indexables():
            read: ReadOnlyArray[int] = _dump(items)

            for value in (*sorted(set(read)), 9):
                first, last = (read.index(value), len(read) - 1 - read[::-1].index(value)) if value in read else (-1, -1)

                for predicate in (None, _equal):
                    with self.subTest(carrier = name, value = value, predicate = predicate is not None):
                        self.assertEqual(items.FindFirstIndex(value, predicate), first)
                        self.assertEqual(items.FindLastIndex(value, predicate), last)

    def test_a_sorted_view_bisects_in_the_order_that_it_reads(self) -> None:
        """A bisection answers a bound counted in the order that GetAt reads, as the searches do. Until
        e59fc2da, the reversed views of a sorted list, _ReversedSortedList and _ReversedSortedTuple,
        bisected their ascending source and answered its bounds, and so did the immutable views that
        delegate to them: on the reversed view of (1, 1, 2, 3), every bound was wrong (Immuabilité 6.4
        §4.2). Since then, they bisect their source on the opposite side, and answer the count less its
        bound. Until f91a553e, the immutable view of _ReversedSortedTuple was that of its source, and read
        and bisected in the ascending order: each view is therefore read before it is bisected."""

        for name, items, expected, descending in _sortedViews():
            with self.subTest(carrier = name): self.assertEqual(_dump(items), expected)

            _assertBisects(self, name, items, expected, descending)

_NAN: float = float("nan")

_SEARCHED: Sequence[ReadOnlyArray[float]] = ((), (1,), (1, 1), (0, 1, 2), (1, 1, 2), (1, 2, 1), (5, 7), (5, 7, 5), (1, 1, 1), (1, 1, 1, 1), (1, 1, 1, 2), (_NAN, 1, _NAN))
"""The sequences searched, with the cases of Immuabilité 6.1 §5, and a NaN, which equals nothing but is
itself: list.index finds it, comparing by identity before equality, and so must the searches."""
_SOUGHT: ReadOnlyArray[float] = (0, 1, 2, 5, 7, 9, _NAN)
_SUBSEQUENCES: Sequence[ReadOnlyArray[float]] = CreateSequence(chain.from_iterable(product((1, 2, 5, 7, _NAN), repeat = length) for length in (1, 2, 3)))
"""Every sequence of one to three values drawn from the items searched, NaN included."""

def _indexOf(items: ReadOnlyArray[float], value: float, start: int, stop: int) -> int|None:
    try: return items.index(value, start, stop)
    except ValueError: return None

def _indexOfSequence(items: ReadOnlyArray[float], values: ReadOnlyArray[float], start: int) -> int|None:
    """The first position from start where the items, sliced to the length of the values, equal them, as
    Python compares two tuples: by identity before equality."""

    return next((index for index in range(start, len(items) - len(values) + 1) if items[index:index + len(values)] == values), None)

def _pair(result: DualNullableValueInfo[int, int]|None) -> tuple[int|None, int]|None:
    return None if result is None else (result.GetKey(), result.GetValue())

def _value(result: INullable[bool]|None) -> bool|str|None:
    return None if result is None else (result.GetValue() if result.HasValue() else "null")

def _invert(answer: bool|None) -> bool|None:
    return None if answer is None else not answer

class TestTheSearchesOfUtilMatchPython(unittest.TestCase):
    """GetIndexOf, GetIndexOfSequence and the searches built on them (WinCopies.Collections.Util), on the
    oracle of the Python tuple. They had no bench, and nothing outside Util calls them. Immuabilité 6.1
    §5 found four defects in them, corrected by ed31bccf and 61e72af7: GetIndexOfSequence ignored its
    start for a single value, answered the end of the sequence rather than its start for several, and
    did not compare the current item again with the first value after a mismatch; ContainsMultipleTimes
    took the end of the search for a count of items. Two answers are asserted since: the start of the
    sequence, which is what the search answers for a single value, and occurrences that do not overlap,
    as str.count counts them."""

    def test_GetIndexOf_finds_a_value_between_a_start_and_an_end(self) -> None:
        for items in _SEARCHED:
            count: int = len(items)

            for value in _SOUGHT:
                with self.subTest(items = items, value = value):
                    self.assertEqual(Util.IndexOf(items, value), _indexOf(items, value, 0, count))

                    for start in range(count + 1):
                        for length in (None, *range(count + 1)):
                            stop: int = count if length is None else length

                            self.assertEqual(_pair(Util.GetIndexOf(items, value, start, length)), (_indexOf(items, value, start, stop), stop), f"from {start} to {length}")

    def test_GetIndexOfSequence_answers_where_the_sequence_starts(self) -> None:
        for items in _SEARCHED:
            for values in _SUBSEQUENCES:
                with self.subTest(items = items, values = values):
                    self.assertEqual(Util.IndexOfSequence(items, values), _indexOfSequence(items, values, 0))

                    for start in range(len(items) + 1): self.assertEqual(Util.GetIndexOfSequence(items, values, start), (_indexOfSequence(items, values, start), len(items), len(values)), f"from {start}")

    def test_a_value_is_found_once_or_more_between_a_start_and_an_end(self) -> None:
        for items in _SEARCHED:
            count: int = len(items)

            for value in _SOUGHT:
                with self.subTest(items = items, value = value):
                    occurrences: int = items.count(value)

                    self.assertEqual(_value(Util.ContainsMultiple(items, value)), occurrences > 1 if occurrences > 0 else "null")
                    self.assertEqual(_value(Util.ContainsOne(items, value)), occurrences == 1 if occurrences > 0 else "null")

                    for start in range(count + 1):
                        for length in (None, *range(count + 1)):
                            stop: int = count if length is None else length
                            first: int|None = _indexOf(items, value, start, stop)
                            second: int|None = None if first is None else _indexOf(items, value, first + 1, stop)
                            answer: bool|None = None if first is None else second is not None

                            self.assertEqual(Util.ContainsMultipleTimes(items, value, start, length), (answer, second, stop), f"from {start} to {length}")
                            self.assertEqual(Util.ContainsOnlyOne(items, value, start, length), (_invert(answer), second, stop), f"from {start} to {length}")

    def test_a_sequence_is_found_once_or_more_without_overlapping(self) -> None:
        for items in _SEARCHED:
            for values in _SUBSEQUENCES:
                with self.subTest(items = items, values = values):
                    for start in range(len(items) + 1):
                        first: int|None = _indexOfSequence(items, values, start)
                        answer: bool|None = None if first is None else _indexOfSequence(items, values, first + len(values)) is not None

                        self.assertEqual(Util.ContainsSequenceMultipleTimes(items, values, start), (answer, first, len(items), len(values)), f"from {start}")
                        self.assertEqual(Util.ContainsOnlyOneSequence(items, values, start), (_invert(answer), first, len(items), len(values)), f"from {start}")

                        if start == 0: self.assertEqual(Util.ContainsMultipleSequences(items, values), answer)

def _getIndexOfSequence(*, ignoresTheStart: bool = False, answersTheEnd: bool = False, forgetsTheCurrentItem: bool = False, comparesByEquality: bool = False) -> GenericFunction[tuple[int|None, int, int]]:
    """GetIndexOfSequence with one of the causes of Immuabilité 6.1 §5, as at 439a3ecf: a single value
    sought from the start of the sequence; the index of the last value answered; the single pass that
    forgot the current item after a mismatch; the == of that version, which does not find a NaN."""

    def equal(x: Any, y: Any) -> bool: return x == y if comparesByEquality else Compare(x, y)

    def getIndexOfSequence(l: ReadOnlyArray[Any], values: ReadOnlyArray[Any], i: int = 0) -> tuple[int|None, int, int]:
        length: int = len(l)
        valuesLength: int = len(values)

        def getResult(index: int|None) -> tuple[int|None, int, int]: return (None if index is None else (index + valuesLength - 1 if answersTheEnd else index), length, valuesLength)

        if length == 0 or valuesLength == 0 or valuesLength > length: return getResult(None)

        if ignoresTheStart and valuesLength == 1: i = 0

        if forgetsTheCurrentItem:
            j: int = 0

            while i < length:
                if equal(l[i], values[j]):
                    j += 1

                    if j == valuesLength: return getResult(i - valuesLength + 1)
                else: j = 0

                i += 1

            return getResult(None)

        while i <= length - valuesLength:
            if all(equal(l[i + j], values[j]) for j in range(valuesLength)): return getResult(i)

            i += 1

        return getResult(None)

    return getIndexOfSequence

class TestTheseBenchesCanFail(unittest.TestCase):
    """The benches of the reversed views, of the immutable tuples, of ToImmutable, of the list builders, of the
    searches of the carriers and of those of Util, run against rebuilt defects: green on the intact tree, red on
    the rebuilt one. Each defect is rebuilt alone, where the code looks it up. The search benches call Util through
    the module, where the searches built on GetIndexOf and GetIndexOfSequence look them up as well."""

    def __assertFalls(self, bench: type[unittest.TestCase], names: Iterable[str], *patches: Any) -> None:
        for name in names:
            with self.subTest(bench = name): _assertFalls(self, bench, name, *patches)
    def __assertSearchFalls(self, name: str, rebuilt: dict[str, Any]) -> None:
        """Rebuilds a cause of Immuabilité 6.1 §5 in Util."""

        _assertFalls(self, TestTheSearchesOfUtilMatchPython, name, mock.patch.multiple(Util, **rebuilt))

    def test_the_benches_fall_when_the_reversed_form_shares_the_items_of_its_source(self) -> None:
        """D-150, as at ca6b78c8: the reversed form shares the items of its source, and only TryGetValue, hence
        the enumeration, translates the index. Every other member answers what the source does."""

        def answersItsSource(name: str) -> GenericFunction[Any]:
            def answer(self: Any, *args: Any) -> Any: return getattr(self.AsReversed(), name)(*args)

            return answer

        views: ReadOnlyArray[Any] = (_ReversedImmutableTuple, _ReversedImmutableEquatableTuple, _ReversedImmutableSortedTuple)

        self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple,
                           ("test_indexing_enumeration_and_slicing_match_python", "test_the_reversed_form_reads_backwards_and_has_this_tuple_for_its_own",
                            "test_the_string_is_that_of_the_python_tuple", "test_a_search_answers_the_index_that_GetAt_reads",
                            "test_a_sorted_tuple_bisects_in_its_own_order", "test_an_equatable_tuple_equals_the_same_items_in_the_same_order",
                            "test_an_immutable_tuple_is_its_own_immutable_form"),
                           *(mock.patch.object(view, name, answersItsSource(name)) for view in views for name in ("_GetItem", "ToString", "FindFirstIndex", "FindLastIndex", "SliceAt")),
                           *(mock.patch.object(view, "ToImmutable", answersItsSource("ToImmutable")) for view in views[1:]),
                           mock.patch.object(_ReversedImmutableEquatableTuple, "Equals", answersItsSource("Equals")),
                           mock.patch.object(_ReversedImmutableSortedTuple, "TryBisect", answersItsSource("TryBisect")))

    def test_the_benches_fall_when_the_equality_compares_the_containers(self) -> None:
        """As before the built tuples, when each immutable tuple held a Python tuple: a list never equals a tuple."""

        def equals(self: Any, item: Any) -> bool: return self._GetItems() == _container(item) if _kind(item) in (_ImmutableEquatableTuple, _BuiltEquatableTuple) else AreTuplesEqual(self, item)

        self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_an_equatable_tuple_equals_the_same_items_in_the_same_order",), mock.patch.object(Kernel.ISequenceEquatableTuple, "Equals", equals))

    def test_the_bench_of_the_equality_between_families_falls_when_each_knows_only_its_own(self) -> None:
        """As at 0c730482, where the immutable tuples and the tuples of the abstraction each had an Equals that compared
        the sequences of their own family only."""

        equalsAny: GenericFunction[bool] = getattr(Kernel.ISequenceEquatableTuple, "Equals")

        def equals(self: Any, item: Any) -> bool: return equalsAny(self, item) if isinstance(self, Immutable.ImmutableTupleAbstract) is isinstance(item, Immutable.ImmutableTupleAbstract) else AreTuplesEqual(self, item)

        self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_equatable_tuples_over_the_same_python_tuple_are_equal_whatever_their_family",), mock.patch.object(Kernel.ISequenceEquatableTuple, "Equals", equals))

    def test_the_bench_of_the_built_tuples_falls_when_they_expose_or_copy_their_list(self) -> None:
        """A built tuple that gives its list, as an immutable tuple gives its Python tuple, a slice that Python takes in
        the list, which is a list, and a constructor that copies."""

        construct: GenericMethod = getattr(Immutable.ImmutableTupleBase, "__init__")

        def exposing(self: Any) -> Any: return self._GetItems()
        def slicing(self: Any, index: Any) -> Any: return self._GetItems()[index]
        def copying(self: Any, items: Any) -> None: construct(self, CreatePyTuple(items))

        defects: Sequence[tuple[str, GenericFunction[Any]]] = (("AsSequence", exposing), ("_GetItem", slicing), ("__init__", copying))

        for name, rebuilt in defects:
            with self.subTest(member = name):
                self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_a_built_tuple_shares_its_list_without_exposing_it",), mock.patch.object(Immutable.ImmutableTupleBase, name, rebuilt))

    def test_the_iteration_bench_falls_when_an_immutable_tuple_is_iterated_by_an_enumerator(self) -> None:
        """As at 10d0c5f1."""

        def tryGetIterator(self: Any) -> Any: return self.TryGetEnumerator().AsIterator()

        for carrier in (Immutable.ImmutableTupleBase, ReversedImmutableTuple):
            with self.subTest(carrier = carrier.__name__):
                self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_iterating_an_immutable_tuple_iterates_its_python_tuple",), mock.patch.object(carrier, "_TryGetIterator", tryGetIterator))

    def test_the_benches_fall_when_an_enumerator_of_an_immutable_tuple_reads_it_backwards(self) -> None:
        """Iterating an immutable tuple no longer runs its enumerators, so that only their own reading shows
        such a defect."""

        def backwards(name: str) -> Selector[Any]: return lambda self: getattr(Tuple[int](self._GetItems()[::-1]), name)()

        for name in ("TryGetEnumerator", "TryGetResumableEnumerator"):
            with self.subTest(enumerator = name):
                self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_indexing_enumeration_and_slicing_match_python",), mock.patch.object(Immutable.ImmutableTupleBase, name, backwards(name)))

    def test_the_benches_fall_when_the_reversed_form_of_a_slice_is_that_of_its_parent(self) -> None:
        """D-150, as at ca6b78c8: the slice of an ImmutableTuple took the reversed form of its parent for
        its own."""

        def sliceAt(self: Any, key: slice, start: int = 0) -> Any:
            result: Any = _ImmutableTuple(self.AsSequence()[key])

            setattr(result, "_ImmutableTupleBase__reversed", ValueFunction[Any](self.AsReversed()))

            return result

        self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_the_reversed_form_reads_backwards_and_has_this_tuple_for_its_own",), mock.patch.object(_ImmutableTuple, "SliceAt", sliceAt))

    def test_the_benches_fall_when_a_descending_tuple_bisects_as_though_it_ascended(self) -> None:
        """The reversed form of a sorted tuple bisects the items that it reads, which descend. Its searches go
        through those of its source, which ascends, so that the bisection alone shows this defect."""

        def tryBisect(self: Any, item: Any, right: bool = False) -> Any: return Util.TryBisect(self.AsSequence(), item, right)

        self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_a_sorted_tuple_bisects_in_its_own_order",), mock.patch.object(_ReversedImmutableSortedTuple, "TryBisect", tryBisect))

    def test_the_benches_fall_when_a_reversed_view_answers_the_bounds_of_its_source(self) -> None:
        """As until e59fc2da: the reversed views of a sorted list bisected their source and answered its
        bounds."""

        def tryBisect(self: Any, item: Any, right: bool = False) -> Any: return self._GetInnerSequence().TryBisect(item, right)
        def tryBisectWithKey(self: Any, item: Any, converter: Any, right: bool = False) -> Any: return self._GetInnerSequence().TryBisectWithKey(item, converter, right)

        self.__assertFalls(TestASearchAnswersTheIndexThatGetAtReads, ("test_a_sorted_view_bisects_in_the_order_that_it_reads",),
                           mock.patch.object(IReversedSortedTuple, "TryBisect", tryBisect), mock.patch.object(IReversedSortedTuple, "TryBisectWithKey", tryBisectWithKey))

    def test_the_benches_fall_when_a_reversed_tuple_over_an_immutable_source_asks_a_view_monitor(self) -> None:
        """As the reversed sorted tuple did until 23c49c86: a view monitor, whatever the source. Over an
        immutable source, the monitor gave the immutable copy of the tuple. Since c16b5eb2, it would give
        the tuple itself, through the default monitors of the source, so that the copy is rebuilt."""

        def copyOf(method: str) -> Selector[Any]:
            def asImmutable(self: Any) -> Any: return getattr(self, method)()

            return asImmutable

        self.__assertFalls(TestReversedView, ("test_a_reversed_tuple_over_an_immutable_source_is_its_own_immutable_view",),
                           *(mock.patch.object(kind, "AsImmutable", copyOf(method)) for kind, method in ((_ReversedTuple, "ToImmutable"),
                                                                                                          (_ReversedEquatableTuple, "ToImmutableEquatable"),
                                                                                                          (_ReversedSortedTuple, "ToImmutableSorted"))))

    def test_the_benches_fall_when_the_immutable_view_of_a_reversed_sorted_tuple_is_that_of_its_source(self) -> None:
        """As until f91a553e, where _ReversedSortedTuple built its view monitor on its source."""

        def asImmutable(self: Any) -> Any: return self.AsReversed().AsImmutable()

        self.__assertFalls(TestASearchAnswersTheIndexThatGetAtReads, ("test_a_sorted_view_bisects_in_the_order_that_it_reads",),
                           mock.patch.object(getattr(ViewReversed, "_ReversedSortedTuple"), "AsImmutable", asImmutable))

    def test_the_benches_fall_when_a_slice_by_a_negative_step_keeps_the_direction_of_its_tuple(self) -> None:
        """An immutable sorted tuple reads its items in ascending order, so that a descending selection must be
        the reversed form of one, and not a tuple of its own."""

        def sliceAt(self: Any, key: slice, start: int = 0) -> Any: return _ImmutableSortedTuple(self.AsSequence()[key])

        self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_a_search_answers_the_index_that_GetAt_reads", "test_a_sorted_tuple_bisects_in_its_own_order"),
                           mock.patch.object(_ImmutableSortedTuple, "SliceAt", sliceAt))

    def test_the_benches_fall_when_FindLastIndex_answers_the_index_in_the_reversed_order(self) -> None:
        """D-152 in the immutable tuples: the index found from the end, not brought back to the start."""

        def findLastIndex(items: Any, item: Any, predicate: Any) -> int: return next((index for index, current in enumerate(reversed(items)) if (Compare if predicate is None else predicate)(current, item)), -1)

        self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_a_search_answers_the_index_that_GetAt_reads",), mock.patch.object(Immutable, "FindLastIndex", findLastIndex))

    def test_the_benches_fall_when_ToImmutable_builds_a_new_tuple_at_each_call(self) -> None:
        def toImmutable(self: Any) -> Any: return CreateImmutableTuple(self.AsSequence())

        self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_an_immutable_tuple_is_its_own_immutable_form",), mock.patch.object(_ImmutableEquatableTuple, "ToImmutable", toImmutable))

    def test_the_benches_fall_when_the_copy_shares_the_list_under_a_tuple(self) -> None:
        """As at dc89efa3, where ImmutableTuple took the sequence it was given: an immutable tuple that holds the
        list of the Tuple rather than a copy of it. CreateImmutableTuple copies since e59fc2da, so the copy is
        rebuilt by setting the items that the tuple holds."""

        def toImmutable(self: Any) -> Any:
            immutable: Any = CreateImmutableTuple(())

            setattr(immutable, "_ImmutableTupleBase__items", self.AsSequence())

            return immutable

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_on_every_family",), mock.patch.object(Tuple, "ToImmutable", toImmutable))

    def test_the_benches_fall_when_the_reversed_form_reads_what_the_constructor_received(self) -> None:
        """As in the first version of the diff of e59fc2da: the reversed form of an immutable tuple was built from
        what its constructor had received, rather than from the items that it holds. The constructor is wrapped
        so that the provider of the reversed form reads the argument again, and receives the items as they are:
        the factory, which looks for the empty tuple, now gives it a Python tuple."""

        construct: GenericMethod = getattr(Immutable.ImmutableTuple, "__init__")

        def rebuilt(self: Any, items: Any) -> None:
            construct(self, items)

            def update(function: Any) -> None: setattr(self, "_ImmutableTupleBase__reversed", function)

            update(getattr(Immutable, "_ImmutableTupleUpdater")(lambda: type(self)(CreatePyTuple(items)[::-1]), update))

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_the_reversed_form_and_the_plain_copy_of_a_copy_keep_its_items",),
                           mock.patch.object(Immutable.ImmutableTuple, "__init__", rebuilt), mock.patch.object(AbstractionSource, "CreateImmutableTuple", _ImmutableTuple))

    def test_the_benches_fall_when_a_tuple_over_a_python_tuple_copies_it(self) -> None:
        def toImmutable(self: Any) -> Any: return CreateImmutableTuple(CreatePyTuple(CreatePyList(self.AsSequence())))

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_tuple_over_a_python_tuple_shares_it",), mock.patch.object(Tuple, "ToImmutable", toImmutable))

    def test_the_bench_of_the_factories_falls_when_they_read_everything_in_place_or_nothing(self) -> None:
        """The first is the state at 0c730482, where the factories called the constructors whatever the items."""

        def answer(value: bool) -> Converter[Any, bool]: return lambda _: value

        for name, isReadInPlace in (("everything", True), ("nothing", False)):
            with self.subTest(read = name):
                self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_the_factories_give_an_immutable_tuple_when_the_items_cannot_change",), mock.patch.object(AbstractionCollection, "IsReadInPlace", answer(isReadInPlace)))

    def test_the_bench_of_the_immutable_tuples_read_falls_when_they_are_not_tuples_of_the_framework(self) -> None:
        """As in the first version of the diff of c16b5eb2: the tests of GetTuple, of GetEquatableTuple and of the tuple
        sources are rebuilt on interfaces that the immutable tuples do not implement."""

        class Other: pass

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_an_immutable_tuple_is_read_as_a_collection_of_the_framework",),
                           mock.patch.object(AbstractionSource, "ITuple", Other), mock.patch.object(AbstractionCollection, "ITuple", Other), mock.patch.object(AbstractionCollection, "IEquatableTuple", Other))

    def test_the_benches_fall_when_the_copy_of_a_reversed_form_reads_its_source(self) -> None:
        def toImmutable(self: Any) -> Any: return CreateImmutableTuple(CreatePyTuple(self.AsReversed()))

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_on_every_family",), mock.patch.object(type(CreateList([0]).AsReversed()), "ToImmutable", toImmutable))

    def test_the_sequence_benches_fall_on_each_cause(self) -> None:
        for cause, rebuilt in (("the start ignored for a single value", _getIndexOfSequence(ignoresTheStart = True)),
                               ("the end answered", _getIndexOfSequence(answersTheEnd = True)),
                               ("the current item forgotten after a mismatch", _getIndexOfSequence(forgetsTheCurrentItem = True)),
                               ("the comparison by equality alone", _getIndexOfSequence(comparesByEquality = True))):
            for name in ("test_GetIndexOfSequence_answers_where_the_sequence_starts", "test_a_sequence_is_found_once_or_more_without_overlapping"):
                with self.subTest(cause = cause, bench = name): self.__assertSearchFalls(name, {"GetIndexOfSequence": rebuilt})

    def test_the_repetition_bench_falls_when_the_end_is_taken_for_a_count(self) -> None:
        """As at 439a3ecf: the second search ended at length - 1 - (index - i), a count of the items left,
        where GetIndexOf takes an end."""

        def containsMultipleTimes(l: ReadOnlyArray[Any], value: Any, i: int = 0, length: int|None = None) -> Any:
            result: Any = Util.GetIndexOf(l, value, i, length)

            if result is None: return None

            index: int|None = result.GetKey()
            end: int = result.GetValue()

            if index is None: return (None, None, end)

            result = Util.GetIndexOf(l, value, index + 1, end - 1 - (index - i))

            return None if result is None else (result.GetKey() is not None, result.GetKey(), result.GetValue())

        self.__assertSearchFalls("test_a_value_is_found_once_or_more_between_a_start_and_an_end", {"ContainsMultipleTimes": containsMultipleTimes})

    def test_the_repetition_bench_falls_when_the_occurrences_overlap(self) -> None:
        """As at 439a3ecf: the second occurrence was sought from the item after the start of the first, so
        that [1, 1] was found twice in [1, 1, 1]."""

        def containsSequenceMultipleTimes(l: ReadOnlyArray[Any], values: ReadOnlyArray[Any], i: int = 0) -> Any:
            initialResult, length, valuesLength = Util.GetIndexOfSequence(l, values, i)

            if initialResult is None: return (None, None, length, valuesLength)

            return (Util.GetIndexOfSequence(l, values, initialResult + 1)[0] is not None, initialResult, length, valuesLength)

        self.__assertSearchFalls("test_a_sequence_is_found_once_or_more_without_overlapping", {"ContainsSequenceMultipleTimes": containsSequenceMultipleTimes})

    def test_the_search_bench_falls_on_each_search_that_D152_answered_from_the_end(self) -> None:
        """As at 3e46743a, each site alone: the FindLastIndex of TupleAbstract, which searched the
        reversed view; that of a sorted list given a predicate; the reversed views, generic and of the
        ordered set, which answered the index of their source."""

        bisect: Callable[[Any, Any, Any], int] = getattr(SortedList, "FindLastIndex")

        def findLastIndex(self: Any, item: Any, predicate: Any = None) -> Any: return Util.FindIndex(self.AsReversed().AsSequence(), item, predicate)
        def sortedFindLastIndex(self: Any, item: Any, predicate: Any = None) -> Any: return bisect(self, item, None) if predicate is None else findLastIndex(self, item, predicate)
        def reversedFindFirstIndex(self: Any, item: Any, predicate: Any = None) -> Any: return self._GetInnerContainer().FindLastIndex(item, predicate)
        def reversedFindLastIndex(self: Any, item: Any, predicate: Any = None) -> Any: return self._GetInnerContainer().FindFirstIndex(item, predicate)
        def setFindFirstIndex(self: Any, item: Any, predicate: Any = None) -> Any: return self._GetContainer().FindLastIndex(item, predicate)
        def setFindLastIndex(self: Any, item: Any, predicate: Any = None) -> Any: return self._GetContainer().FindFirstIndex(item, predicate)

        reversedView: Any = getattr(ViewReversed, "_ReversedAbstract")
        reversedSet: Any = getattr(MappingExtensions, "_ReadOnlyOrderedSetReversedTuple")

        for site, patches in (("TupleAbstract", (mock.patch.object(View.TupleAbstract, "FindLastIndex", findLastIndex),)),
                              ("SortedList", (mock.patch.object(SortedList, "FindLastIndex", sortedFindLastIndex),)),
                              ("the reversed views", (mock.patch.object(reversedView, "FindFirstIndex", reversedFindFirstIndex), mock.patch.object(reversedView, "FindLastIndex", reversedFindLastIndex))),
                              ("the reversed view of the ordered set", (mock.patch.object(reversedSet, "FindFirstIndex", setFindFirstIndex), mock.patch.object(reversedSet, "FindLastIndex", setFindLastIndex)))):
            with self.subTest(site = site): _assertFalls(self, TestASearchAnswersTheIndexThatGetAtReads, "test_on_every_carrier", *patches)

    def test_the_cache_benches_fall_on_a_cache_that_keeps_nothing(self) -> None:
        """As at 1f2404a9: every call copies. _Get and _GetCollection of the projections are rebuilt to create a copy at
        each call."""

        def copying(self: Any, reference: Any, items: Iterable[Any]) -> Any: return reference.Update(items)
        def copyingCollection(self: Any, reference: Any) -> Any: return reference.Update()

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_projection_is_given_back_until_its_collection_changes",), mock.patch.object(ImmutableProjection.ImmutableProjectionBase, "_Get", copying), mock.patch.object(ImmutableProjection.ImmutableProjectionBase, "_GetCollection", copyingCollection))
    def test_the_weak_bench_falls_on_a_cache_that_holds_its_copies_strongly(self) -> None:
        """The weak references through which the projections hold their copies are rebuilt to hold them strongly: ref,
        as UpdatableWeakReference looks it up."""

        def strong(item: Any) -> Function[Any]: return lambda: item

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_projection_that_nobody_holds_is_not_kept",), mock.patch.object(TypingWeak, "ref", strong))
    def test_the_strong_bench_falls_when_a_tuple_immutable_in_fact_keeps_no_copy(self) -> None:
        """As at 1f2404a9 for a tuple over a tuple: IsImmutable of the abstractors is rebuilt to answer False, so that
        they copy at each call. The hashable tuple, which keeps its copies whatever it answers, is left as it is."""

        def mutable(self: Any) -> bool: return False

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_tuple_immutable_in_fact_keeps_its_copies_as_views",), mock.patch.object(AbstractionCollection.PolymorphTuple, "IsImmutable", mutable))
    def test_the_abstractor_bench_falls_when_a_copy_is_kept_over_a_modifiable_container(self) -> None:
        """Option 1 of Immuabilité 6.12 §2, which kept the copy of every tuple that has collection monitors: IsTracked
        of the abstractors, which the tuples that read them have tested since 6d4e2b7f, in place of IsImmutable, is
        rebuilt to answer True, so that these tuples keep their copy."""

        def tracked(self: Any) -> bool: return True

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_copy_is_never_outdated_behind_an_abstractor",), mock.patch.object(AbstractionCollection.PolymorphTuple, "IsTracked", tracked))
    def test_the_encapsulation_bench_falls_without_the_subscription(self) -> None:
        """As at 0cf68f5e: the way through which a collection of the abstraction subscribes to the collection of the
        framework that it reads, TryRegisterMonitor of the forwarding source that holds that collection, is rebuilt to do
        nothing. The tuples, the arrays and the lists all subscribe through it since the forwarding sources (292954e0);
        the circular types, which subscribe through classes of their own, keep their subscription (D-157). Since
        78e5fdad, the lists and the arrays over a list of the framework give the copy of that list, and only the
        subtests of the forms built on them fall."""

        def unsubscribed(self: Any, received: Any) -> None: pass

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_copy_is_never_outdated_behind_a_collection_of_the_framework_that_it_encapsulates",), mock.patch.object(AbstractionSource.IForwardingCollectionSource, "TryRegisterMonitor", unsubscribed))
    def test_the_tracking_bench_falls_when_a_collection_of_the_framework_is_read_as_a_python_sequence(self) -> None:
        """As at 9d4d830a, before the forwarding sources: IsTracked and GetMutability of the forwarding source are
        rebuilt to answer as an untracked source does, so that a collection over a collection of the framework is
        untracked and Mutable whatever that collection answers."""

        def untracked(self: Any) -> bool: return False
        def mutable(self: Any) -> Mutability: return Mutability.Mutable

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_collection_tells_whether_every_write_of_what_it_reads_goes_through_the_framework",), mock.patch.object(AbstractionSource.IForwardingCollectionSource, "IsTracked", untracked), mock.patch.object(AbstractionSource.IForwardingCollectionSource, "GetMutability", mutable))
    def test_the_window_bench_falls_when_every_slice_is_owned(self) -> None:
        """Rebuilds a slice handed over as owned whatever the sequence sliced, so that the collection that holds the
        slice of a window is tracked and keeps a copy that a write of the storage outdates."""

        def ownEverySlice(items: MutableSequence[int], key: slice, start: int) -> Any: return AbstractionCollection._OwnedListSource[int](items[key]) # pyright: ignore[reportPrivateUsage]

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_the_slice_of_a_sequence_that_may_share_its_items_is_never_outdated",), mock.patch.object(AbstractionCollection, "_GetListSlice", ownEverySlice))
    def test_the_python_list_bench_falls_when_an_untracked_collection_keeps_its_copy(self) -> None:
        """As at c40e57e1, where the lists and the arrays kept their copy whatever they read: IsTracked of the untracked
        sources is rebuilt to answer True, so that a collection that encapsulates a Python list, and the forms built on
        it, keep their copy."""

        def tracked(self: Any) -> bool: return True

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_copy_is_never_outdated_behind_a_python_list_that_it_encapsulates",), mock.patch.object(AbstractionSource.IUntrackedCollectionSource, "IsTracked", tracked))
    def test_the_forwarding_bench_falls_when_a_tuple_copies_what_it_reads(self) -> None:
        """As at c40e57e1, where a tuple over a collection of the framework copied it: ToImmutable of the forwarding
        sources in their sequence form is rebuilt to copy what they read."""

        def copying(self: Any) -> Any: return CreateImmutableTuple(self._GetItems())

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_tuple_over_a_collection_of_the_framework_gives_its_copy",), mock.patch.object(AbstractionSource.IterableForwardingCollectionSource, "ToImmutable", copying))
    def test_the_list_forwarding_bench_falls_when_a_list_keeps_a_copy_of_its_own(self) -> None:
        """As at 9e5df14a, where a list or an array over a list of the framework kept a copy of its own: GetImmutable of
        the forwarding sources in their mutable form is rebuilt to return the copy that the collection keeps."""

        def own(self: Any, getProjection: Any) -> Any: return getProjection().GetImmutable(self._GetItems())

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_list_or_an_array_over_a_list_of_the_framework_gives_its_copy",), mock.patch.object(AbstractionSource.MutableIterableForwardingCollectionSource, "GetImmutable", own))
    def test_the_refill_bench_falls_when_a_filled_cache_does_not_make_itself_active(self) -> None:
        """_Get and _GetCollection of the projections are rebuilt without _Activate: a cache filled again is not reached
        by the invalidation under way, nor by the following ones."""

        def inactive(self: Any, reference: Any, items: Iterable[Any]) -> Any:
            item: Any = reference.TryGetValue()

            return reference.Update(items) if item is None else item
        def inactiveCollection(self: Any, reference: Any) -> Any:
            item: Any = reference.TryGetValue()

            return reference.Update() if item is None else item

        self.__assertFalls(TestToImmutableCopiesWhatTheCollectionReads, ("test_a_copy_taken_while_a_write_invalidates_does_not_outlive_it",), mock.patch.object(ImmutableProjection.ImmutableProjectionBase, "_Get", inactive), mock.patch.object(ImmutableProjection.ImmutableProjectionBase, "_GetCollection", inactiveCollection))

    def test_the_bench_of_the_empty_tuples_falls_when_one_is_built_anew(self) -> None:
        """Each factory that forgets the empty tuple, then each reversed form that does."""

        def create(kind: Any) -> Converter[Any, Any]: return lambda items: kind(items)

        for module, name, kind in ((ExtensionsCore, "CreateImmutableTuple", _ImmutableTuple), (ExtensionsCore, "CreateImmutableEquatableTuple", _ImmutableEquatableTuple),
                                   (ExtensionsCore, "_CreateImmutableSortedTuple", _ImmutableSortedTuple), (AbstractionCollection, "CreateHashableTuple", HashableTuple)):
            with self.subTest(factory = name): self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_every_immutable_tuple_without_items_is_the_empty_one",), mock.patch.object(module, name, create(kind)))

        for kind, view in ((_ImmutableTuple, _ReversedImmutableTuple), (_ImmutableEquatableTuple, _ReversedImmutableEquatableTuple), (_ImmutableSortedTuple, _ReversedImmutableSortedTuple)):
            with self.subTest(reversedForm = view.__name__): self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_every_immutable_tuple_without_items_is_the_empty_one",), mock.patch.object(kind, "_CreateReversedView", create(view)))

        def reverse(self: Any) -> Any: return getattr(ViewReversed, "_ReversedHashableTuple")(self._ReversedHashableTupleUpdater__array)

        with self.subTest(reversedForm = "_ReversedHashableTuple"):
            self.__assertFalls(TestAnImmutableTupleReadsLikeAPythonTuple, ("test_every_immutable_tuple_without_items_is_the_empty_one",), mock.patch.object(getattr(ViewReversed, "_ReversedHashableTupleUpdater"), "_GetValue", reverse))

    def __assertBuilderFalls(self, names: Iterable[str], *patches: Any) -> None:
        self.__assertFalls(TestAListBuilderGivesItsItemsToAnImmutableTuple, names, *patches)

    def test_the_builder_benches_fall_when_the_storage_does_not_give_its_list(self) -> None:
        """A storage that builds on a copy of its list, then one that builds on its list and goes on with it."""

        def copies(self: Any, revoke: bool) -> Any:
            items: Any = self.TryGetItems()

            if not items: return build(self, revoke)

            self._BuilderStorage__items = [*items]

            return build(self, revoke)
        def keeps(self: Any, revoke: bool) -> Any:
            items: Any = self.TryGetItems()
            result: Any = build(self, revoke)

            if not revoke: self._BuilderStorage__items = items

            return result

        build: Any = getattr(BuilderStorage, "TryBuild")

        self.__assertBuilderFalls(("test_the_tuple_holds_the_list_of_the_builder",), mock.patch.object(BuilderStorage, "TryBuild", copies))
        self.__assertBuilderFalls(("test_each_call_answers_and_leaves_the_builder_as_the_contract_says", "test_no_write_reaches_a_tuple_once_it_is_built"), mock.patch.object(BuilderStorage, "TryBuild", keeps))

    def test_the_builder_benches_fall_when_the_list_does_not_read_the_storage(self) -> None:
        """A list that copies the source of the builder, as it does any iterable: it writes to its copy, and the
        storage has nothing to build."""

        self.__assertBuilderFalls(("test_each_call_answers_and_leaves_the_builder_as_the_contract_says",), mock.patch.object(AbstractionCollection, "_GetListSource", AbstractionSource.GetListSource))

        # A sorted list sorts a copy of what it does not recognize, such as the list alone.
        self.__assertBuilderFalls(("test_each_call_answers_and_leaves_the_builder_as_the_contract_says",), mock.patch.object(AbstractionCollection, "_BuilderSortedListSource", getattr(BuilderStorage, "GetItems")))

    def test_the_builder_benches_fall_when_the_sorted_list_does_not_keep_its_order(self) -> None:
        """An Add that appends, which no check would stop."""

        def appends(self: Any, item: int) -> None:
            self._InvalidateViews()
            self._GetContainer().append(item)

        self.__assertBuilderFalls(("test_a_sorted_builder_builds_a_sorted_tuple_whatever_wrote_to_it",), mock.patch.object(SortedList, "Add", appends))

    def test_the_builder_benches_fall_when_a_build_is_not_a_write(self) -> None:
        """A build that invalidates nothing, then one that invalidates even when it changes nothing."""

        def invalidatesNothing(self: Any, items: Any, revoke: bool) -> Any: return self._GetStorage().TryBuild(revoke)
        def invalidatesAlways(self: Any, items: Any, revoke: bool) -> Any:
            self._InvalidateViews()

            return self._GetStorage().TryBuild(revoke)

        for rebuilt in (invalidatesNothing, invalidatesAlways):
            self.__assertBuilderFalls(("test_a_call_revokes_the_views_and_invalidates_the_enumerators_when_it_changes_the_builder",), mock.patch.object(ImmutableBuilderBase, "_ImmutableBuilderBase__TryBuild", rebuilt))

    def test_the_builder_benches_fall_when_the_revocation_is_not_that_of_the_contract(self) -> None:
        """A revocation that follows the result of the call, one that is not the default, and a TryBuild that
        raises on a revoked builder."""

        def followsTheResult(self: Any, items: Any, revoke: bool) -> Any:
            return tryBuild(self, items, revoke and len(items) > 0)
        def raises(self: Any, revoke: bool = True) -> Any:
            self._GetStorage().GetItems()

            return publicTryBuild(self, revoke)

        tryBuild: Any = getattr(ImmutableBuilderBase, "_ImmutableBuilderBase__TryBuild")
        build: Any = getattr(ImmutableBuilderBase, "Build")
        publicTryBuild: Any = getattr(ImmutableBuilderBase, "TryBuild")

        def isNotTheDefault(self: Any, revoke: bool = False) -> Any: return build(self, revoke)

        for name, rebuilt in (("_ImmutableBuilderBase__TryBuild", followsTheResult), ("TryBuild", raises), ("Build", isNotTheDefault)):
            self.__assertBuilderFalls(("test_each_call_answers_and_leaves_the_builder_as_the_contract_says",), mock.patch.object(ImmutableBuilderBase, name, rebuilt))

    def test_the_builder_benches_fall_when_a_revoked_builder_still_answers(self) -> None:
        """A revoked storage that reads as an empty one: a write made by mistake after the build is lost."""

        def answers(self: Any) -> Any:
            items: Any = self.TryGetItems()

            return [] if items is None else items

        self.__assertBuilderFalls(("test_each_call_answers_and_leaves_the_builder_as_the_contract_says", "test_a_revoked_builder_refuses_every_read_and_every_write"), mock.patch.object(BuilderStorage, "GetItems", answers))

    def test_the_builder_benches_fall_when_a_copy_shares_the_list(self) -> None:
        """A ToImmutable that gives the list instead of copying it, as Build does."""

        def shares(self: Any, getProjection: Any) -> Any: return _BuiltTuple(self.GetItems())

        self.__assertBuilderFalls(("test_a_copy_leaves_the_builder_as_it_is",), mock.patch.object(getattr(AbstractionCollection, "_BuilderListSource"), "GetImmutable", shares))

if __name__ == "__main__": unittest.main()