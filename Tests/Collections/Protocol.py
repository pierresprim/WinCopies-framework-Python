"""
The Python path against Python.

A framework collection is reached by two paths, each with a contract of its own (3.7 §1).
The framework's methods are strict: GetAt, SetAt, RemoveAt and Insert take a position as it is,
refuse a negative one, and count from the end only when asked to, through ReverseIndex. The
Python protocol -- l[i], l[i] = x, del l[i], insert, pop, in -- follows Python instead: a negative
index counts from the end, one outside the sequence raises IndexError, and insert brings its index
back inside the sequence as list.insert does.

So the benches here compare the Python path of every carrier against a Python list holding what
the carrier reads, and the reference is computed, never written by hand. D-53 was the Python path
refusing a negative index; D-79, a converting list writing its own values into its source without
converting them back; D-80, a converting collection answering `in` by asking itself again.

One thing departs from Python on purpose: a write stops an iteration that is under way, where a Python
list goes on with what it finds. It stops it in both directions.
"""

import contextlib
import inspect
import sys
import unittest

import WinCopies.Collections.Range as RangeModule

from collections.abc import Iterator, Sequence as PySequence, MutableSequence as PyMutableSequence
from typing import Any
from unittest import mock

from WinCopies.Collections.Abstract.Collection import TupleCollectionAbstractBase, Tuple as ConvertingTuple, List as ConvertingList
from WinCopies.Collections.Abstraction.Collection import CreateArray, CreateArrayCollection, CreateList, CreateListBuilder, CreateSortedList, CreateTuple, TryCreateSizedList
from WinCopies.Collections.Abstraction.Mapping.Extensions import CreateOrderedSet
from WinCopies.Collections.Abstraction.Selection import Converters
from WinCopies.Collections.Abstraction.Selection.Collection import List as SelectionList
from WinCopies.Collections.Circular import CircularList, CircularTuple, RotatableList
from WinCopies.Collections.Core import Mutability
from WinCopies.Collections.Extensions import ReadOnlySequenceBase, Sequence, MutableSequence
from WinCopies.Collections.Extensions.Core import IListBuilder, ImmutableTuple
from WinCopies.Collections.ObjectModel.Collection import ObservableCollection
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Delegate import Action, Converter, Function, Selector, IndexedValueComparison

type _Factory = Function[Any]
type _Act = Selector[Any]

class _ConvertingTuple(ConvertingTuple[int, str]):
    """Read-only converter over an inner tuple of ints, as in Registry.py."""

    def _Clone(self, items: Any) -> "_ConvertingTuple": return _ConvertingTuple(items)

    def _Convert(self, item: int) -> str: return str(item)

    def GetMutability(self) -> Mutability: return Mutability.ReadOnly

class _ConvertingList(ConvertingList[int, str]):
    """Two-way converter over an inner list of ints, as in Registry.py."""

    def _Clone(self, items: Any) -> "_ConvertingList": return _ConvertingList(items)

    def _Convert(self, item: int) -> str: return str(item)
    def _ConvertBack(self, item: str) -> int: return int(item)

    def GetMutability(self) -> Mutability: return Mutability.Mutable

def _sizedList(capacity: int, content: list[int]|None = None) -> Any:
    items: Any = TryCreateSizedList(capacity, [0, 1, 2] if content is None else content)

    assert items is not None

    return items

def _listBuilder() -> IListBuilder[int, ImmutableTuple[int]]:
    items: IListBuilder[int, ImmutableTuple[int]] = CreateListBuilder()

    items.AddRange((0, 1, 2))

    return items

_CARRIERS: ReadOnlyArray[tuple[str, _Factory, tuple[Any, Any], tuple[bool, bool, bool]]] = (
    ("List",                               lambda: CreateList([0, 1, 2]),                                                      (7, 9),     (True,  True,  True)),
    ("List, empty",                        lambda: CreateList(list[int]()),                                                    (7, 9),     (True,  True,  True)),
    ("ListBuilder",                        _listBuilder,                                                                       (7, 9),     (True,  True,  True)),
    ("SizedList, spare capacity",          lambda: _sizedList(5),                                                              (7, 9),     (True,  True,  True)),
    ("SizedList, full",                    lambda: _sizedList(3),                                                              (7, 9),     (True,  True,  False)),
    ("ObservableCollection",               lambda: ObservableCollection[int](CreateList([0, 1, 2])),                          (7, 9),     (True,  True,  True)),
    ("List.AsReversed()",                  lambda: CreateList([2, 1, 0]).AsReversed(),                                         (7, 9),     (True,  True,  True)),
    ("OrderedSet.AsList()",                lambda: CreateOrderedSet([0, 1, 2]).AsList(),                                       (7, 9),     (True,  True,  True)),
    ("OrderedSet.AsList().AsReversed()",   lambda: CreateOrderedSet([2, 1, 0]).AsList().AsReversed(),                          (7, 9),     (True,  True,  True)),
    ("Selection.List",                     lambda: SelectionList[int, int](CreateList([0, 1, 2]), Converters[int, int](int, int)), (7, 9), (True,  True,  True)),
    ("converting list, int to str",        lambda: _ConvertingList(CreateList([0, 1, 2])),                                     ("7", "9"), (True,  True,  True)),
    ("CircularList, start 1",              lambda: CircularList[int](CreateList([2, 0, 1]), 1),                                (7, 9),     (True,  True,  True)),
    ("CircularList over a full SizedList", lambda: CircularList[int](_sizedList(3, [2, 0, 1]), 1),                             (7, 9),     (True,  True,  False)),
    ("CircularList over OrderedSet.AsList()", lambda: CircularList[int](CreateOrderedSet([2, 0, 1]).AsList(), 1),              (7, 9),     (True,  True,  True)),
    ("CircularList.AsReversed()",          lambda: CircularList[int](CreateList([1, 0, 2]), 2).AsReversed(),                   (7, 9),     (True,  True,  True)),
    ("RotatableList, start 1",             lambda: RotatableList[int](CreateList([2, 0, 1]), 1),                               (7, 9),     (True,  True,  True)),
    ("RotatableList.AsCircular()",         lambda: RotatableList[int](CreateList([2, 0, 1]), 1).AsCircular(),                  (7, 9),     (True,  True,  True)),
    ("CreateArray",                        lambda: CreateArray([0, 1, 2]),                                                     (7, 9),     (False, False, False)),
    ("List.AsReadOnly()",                  lambda: CreateList([0, 1, 2]).AsReadOnly(),                                         (7, 9),     (False, False, False)),
    ("List.AsImmutable()",                 lambda: CreateList([0, 1, 2]).AsImmutable(),                                        (7, 9),     (False, False, False)),
    ("CircularTuple, start 1",             lambda: CircularTuple[int](CreateList([2, 0, 1]).AsImmutable(), 1),                (7, 9),     (False, False, False)),
    ("CircularList.AsReadOnly()",          lambda: CircularList[int](CreateList([2, 0, 1]), 1).AsReadOnly(),                   (7, 9),     (False, False, False)),
    ("converting tuple, int to str",       lambda: _ConvertingTuple(CreateTuple([0, 1, 2])),                                   ("7", "9"), (False, False, False)),
    ("CreateTuple",                        lambda: CreateTuple([0, 1, 2]),                                                     (7, 9),     (False, False, False)),
    ("CreateSortedList",                   lambda: CreateSortedList([0, 1, 2]),                                                (7, 9),     (False, False, False)),
    ("SizedList.ToSlice(0:3)",             lambda: _sizedList(5).ToSlice(slice(0, 3)),                                         (7, 9),     (False, False, False)))
"""Every carrier of the Python path at hand, reading (0, 1, 2) unless empty, with the value it writes
and the one it inserts, and what its Python path offers: item assignment, removal (del and pop),
insertion. A full SizedList removes but cannot insert; an array, read-only views and tuples offer
reading only, an array having no item assignment on its Python path. The eleven lists of
Contract.py are here, with a circular list's reversed view, converting collections, and the
tuples that delegate to a Python sequence."""

def _sequence(carrier: Any) -> Any:
    """The carrier's Python face: its mutable sequence where it has one, its sequence otherwise."""

    return carrier.AsMutableSequence() if hasattr(carrier, "AsMutableSequence") else carrier.AsSequence()

def _at(act: IndexedValueComparison[Any], index: Any) -> _Act:
    return lambda sequence: act(index, sequence)

class _Index:
    """An index that is not an int, but gives one, which a Python sequence takes as well."""

    def __init__(self, value: int) -> None: self.__value: int = value

    def __index__(self) -> int: return self.__value

def _scalarChanges(count: int, values: tuple[Any, Any], offers: tuple[bool, bool, bool]) -> Iterator[tuple[str, _Act]]:
    """Every scalar use of the Python path on a carrier of `count` items: indices from two before
    the start to one past the end, so that a negative one falls inside, at the edge and outside;
    insert from three before to two past, since insert brings an index back inside the sequence. An index
    that is not an int is read and written once on each side of 0."""

    value, inserted = values
    writes, removes, inserts = offers

    for index in range(-count - 2, count + 2):
        yield (f"l[{index}]", _at(lambda i, l: l[i], index))

        if writes: yield (f"l[{index}] = {value!r}", _at(lambda i, l: l.__setitem__(i, value), index))

        if removes:
            yield (f"del l[{index}]", _at(lambda i, l: l.__delitem__(i), index))
            yield (f"l.pop({index})", _at(lambda i, l: l.pop(i), index))

    for index in (1, -1):
        yield (f"l[_Index({index})]", _at(lambda i, l: l[i], _Index(index)))

        if writes: yield (f"l[_Index({index})] = {value!r}", _at(lambda i, l: l.__setitem__(i, value), _Index(index)))

    if removes: yield ("l.pop()", lambda l: l.pop())

    if inserts:
        for index in range(-count - 3, count + 3): yield (f"l.insert({index}, {inserted!r})", _at(lambda i, l: l.insert(i, inserted), index))

def _outcome(sequence: Any, act: _Act, read: Function[list[Any]]) -> str:
    """What a use answers and leaves: the type of what it raises, or its result and the content."""

    try: answer: Any = act(sequence)
    except Exception as exception: return type(exception).__name__

    return f"{answer!r} {read()}"

def _scalarCases() -> Iterator[tuple[str, str, _Factory, _Act]]:
    for name, factory, values, offers in _CARRIERS:
        for label, act in _scalarChanges(factory().GetCount(), values, offers): yield (name, label, factory, act)

def _divergeScalar(factory: _Factory, act: _Act) -> str|None:
    model: list[Any] = list(factory().AsIterable())
    expected: str = _outcome(model, act, lambda: model)
    carrier: Any = factory()
    actual: str = _outcome(_sequence(carrier), act, lambda: list(carrier.AsIterable()))

    return None if actual == expected else f"gives {actual}; Python gives {expected}"

class TestAScalarIndexIsResolvedAsPythonDoes(unittest.TestCase):
    """D-53, closed: the Python path refused a negative scalar index, raised KeyError for one out of
    range, and insert refused an index that list.insert brings back inside the sequence.

    From cfd3fb40 to its repair on 2026-12-20, _at gave the act the sequence where it expects the
    index: every use raised the same TypeError or AttributeError on both paths, and the bench
    compared nothing, while its control counted that error as a fall. RotatableList and its circular
    view joined the carriers then: until d15b4a97, the insert of the circular view did nothing."""

    def test_every_scalar_use_matches_python(self) -> None:
        for name, label, factory, act in _scalarCases():
            with self.subTest(carrier = name, use = label):
                divergence: str|None = _divergeScalar(factory, act)

                self.assertIsNone(divergence, f"{name}, {label}: {divergence}")

    def test_the_framework_path_stays_strict(self) -> None:
        """The other path is unchanged: a negative position is refused, by raising or by answering."""

        def refuses(act: _Act) -> bool:
            try: return act(CreateList([0, 1, 2])) in (False, None)
            except (IndexError, KeyError): return True

        uses: ReadOnlyArray[tuple[str, _Act]] = (
            ("GetAt(-1)",        lambda l: l.GetAt(-1)),
            ("SetAt(-1, 7)",     lambda l: l.SetAt(-1, 7)),
            ("RemoveAt(-1)",     lambda l: l.RemoveAt(-1)),
            ("TryRemoveAt(-1)",  lambda l: l.TryRemoveAt(-1)),
            ("Insert(-1, 9)",    lambda l: l.Insert(-1, 9)),
            ("TryInsert(-1, 9)", lambda l: l.TryInsert(-1, 9)))

        for label, act in uses:
            with self.subTest(use = label): self.assertTrue(refuses(act), f"{label} took a negative position")

_KEYS: ReadOnlyArray[int|slice] = (*range(-4, 4), *(slice(first, last, step) for first in (None, 0, 1, -1) for last in (None, 2, -1) for step in (None, 1, 2, -1)))
"""Every scalar index of a three-item list and one past either end, and slices with every kind of
bound and step."""

def _divergeConverted(key: int|slice) -> str|None:
    source: Any = CreateList([0, 1, 2])
    view: Any = _ConvertingList(source)
    value: Any = "7" if isinstance(key, int) else [str(70 + offset) for offset in range(len(range(*key.indices(3))))]
    model: list[Any] = list(view.AsIterable())
    expected: list[Any]|str

    try:
        model[key] = value
        expected = model
    except Exception as exception: expected = type(exception).__name__

    try: view.AsMutableSequence()[key] = value
    except Exception as exception: return None if type(exception).__name__ == expected else f"raised {exception!r}; Python gives {expected}"

    content: list[Any] = list(view.AsIterable())
    inner: list[Any] = list(source.AsIterable())

    if content != expected: return f"reads {content}; Python gives {expected}"

    return None if all(type(item) is int for item in inner) else f"left {inner} in its source"

class TestAConvertingListWritesConvertedValues(unittest.TestCase):
    """D-79, closed: item and slice assignment on a converting list wrote the view's own values into
    its source, without converting them back. The view could not show it, reading str('7') back as
    '7': over a source of ints, c[0] = '7' left ['7', 1, 2] there."""

    def test_every_assignment_matches_python_and_converts_back(self) -> None:
        for key in _KEYS:
            with self.subTest(key = key):
                divergence: str|None = _divergeConverted(key)

                self.assertIsNone(divergence, f"c[{key}] = ...: {divergence}")

_MEMBERS: ReadOnlyArray[tuple[str, _Factory, ReadOnlyArray[Any]]] = (
    ("converting list, int to str",  lambda: _ConvertingList(CreateList([0, 1, 2])),   ("1", "9", 1)),
    ("converting tuple, int to str", lambda: _ConvertingTuple(CreateTuple([0, 1, 2])), ("1", "9", 1)),
    ("Selection.List",               lambda: SelectionList[int, int](CreateList([0, 1, 2]), Converters[int, int](int, int)), (1, 9, "1")))
"""Converting collections, each asked for an item it holds, one it does not, and one of the source's
type or the view's that it does not hold either."""

def _answer(ask: Function[bool]) -> bool|str:
    """What a membership question answers, a recursion being reported as an answer, so that a bench
    falls on it by an assertion."""

    try: return ask()
    except RecursionError: return "RecursionError"

class TestAConvertingCollectionAnswersMembership(unittest.TestCase):
    """D-80, closed: Contains asked `value in self.AsSequence()`, and the sequence is the collection
    itself, whose __contains__ asks Contains again. Contains and `in` raised RecursionError on every
    converting collection, Selection.List among them."""

    def test_contains_and_in_match_python(self) -> None:
        for name, factory, values in _MEMBERS:
            for value in values:
                with self.subTest(carrier = name, value = value):
                    collection: Any = factory()
                    expected: bool = value in list(collection.AsIterable())

                    self.assertIs(_answer(lambda: collection.Contains(value)), expected, f"{name}.Contains({value!r})")
                    self.assertIs(_answer(lambda: value in collection.AsSequence()), expected, f"{value!r} in {name}")

def _run(bench: unittest.TestCase|unittest.TestSuite, failfast: bool = False) -> unittest.TestResult:
    result: unittest.TestResult = unittest.TestResult()

    result.failfast = failfast

    unittest.TestSuite((bench,)).run(result)

    return result

def _fell(result: unittest.TestResult) -> int:
    return len(result.failures) + len(result.errors)

def _everywhere(name: str, replacement: Any) -> contextlib.ExitStack:
    """Replaces a function in every framework module that imported it, since each holds its own
    reference."""

    stack: contextlib.ExitStack = contextlib.ExitStack()

    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("WinCopies.") and name in vars(module): stack.enter_context(mock.patch.object(module, name, replacement))

    return stack

def _refusal(act: _Act, target: Any) -> str:
    try: act(target)
    except Exception as exception: return f"{type(exception).__name__}: {exception}"

    return "no refusal"

def _zeroStepCalls(offers: tuple[bool, bool, bool]) -> Iterator[tuple[str, _Act]]:
    yield ("l[::0]", lambda s: s[::0])

    if offers[0]: yield ("l[::0] = []", lambda s: s.__setitem__(slice(None, None, 0), []))
    if offers[1]: yield ("del l[::0]", lambda s: s.__delitem__(slice(None, None, 0)))

class TestAZeroStepIsRefusedAsPythonDoes(unittest.TestCase):
    """D-86, closed: a zero step was refused with a bare IndexError by the assignment and the deletion
    of a slice, under a docstring that said it was refused as CPython refuses it; CPython raises
    ValueError("slice step cannot be zero"). Reading such a slice already raised ValueError, from
    slice.indices, so only the writes diverged."""

    def test_every_carrier_refuses_a_zero_step_as_python_does(self) -> None:
        for carrier, factory, _, offers in _CARRIERS:
            for label, act in _zeroStepCalls(offers):
                with self.subTest(carrier = carrier, call = label):
                    items: Any = factory()
                    before: list[Any] = list(items.AsIterable())

                    self.assertEqual(_refusal(act, _sequence(items)), _refusal(act, list(before)), f"{carrier}, {label}")
                    self.assertEqual(list(items.AsIterable()), before, f"{carrier}, {label} changed the content while refusing")

type _Written = tuple[Any, Action]
"""A collection of at least two items, and a write that reaches it."""

def _written() -> Iterator[tuple[str, Function[_Written]]]:
    """The carriers that offer item assignment, written through it, then those that are written otherwise:
    by a method of the framework, or through the collection that they read."""

    def assigned(factory: _Factory, value: Any) -> Function[_Written]:
        def make() -> _Written:
            items: Any = factory()

            return items, lambda: _sequence(items).__setitem__(0, value)

        return make
    def over(read: Selector[Any]) -> Function[_Written]:
        def make() -> _Written:
            items: Any = CreateList([0, 1, 2])

            return read(items), lambda: items.Add(9)

        return make
    def on(factory: _Factory, write: Converter[Any, Any]) -> Function[_Written]:
        def make() -> _Written:
            items: Any = factory()

            return items, lambda: write(items)

        return make
    def overOrderedSet(read: Selector[Any]) -> Function[_Written]:
        def make() -> _Written:
            items: Any = CreateOrderedSet([0, 1, 2])

            return read(items), lambda: items.Add(9)

        return make

    for carrier, factory, (value, _), offers in _CARRIERS:
        if offers[0] and factory().GetCount() > 1: yield (carrier, assigned(factory, value))

    yield ("CreateArray", on(lambda: CreateArray([0, 1, 2]), lambda items: items.SetAt(0, 9)))
    yield ("CreateArray, AsReversed()", on(lambda: CreateArray([0, 1, 2]).AsReversed(), lambda items: items.SetAt(0, 9)))
    yield ("CreateArrayCollection", on(lambda: CreateArrayCollection([0, 1, 2]), lambda items: items.SetAt(0, 9)))
    yield ("CreateSortedList", on(lambda: CreateSortedList([0, 1, 2]), lambda items: items.Add(9)))
    yield ("CreateSortedList, AsReversed()", on(lambda: CreateSortedList([0, 1, 2]).AsReversed(), lambda items: items.Add(9)))
    yield ("List.AsReadOnly()", over(lambda items: items.AsReadOnly()))
    yield ("List.AsReadOnly().AsReversed()", over(lambda items: items.AsReadOnly().AsReversed()))
    yield ("List.AsFixedSize()", over(lambda items: items.AsFixedSize()))
    yield ("List.AsImmutable()", over(lambda items: items.AsImmutable()))
    yield ("List.AsImmutable().AsReversed()", over(lambda items: items.AsImmutable().AsReversed()))
    yield ("CreateTuple over a list", over(CreateTuple))
    yield ("CircularTuple over a list", over(lambda items: CircularTuple[int](items, 1)))
    yield ("converting tuple over a list", over(_ConvertingTuple))
    yield ("OrderedSet.AsTuple()", overOrderedSet(lambda items: items.AsTuple()))
    yield ("OrderedSet.AsTuple().AsReversed()", overOrderedSet(lambda items: items.AsTuple().AsReversed()))

def _stepAfterAWrite(iterate: Converter[Any, Iterator[Any]], make: Function[_Written]) -> str:
    """What the second step of an iteration gives when a write comes after the first one: an item, or the
    name of what it raises."""

    items, write = make()
    iterator: Iterator[Any] = iterate(_sequence(items))

    next(iterator)
    write()

    try: return f"the item {next(iterator)}"
    except Exception as exception: return type(exception).__name__

def _loaded(cls: type) -> Iterator[type]:
    """The subclasses of a class, at every depth."""

    subclass: type

    for subclass in cls.__subclasses__():
        yield subclass
        yield from _loaded(subclass)

class TestAReversedIterationIsThatOfPythonUntilAWrite(unittest.TestCase):
    """Until f3754629, reversed() was the generator that collections.abc gives to every sequence. It read
    the collection by index and knew nothing of its writes: an insertion before its position made it skip
    an item, a removal made it give one twice, and a clearing made it raise IndexError."""

    def test_it_gives_what_the_carrier_reads_backwards(self) -> None:
        """Twice over, since each call starts afresh, and with an item added between the call and the
        first step where the carrier takes one."""

        for carrier, factory, (_, value), offers in _CARRIERS:
            with self.subTest(carrier = carrier):
                items: Any = factory()
                sequence: Any = _sequence(items)
                expected: list[Any] = list(items.AsIterable())[::-1]

                for _ in range(2): self.assertEqual(list(reversed(sequence)), expected)

                if offers[2]:
                    iterator: Iterator[Any] = reversed(sequence)

                    sequence.append(value)

                    self.assertEqual(list(iterator), [value, *expected])

    def test_a_write_stops_it_as_it_stops_a_loop(self) -> None:
        for carrier, make in _written():
            with self.subTest(carrier = carrier):
                for direction, iterate in (("forwards", iter), ("backwards", reversed)):
                    self.assertEqual(_stepAfterAWrite(iterate, make), "InvalidatedError", f"{carrier}, {direction}")

    def test_no_sequence_takes_its_protocol_from_the_standard_library(self) -> None:
        """collections.abc writes the rest of the protocol of a sequence on the few members that it asks for.
        What it writes knows nothing of the framework, as reversed() showed, so that a base of the
        framework gives each of these members instead, be it by calling the one it replaces."""

        subjects: ReadOnlyArray[tuple[type, type]] = ((PySequence, Sequence), (PyMutableSequence, MutableSequence))

        for source, target in subjects:
            members: dict[str, Any] = {name: member for name, member in vars(source).items() if inspect.isfunction(member) and not getattr(member, "__isabstractmethod__", False)}
            found: ReadOnlyArray[type] = (target, *_loaded(target))

            self.assertGreaterEqual(len(members), 5)
            self.assertGreater(len(found), 5)

            for name, member in members.items():
                with self.subTest(member = name):
                    self.assertEqual([cls.__qualname__ for cls in found if getattr(cls, name) is member], [])

class TestTheProtocolBenchesCanFail(unittest.TestCase):
    """Each bench is run against the framework rebuilt with the defect it guards: green on the
    intact tree, red on the rebuilt one. A run that only has to show a bench falls stops at its
    first failure."""

    def _assertFalls(self, bench: Function[unittest.TestCase], rebuild: Function[contextlib.AbstractContextManager[Any]], what: str) -> None:
        self.assertEqual(_fell(_run(bench())), 0, f"the {what} bench is expected to pass on the intact tree")

        with rebuild(): broken: unittest.TestResult = _run(bench(), True)

        self.assertEqual(len(broken.errors), 0, f"the {what} bench raised on the rebuilt tree")
        self.assertGreater(len(broken.failures), 0, f"the {what} bench did not fall on the rebuilt tree")

    def test_the_scalar_bench_falls_when_the_index_is_taken_as_it_is(self) -> None:
        """Taking the index as it is, as both resolutions did before, rebuilds D-53."""

        def asItIs(index: Any, length: int) -> int: return int(index)

        def rebuild() -> contextlib.ExitStack:
            stack: contextlib.ExitStack = _everywhere("GetSequenceIndex", asItIs)

            stack.enter_context(_everywhere("GetSequenceInsertionIndex", asItIs))

            return stack

        self._assertFalls(lambda: TestAScalarIndexIsResolvedAsPythonDoes("test_every_scalar_use_matches_python"), rebuild, "scalar")

    def test_the_conversion_bench_falls_when_the_value_is_written_as_it_is(self) -> None:
        """Writing the view's value into the source as it is rebuilds D-79."""

        def asItIs(self: Any, index: Any, value: Any) -> None: self._GetContainer().AsMutableSequence()[index] = value

        target: Any = ConvertingList

        self._assertFalls(lambda: TestAConvertingListWritesConvertedValues("test_every_assignment_matches_python_and_converts_back"),
                          lambda: mock.patch.object(target, "__setitem__", asItIs), "conversion")

    def test_the_membership_bench_falls_when_contains_asks_itself(self) -> None:
        """Asking `in` of the collection itself rebuilds D-80."""

        def asksItself(self: Any, value: Any) -> bool: return value in self.AsSequence()

        target: Any = TupleCollectionAbstractBase

        self._assertFalls(lambda: TestAConvertingCollectionAnswersMembership("test_contains_and_in_match_python"),
                          lambda: mock.patch.object(target, "Contains", asksItself), "membership")

    def test_the_zero_step_bench_falls_when_a_zero_step_raises_a_bare_index_error(self) -> None:
        """The refusal of a zero step as it stood until D-86."""

        def bare() -> Any: raise IndexError()

        self._assertFalls(lambda: TestAZeroStepIsRefusedAsPythonDoes("test_every_carrier_refuses_a_zero_step_as_python_does"),
                          lambda: mock.patch.object(RangeModule, "ThrowZeroStepError", bare), "zero step")

    def test_the_write_and_origin_benches_fall_when_reversed_is_that_of_python(self) -> None:
        """The generator of collections.abc, which every sequence had until f3754629."""

        for name in ("test_a_write_stops_it_as_it_stops_a_loop", "test_no_sequence_takes_its_protocol_from_the_standard_library"):
            with self.subTest(bench = name):
                self._assertFalls(lambda: TestAReversedIterationIsThatOfPythonUntilAWrite(name),
                                  lambda: mock.patch.object(ReadOnlySequenceBase, "__reversed__", getattr(PySequence, "__reversed__")), name)

    def test_the_content_bench_falls_when_reversed_reads_forwards(self) -> None:
        def forwards(self: Any) -> Any: return iter(self)

        target: Any = Sequence

        self._assertFalls(lambda: TestAReversedIterationIsThatOfPythonUntilAWrite("test_it_gives_what_the_carrier_reads_backwards"),
                          lambda: mock.patch.object(target, "_TryGetReversedIterator", forwards), "content")

if __name__ == '__main__': unittest.main()
