"""
Conformance of the circular list to a model of what it means.

A circular list reads its container from a start and wraps around: over (2, 0, 1) with start 1
it reads (0, 1, 2). Every structural change therefore has two parts, the change to the container
and the change to the start, and the second is the one that went wrong. D-71 left the start where
it was after an insertion before the physical head, D-72 left it past the count after a first
insertion into an empty source, and D-73 left it in place after a removal before the head. Each
was invisible to any bench that read one carrier at one start, because the content comes out
right whenever the position lands after the head.

So the benches here compare every insertion and every removal, at every logical index and every
start, against a Python list holding the logical content. The reference is computed, never
written by hand. The reversal is in the same grid since D-85: it reversed the container and left
the start where it was, which reads the list reversed only when twice the start is a multiple of
the count.

The start is a physical position in the source (3.6 §5). A source changed by another path can
leave it past the count; the list then reads, and must write, from that position reduced modulo
the count, and a read never stores the reduced value back: what the list reads would otherwise
depend on whether it had been read while its source was shorter. D-76 was the writes disagreeing
with the reads there. So the second grid changes the source directly before every change of the
list, and the model is what the list reads at that point. An insertion or a removal through the
list, unlike a read, writes a start inside the container: a source then growing past its end
leaves the start where it was, which both grids assert.

A third grid goes through the Python protocol instead of the framework's methods: item and slice
assignment and deletion, against a Python list. The Python path is a path of its own, with its own
contract (3.7 §1), and D-78 lived there unseen by the two grids above: the list converted the
logical index twice.

A fourth grid runs the slice assignments over containers that refuse: an ordered set's list view,
which refuses a value it already holds, and a full sized list, which refuses to grow. The third
grid's container refuses nothing, so it could not see what a view does with a refusal: D-84, the
list asked its container about its own positions, untranslated, and the container judged other
items than those leaving.

A fifth grid slices every circular type, and its views, by the keys of the third, against a Python
list. Nothing read a slice before it: the key's bounds were translated into the container, where a
selection that goes past the end is two spans that no slice expresses, so that the items were wrong
without an error (Collections 5.1).

The revocation benches cover D-75: a circular type's immutable view is revoked by whatever changes
what the list reads, and by nothing else.

The last benches cover D-116: the circular tuples said they were immutable while SetStart rotated
them. The circular types now come in two families, the rotatable types alone exposing SetStart, and
each declares what can change it (Circular 1 §3).
"""

import contextlib
import gc
import unittest
import weakref

from collections.abc import Callable, Iterator, MutableSequence
from typing import Any
from unittest import mock

from WinCopies.Collections.Abstraction.Collection import Array, SizedList, CreateTuple, CreateEquatableTuple, CreateHashableTuple, CreateArray, CreateList, CreateSortedList, TryCreateSizedList
from WinCopies.Collections.Abstraction.Mapping.Extensions import CreateOrderedSet
from WinCopies.Collections.Abstraction.Selection import Converters
from WinCopies.Collections.Abstraction.Selection.Collection import Tuple as SelectionTuple, Array as SelectionArray, List as SelectionList
from WinCopies.Collections.Circular import (CircularAbstract, CircularTuple, CircularEquatableTuple, CircularHashableTuple, CircularArray, CircularList,
                                            RotatableAbstract, RotatableTuple, RotatableEquatableTuple, RotatableArray, RotatableList)
from WinCopies.Collections.Core import Mutability, IArray
from WinCopies.Collections.Iteration import Select
from WinCopies.Collections.ObjectModel.Collection import ObservableCollection
from WinCopies.Collections.Generation import IRemovable
from WinCopies.Collections.Range import RemoveItems, SetItems
from WinCopies.Collections.Registry.Core import CollectionRegistry
from WinCopies.Collections.Util import CreateList as _CreateList, ThrowCapacityError
from WinCopies.Typing import NotSupportedError
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Delegate import Method, Function, Converter, Selector, IndexedValueFunction, IndexedValueComparison, Operator
from WinCopies.Typing.Discard import InvalidatedError

type _Act = Selector[Any]
type _Model = Converter[MutableSequence[int], Any]
type _Foreign = Selector[Any]

_SIZES: range = range(0, 5)
"""Sources of zero to four items: the empty one, one where every position is the head, and enough
others that a position falls before, at and after the head for some start."""

def _logical(start: int, items: ReadOnlyArray[int]) -> MutableSequence[int]:
    count: int = len(items)

    return _CreateList(Select(range(count), lambda offset: items[(start + offset) % count]))

def _at(act: Operator[Any], model: IndexedValueFunction[MutableSequence[int], Any], argument: int) -> tuple[_Act, _Model]:
    """One change and its model, closed over one argument: an index, a value or a count."""

    return (lambda circular: act(circular, argument), lambda items: model(argument, items))

def _bind(act: Operator[Any], argument: Any) -> _Foreign:
    """One change closed over one argument: a position, a position and a count, or a slice."""

    return lambda source: act(source, argument)

def _chain(*steps: Converter[Any, Any]) -> Method[Any]:
    """Several changes applied in order to one carrier, the circular list or the model."""

    def run(target: Any) -> None:
        for step in steps: step(target)

    return run

def _emptiedThenAdded(count: int) -> tuple[_Act, _Model]:
    """Every item removed, then one added: the start must come back inside a count of one."""

    return (_chain(lambda c: c.RemoveRange(0, count), lambda c: c.Add(9)), _chain(lambda l: l.clear(), lambda l: l.append(9)))

def _changes(view: MutableSequence[int]) -> Iterator[tuple[str, _Act, _Model]]:
    """Every structural change the circular list exposes, with the same change on the model, for a
    list that reads `view`: insertions at every logical index including the append position, and
    removals at every logical index, by position and by value; and the reversal."""

    for index in range(len(view) + 1):
        yield (f"Insert({index}, 9)", *_at(lambda c, i: c.Insert(i, 9), lambda i, l: l.insert(i, 9), index))
        yield (f"TryInsert({index}, 9)", *_at(lambda c, i: c.TryInsert(i, 9), lambda i, l: l.insert(i, 9), index))
        yield (f"InsertRange({index}, [8, 9])", *_at(lambda c, i: c.InsertRange(i, [8, 9]), lambda i, l: l.__setitem__(slice(i, i), [8, 9]), index))
        yield (f"TryInsertRange({index}, [8, 9])", *_at(lambda c, i: c.TryInsertRange(i, [8, 9]), lambda i, l: l.__setitem__(slice(i, i), [8, 9]), index))

    yield ("Add(9)", lambda c: c.Add(9), lambda l: l.append(9))
    yield ("TryAdd(9)", lambda c: c.TryAdd(9), lambda l: l.append(9))
    yield ("AddRange([8, 9])", lambda c: c.AddRange([8, 9]), lambda l: l.extend([8, 9]))

    for index in range(len(view)):
        yield (f"RemoveAt({index})", *_at(lambda c, i: c.RemoveAt(i), lambda i, l: l.pop(i), index))
        yield (f"TryRemoveAt({index})", *_at(lambda c, i: c.TryRemoveAt(i), lambda i, l: l.pop(i), index))
        yield (f"RemoveRange({index}, 1)", *_at(lambda c, i: c.RemoveRange(i, 1), lambda i, l: l.pop(i), index))
        yield (f"Remove(value at {index})", *_at(lambda c, v: c.Remove(v), lambda v, l: l.remove(v), view[index]))

    yield ("reverse()", lambda c: c.AsMutableSequence().reverse(), lambda l: l.reverse())

def _cases() -> Iterator[tuple[str, ReadOnlyArray[int], int, _Act, _Model]]:
    """Every change of `_changes`, at every start of every size, and three sequences that start from
    or return to an empty source, which is where the start has nowhere valid to point."""

    for size in _SIZES:
        items: ReadOnlyArray[int] = tuple(range(size))

        for start in range(max(size, 1)):
            for label, act, model in _changes(_logical(start, items)): yield (label, items, start, act, model)

            yield ("Add(9), then Insert(0, 7)", items, start,
                   _chain(lambda c: c.Add(9), lambda c: c.Insert(0, 7)), _chain(lambda l: l.append(9), lambda l: l.insert(0, 7)))
            yield ("Add(8), Add(9), then RemoveAt(0)", items, start,
                   _chain(lambda c: c.Add(8), lambda c: c.Add(9), lambda c: c.RemoveAt(0)), _chain(lambda l: l.extend([8, 9]), lambda l: l.pop(0)))

            if size > 0: yield ("RemoveRange(0, all), then Add(9)", items, start, *_emptiedThenAdded(size))

def _foreignChanges(size: int) -> Iterator[tuple[str, _Foreign]]:
    """Changes of a source of `size` items by another path than the circular list: removals that
    shrink it, down to empty, which is what leaves the start past the count; and insertions at every
    position and an append, which move what the list reads without leaving it out of bounds."""

    for position in range(size):
        yield (f"src.RemoveAt({position})", _bind(lambda s, p: s.RemoveAt(p), position))

        for count in range(2, size - position + 1): yield (f"src.RemoveRange({position}, {count})", _bind(lambda s, r: s.RemoveRange(*r), (position, count)))

    for position in range(size + 1): yield (f"src.Insert({position}, 7)", _bind(lambda s, p: s.Insert(p, 7), position))

    yield ("src.Add(7)", lambda s: s.Add(7))

def _overChangedSource(size: int, start: int, foreign: _Foreign) -> Any:
    source: Any = CreateList(list(range(size)))
    circular: Any = CircularList[int](source, start)

    foreign(source)

    return circular

def _foreignCases() -> Iterator[tuple[str, int, int, _Foreign, _Act, _Model]]:
    """Every change of the source by another path, then every change of `_changes` on the list."""

    for size in _SIZES:
        for start in range(max(size, 1)):
            for foreignLabel, foreign in _foreignChanges(size):
                for label, act, model in _changes(list(_overChangedSource(size, start, foreign).AsIterable())):
                    yield (f"{foreignLabel}, then {label}", size, start, foreign, act, model)

def _compare(circular: Any, act: _Act, expected: MutableSequence[int]) -> str|None:
    """Applies a change to the list and compares what it then reads with the model. The start it
    reports must then survive its source growing past the end: a change of the list writes back a
    start inside the container, which an append does not move."""

    try: act(circular)
    except Exception as exception: return f"raised {exception!r}; the model reads {expected}"

    content: list[int] = list(circular.AsIterable())

    if content != expected: return f"reads {content}; the model reads {expected}"

    start: int = circular.GetStart()

    circular._GetContainer().Add(7)

    return None if circular.GetStart() == start else f"start {start} moved to {circular.GetStart()} when its source grew"

def _diverge(items: ReadOnlyArray[int], start: int, act: _Act, model: _Model) -> str|None:
    expected: MutableSequence[int] = _logical(start, items)

    model(expected)

    return _compare(CircularList[int](CreateList(list(items)), start), act, expected)

def _divergeAfter(size: int, start: int, foreign: _Foreign, act: _Act, model: _Model) -> str|None:
    circular: Any = _overChangedSource(size, start, foreign)
    expected: list[int] = list(circular.AsIterable())

    model(expected)

    return _compare(circular, act, expected)

class TestTheCircularListMatchesItsModel(unittest.TestCase):
    """Every structural change, at every start and every logical index, against the model."""

    def test_every_change_matches_the_model(self) -> None:
        for label, items, start, act, model in _cases():
            with self.subTest(size = len(items), start = start, change = label):
                divergence: str|None = _diverge(items, start, act, model)

                self.assertIsNone(divergence, f"{len(items)} items, start {start}, {label}: {divergence}")

class TestTheCircularListWritesWhereItReads(unittest.TestCase):
    """D-76, closed: after its source was changed by another path, the list wrote from the start
    it had stored, past the count, while it read from that start reduced modulo the count. Add
    raised IndexError, TryAdd answered False, and a range inserted into a source emptied that way
    read reversed."""

    def test_every_change_after_a_change_of_the_source_matches_the_model(self) -> None:
        for label, size, start, foreign, act, model in _foreignCases():
            with self.subTest(size = size, start = start, change = label):
                divergence: str|None = _divergeAfter(size, start, foreign, act, model)

                self.assertIsNone(divergence, f"{size} items, start {start}, {label}: {divergence}")

def _overEmptySizedList() -> Any:
    items: Any = TryCreateSizedList(0, list[int]())

    assert items is not None

    return CircularList[int](items, 0)

def _overEmptyOrderedSet() -> Any:
    return CircularList[int](CreateOrderedSet(list[int]()).AsList(), 0)

_EMPTY_REFUSALS: ReadOnlyArray[tuple[str, Function[Any], _Act, bool|None]] = (
    ("capacity 0, TryAdd(9)",                  _overEmptySizedList,  lambda c: c.TryAdd(9),                 False),
    ("capacity 0, TryInsertRange(0, [9])",     _overEmptySizedList,  lambda c: c.TryInsertRange(0, [9]),     None),
    ("ordered set, TryAddRange([7, 7])",       _overEmptyOrderedSet, lambda c: c.TryAddRange([7, 7]),        None),
    ("ordered set, TryInsertRange(0, [7, 7])", _overEmptyOrderedSet, lambda c: c.TryInsertRange(0, [7, 7]),  None))
"""Insertions into an empty circular list over a container that refuses them. Contract.py covers
refusals on a non-empty circular list; the empty source takes a branch of its own."""

class TestAnEmptySourceAnswersAsItsContainer(unittest.TestCase):
    """D-74 on the empty branch, closed: the helper discarded the container's answer there and
    returned True, so a refused insertion into an empty circular list reported itself done."""

    def test_a_refused_insertion_answers_as_a_refusal(self) -> None:

        for label, factory, act, expected in _EMPTY_REFUSALS:
            with self.subTest(change = label):
                circular: Any = factory()

                self.assertIs(act(circular), expected, label)
                self.assertEqual(circular.GetCount(), 0, f"{label} wrote while refusing")

def _run(*tests: unittest.TestCase|unittest.TestSuite, failfast: bool = False) -> unittest.TestResult:
    """Runs benches into a result of their own. A run that only has to show a bench falls stops at
    its first failure."""

    result: unittest.TestResult = unittest.TestResult()

    result.failfast = failfast

    unittest.TestSuite(tests).run(result)

    return result

def _fell(result: unittest.TestResult) -> int:
    return len(result.failures) + len(result.errors)

class TestTheModelBenchCanFail(unittest.TestCase):
    """The model bench is run against a circular list that never moves its start, which rebuilds
    D-71, D-72 and D-73 at once: green on the intact tree, red on the rebuilt one."""

    def test_it_falls_when_the_start_never_moves(self) -> None:
        """The list writes its start back through _SetStart. Since D-116, SetStart only exposes it, and
        on the rotatable list alone."""

        def frozen(self: Any, start: int = 0) -> None: pass

        bench: unittest.TestCase = TestTheCircularListMatchesItsModel("test_every_change_matches_the_model")

        self.assertEqual(_fell(_run(bench)), 0, "the model bench is expected to pass on the intact tree")

        target: Any = CircularList

        with mock.patch.object(target, "_SetStart", frozen): broken: unittest.TestResult = _run(bench, failfast = True)

        self.assertGreater(_fell(broken), 0, "the model bench did not fall with the start frozen")

    def test_it_falls_when_the_reversal_leaves_the_start(self) -> None:
        """The reversal as it stood until D-85: the container reversed, the start left in place."""

        def reversedInPlace(self: Any) -> None: self._GetContainer().AsMutableSequence().reverse()

        bench: unittest.TestCase = TestTheCircularListMatchesItsModel("test_every_change_matches_the_model")

        self.assertEqual(_fell(_run(bench)), 0, "the model bench is expected to pass on the intact tree")

        target: Any = CircularList

        with mock.patch.object(target, "_Reverse", reversedInPlace): broken: unittest.TestResult = _run(bench, failfast = True)

        self.assertGreater(_fell(broken), 0, "the model bench did not fall with the reversal leaving the start")

class TestTheSecondGridCanFail(unittest.TestCase):
    """The second grid is run against a circular list that reports its start as stored, without the
    reduction modulo the count, which rebuilds D-76: green on the intact tree, red on the rebuilt
    one."""

    def test_it_falls_when_the_start_is_used_unreduced(self) -> None:
        def unreduced(self: Any) -> Any: return self._CircularAbstract__start

        bench: unittest.TestCase = TestTheCircularListWritesWhereItReads("test_every_change_after_a_change_of_the_source_matches_the_model")

        self.assertEqual(_fell(_run(bench)), 0, "the second grid is expected to pass on the intact tree")

        target: Any = CircularAbstract

        with mock.patch.object(target, "GetStart", unreduced): broken: unittest.TestResult = _run(bench, failfast = True)

        self.assertGreater(_fell(broken), 0, "the second grid did not fall with the start unreduced")

_KEYS: ReadOnlyArray[slice] = tuple(slice(first, last, step) for first in (None, 0, 1, -1, -3) for last in (None, 1, 3, -1) for step in (None, 1, 2, -1))
"""Slices with every kind of bound and step, negative ones included: a slice already counted from
the end on the Python path."""

def _pythonChanges(size: int) -> Iterator[tuple[str, _Act]]:
    """Item and slice assignment and deletion by the Python protocol, each applied alike to the
    mutable sequence of the list and to a Python list: at every index, and over every slice of
    `_KEYS` with a shorter value and with a value of the slice's own length."""

    for index in range(size):
        yield (f"l[{index}] = 7", _bind(lambda l, i: l.__setitem__(i, 7), index))
        yield (f"del l[{index}]", _bind(lambda l, i: l.__delitem__(i), index))

    for key in _KEYS:
        yield (f"del l[{key}]", _bind(lambda l, k: l.__delitem__(k), key))
        yield (f"l[{key}] = [7, 8]", _bind(lambda l, k: l.__setitem__(k, [7, 8]), key))
        yield (f"l[{key}] = as many items", _bind(lambda l, k: l.__setitem__(k, list(range(70, 70 + len(range(*k.indices(len(l))))))), key))

def _divergePython(size: int, start: int, act: _Act) -> str|None:
    circular: Any = CircularList[int](CreateList(list(range(size))), start)
    expected: list[int]|str = list(circular.AsIterable())

    try: act(expected)
    except Exception as exception: expected = type(exception).__name__

    try: act(circular.AsMutableSequence())
    except Exception as exception: return None if type(exception).__name__ == expected else f"raised {exception!r}; Python gives {expected}"

    content: list[int] = list(circular.AsIterable())

    return None if content == expected else f"reads {content}; Python gives {expected}"

class TestThePythonPathWritesWhereItReads(unittest.TestCase):
    """D-78, closed: item and slice assignment and deletion converted the logical index to a position
    in the container, then handed it to SetItems and RemoveItems, which convert it again through the
    list's own methods. Whenever the start was not 0 they wrote and removed at the wrong place: over
    a list reading [2, 3, 0, 1], c[0] = 7 read [2, 3, 7, 1] and del c[0:2] removed nothing."""

    def test_every_assignment_and_deletion_matches_python(self) -> None:
        for size in _SIZES[1:]:
            for start in range(size):
                for label, act in _pythonChanges(size):
                    with self.subTest(size = size, start = start, change = label):
                        divergence: str|None = _divergePython(size, start, act)

                        self.assertIsNone(divergence, f"{size} items, start {start}, {label}: {divergence}")

class TestThePythonPathGridCanFail(unittest.TestCase):
    """The third grid is run against a circular list that converts the index of an item twice again,
    which rebuilds D-78: green on the intact tree, red on the rebuilt one."""

    def test_it_falls_when_the_index_is_converted_twice(self) -> None:
        def convert(items: Any, index: Any) -> Any: return items.GetCircularIndex(index) if isinstance(index, int) else index

        def assignTwice(self: Any, index: Any, value: Any) -> None: SetItems(self, convert(self, index), value)
        def deleteTwice(self: Any, index: Any) -> None: RemoveItems(self, convert(self, index))

        bench: unittest.TestCase = TestThePythonPathWritesWhereItReads("test_every_assignment_and_deletion_matches_python")

        self.assertEqual(_fell(_run(bench)), 0, "the third grid is expected to pass on the intact tree")

        target: Any = CircularList

        with mock.patch.object(target, "__setitem__", assignTwice), mock.patch.object(target, "__delitem__", deleteTwice):
            broken: unittest.TestResult = _run(bench, failfast = True)

        self.assertGreater(_fell(broken), 0, "the third grid did not fall with the index converted twice")

type _Rule = IndexedValueComparison[list[int]]
type _Carrier = tuple[IndexedValueFunction[int, Any], Selector[int], bool, _Rule]

def _distinctKeys(size: int) -> Iterator[slice]:
    """The slices of `_KEYS` that resolve differently over `size` items. Two keys that resolve
    alike are one and the same assignment; how a key resolves is the third grid's to check."""

    seen: set[tuple[int, int, int]] = set()

    for key in _KEYS:
        if (resolved := key.indices(size)) not in seen:
            seen.add(resolved)

            yield key

def _breaksUnicity(size: int, content: list[int]) -> bool: return len(set(content)) < len(content)
def _overflows(size: int, content: list[int]) -> bool: return len(content) > size

_REFUSALS: dict[_Rule, str] = {_breaksUnicity: "DuplicateKeyError", _overflows: "InvalidOperationError"}
"""The error a refusal of each rule raises: the one the container's other routes raise for the same
cause, which the slice route says too since D-47's point 4."""

def _same(value: int) -> int: return value

def _overSet(size: int) -> Any: return CreateOrderedSet(list(range(size))).AsList()
def _overFull(size: int) -> Any:
    items: Any = TryCreateSizedList(size, list(range(size)))

    assert items is not None

    return items

_REFUSING: dict[str, _Carrier] = {
    "CircularList over OrderedSet.AsList()": (lambda n, s: CircularList[int](_overSet(n), s), _same, True, _breaksUnicity),
    "OrderedSet.AsList().AsReversed()": (lambda n, s: _overSet(n).AsReversed(), _same, False, _breaksUnicity),
    "CircularList over OrderedSet.AsList().AsReversed()": (lambda n, s: CircularList[int](_overSet(n).AsReversed(), s), _same, True, _breaksUnicity),
    "CircularList over OrderedSet.AsList(), AsReversed()": (lambda n, s: CircularList[int](_overSet(n), s).AsReversed(), _same, True, _breaksUnicity),
    "ObservableCollection over CircularList over OrderedSet.AsList()": (lambda n, s: ObservableCollection[int](CircularList[int](_overSet(n), s)), _same, True, _breaksUnicity),
    "Selection.List, x + 10, over CircularList over OrderedSet.AsList()": (lambda n, s: SelectionList[int, int](CircularList[int](_overSet(n), s), Converters[int, int](lambda x: x + 10, lambda x: x - 10)), lambda v: v + 10, True, _breaksUnicity),
    "CircularList over a full SizedList": (lambda n, s: CircularList[int](_overFull(n), s), _same, True, _overflows)}
"""Each carrier with how its values read, whether it has a start, and the rule its container holds.
One carrier for every implementation of CanSetRange that does more than answer: the circular list
translates, the reversed view mirrors, the converting list converts the items, the observable
collection passes through, and the sized list reads how many positions leave -- which, under a
circular list, it reads from a translation. Each of them took thousands of calls in the suite
without ever answering False, so none of them had been seen refusing."""

_UNIQUE_VALUES: ReadOnlyArray[list[int]] = ([0], [7], [7, 0], [7, 7], [0, 7, 8])
"""Values for a span of a list holding some of 0 to 3, once each: one held unless the span frees
it, one never held, the two together, one given twice, and one longer than most spans."""

def _divergeRefusing(carrier: Any, convert: Selector[int], refuses: _Rule, size: int, key: slice, value: list[int]) -> str|None:
    value = [convert(item) for item in value]
    before: list[int] = list(carrier.AsIterable())
    model: list[int] = list(before)
    expected: list[int]|str

    # The rule a Python list does not hold: an assignment that breaks it is refused with the error
    # of its cause, as the container's other routes refuse it, and a refusal writes nothing.
    try:
        model[key] = value
        expected = _REFUSALS[refuses] if refuses(size, model) else model
    except Exception as exception: expected = type(exception).__name__

    try: carrier.AsMutableSequence()[key] = value
    except Exception as exception:
        content: list[int] = list(carrier.AsIterable())

        if type(exception).__name__ != expected: return f"raised {exception!r}; the model gives {expected}"

        return None if content == before else f"raised {exception!r} and left {content}; a refusal leaves {before}"

    content = list(carrier.AsIterable())

    return None if content == expected else f"reads {content}; the model gives {expected}"

class TestThePythonPathRefusesWhatItsContainerRefuses(unittest.TestCase):
    """D-84, closed: CanSetRange handed the container the span as the list numbers it, so whenever
    the start was not 0 the container judged the items at other positions than those leaving. Over
    an ordered set view read as (0, 1, 2, 3) with start 1, c[0:1] = [3] was let through, removed
    the 0, then had its insertion refused: (1, 2, 3) and a bare KeyError. c[0:1] = [0], which puts
    back the value it frees, was refused.

    Every slice assignment of `_KEYS` that resolves to a span of its own, with every value of
    `_UNIQUE_VALUES`, on one to four items and at every start, against a Python list that holds
    the carrier's rule."""

    def __assertCarrier(self, label: str) -> None:
        factory, convert, rotates, refuses = _REFUSING[label]

        for size in _SIZES[1:]:
            for start in range(size) if rotates else range(1):
                for key in _distinctKeys(size):
                    for value in _UNIQUE_VALUES:
                        with self.subTest(size = size, start = start, key = key, value = value):
                            divergence: str|None = _divergeRefusing(factory(size, start), convert, refuses, size, key, value)

                            self.assertIsNone(divergence, f"{label}, {size} items, start {start}, l[{key}] = {value}: {divergence}")

    def test_a_circular_list_over_an_ordered_set(self) -> None: self.__assertCarrier("CircularList over OrderedSet.AsList()")
    def test_a_reversed_ordered_set(self) -> None: self.__assertCarrier("OrderedSet.AsList().AsReversed()")
    def test_a_circular_list_over_a_reversed_ordered_set(self) -> None: self.__assertCarrier("CircularList over OrderedSet.AsList().AsReversed()")
    def test_a_reversed_circular_list(self) -> None: self.__assertCarrier("CircularList over OrderedSet.AsList(), AsReversed()")
    def test_an_observable_circular_list(self) -> None: self.__assertCarrier("ObservableCollection over CircularList over OrderedSet.AsList()")
    def test_a_converting_circular_list(self) -> None: self.__assertCarrier("Selection.List, x + 10, over CircularList over OrderedSet.AsList()")
    def test_a_circular_list_over_a_full_sized_list(self) -> None: self.__assertCarrier("CircularList over a full SizedList")

class TestTheFourthGridCanFail(unittest.TestCase):
    """Each implementation of CanSetRange the fourth grid stands for is rebuilt into the defect it
    could have, and the grid of its carrier is run against it: green on the intact tree, red on the
    rebuilt one."""

    def __assertFalls(self, test: str, target: Any, rebuilt: Any, defect: str) -> None:
        bench: unittest.TestCase = TestThePythonPathRefusesWhatItsContainerRefuses(test)

        self.assertEqual(_fell(_run(bench)), 0, f"{test} is expected to pass on the intact tree")

        with mock.patch.object(target, "CanSetRange", rebuilt): broken: unittest.TestResult = _run(bench, failfast = True)

        self.assertGreater(_fell(broken), 0, f"{test} did not fall with {defect}")

    def test_it_falls_when_the_circular_list_does_not_translate(self) -> None:
        """D-84 itself."""

        def untranslated(self: Any, indices: Any, items: Any, throwOnError: bool = False) -> Any: return self._GetContainer().CanSetRange(indices, items, throwOnError)

        self.__assertFalls("test_a_circular_list_over_an_ordered_set", CircularList, untranslated, "the span untranslated")

    def test_it_falls_when_the_reversed_view_does_not_mirror(self) -> None:
        def unmirrored(self: Any, indices: Any, items: Any, throwOnError: bool = False) -> Any: return self._GetContainerAsList().CanSetRange(indices, items, throwOnError)

        self.__assertFalls("test_a_reversed_ordered_set", type(_overSet(1).AsReversed()), unmirrored, "the span unmirrored")

    def test_it_falls_when_the_converting_list_does_not_convert(self) -> None:
        def unconverted(self: Any, indices: Any, items: Any, throwOnError: bool = False) -> Any: return self._GetContainer().CanSetRange(indices, items, throwOnError)

        self.__assertFalls("test_a_converting_circular_list", SelectionList, unconverted, "the items unconverted")

    def test_it_falls_when_the_observable_collection_does_not_ask(self) -> None:
        def silent(self: Any, indices: Any, items: Any, throwOnError: bool = False) -> Any: return True

        self.__assertFalls("test_an_observable_circular_list", ObservableCollection, silent, "the question unasked")

    def test_it_falls_when_the_sized_list_does_not_count_what_leaves(self) -> None:
        def blind(self: Any, indices: Any, items: Any, throwOnError: bool = False) -> Any:
            if self.ValidateLength(items.GetCount()): return True

            if throwOnError: ThrowCapacityError()

            return False

        self.__assertFalls("test_a_circular_list_over_a_full_sized_list", SizedList, blind, "the leaving positions uncounted")

    def test_it_falls_when_the_sized_list_refuses_without_its_cause(self) -> None:
        """D-47's point 4: a refusal answered rather than raised, which the slice route's guard can only
        refuse with the error of no cause."""

        def mute(self: Any, indices: Any, items: Any, throwOnError: bool = False) -> Any: return self.ValidateLength(items.GetCount() - indices.GetCount())

        self.__assertFalls("test_a_circular_list_over_a_full_sized_list", SizedList, mute, "the refusal answered")

_SLICED: ReadOnlyArray[tuple[str, IndexedValueFunction[ReadOnlyArray[int], Any]]] = (
    ("CircularTuple",                lambda start, items: CircularTuple[int](CreateTuple(items), start)),
    ("RotatableTuple",               lambda start, items: RotatableTuple[int](CreateTuple(items), start)),
    ("CircularEquatableTuple",       lambda start, items: CircularEquatableTuple[int](CreateEquatableTuple(items), start)),
    ("RotatableEquatableTuple",      lambda start, items: RotatableEquatableTuple[int](CircularEquatableTuple[int](CreateEquatableTuple(items), 0), start)),
    ("CircularHashableTuple",        lambda start, items: CircularHashableTuple[int](CreateHashableTuple(items), start)),
    ("CircularArray",                lambda start, items: CircularArray[int](CreateArray(items), start)),
    ("RotatableArray",               lambda start, items: RotatableArray[int](CreateArray(items), start)),
    ("CircularList",                 lambda start, items: CircularList[int](CreateList(items), start)),
    ("RotatableList",                lambda start, items: RotatableList[int](CreateList(items), start)),
    ("CircularTuple over a sorted list", lambda start, items: CircularTuple[int](CreateSortedList(items), start)),
    ("CircularList over CircularList", lambda start, items: CircularList[int](CircularList[int](CreateList(items), start), 1)),
    ("CircularList over a reversed list", lambda start, items: CircularList[int](CreateList(items).AsReversed(), start)))
"""Every circular type, and three containers that read a start, or an order, of their own."""

_SLICED_FORMS: ReadOnlyArray[tuple[str, Selector[Any]]] = (("", lambda c: c), (".AsReversed()", lambda c: c.AsReversed()))
"""The collection and its reversed form, which mirrors the key. The other views hand the key over, which Registry.py
holds for every collection."""

def _divergeSlices(items: Any) -> ReadOnlyArray[str]:
    """The slices of a collection, by every key of `_KEYS`, that are not those of the Python list of what
    it reads."""

    def read(key: slice) -> list[int]|str:
        try: return list(items.ToSlice(key).AsIterable())
        except Exception as exception: return repr(exception)

    content: list[int] = list(items.AsIterable())

    return tuple(f"{key} gives {taken}; Python gives {content[key]}" for key, taken in ((key, read(key)) for key in _KEYS) if taken != content[key])

def _refusing() -> Converters[int, int]:
    """Converters that read an item ten times as great, and refuse to write one that is no multiple of ten."""

    def convertBack(item: int) -> int:
        if item % 10 != 0: raise ValueError(item)

        return item // 10

    return Converters[int, int](lambda item: item * 10, convertBack)

class TestACircularSliceReadsLikePython(unittest.TestCase):
    """What a circular collection gives for a slice is what Python gives for the same slice of the items
    that the collection reads, since a circular collection is a tuple, an array or a list as any other,
    whatever the order of its container.

    The container selects the items, from the start of the collection, so that the slice is of the kind
    that the container gives (Collections 5.1)."""

    def test_every_slice_agrees_with_python(self) -> None:
        for name, create in _SLICED:
            for size in _SIZES:
                for start in range(max(size, 1)):
                    for form, project in _SLICED_FORMS:
                        with self.subTest(carrier = f"{name}{form}", size = size, start = start):
                            circular: Any = create(start, tuple(range(size)))
                            wrong: ReadOnlyArray[str] = _divergeSlices(project(circular))

                            self.assertEqual(len(wrong), 0, f"{len(wrong)} of {len(_KEYS)} slices disagree with Python; first {wrong[:1]}")

    def test_the_slice_of_a_selection_keeps_its_converters(self) -> None:
        """A selection refuses what its converters refuse, and so does its slice, which would otherwise
        take a value that the selection cannot hold. It holds for a slice that goes past the end of the
        container as for another one: where the container ends is no concern of the consumer."""

        for name, circular in (("list", CircularList[int](SelectionList[int, int](CreateList([0, 1, 2, 3]), _refusing()), 2)),
                               ("array", CircularArray[int](SelectionArray[int, int](CreateArray([0, 1, 2, 3]), _refusing()), 2))):
            for key in (slice(0, 2), slice(1, 3), slice(None), slice(None, None, -1)):
                with self.subTest(carrier = name, key = key):
                    taken: Any = circular.ToSlice(key)

                    self.assertRaises(ValueError, lambda: taken.SetAt(0, 5))

                    taken.SetAt(0, 50)

                    self.assertEqual(taken.GetAt(0), 50)

    def test_the_slice_of_a_selection_converts_nothing(self) -> None:
        """A selection converts an item when it is read, and a slice reads none, so that taking one does
        not run the converter of the consumer."""

        converted: list[int] = []

        def convert(item: int) -> int:
            converted.append(item)

            return item

        circular: CircularTuple[int] = CircularTuple[int](SelectionTuple[int, int](CreateTuple((0, 1, 2, 3)), convert), 2)

        converted.clear()

        taken: Any = circular.ToSlice(slice(1, 3))

        self.assertEqual(converted, [])
        self.assertEqual((list(taken.AsIterable()), converted), ([3, 0], [3, 0]))

    def test_an_array_whose_count_can_change_is_refused_if_it_is_no_list(self) -> None:
        """The slice of a circular array has a fixed size. A list gives its fixed-size view, and an array
        that says that its count can change gives none: handed over as it is, it would be taken for an
        array of a fixed size."""

        circular: CircularArray[int] = CircularArray[int](CreateArray([0, 1, 2]), 1)

        self.assertEqual(circular.ToSlice(slice(0, 2)).GetMutability(), Mutability.FixedSize)

        with mock.patch.object(Array, "GetMutability", return_value = Mutability.Mutable): self.assertRaises(NotSupportedError, lambda: circular.ToSlice(slice(0, 2)))

class TestTheFifthGridCanFail(unittest.TestCase):
    """The benches of the slices are run against circular collections that take them as they did before
    (Collections 5.1): green on the intact tree, red on the rebuilt one, by an assertion."""

    def __assertFalls(self, name: str, *patches: Any) -> None:
        bench: unittest.TestCase = TestACircularSliceReadsLikePython(name)

        self.assertEqual(_fell(_run(bench)), 0, f"{name} is expected to pass on the intact tree")

        with contextlib.ExitStack() as stack:
            for patch in patches: stack.enter_context(patch)

            broken: unittest.TestResult = _run(bench, failfast = True)

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertGreater(len(broken.failures), 0, f"{name} did not fall on the rebuilt defect")

    def test_the_grid_falls_when_the_bounds_of_the_key_are_translated(self) -> None:
        """As until 9b920e52: the two bounds were translated into the container, which took one slice."""

        def translated(self: Any, key: slice, start: int = 0) -> Any:
            def getIndex(index: int) -> int: return index if index == count else self.GetCircularIndex(index)

            count: int = self.GetCount()
            first, last, step = key.indices(count)

            return self._GetContainer().ToSlice(slice(getIndex(first), getIndex(last), step))

        self.__assertFalls("test_every_slice_agrees_with_python", mock.patch.object(CircularTuple, "ToSlice", translated))

    def test_the_grid_falls_when_an_inner_start_is_forgotten(self) -> None:
        """A circular collection that reads another one is handed a start, which adds to its own."""

        def forgetful(self: Any, key: slice, start: int = 0) -> Any: return self._GetContainer().ToSlice(key, self.GetStart())

        self.__assertFalls("test_every_slice_agrees_with_python", mock.patch.object(CircularList, "ToSlice", forgetful))

    def test_the_selection_benches_fall_when_the_items_are_read_one_by_one(self) -> None:
        """The form that was tried first: it reads the right items, but the slice of a selection is then a
        plain collection of converted items."""

        def readOneByOne(create: Converter[Any, Any]) -> Any:
            def toSlice(self: Any, key: slice, start: int = 0) -> Any: return create([self.GetAt(index) for index in range(*key.indices(self.GetCount()))])

            return toSlice

        self.__assertFalls("test_the_slice_of_a_selection_keeps_its_converters", mock.patch.object(CircularList, "ToSlice", readOneByOne(CreateList)), mock.patch.object(CircularArray, "ToSlice", readOneByOne(CreateArray)))
        self.__assertFalls("test_the_slice_of_a_selection_converts_nothing", mock.patch.object(CircularTuple, "ToSlice", readOneByOne(CreateTuple)))

_REVOKING: ReadOnlyArray[tuple[str, Operator[Any]]] = (
    ("c.Add(9)",                lambda c, s: c.Add(9)),
    ("c.RemoveAt(0)",           lambda c, s: c.RemoveAt(0)),
    ("c[0] = 7",                lambda c, s: c.__setitem__(0, 7)),
    ("src.Add(9)",              lambda c, s: s.Add(9)),
    ("src.RemoveAt(0)",         lambda c, s: s.RemoveAt(0)),
    ("src.SetAt(0, 7)",         lambda c, s: s.SetAt(0, 7)),
    ("src.AsReversed().Add(9)", lambda c, s: s.AsReversed().Add(9)))
"""Every path by which what a circular list reads can change: its own changes, and its source changed
directly or through another of its views. A rotatable list adds its start, _ROTATING."""

_ROTATING: ReadOnlyArray[tuple[str, Operator[Any]]] = (("c.SetStart(1)", lambda c, s: c.SetStart(1)),)

_REVOKING_AN_ARRAY: ReadOnlyArray[tuple[str, Operator[Any]]] = (
    ("c.SetAt(0, 7)",                lambda c, s: c.SetAt(0, 7)),
    ("c.Swap(0, 1)",                 lambda c, s: c.Swap(0, 1)),
    ("src.SetAt(0, 7)",              lambda c, s: s.SetAt(0, 7)),
    ("src.AsReversed().SetAt(0, 9)", lambda c, s: s.AsReversed().SetAt(0, 9)))
"""The paths of _REVOKING that a rotatable array over an array opens: its size and its source's are
fixed, so they change only by what they hold and where."""

def _overSources() -> ReadOnlyArray[tuple[str, Function[tuple[Any, Any]], ReadOnlyArray[tuple[str, Operator[Any]]]]]:
    """Both circular lists and the rotatable array over a source of their own, each with the changes
    it can undergo: since D-116, only the rotatable ones expose their start. The rotatable array is
    the only one built here, and could not be built at all between dc89efa3 and the fix that followed
    it, while no bench noticed (Immuabilité 6.1 §6.1)."""

    def over(items: Function[Any], create: Converter[Any, Any]) -> Function[tuple[Any, Any]]:
        def build() -> tuple[Any, Any]:
            source: Any = items()

            return (source, create(source))

        return build

    def aList() -> Any: return CreateList([0, 1, 2, 3])
    def anArray() -> Any: return CreateArray([0, 1, 2, 3])

    return (("CircularList",   over(aList,   lambda source: CircularList[int](source, 2)),   _REVOKING),
            ("RotatableList",  over(aList,   lambda source: RotatableList[int](source, 2)),  _ROTATING + _REVOKING),
            ("RotatableArray", over(anArray, lambda source: RotatableArray[int](source, 2)), _ROTATING + _REVOKING_AN_ARRAY))

def _revoked(view: Any) -> bool:
    try: list(view.AsIterable())
    except InvalidatedError: return True

    return False

class TestTheImmutableViewOfACircularTypeIsRevoked(unittest.TestCase):
    """D-75, closed: no change revoked the immutable view of a circular type, so a view said to be
    immutable changed its content. The list now subscribes its registries to its source's and
    invalidates them in SetStart, in every case: whoever relies on an invalidation relies on it
    whatever the change (3.6 §5)."""

    def test_every_change_revokes_it(self) -> None:
        for name, create, changes in _overSources():
            for label, change in changes:
                with self.subTest(list = name, change = label):
                    source, circular = create()
                    view: Any = circular.AsImmutable()

                    change(circular, source)

                    self.assertTrue(_revoked(view), f"{label} left the immutable view of the {name} live")

    def test_the_read_only_view_stays_live(self) -> None:
        for name, create, changes in _overSources():
            for label, change in changes:
                with self.subTest(list = name, change = label):
                    source, circular = create()
                    view: Any = circular.AsReadOnly()

                    change(circular, source)

                    self.assertEqual(list(view.AsIterable()), list(circular.AsIterable()), f"{label} on the {name}")

    def test_a_new_immutable_view_reads_the_change(self) -> None:
        for name, create, changes in _overSources():
            for label, change in changes:
                with self.subTest(list = name, change = label):
                    source, circular = create()

                    circular.AsImmutable()
                    change(circular, source)

                    self.assertEqual(list(circular.AsImmutable().AsIterable()), list(circular.AsIterable()), f"{label} on the {name}")

    def test_its_start_revokes_nothing_else(self) -> None:
        source: Any = CreateList([0, 1, 2, 3])
        sourceView: Any = source.AsImmutable()
        circular: Any = RotatableList[int](source, 1)
        sibling: Any = CircularList[int](source, 2)
        siblingView: Any = sibling.AsImmutable()

        circular.SetStart(3)

        self.assertFalse(_revoked(sourceView), "SetStart revoked the immutable view of the source")
        self.assertFalse(_revoked(siblingView), "SetStart revoked the immutable view of another circular list over the same source")

    def test_a_circular_list_over_it_follows_its_start(self) -> None:
        inner: Any = RotatableList[int](CreateList([0, 1, 2, 3]), 1)
        view: Any = CircularList[int](inner, 1).AsImmutable()

        inner.SetStart(3)

        self.assertTrue(_revoked(view))

    def test_a_circular_tuple_revokes_it_on_its_start(self) -> None:
        circular: Any = RotatableTuple[int](CreateList([0, 1, 2, 3]).AsImmutable(), 1)
        view: Any = circular.AsImmutable()

        circular.SetStart(2)

        self.assertTrue(_revoked(view))

class TestADroppedCircularListLeavesItsSource(unittest.TestCase):
    """The subscription goes through the collection registry of the source. A circular list is one
    view among many over a source that may outlive them all, so it must not stay in the source once
    dropped. It used to unsubscribe from a finalizer, which changed the list of the registry at any
    point (D-123). The registry now holds the monitors registered by RegisterMonitor weakly, without
    a callback, and drops those whose owner is gone (Registre 8)."""

    def test_its_registries_do_not_outlive_it(self) -> None:
        source: Any = CreateList([0, 1, 2, 3])
        circular: Any = CircularList[int](source, 1)
        registries: weakref.ReferenceType[Any] = weakref.ref(circular._GetCollectionRegistries())

        circular.AsImmutable()

        del circular

        # The list sits in a cycle with its registries, which the source holds weakly only, so the
        # collector frees them all. The second collection is that of the time of the finalizer.
        gc.collect()
        gc.collect()

        self.assertIsNone(registries(), "the source kept the registries of a dropped circular list")

def _circularTypes() -> ReadOnlyArray[tuple[str, Function[Any], Mutability, Mutability, Mutability|None]]:
    """Every circular type over each kind of source that it takes, with what Circular 1 §3 decided: the
    mutability that its class fixes, ReadOnly for a tuple, FixedSize for a rotatable tuple and an array,
    Mutable for a list; its source mutability, that of its container, which a rotatable type raises to
    FixedSize since its start can change; and, for a rotatable type alone, the mutability of its
    circular family, which its AsCircular view declares."""

    def orderedSetTuple() -> Any: return CreateOrderedSet((0, 1, 2, 3)).AsTuple()

    return (
        ("CircularTuple(Tuple)",                          lambda: CircularTuple[int](CreateTuple((0, 1, 2, 3)), 1),                                              Mutability.ReadOnly,  Mutability.ReadOnly,  None),
        ("CircularTuple(List)",                           lambda: CircularTuple[int](CreateList([0, 1, 2, 3]), 1),                                               Mutability.ReadOnly,  Mutability.Mutable,   None),
        ("RotatableTuple(Tuple)",                         lambda: RotatableTuple[int](CreateTuple((0, 1, 2, 3)), 1),                                             Mutability.FixedSize, Mutability.FixedSize, Mutability.ReadOnly),
        ("RotatableTuple(List)",                          lambda: RotatableTuple[int](CreateList([0, 1, 2, 3]), 1),                                              Mutability.FixedSize, Mutability.Mutable,   Mutability.ReadOnly),
        ("CircularEquatableTuple(EquatableTuple)",        lambda: CircularEquatableTuple[int](CreateEquatableTuple((0, 1, 2, 3)), 1),                            Mutability.ReadOnly,  Mutability.ReadOnly,  None),
        ("CircularEquatableTuple(OrderedSet.AsTuple())",  lambda: CircularEquatableTuple[int](orderedSetTuple(), 1),                                             Mutability.ReadOnly,  Mutability.Mutable,   None),
        ("CircularHashableTuple(HashableTuple)",          lambda: CircularHashableTuple[int](CreateHashableTuple((0, 1, 2, 3)), 1),                              Mutability.ReadOnly,  Mutability.ReadOnly,  None),
        ("RotatableEquatableTuple(EquatableTuple)",       lambda: RotatableEquatableTuple[int](CircularEquatableTuple[int](CreateEquatableTuple((0, 1, 2, 3)), 0), 1), Mutability.FixedSize, Mutability.FixedSize, Mutability.ReadOnly),
        ("RotatableEquatableTuple(OrderedSet.AsTuple())", lambda: RotatableEquatableTuple[int](CircularEquatableTuple[int](orderedSetTuple(), 0), 1),            Mutability.FixedSize, Mutability.Mutable,   Mutability.ReadOnly),
        ("CircularArray(Array)",                          lambda: CircularArray[int](CreateArray([0, 1, 2, 3]), 1),                                              Mutability.FixedSize, Mutability.Mutable,   None),
        ("RotatableArray(Array)",                         lambda: RotatableArray[int](CreateArray([0, 1, 2, 3]), 1),                                             Mutability.FixedSize, Mutability.Mutable,   Mutability.FixedSize),
        ("CircularList(List)",                            lambda: CircularList[int](CreateList([0, 1, 2, 3]), 1),                                                Mutability.Mutable,   Mutability.Mutable,   None),
        ("RotatableList(List)",                           lambda: RotatableList[int](CreateList([0, 1, 2, 3]), 1),                                               Mutability.Mutable,   Mutability.Mutable,   Mutability.Mutable))

class TestACircularTypeDeclaresWhatCanChangeIt(unittest.TestCase):
    """D-116: the circular tuples said they were immutable while SetStart rotated them, so that their
    reversed forms, which trusted that, and the hashable one read or hashed differently after a
    rotation, and AsReadOnly gave back the tuple itself, SetStart included (Circular 1 §2). The
    circular types now come in two families, and the rotatable one alone exposes SetStart (§3)."""

    def test_its_mutabilities_follow_its_family(self) -> None:
        """What its class fixes, what can change under it, whether it says it is immutable, and whether
        it rotates: a rotatable type never says it is immutable, since its start can change what it
        reads."""

        for name, create, mutability, source, family in _circularTypes():
            with self.subTest(type = name):
                circular: Any = create()

                self.assertEqual(circular.GetMutability(), mutability)
                self.assertEqual(circular.GetSourceMutability(), source)
                self.assertEqual(circular.IsImmutable(), source == Mutability.ReadOnly)
                self.assertEqual(hasattr(circular, "SetStart"), family is not None)

    def test_the_views_of_a_rotatable_type_do_not_rotate(self) -> None:
        """AsCircular gives the rotatable type as its circular family, and AsReadOnly gives that same
        view for a tuple, and a view without writes for an array or a list (§3). Neither exposes
        SetStart, and both follow the rotations of the type, which they keep reading."""

        for name, create, _, _, family in _circularTypes():
            if family is None: continue

            with self.subTest(type = name):
                rotatable: Any = create()
                circular: Any = rotatable.AsCircular()
                readOnly: Any = rotatable.AsReadOnly()

                self.assertFalse(hasattr(circular, "SetStart"), "AsCircular exposes SetStart")
                self.assertFalse(hasattr(readOnly, "SetStart"), "AsReadOnly exposes SetStart")
                self.assertEqual(circular.GetMutability(), family)
                self.assertEqual(readOnly.GetMutability(), Mutability.ReadOnly)

                if family == Mutability.ReadOnly:
                    self.assertIs(readOnly, circular, "AsReadOnly of a rotatable tuple is not its AsCircular view")
                else:
                    self.assertNotIsInstance(readOnly, IArray, "AsReadOnly of a rotatable array or list writes")

                rotatable.SetStart(2)

                for view in (circular, readOnly): self.assertEqual(list(view.AsIterable()), list(rotatable.AsIterable()))

class TestTheRevocationBenchesCanFail(unittest.TestCase):
    """The D-75 benches are run against a circular list rebuilt without its subscription, and the D-116
    benches against circular types rebuilt as they stood before their correction: green on the intact
    tree, red on the rebuilt one."""

    def test_the_revocation_bench_falls_without_the_subscription(self) -> None:
        """Unsubscribing at once and invalidating nothing when the start moves rebuilds D-75. Since D-116
        the two families of circular types reach _InvalidateViews through two abstract classes, and
        both are given the rebuilt one."""

        registerMonitor: Callable[[CollectionRegistry[Any], Any], IRemovable] = CollectionRegistry[Any].RegisterMonitor

        # The subscription is the registration of the registries of the list in the registry of its
        # source, so unsubscribing at once is removing them as soon as they are registered.
        def unsubscribed(self: Any, item: Any) -> IRemovable:
            removable: IRemovable = registerMonitor(self, item)

            removable.Remove()

            return removable
        def nothing(self: Any) -> None: pass

        # A suite drops its tests once run, so each run loads its own.
        def bench() -> unittest.TestSuite: return unittest.defaultTestLoader.loadTestsFromTestCase(TestTheImmutableViewOfACircularTypeIsRevoked)

        self.assertEqual(_fell(_run(bench())), 0, "the revocation bench is expected to pass on the intact tree")

        with (mock.patch.object(CollectionRegistry, "RegisterMonitor", unsubscribed),
              mock.patch.object(CircularAbstract, "_InvalidateViews", nothing), mock.patch.object(RotatableAbstract, "_InvalidateViews", nothing)):
            broken: unittest.TestResult = _run(bench(), failfast = True)

        self.assertGreater(_fell(broken), 0, "the revocation bench did not fall without the subscription")

    def test_the_lifetime_bench_falls_when_the_list_never_unsubscribes(self) -> None:
        """A list that never unsubscribes is a list whose registries the source holds strongly, as
        RegisterObject does."""

        registerMonitor: Callable[[CollectionRegistry[Any], Any], IRemovable] = CollectionRegistry[Any].RegisterMonitor

        def kept(self: Any, item: Any) -> IRemovable:
            self.RegisterObject(item)

            return registerMonitor(self, item)

        bench: unittest.TestCase = TestADroppedCircularListLeavesItsSource("test_its_registries_do_not_outlive_it")

        self.assertEqual(_fell(_run(bench)), 0, "the lifetime bench is expected to pass on the intact tree")

        with mock.patch.object(CollectionRegistry, "RegisterMonitor", kept): broken: unittest.TestResult = _run(bench, failfast = True)

        self.assertGreater(_fell(broken), 0, "the lifetime bench did not fall with the list never unsubscribing")

    def __assertFallsByAssertion(self, name: str, *patches: Any) -> None:
        """Runs a bench of D-116 on the intact tree, then with the patches that rebuild a state before its
        correction, where it must fall by a failed assertion and not by an error."""

        bench: unittest.TestCase = TestACircularTypeDeclaresWhatCanChangeIt(name)

        self.assertEqual(_fell(_run(bench)), 0, f"{name} is expected to pass on the intact tree")

        with contextlib.ExitStack() as stack:
            for patch in patches: stack.enter_context(patch)

            broken: unittest.TestResult = _run(bench)

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertGreater(len(broken.failures), 0, f"{name} did not fall on the rebuilt defect")

    def test_the_mutability_bench_falls_when_a_rotatable_type_reads_its_source_alone(self) -> None:
        """As at 74b1c87: a circular tuple answered the source mutability of its container, and said it
        was immutable over an immutable one while SetStart rotated it. The rotatable types are given that
        answer back."""

        def fromTheContainer(self: Any) -> Any: return self._GetInnerContainer().GetSourceMutability()

        self.__assertFallsByAssertion("test_its_mutabilities_follow_its_family", mock.patch.object(RotatableAbstract, "TryGetSourceMutability", fromTheContainer))

    def test_the_mutability_bench_falls_when_a_circular_tuple_rotates(self) -> None:
        """As at 74b1c87 too: the circular tuples exposed SetStart, which the rotatable types alone do
        since D-116. The circular tuple is given it back."""

        def setStart(self: Any, start: int = 0) -> None: self._SetStart(start)

        self.__assertFallsByAssertion("test_its_mutabilities_follow_its_family", mock.patch.object(CircularTuple, "SetStart", setStart, create = True))

    def test_the_views_bench_falls_when_a_rotatable_array_reads_only_through_its_circular_view(self) -> None:
        """As at a20dcf79, where the bench falls as well: AsReadOnly of a rotatable array or list gave its
        AsCircular view, which writes."""

        def circular(self: Any) -> Any: return self.AsCircular()

        self.__assertFallsByAssertion("test_the_views_of_a_rotatable_type_do_not_rotate",
                                      mock.patch.object(RotatableArray, "AsReadOnly", circular), mock.patch.object(RotatableList, "AsReadOnly", circular))

if __name__ == '__main__': unittest.main()
