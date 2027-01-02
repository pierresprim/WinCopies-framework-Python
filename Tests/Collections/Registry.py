"""
Regression harness for the registry and the life cycle of revocable views.

These tests are **parameterised by concrete type**: every invariant is exercised
on each indexable type that supports it, rather than on one representative.
A family assumed to be uniform has several behavioural strata, invisible to
a reading by invariant and only found by instantiating the types one by one.

Two method constraints, inherited from that review's protocol, without which the
measurements are wrong:

  * any object-lifetime measurement forces `gc.collect()` first — a view sits in
    a cycle through its own monitor updater, so its release goes through the
    cyclic collector;
  * the "mutate first, observe second" order is exercised explicitly: that is
    where the registry disarming of D-2 used to hide.

This module is discovered by the line that runs the rest of the suite, and no
longer has to be named. The default unittest pattern, test*.py, matches no file
here and finds only the two packages. The pattern *.py takes every module, but
takes Tests/__init__.py and Tests/Typing/__init__.py twice: once as the packages
they are, and once as modules of their own, so that their tests run twice under
names that differ, which neither unittest nor a count by name reports as
duplicates. The suite is run with the pattern that takes every module once:

    python3 -m unittest discover -s Tests -t . -p '[!_]*.py'
"""

import contextlib
import gc
import unittest
import weakref

from abc import abstractmethod
from collections import UserList
from collections.abc import Iterable, Iterator, Sequence, MutableSequence, Collection, Generator
from typing import cast, final, Any, Callable
from unittest import mock



import WinCopies.Collections.Abstract.Mapping as AbstractMapping
import WinCopies.Collections.Abstraction.Collection as AbstractionCollection
import WinCopies.Collections.Extensions.Kernel as CollectionKernel

from WinCopies import Abstract
from WinCopies.Collections import DuplicateKeyError
from WinCopies.Collections.Abstract.Collection import (Tuple as ConvertingTuple, EquatableTuple as ConvertingEquatableTuple, HashableTuple as ConvertingHashableTuple,
                                                       List as ConvertingList)
from WinCopies.Collections.Abstraction.Collection import (Tuple, EquatableTuple, HashableTuple,
                                                          Array, ArrayList, ArrayCollection, SizedArray,
                                                          List, SortedList,
                                                          CreateListBuilder, CreateSortedListBuilder, MakeList, MakeArray, TryCreateSizedList)
from WinCopies.Collections.Abstraction.Collection import _ArrayCollection #pyright: ignore[reportPrivateUsage]
from WinCopies.Collections.Abstraction.Mapping import CreateSet, CreateDictionary
from WinCopies.Collections.Abstraction.Mapping.Extensions import CreateOrderedSet
from WinCopies.Collections.Abstraction.Selection import Converters
from WinCopies.Collections.Abstraction.Selection.Collection import (Tuple as SelectionTuple, EquatableTuple as SelectionEquatableTuple, HashableTuple as SelectionHashableTuple,
                                                                    List as SelectionList, Set as SelectionSet, Dictionary as SelectionDictionary)
from WinCopies.Collections.Circular import (IRotatableTuple, CircularList, CircularTuple, CircularEquatableTuple, CircularHashableTuple, CircularArray,
                                            RotatableAbstract, RotatableTuple, RotatableEquatableTuple, RotatableArray, RotatableList)
from WinCopies.Collections.Core import Mutability, ICountable, ICollection, IWriteOnlyIndexable, ITuple, IArray, IListBase, IList, ISortedList
from WinCopies.Collections.Enumeration import IterationResult
from WinCopies.Collections.Enumeration.Core import IEnumerator, AsIterator
from WinCopies.Collections.Extensions.Core import (ITupleBase,
                                                   ITuple as _ITuple, ISortedTuple, IEquatableTuple, IHashableTuple,
                                                   IList as _IList, ISizedList, IListBuilder, ISortedListBuilder,
                                                   ImmutableTuple, ImmutableSortedTuple,
                                                   ICollectionMonitors,
                                                   CreateImmutableTuple,
                                                   _GetCollectionMonitors) #pyright: ignore[reportPrivateUsage]
from WinCopies.Collections.Extensions.Kernel import ITuple as _IKernelTuple, IList as _IKernelList
from WinCopies.Collections.Extensions.Mapping import IOrderedSet
from WinCopies.Collections.Extensions.Revocable import RevocableViewRegistry
from WinCopies.Collections.Linked.Singly import IReadOnlyCountableEnumerableList
from WinCopies.Collections.Loop import DoForEachItem
from WinCopies.Collections.ObjectModel.Collection import IObservableCollection, ObservableCollection
from WinCopies.Collections.Registry import IActivationObject, IActivatableMonitor
from WinCopies.IO.Stream import IMemoryTextStream, MemoryTextStream
from WinCopies.Typing import InvalidOperationError, NotSupportedError
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Delegate import Method, Function, Converter, Selector, IFunction, StructBase
from WinCopies.Typing.Discard import DiscardReason, InvalidatedError, DiscardedError

type Factory[T] = Function[T]
type Action[T] = Converter[T, Any]

class _Handle(IFunction[int]):
    """Cell initialiser for ArrayList, which takes a provider rather than a sequence."""

    @final
    def GetValue(self) -> int: return 0

def _createTuple() -> ReadOnlyArray[int]: return (1, 2, 3)

def _equatableSource() -> IEquatableTuple[int]: return EquatableTuple[int](_createTuple())
def _hashableSource() -> IHashableTuple[int]: return HashableTuple[int](_createTuple())

def _source() -> List[int]: return List[int]([1, 2, 3])

def _listBuilder() -> IListBuilder[int, ImmutableTuple[int]]:
    """A builder receives no item when it is created, so they are added afterwards."""

    items: IListBuilder[int, ImmutableTuple[int]] = CreateListBuilder()

    items.AddRange(_createTuple())

    return items

def _sortedListBuilder() -> ISortedListBuilder[int, ImmutableSortedTuple[int]]:
    items: ISortedListBuilder[int, ImmutableSortedTuple[int]] = CreateSortedListBuilder()

    items.AddRange(_createTuple())

    return items

def _arrayList() -> ArrayList[int]:
    """ArrayList initialises from a provider, so every cell starts equal. The values are
    told apart afterwards: otherwise Move and Swap would take effect without the
    observable content showing it."""

    items: ArrayList[int] = ArrayList[int](3, _Handle())

    for index in range(3): items.SetAt(index, index + 1)

    return items

def _sizedArray() -> SizedArray[int]:
    """SizedArray fills every cell with one default value, so its cells are told apart
    afterwards for the same reason as ArrayList's."""

    items: SizedArray[int] = SizedArray[int](3, 0)

    for index in range(3): items.SetAt(index, index + 1)

    return items

def _sizedList() -> ISizedList[int]:
    """A sized list with spare capacity: a full one refuses every insertion and would
    leave six write paths unexercised."""

    items: ISizedList[int]|None = TryCreateSizedList(6, [1, 2, 3])

    assert items is not None

    return items

# Mutation recipes, by member name. No type carries them all; the harness exercises
# only those a type exposes, which gives C5 coverage without writing one test per
# (type, mutator) pair.
_MUTATORS: dict[str, Action[IList[int]]] = {
    "Add":            lambda o: o.Add(9),
    "AddLeft":        lambda o: cast(ISortedList[int], o).AddLeft(9),
    "AddRange":       lambda o: o.AddRange((7, 8)),
    "TryAddRange":    lambda o: o.TryAddRange((7, 8)),
    "Insert":         lambda o: o.Insert(1, 9),
    "TryInsert":      lambda o: o.TryInsert(1, 9),
    "InsertRange":    lambda o: o.InsertRange(1, (7, 8)),
    "TryInsertRange": lambda o: o.TryInsertRange(1, (7, 8)),
    "InsertValues":   lambda o: o.InsertValues(1, 7, 8),
    "SetAt":          lambda o: o.SetAt(0, 9),
    "TrySetAt":       lambda o: o.TrySetAt(0, 9),
    "RemoveAt":       lambda o: o.RemoveAt(0),
    "TryRemoveAt":    lambda o: o.TryRemoveAt(0),
    "Remove":         lambda o: o.Remove(1),
    "TryRemove":      lambda o: o.TryRemove(1),
    "RemoveRange":    lambda o: o.RemoveRange(0, 2),
    "TryRemoveRange": lambda o: o.TryRemoveRange(0, 2),
    "Move":           lambda o: o.Move(0, 2),
    "TryMove":        lambda o: o.TryMove(0, 2),
    "Swap":           lambda o: o.Swap(0, 2),
    "TrySwap":        lambda o: o.TrySwap(0, 2),
    "Clear":          lambda o: o.Clear()}

class _CaseBase:
    @abstractmethod
    def GetName(self) -> str: ...

    @abstractmethod
    def Create(self) -> Any: ...
class _Case[T](_CaseBase):
    """A concrete type and its factory."""

    def __init__(self, name: str, factory: Factory[T]) -> None:
        self.__name = name
        self.__factory = factory

    @final
    def GetName(self) -> str: return self.__name

    def Create(self) -> T: return self.__factory()

class _MutableCaseBase(_CaseBase):
    @abstractmethod
    def Mutate(self, items: IList[int]) -> object: ...
    @abstractmethod
    def Refuse(self, items: IList[int]) -> object: ...

    @abstractmethod
    def GetMutators(self, items: Any) -> ReadOnlyArray[tuple[str, Action[Any]]]: ...
class _MutableCase[T](_Case[T], _MutableCaseBase):
    """A mutable type, with a way to mutate it effectively and a way to be refused.

    'refuse' applies a mutation the type must reject: it is what checks C6, and its
    wording differs depending on whether the type is resizable or fixed-size.
    """

    def __init__(self, name: str, factory: Factory[T], mutate: Action[T], refuse: Action[T]) -> None:
        super().__init__(name, factory)

        self.__mutate: Action[T] = mutate
        self.__refuse: Action[T] = refuse

    @final
    def __Process(self, items: IList[int], action: Action[T]) -> object: return action(cast(T, items))

    @final
    def Mutate(self, items: IList[int]) -> object: return self.__Process(items, self.__mutate)
    @final
    def Refuse(self, items: IList[int]) -> object: return self.__Process(items, self.__refuse)
    
    def GetMutators(self, items: T) -> ReadOnlyArray[tuple[str, Action[IList[int]]]]:
        return tuple((n, f) for n, f in _MUTATORS.items() if callable(getattr(items, n, None)))

def _snapshot[T](items: ITuple[T]) -> ReadOnlyArray[T]:
    """Observable content, used to establish that a mutation actually took place.

    Generic over the element type: the selection stratum converts, so its benches read
    a tuple of str out of a source of int.
    """

    return tuple(items.GetAt(i) for i in range(items.GetCount()))

# Converting collections: TIn inside, TOut outside. S10 asks for the registration to reach
# the root across a conversion, which no projection form exercises — a converter is the one
# derivation that changes the element type rather than the order or the write surface.
class _ConvertingTuple(ConvertingTuple[int, str]):
    """Read-only converter over an inner tuple of ints."""

    def _Clone(self, items: Any) -> "_ConvertingTuple": return _ConvertingTuple(items)

    def _Convert(self, item: int) -> str: return str(item)

    def GetMutability(self) -> Mutability: return Mutability.ReadOnly
class _ConvertingList(ConvertingList[int, str]):
    """Two-way converter over an inner list of ints."""

    def _Clone(self, items: Any) -> "_ConvertingList": return _ConvertingList(items)

    def _Convert(self, item: int) -> str: return str(item)
    def _ConvertBack(self, item: str) -> int: return int(item)

    def GetMutability(self) -> Mutability: return Mutability.Mutable

# Depth at which the generation chain is attested. Addendum 5 §1 records fifty, measured
# out of tree; the figure is carried here so that the claim and its check are the same
# object.
_GENERATIONS: int = 50

# Derivation forms a type may expose. Each one is a second level between the root and
# the revocable, and the failure mode C7 targets is registration with the immediate
# parent rather than the root: one level works, two levels break.
_PROJECTIONS: ReadOnlyArray[str] = ("AsReversed", "AsReadOnly", "AsFixedSize")

def _projections(items: Any) -> list[tuple[str, Any]]:
    return [(n, getattr(items, n)()) for n in _PROJECTIONS if callable(getattr(items, n, None))]

def _projectionChains(items: Any, depth: int = 2) -> Generator[ReadOnlyArray[str]]:
    """The chains of one to depth projections that a collection exposes, each looked up on the form
    that the chain has reached."""

    for name, projection in _projections(items):
        yield (name,)

        if depth > 1:
            for chain in _projectionChains(projection, depth - 1): yield (name, *chain)

def _projectAlong(items: Any, chain: ReadOnlyArray[str]) -> Any:
    for name in chain: items = getattr(items, name)()

    return items

def _resizable(items: ICollection[int]) -> bool|None: return items.TryRemoveAt(99)
def _fixed(items: IWriteOnlyIndexable[int]) -> bool: return items.TrySetAt(99, 9)

# Abstraction stratum: own registry. ObjectModel stratum: registry routed to the
# source. The Abstract stratum is absent — its types are abstract, hence not
# instantiable; Selection has its own test class further down.
_IMMUTABLE: ReadOnlyArray[_CaseBase] = (
    _Case("Tuple",          lambda: Tuple[int](_createTuple())),
    _Case("EquatableTuple", lambda: _equatableSource()),
    _Case("HashableTuple",  lambda: _hashableSource()))

# ObjectModel.Collection is absent on purpose: it is abstract by design, and
# ObservableCollection is its concrete type. It does instantiate at runtime, for want
# of an abstractness constraint; pyright, for its part, rejects it.
_MUTABLE: ReadOnlyArray[_MutableCaseBase] = (
    _MutableCase("List",       _source,       lambda o: o.Add(9),      _resizable),
    _MutableCase("ListBuilder", _listBuilder, lambda o: o.Add(9),      _resizable),
    _MutableCase("SortedList", lambda: SortedList[int]([3, 1, 2]), lambda o: o.Add(9),      _resizable),
    _MutableCase("SortedListBuilder", _sortedListBuilder, lambda o: o.Add(9), _resizable),
    _MutableCase("SizedList",  _sizedList,                         lambda o: o.SetAt(0, 9), _resizable),
    _MutableCase("Array",      lambda: Array[int]([1, 2, 3]),      lambda o: o.SetAt(0, 9), _fixed),
    _MutableCase("ArrayList",  _arrayList,                         lambda o: o.SetAt(0, 9), _fixed),
    _MutableCase("ArrayCollection", lambda: ArrayCollection[int]([1, 2, 3]), lambda o: o.SetAt(0, 9), _fixed),
    _MutableCase("SizedArray", _sizedArray,                        lambda o: o.SetAt(0, 9), _fixed),
    _MutableCase("ObservableCollection", lambda: ObservableCollection[int](_source()), lambda o: o.Add(9), _resizable))

_ALL: ReadOnlyArray[_CaseBase] = _IMMUTABLE + _MUTABLE

def _revoked(view: ICountable) -> bool:
    try:
        view.GetCount()

        return False
    except DiscardedError: return True

def _countCookies() -> int:
    """Live revocation cookies. The type is private, so it is recognised by name rather
    than imported, to avoid depending on something outside the public API."""

    gc.collect()

    return sum(1 for o in gc.get_objects() if type(o).__name__ == "_RevocableViewCookie")

def _cookieType() -> Any:
    """The cookie type, resolved by name rather than imported: it is private, and this
    module keeps its imports to the public API."""

    import WinCopies.Collections.Extensions.Revocable as revocable

    return getattr(revocable, "_RevocableViewCookie")

@contextlib.contextmanager
def _counting() -> Generator[Function[int]]:
    """Counts the revocation cookies *constructed* inside the block.

    C4 forbids an allocation, which is a flow. A census of live cookies is a stock and
    cannot establish it: anything allocated and collected inside the window leaves the
    census unchanged. Nothing public reports a construction count, so the constructor is
    wrapped for the duration of the block and restored on the way out. It reaches past the
    public API, as the controls of this module do, and it is confined here.
    """

    count: int = 0
    cookie: Any = _cookieType()
    original: Any = cookie.__init__

    def counted(self: Any, *args: Any, **kwargs: Any) -> None:
        nonlocal count

        count += 1

        original(self, *args, **kwargs)

    cookie.__init__ = counted

    try: yield lambda: count
    finally: cookie.__init__ = original

def _subTest(test: unittest.TestCase, case: _MutableCaseBase, action: Callable[[_MutableCaseBase, _IList[int]], None]) -> None:
    with test.subTest(type = case.GetName()): action(case, cast(_IList[int], case.Create()))
def _subTestsOf(test: unittest.TestCase, cases: ReadOnlyArray[_MutableCaseBase], action: Callable[[_MutableCaseBase, _IList[int]], None]) -> None:
    for case in cases: _subTest(test, case, action)

# Every mutable case. Three benches once ran on _MUTABLE minus ArrayList, one open defect
# each, and each exclusion was paired with a named bench on that type: the named counterpart
# signals by turning into an unexpected success, an exclusion by name signals nothing and has
# to be lifted by hand. The three defects are closed, the exclusions and their counterparts
# are both gone, and no subset by name is left. The one subset that remains, below, is
# computed from what the types expose and its complement is asserted by a bench of its own —
# which is what makes it a fact about the family rather than the marker of an open defect.
def _subTests(test: unittest.TestCase, action: Callable[[_MutableCaseBase, _IList[int]], None]) -> None:
    _subTestsOf(test, _MUTABLE, action)

def _writableSlices() -> ReadOnlyArray[_MutableCaseBase]:
    """The cases whose slice offers a positional write, measured rather than listed: a type
    that gains or loses one is picked up here without anything to edit. The complement is
    asserted by TestSliceIndependence.test_one_type_alone_slices_without_a_write_surface."""

    return tuple(case for case in _MUTABLE if isinstance(case.Create().ToSlice(slice(0, 2)), IArray))

# The equatable and hashable subjects, enumerated by family. AsImmutable() promises a
# narrowed return type per family, and the unit of that promise is the family and not one
# representative: of the five equatable paths it was written for, three missed it and two kept
# it, and no single representative would have shown both.
def _equatableSubjects() -> ReadOnlyArray[_CaseBase]:
    """Every constructible IEquatableTuple, the circular ones over an immutable source and over a mutable
    one included."""

    def orderedSetTuple() -> IEquatableTuple[int]: return CreateOrderedSet(_createTuple()).AsTuple()
    def rotatable(source: IEquatableTuple[int]) -> RotatableEquatableTuple[int]: return RotatableEquatableTuple[int](CircularEquatableTuple[int](source, 0), 1)

    return (
        _Case("EquatableTuple",                           _equatableSource),
        _Case("EquatableTuple.AsReversed",                lambda: _equatableSource().AsReversed()),
        _Case("SelectionEquatableTuple",                  lambda: SelectionEquatableTuple[int, str](_equatableSource(), str)),
        _Case("SelectionEquatableTuple.AsReversed",       lambda: SelectionEquatableTuple[int, str](_equatableSource(), str).AsReversed()),
        _Case("OrderedSetTuple",                          lambda: CreateOrderedSet(_createTuple()).AsTuple()),
        _Case("OrderedSetTuple.AsReversed",               lambda: CreateOrderedSet(_createTuple()).AsTuple().AsReversed()),
        _Case("CircularEquatableTuple",                   lambda: CircularEquatableTuple[int](_equatableSource(), 1)),
        _Case("CircularEquatableTuple(OrderedSetTuple)",  lambda: CircularEquatableTuple[int](orderedSetTuple(), 1)),
        _Case("RotatableEquatableTuple",                  lambda: rotatable(_equatableSource())),
        _Case("RotatableEquatableTuple(OrderedSetTuple)", lambda: rotatable(orderedSetTuple())),
        _Case("RotatableEquatableTuple.AsCircular",       lambda: rotatable(_equatableSource()).AsCircular()),
        _Case("RotatableEquatableTuple.AsReversed",       lambda: rotatable(_equatableSource()).AsReversed()))

def _hashableSubjects() -> ReadOnlyArray[_CaseBase]:
    """Every constructible IHashableTuple, reversed, converting and circular forms included."""

    return (
        _Case("HashableTuple",                     _hashableSource),
        _Case("HashableTuple.AsReversed",          lambda: _hashableSource().AsReversed()),
        _Case("SelectionHashableTuple",            lambda: SelectionHashableTuple[int, str](_hashableSource(), str)),
        _Case("SelectionHashableTuple.AsReversed", lambda: SelectionHashableTuple[int, str](_hashableSource(), str).AsReversed()),
        _Case("CircularHashableTuple",             lambda: CircularHashableTuple[int](_hashableSource(), 1)),
        _Case("CircularHashableTuple.AsReversed",  lambda: CircularHashableTuple[int](_hashableSource(), 1).AsReversed()))

def _allocatesAView(subject: _ITuple[Any]) -> bool:
    """Whether AsImmutable() went through the revocable registry, read as a flow of cookie
    constructions and not as a census — the distinction _counting exists for. Takes a fresh
    subject each time, since a view is memoised after its first request."""

    with _counting() as count: subject.AsImmutable()

    return count() > 0

def _generationSubjects() -> ReadOnlyArray[tuple[str, Factory[Any], Action[Any]]]:
    """The mutable cases, and the circular types, each with a change that revokes its immutable views:
    the circular list changes through itself, and the rotatable tuples by their start, which alone
    can change them."""

    return (*((case.GetName(), case.Create, case.Mutate) for case in _MUTABLE),
            ("CircularList", lambda: CircularList[int](_source(), 1), lambda items: items.Add(9)),
            ("RotatableTuple", lambda: RotatableTuple[int](Tuple[int](_createTuple()), 1), lambda items: items.SetStart(2)),
            ("RotatableEquatableTuple", lambda: RotatableEquatableTuple[int](CircularEquatableTuple[int](_equatableSource(), 0), 1), lambda items: items.SetStart(2)))

class TestGenerationIdentity(unittest.TestCase):
    """C2 and C3: one generation, one instance; one mutation, a fresh generation."""

    def test_same_instance_within_a_generation(self) -> None:
        for case in _ALL:
            with self.subTest(type = case.GetName()):
                items = cast(ITuple[int], case.Create())

                self.assertIs(items.AsImmutable(), items.AsImmutable())

    def test_new_and_distinct_instance_after_mutation(self) -> None:
        def subTest(case: _MutableCaseBase, items: IList[int]) -> None:
            first: ITuple[int] = items.AsImmutable()
            
            case.Mutate(items)

            second: ITuple[int] = items.AsImmutable()

            self.assertIsNot(second, first)
            self.assertFalse(_revoked(second))

        _subTests(self, subTest)

    def test_generations_chain(self) -> None:
        """Revocation is not one-shot: every generation dies in turn."""

        def subTest(case: _MutableCaseBase, items: IList[int]) -> None:
            views: list[ITuple[int]] = []

            for _ in range(4):
                views.append(items.AsImmutable())

                case.Mutate(items)

            for index, view in enumerate(views):
                with self.subTest(generation = index): self.assertTrue(_revoked(view))

        _subTests(self, subTest)

    def test_the_chain_holds_at_fifty_generations(self) -> None:
        """The depth the dossier attests, brought into the repository.

        `test_generations_chain` establishes the shape on four generations, which is what
        T1 asks; the fifty of addendum 5 §1 were measured once, out of tree, and nothing
        in the harness said at what depth the chain still held. Depth is the axis on which
        a latch degrades without the shape changing — D-2 was exactly a two-position latch
        that looked right for one generation — so it is worth asserting rather than
        remembering.

        One type is enough here: the shape is already covered on every type above, and
        what this bench adds is depth, not breadth.
        """

        items: IList[int] = _source()
        views: list[ITuple[int]] = []

        for _ in range(_GENERATIONS):
            views.append(items.AsImmutable())

            items.Add(9)

        self.assertEqual(len(views), _GENERATIONS)

        revoked: int = sum(1 for view in views if _revoked(view))

        self.assertEqual(revoked, _GENERATIONS, f"{revoked} of {_GENERATIONS} generations were revoked")

    def test_every_projection_gives_a_new_generation_after_mutation(self) -> None:
        """C3 through every chain of one or two projections: once a change of the root has revoked the
        immutable view of a projection, the projection gives a new one, which reads it.

        Until 4786bbd1, a reversed tuple over a mutable source kept the first immutable view that it
        had given, and gave it back once revoked: the reversed form of the read-only view of the lists,
        of the arrays and of the circular list, and the reversed form of the rotatable tuples."""

        for name, create, change in _generationSubjects():
            for chain in _projectionChains(create()):
                with self.subTest(type = name, projection = ".".join(chain)):
                    items: Any = create()
                    projection: Any = _projectAlong(items, chain)
                    first: ITuple[int] = projection.AsImmutable()

                    change(items)

                    second: ITuple[int] = projection.AsImmutable()

                    self.assertIsNot(second, first)
                    self.assertFalse(_revoked(second))
                    self.assertEqual(_snapshot(second), _snapshot(projection))

class TestLazyCreation(unittest.TestCase):
    """C4: no revocable is allocated until one is asked for.

    Measured as a flow, since that is what C4 states. The stock — how many cookies are
    left standing afterwards — is a different property and lives in TestRegistryRetention.
    """

    def test_mutating_without_asking_allocates_nothing(self) -> None:
        def subTest(case: _MutableCaseBase, items: IList[int]) -> None:
            with _counting() as allocated:
                for _ in range(20): case.Mutate(items)

                self.assertEqual(allocated(), 0)

        _subTests(self, subTest)

    def test_the_counter_rejects_a_window_that_does_allocate(self) -> None:
        """The control at the level of the invariant: a window that violates C4 and whose
        allocations are all collected before it closes. A census returns the same figure
        for this window and for the conforming one; only the counter tells them apart, and
        that is the whole reason it is here."""

        items = _source()
        before: int = _countCookies()

        with _counting() as allocated:
            for _ in range(20):
                items.Add(9)

                view: ITuple[int] = items.AsImmutable()

                del view

            self.assertEqual(allocated(), 20)

        self.assertEqual(_countCookies(), before)

class TestRegistryRetention(unittest.TestCase):
    """D5, registry side: mutating without ever asking for a view leaves no cookie behind.

    This is what a census establishes, and it is not C4. Filed here under the invariant it
    does establish rather than under the one its previous name announced.
    """

    def test_mutating_without_asking_retains_no_cookie(self) -> None:
        def subTest(case: _MutableCaseBase, items: IList[int]) -> None:
            before: int = _countCookies()

            for _ in range(20): case.Mutate(items)

            self.assertEqual(_countCookies(), before)

        _subTests(self, subTest)

class TestWritePathCoverage(unittest.TestCase):
    """C5: one test per mutator, per type. The failure mode is the forgotten path, so a
    sample proves nothing — only exhaustiveness does."""

    def test_every_mutator_revokes(self) -> None:
        """The verdict follows the effect, not the intent: a mutator that refuses need not
        revoke — that is C6 — while one that writes must."""

        for case in _MUTABLE:
            for name, mutate in case.GetMutators(case.Create()):
                with self.subTest(type = case.GetName(), mutator = name):
                    items = cast(ITupleBase[int], case.Create())
                    view = items.AsImmutable()
                    before: ReadOnlyArray[int] = _snapshot(items)

                    try: mutate(items)
                    except Exception as error: self.skipTest(f"{name} does not apply to this type: {type(error).__name__}")

                    if _snapshot(items) == before: self.assertFalse(_revoked(view), f"{name} changed nothing yet revoked")
                    else: self.assertTrue(_revoked(view), f"{name} mutated the collection without revoking")

class TestIneffectiveMutation(unittest.TestCase):
    """C6: it is the effective mutation that revokes, not the attempt."""

    def test_a_refused_mutation_leaves_the_view_valid(self) -> None:
        def subTest(case: _MutableCaseBase, items: IList[int]) -> None:
            view = items.AsImmutable()
            before: ReadOnlyArray[int] = _snapshot(items)

            self.assertIsNot(case.Refuse(items), True)
            self.assertEqual(_snapshot(items), before)
            self.assertFalse(_revoked(view))

        _subTests(self, subTest)

def _project(test: unittest.TestCase, action: Callable[[_MutableCaseBase, IList[int], ITupleBase[int], ITuple[int]], None]) -> None:
    for case in _MUTABLE:
        for name, _ in _projections(case.Create()):
            with test.subTest(type = case.GetName(), projection = name):
                items: IList[int] = cast(IList[int], case.Create())
                projection: ITupleBase[int] = cast(ITupleBase[int], getattr(items, name)())

                action(case, items, projection, projection.AsImmutable())

class TestRootRegistration(unittest.TestCase):
    """C7 and C8: registration targets the root, and projections survive."""

    def test_mutating_the_source_revokes_a_view_taken_on_the_wrapper(self) -> None:
        source: _IList[int] = _source()
        items: IObservableCollection[int] = ObservableCollection[int](source)
        view: ITuple[int] = items.AsImmutable()

        self.assertIs(items.GetCollectionMonitors(), source.GetCollectionMonitors())

        source.Add(9)

        self.assertTrue(_revoked(view))

    def test_a_chain_two_deep_still_reaches_the_root(self) -> None:
        """C7 on every type and every derivation form it exposes. A revocable obtained
        from a projection must die when the root is mutated, not merely when the
        projection is."""

        def project(case: _MutableCaseBase, items: IList[int], _: ITupleBase[int], view: ITuple[int]) -> None:
            case.Mutate(items)

            self.assertTrue(_revoked(view))

        _project(self, project)

class TestProjectionsSurvive(unittest.TestCase):
    """C8: only the revocable dies. A projection is a view of the framework, not a
    dependant of the registry; invalidating it too would change the behaviour of a
    pre-existing type for reasons unrelated to immutability."""

    def test_the_projection_itself_survives_the_mutation(self) -> None:
        def project(case: _MutableCaseBase, items: IList[int], projection: ITupleBase[int], view: ITuple[int]) -> None:
            expected: int = items.GetCount()

            case.Mutate(items)

            self.assertTrue(_revoked(view))
            self.assertEqual(projection.GetCount(), items.GetCount())
            self.assertGreaterEqual(items.GetCount(), min(expected, 1))

        _project(self, project)

# The value the containment and search paths look for. Named rather than written twice: the
# bench compares what a path returns against what the content says it should, and the two
# sides have to be asking the same question for the comparison to mean anything.
_PROBE_VALUE: int = 1

def _readPaths(view: _ITuple[int]) -> dict[str, Function[Any]]:
    """The read surface D1 speaks of, shared by the two benches below.

    They are two halves of one statement: these paths answer while the view is alive, and
    they raise once it is revoked. Asserting only the second half would pass just as well
    on a path that never answers at all.

    The Python protocol surface is swept alongside the named one, and for the same reason it
    exists: a consumer reaches a view through len(), iteration and indexing without thinking
    about it, so a hole there would be the one nobody notices. An adversarial sweep of a
    revoked view found none — every path below refuses — but the finding deserves an assertion
    rather than a note, since one point of passage holds them all and a refactoring moves
    points of passage.

    Those paths go through AsSequence(), which is measured to be the view itself, so the
    object and the methods are the same ones a consumer reaches with len() or a subscript.
    What changes is the typing: ITuple does not statically promise Sized, Iterable, indexable
    or Reversible, and both checkers say so on the direct form. Reaching the surface through
    the API that declares it costs nothing at runtime and keeps the sweep type-clean.
    """

    return {"GetCount":       view.GetCount,
            "GetAt":          lambda: view.GetAt(0),
            "Contains":       lambda: view.Contains(_PROBE_VALUE),
            "TryGetValue":    lambda: view.TryGetValue(0).GetValue(),
            "FindFirstIndex": lambda: view.FindFirstIndex(_PROBE_VALUE),
            "len":            lambda: len(view.AsSequence()),
            "iteration":      lambda: list(view.AsIterable()),
            "getitem":        lambda: view.AsSequence()[0],
            "slice":          lambda: list(view.AsSequence()[0:2]),
            "in":             lambda: _PROBE_VALUE in view.AsSequence(),
            "reversed()":     lambda: list(reversed(view.AsSequence())),
            "bool()":         lambda: bool(view.AsSequence())}

class TestRevocationIsTotal(unittest.TestCase):
    """D1: every read raises. None returns stale content.

    Totality is not reached today: ==, != and hash() answer on a revoked view. They are
    left out of the sweep below and recorded in TestEqualityContract instead, so that the
    hole reads as a known defect rather than as a claim of totality that happens to pass.
    """

    def test_every_read_path_answers_before_revocation(self) -> None:
        """The control the bench below needs in order to mean anything.

        `test_every_read_path_raises` is satisfied by a path that raises for the wrong
        reason, or that cannot answer at all. D-33 was exactly that: `Contains` recursed
        without bound on ArrayList, and the sweep never saw it because it only ever ran
        against a revoked view, where revocation raised first. A read path has to be shown
        working before its refusal proves anything.

        The values are checked, not merely the absence of an exception: a path that
        answers wrongly would otherwise read as healthy.
        """

        expected: dict[str, Converter[ReadOnlyArray[int], Any]] = {
            "GetCount":       lambda content: len(content),
            "GetAt":          lambda content: content[0],
            "Contains":       lambda content: _PROBE_VALUE in content,
            "TryGetValue":    lambda content: content[0],
            "FindFirstIndex": lambda content: content.index(_PROBE_VALUE),
            "len":            lambda content: len(content),
            "iteration":      lambda content: list(content),
            "getitem":        lambda content: content[0],
            "slice":          lambda content: list(content[0:2]),
            "in":             lambda content: _PROBE_VALUE in content,
            "reversed()":     lambda content: list(reversed(content)),
            "bool()":         lambda content: bool(content)}

        for case in _ALL:
            items = cast(_ITuple[int], case.Create())
            content: ReadOnlyArray[int] = _snapshot(items)
            view: _ITuple[int] = items.AsImmutable()

            for name, read in _readPaths(view).items():
                with self.subTest(type = case.GetName(), read = name):
                    self.assertEqual(read(), expected[name](content))

    def test_a_read_path_reports_an_absent_value_as_absent(self) -> None:
        """The other half of D-33's lesson, and the more dangerous one.

        The correction that suggests itself for a containment test is to delegate to the
        inner container, which on the array strata holds boxes rather than values: it
        answers False for everything, present or not. That trades a loud failure for a
        silent wrong answer, so the absent case is asserted alongside the present one.
        """

        for case in _ALL:
            items = cast(_ITuple[int], case.Create())
            absent: int = max(_snapshot(items)) + 1
            view: _ITuple[int] = items.AsImmutable()

            with self.subTest(type = case.GetName()):
                self.assertTrue(view.Contains(_snapshot(items)[0]))
                self.assertFalse(view.Contains(absent))

    def test_every_read_path_raises(self) -> None:
        for case in _MUTABLE:
            items: _IList[int] = cast(_IList[int], case.Create())
            view: _ITuple[int] = items.AsImmutable()

            case.Mutate(items)

            for name, read in _readPaths(view).items():
                with self.subTest(type = case.GetName(), read = name): self.assertRaises(DiscardedError, read)

    def test_the_error_names_the_cause(self) -> None:
        """A consumer must be able to tell invalidation from disposal."""

        items: IList[int] = _source()
        view: ITuple[int] = items.AsImmutable()

        items.Add(9)

        with self.assertRaises(InvalidatedError) as caught: view.GetCount()

        self.assertEqual(caught.exception.GetDiscardReason(), DiscardReason.Invalidated)

def _revocableEquatableView() -> tuple[IEquatableTuple[int], Action[Any]]:
    """An equatable view that can actually be revoked, with the mutation that revokes it.

    The ordered set's tuple is the only equatable subject in reach whose source is mutable:
    EquatableTuple and HashableTuple are both ReadOnly over a ReadOnly source, so their views
    are never revoked and could not carry a bench about revocation at all.
    """

    items = CreateOrderedSet(_createTuple())

    return (items.AsTuple().AsImmutable(), lambda _: items.Add(9))

class TestEqualityContract(unittest.TestCase):
    """D-31 and D-32, and what became of them.

    D-32 is closed. A view used to compare by identity where its subject compared by content,
    and to hand out object.__hash__ where its subject refused to be hashed — one view class
    served every subject, so what the subject decided was neither carried nor withheld
    faithfully. Two concrete view classes closed both halves, and the two benches that
    recorded them are now ordinary green benches.

    D-31 is closed for the equatable family and deliberately open for the plain one. An
    equatable view refuses equality once revoked, because its Equals goes through the same
    guard as every other read. A plain view has no equality of its own: it falls back to
    object, which compares by identity and hashes by address, and neither touches the guard.
    That is an exclusion by omission, not by choice — the design rule gives a plain view no
    equality to refuse — so the second bench asserts the exclusion rather than wishing it
    away. It turns red the day a plain view acquires an equality, which is when the question
    would need answering again.

    The symmetrical bench on hashing is absent on purpose: an equatable view is unhashable
    before revocation as well as after, so "hashing raises once revoked" would pass without
    measuring revocation at all. Measured, not assumed.
    """

    def test_a_revoked_equatable_view_refuses_equality(self) -> None:
        """D-31 for the family that has an equality to refuse.

        Both halves are asserted. A bench that only checks the refusal passes just as well on
        a view whose equality never answered in the first place — the lesson of D-33, applied
        here to the one read path the revocation sweep cannot reach, since it lives on the
        type rather than on the guard.
        """

        view, revoke = _revocableEquatableView()
        other, _ = _revocableEquatableView()

        self.assertEqual(view, other)

        revoke(None)

        self.assertRaises(DiscardedError, lambda: view == other)
        self.assertRaises(DiscardedError, lambda: view.Equals(other))

    def test_a_plain_view_is_excluded_from_the_equality_contract(self) -> None:
        """The exclusion, asserted rather than wished away — the counterpart of the bench
        above and the record of what D-31 leaves open.

        A plain view inherits object's equality and hashing, so a revoked one still answers
        both: identity remains well defined once the content is gone. These assertions are
        what makes the omission visible, and what turns red the day a plain view is given an
        equality of its own — at which point it owes the refusal too.
        """

        items: IList[int] = _source()
        view: ITuple[int] = items.AsImmutable()
        other: ITuple[int] = _source().AsImmutable()

        items.Add(9)

        self.assertTrue(_revoked(view), "the view must be revoked here, or the two assertions below mean nothing")
        self.assertFalse(view == other)
        self.assertIsInstance(hash(view), int)

    def test_a_view_carries_the_equality_of_its_subject(self) -> None:
        """D-32: the subject compares by content, and so must its view, or AsImmutable()
        returns something that is not substitutable for what it exposes. Was an expected
        failure while one view class served every subject."""

        subject: IEquatableTuple[int] = _equatableSource()
        other: IEquatableTuple[int] = _equatableSource()

        self.assertTrue(subject.Equals(other))
        self.assertEqual(subject.AsImmutable(), other.AsImmutable())

    def test_a_view_does_not_grant_a_hashability_its_subject_refuses(self) -> None:
        """D-32, the other way round: EquatableTuple is deliberately unhashable, so a type
        that cannot be a key must not have a view that can."""

        subject: IEquatableTuple[int] = _equatableSource()

        self.assertRaises(TypeError, lambda: hash(subject))
        self.assertRaises(TypeError, lambda: hash(subject.AsImmutable()))

# The views whose reading differs from what lies beneath them: in reverse, from another start, or
# converted. Each comes with what it reads and with the content of the tuple at the bottom. The
# circular tuples read _ROTATED from its index 1, that is (1, 2, 3).
type _ReadingView = tuple[str, Factory[IEquatableTuple[Any]], ReadOnlyArray[Any], ReadOnlyArray[Any]]

_ROTATED: ReadOnlyArray[int] = (3, 1, 2)

def _readingViews() -> ReadOnlyArray[_ReadingView]:
    """The circular tuples of Abstraction/Circular.py, which 2cc5507 corrected as well, were absent:
    pyright and mypy held both abstract. 6773f581 removed the module."""

    return (
        ("EquatableTuple.AsReversed",  lambda: _equatableSource().AsReversed(),                               (3, 2, 1),       _createTuple()),
        ("HashableTuple.AsReversed",   lambda: _hashableSource().AsReversed(),                                (3, 2, 1),       _createTuple()),
        ("OrderedSetTuple.AsReversed", lambda: CreateOrderedSet(_createTuple()).AsTuple().AsReversed(),       (3, 2, 1),       _createTuple()),
        ("CircularEquatableTuple",     lambda: CircularEquatableTuple[int](EquatableTuple[int](_ROTATED), 1), _createTuple(),  _ROTATED),
        ("CircularHashableTuple",      lambda: CircularHashableTuple[int](HashableTuple[int](_ROTATED), 1),   _createTuple(),  _ROTATED),
        ("SelectionEquatableTuple",    lambda: SelectionEquatableTuple[int, str](_equatableSource(), str),    ("1", "2", "3"), _createTuple()),
        ("SelectionHashableTuple",     lambda: SelectionHashableTuple[int, str](_hashableSource(), str),      ("1", "2", "3"), _createTuple()))

class TestATupleComparesWhatItReads(unittest.TestCase):
    """D-95, D-97, D-98, D-102 and D-103, closed together by 2cc5507 under the rule the sources keep
    (4.5 §1): an equatable or hashable tuple compares by content, in the order it reads, and a
    hashable one hashes as it compares. The views did not keep it. The reversed tuples handed both
    to their source, so that a reversed view was unequal to itself, equal to its source, and hashed
    as its source (D-97, D-98). The circular tuples compared by identity and hashed their source's
    order (D-102). The converting tuples compared and hashed their source's values (D-103). And the
    ordered set's reversed tuple handed the comparison to the other side, which recursed between two
    of them (D-95). The equality was asymmetric besides: a source compared with a view reads the
    view, and answered True where the view, answering for its source, said False.

    Nothing measured it. TestEqualityContract compares sources and the immutable views of direct
    subjects, which read as their source does, so a delegation answers it rightly. These benches
    compare each view with itself, with a twin, and with plain tuples of what it reads and of what
    lies beneath it."""

    def test_a_view_is_equal_to_itself_to_its_twin_and_to_what_it_reads(self) -> None:
        for name, create, reads, _ in _readingViews():
            with self.subTest(view = name):
                view: IEquatableTuple[Any] = create()
                plain: IEquatableTuple[Any] = EquatableTuple[Any](reads)

                self.assertTrue(view.Equals(view), f"{name} is not equal to itself")
                self.assertTrue(view.Equals(create()), f"{name} is not equal to its twin")
                self.assertTrue(view.Equals(plain), f"{name} is not equal to a tuple of what it reads, {reads}")
                self.assertTrue(plain.Equals(view), f"a tuple of what {name} reads is not equal to it")
                self.assertTrue(view == plain, f"{name} == a tuple of what it reads answers otherwise than Equals")

    def test_a_view_is_not_equal_to_what_lies_beneath_it(self) -> None:
        """What a view reads differs from what lies beneath it, in order or in value, so a view that
        answers for its source is equal to the one and not to the other."""

        for name, create, _, beneath in _readingViews():
            with self.subTest(view = name):
                view: IEquatableTuple[Any] = create()
                plain: IEquatableTuple[Any] = EquatableTuple[Any](beneath)

                self.assertFalse(view.Equals(plain), f"{name} is equal to a tuple of what lies beneath it, {beneath}")
                self.assertFalse(plain.Equals(view), f"a tuple of what lies beneath {name} is equal to it")

    def test_a_hashable_view_hashes_what_it_reads(self) -> None:
        """The hash follows the equality: a hashable view hashes as a HashableTuple of what it reads.
        The hashable views are the IHashableTuple ones of the table, measured rather than listed."""

        hashable: int = 0

        for name, create, reads, _ in _readingViews():
            view: IEquatableTuple[Any] = create()

            if isinstance(view, IHashableTuple):
                hashable += 1

                with self.subTest(view = name): self.assertEqual(hash(view), hash(HashableTuple[Any](reads)), f"{name} does not hash as a tuple of what it reads, {reads}")

        self.assertGreater(hashable, 0, "no view of the table is hashable, and this bench measured nothing")

    def test_the_reversed_tuple_of_an_ordered_set_compares_its_own_order(self) -> None:
        """D-95 in its own terms. The ordered set's tuples compare with Python sequences too, which an
        EquatableTuple does not (4.10 §5), and that is where the reversed one answered with its
        source's order: it was equal to [1, 2, 3] and not to [3, 2, 1]. Against another tuple it
        handed the comparison to the other side, and two reversed tuples handed it to each other
        until the stack ran out."""

        direct: IEquatableTuple[int] = CreateOrderedSet(_createTuple()).AsTuple()
        view: IEquatableTuple[int] = direct.AsReversed()
        twin: IEquatableTuple[int] = CreateOrderedSet(_createTuple()).AsTuple().AsReversed()

        for other, value, expected in (("[3, 2, 1]",              [3, 2, 1], True),
                                       ("[1, 2, 3]",              [1, 2, 3], False),
                                       ("the direct tuple",       direct,    False),
                                       ("another reversed tuple", twin,      True)):
            with self.subTest(other = other): self.assertIs(view.Equals(value), expected, f"the reversed tuple against {other}")

        self.assertFalse(direct.Equals(view), "the direct tuple is equal to its reverse")

class TestTheTupleEqualityBenchesCanFail(unittest.TestCase):
    """The benches of 2cc5507, run against each view's equality as it stood before: green on the
    intact tree, red on the rebuilt one. Each defect is rebuilt alone, on the class that carries the
    methods: the reversed classes are private and reached through the objects, as Mapping.py reaches
    them, the circular and converting ones by their public names. For each class it rebuilds, a
    control reruns the one bench that names its defect; each bench is rerun by one control at least."""

    __ITSELF: str = "test_a_view_is_equal_to_itself_to_its_twin_and_to_what_it_reads"
    __BENEATH: str = "test_a_view_is_not_equal_to_what_lies_beneath_it"
    __HASH: str = "test_a_hashable_view_hashes_what_it_reads"

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, target: Any, rebuilt: dict[str, Any]) -> None:
        self.assertEqual(_fallen(_runBenches(((bench, name),))), 0, f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, **rebuilt): broken: unittest.TestResult = _runBenches(((bench, name),))

        self.assertGreater(_fallen(broken), 0, f"{name} did not fall on the rebuilt defect")

    def __assertEachFalls(self, rows: ReadOnlyArray[tuple[Any, dict[str, Any], str]]) -> None:
        for target, rebuilt, name in rows:
            with self.subTest(target = target.__qualname__): self.__assertFalls(TestATupleComparesWhatItReads, name, target, rebuilt)

    def test_the_ordered_set_bench_falls_when_the_reversed_tuple_hands_the_comparison_over(self) -> None:
        """As before 2cc5507, D-95: the ordered set's reversed tuple, which carries Equals, handed a
        tuple to the other side's equality and compared anything else with its direct tuple."""

        def handing(self: Any, item: object) -> Any: return item is self or item == self if isinstance(item, IEquatableTuple) else self._Equals(self._GetContainer(), item)

        self.__assertFalls(TestATupleComparesWhatItReads, "test_the_reversed_tuple_of_an_ordered_set_compares_its_own_order",
                           type(CreateOrderedSet(_createTuple()).AsTuple().AsReversed()), {"Equals": handing})

    def test_the_benches_fall_when_a_reversed_tuple_answers_for_its_source(self) -> None:
        """As before 2cc5507, D-98 and D-97: the reversed equatable tuple handed Equals to its source,
        and was not equal to itself; the reversed hashable tuple handed Equals and Hash, and hashed as
        its source. Each class carries what it handed."""

        def handed(self: Any, item: object) -> Any: return self._GetContainer().Equals(item)
        def handedHash(self: Any) -> Any: return self._GetContainer().Hash()

        self.__assertEachFalls(((type(_equatableSource().AsReversed()), {"Equals": handed},                     self.__ITSELF),
                                (type(_hashableSource().AsReversed()),  {"Equals": handed, "Hash": handedHash}, self.__HASH)))

    def test_the_benches_fall_when_a_circular_tuple_compares_by_identity(self) -> None:
        """As before 2cc5507, D-102: the circular tuples, which carry their equality, compared by
        identity, and the hashable one hashed its source."""

        def identical(self: Any, item: object) -> Any: return self is item
        def handedHash(self: Any) -> Any: return self._GetContainer().Hash()

        self.__assertEachFalls(((CircularEquatableTuple, {"Equals": identical},                     self.__ITSELF),
                                (CircularHashableTuple,  {"Equals": identical, "Hash": handedHash}, self.__HASH)))

    def test_the_benches_fall_when_a_converting_tuple_answers_with_its_source_values(self) -> None:
        """As before 2cc5507, D-103: the converting tuples handed Equals, and the hashable one Hash, to
        the tuple they convert. The Abstract stratum's EquatableTuple and HashableTuple carry them,
        and the Selection ones derive from these."""

        def handed(self: Any, item: object) -> Any: return self is item or self._GetContainer().Equals(item)
        def handedHash(self: Any) -> Any: return self._GetContainer().Hash()

        self.__assertEachFalls(((ConvertingEquatableTuple, {"Equals": handed},                     self.__BENEATH),
                                (ConvertingHashableTuple,  {"Equals": handed, "Hash": handedHash}, self.__HASH)))

class TestImmutableViewTyping(unittest.TestCase):
    """AsImmutable() promises a narrowed return type per family, and the promise is now kept.

    It was not when this class was written. The revocable view had a single concrete class, so
    the narrowed overloads of CreateRevocableView could not be honoured whatever they
    declared, and neither checker saw it: on a minimal probe of the same shape — overloads
    from narrowest to widest, an implementation returning the union and constructing only the
    widest class — pyright 1.1.414 and mypy 2.3.1, both strict, reported nothing. Nothing in
    the suite read the returned type either, which is how a green suite sat on top of it.

    Two concrete views and a runtime dispatch closed it. The benches are kept as they are: the
    promise is held by a class choice made at one point in the code, and a class choice is
    exactly what a refactoring moves without noticing.

    The hashable family is held differently — by construction rather than by care.
    IHashableTuple declares AsImmutable @final and answers with itself, so there is no view to
    be wrong about, and the overload that once promised one is gone. While an override of that
    @final stood, the hashable path through Selection returned a revocable view under an
    IHashableTuple signature; the first two benches keep that from coming back.
    """

    def test_a_hashable_subject_is_its_own_immutable_view(self) -> None:
        """A hashable tuple cannot mutate — it is part of the contract — so it is already its
        own immutable view. Four paths, the two the removed override went through included."""

        for case in _hashableSubjects():
            with self.subTest(type = case.GetName()):
                subject: IHashableTuple[Any] = case.Create()

                self.assertIs(subject.AsImmutable(), subject)

    def test_a_hashable_subject_allocates_no_view(self) -> None:
        """The same contract read as a cost instead of a type. An override returning something
        of the right type but allocating to get there would pass the bench above and fall
        here, which is why both are kept."""

        for case in _hashableSubjects():
            with self.subTest(type = case.GetName()):
                self.assertFalse(_allocatesAView(case.Create()))

    def test_an_equatable_subject_gets_an_equatable_view(self) -> None:
        """The promise itself, asserted as the enumeration of the paths that break it so that
        a failure names them instead of stopping at the first. It was an expected failure
        until the equatable view became a class of its own."""

        self.assertEqual(tuple(case.GetName() for case in _equatableSubjects() if not isinstance(case.Create().AsImmutable(), IEquatableTuple)), ())

    def test_an_equatable_view_is_allocated_exactly_when_it_is_not_the_subject_itself(self) -> None:
        """What replaced the perimeter bench this class used to carry.

        That one asserted the defect's extent — the type was missed exactly where the registry
        allocated — and it was written to fall when the fix landed. It did. The dichotomy it
        measured is still the useful one, read the other way round: a subject either answers
        with itself and allocates nothing, or hands out a view the registry allocated, never
        both. An allocation that produced the subject itself, or a self-answer that allocated
        on the way, would each be a leak this catches.

        Until 6773f581, allocating was *not* the same as the subject being mutable: two of the
        six subjects were already immutable and allocated anyway, since the optional optimisation
        of the design rule did not reach the direct equatable tuples. It now reaches every subject,
        and the bench that follows asserts it.
        """

        for case in _equatableSubjects():
            with self.subTest(type = case.GetName()):
                subject: _ITuple[Any] = case.Create()
                view: _ITuple[Any] = subject.AsImmutable()

                self.assertEqual(view is subject, not _allocatesAView(case.Create()))
                self.assertIsInstance(view, IEquatableTuple)

    def test_a_subject_is_its_own_immutable_view_exactly_when_it_is_immutable(self) -> None:
        """A subject that nothing can change has nothing to revoke. Since 6773f581, a tuple that is
        immutable at its construction builds neither registries nor a view monitor: it is its own
        immutable view, gives the default collection monitors, in place of None since c16b5eb2, and
        allocates no view, while a subject that can change has monitors of its own, or those of what
        it reads (Immuabilité 6.6 §1). Until 6773f581, the direct equatable tuples and the circular
        tuples over an immutable source allocated a view, and every immutable subject but the
        immutable tuples had built its collection monitors."""

        for case in _immutabilitySubjects():
            with self.subTest(type = case.GetName()):
                subject: _ITuple[Any] = case.Create()
                immutable: bool = subject.IsImmutable()

                self.assertEqual(subject.AsImmutable() is subject, immutable)
                self.assertEqual(subject.GetCollectionMonitors() is _GetCollectionMonitors(), immutable)
                self.assertEqual(_allocatesAView(case.Create()), not immutable)

    def test_the_collection_monitors_of_an_immutable_subject_do_nothing(self) -> None:
        """An immutable subject gives default collection monitors (c16b5eb2): a monitor registered in them
        receives no activation object, and its registration is removed without effect; the subject is its
        own view there, and an enumerator that they create reads its items."""

        count: int = 0

        for case in _immutabilitySubjects():
            subject: _ITuple[Any] = case.Create()

            if not subject.IsImmutable(): continue

            count += 1

            with self.subTest(type = case.GetName()):
                monitors: ICollectionMonitors = subject.GetCollectionMonitors()
                monitor: _Registered = _Registered()

                monitors.RegisterMonitor(monitor).Remove()

                self.assertFalse(monitor.WasActivable(), "the monitors of an immutable subject registered a monitor")
                self.assertIs(monitors.GetRevocableViewMonitor().CreateRevocableView(subject), subject)
                self.assertEqual(tuple(AsIterator(monitors.GetEnumeratorMonitor().CreateEnumerator(subject))), tuple(subject.AsIterable()))

        self.assertGreater(count, 0)

    def test_a_subject_that_rotates_is_not_immutable(self) -> None:
        """D-116: the circular tuples said they were immutable while SetStart rotated them. The benches
        above never rotate a tuple, so the circular family passed them whatever it declared: a rotatable
        tuple said to be immutable is its own immutable view, consistently (Circular 1 §2). This one
        rotates every equatable and hashable subject that can rotate, and asserts that the rotation
        revokes the immutable view that the subject gave before it."""

        rotating: int = 0

        for case in (*_equatableSubjects(), *_hashableSubjects()):
            subject: _ITuple[Any] = case.Create()

            if not isinstance(subject, IRotatableTuple): continue

            rotating += 1

            with self.subTest(type = case.GetName()):
                rotatable: IRotatableTuple[Any] = subject
                view: _ITuple[Any] = rotatable.AsImmutable()

                self.assertFalse(rotatable.IsImmutable())

                rotatable.SetStart(2)

                self.assertTrue(_revoked(view))

        self.assertGreater(rotating, 0, "no subject rotates")

    def test_a_tuple_that_stops_being_immutable_without_a_view_monitor_raises(self) -> None:
        """The contract of ITupleBase._GetCollectionViewMonitor: a tuple without a view monitor is its
        own immutable view only as long as it is immutable. An implementation whose tuple stops being
        immutable after it gave no monitor breaks it, and AsImmutable, which can then neither return the
        tuple nor get a view, raises NotSupportedError, through GetImmutableView since e125764b. The
        break is simulated on every immutable subject that relies on its view monitor, by making
        IsImmutable answer False once the subject is built. The hashable tuples are their own immutable
        view whatever IsImmutable answers, and the reversed forms decide at their construction, so
        neither relies on a view monitor."""

        import WinCopies.Collections.Extensions.Collection as collection

        def mutable(self: Any) -> bool: return False

        relying: int = 0

        for case in _immutabilitySubjects():
            subject: _ITuple[Any] = case.Create()

            if not subject.IsImmutable() or not isinstance(subject, collection.ITupleBase) or isinstance(subject, IHashableTuple): continue

            relying += 1

            with self.subTest(type = case.GetName()):
                self.assertIsNone(getattr(subject, "_GetCollectionViewMonitor")())

                with mock.patch.object(type(subject), "IsImmutable", mutable), self.assertRaises(NotSupportedError): subject.AsImmutable()

        self.assertGreater(relying, 0, "no subject relies on its view monitor")

def _immutabilitySubjects() -> ReadOnlyArray[_CaseBase]:
    """Every case of the harness, every equatable and hashable subject, the circular ones included, and
    the other circular tuples over an immutable source and over a mutable one, each with its reversed
    form."""

    circular: ReadOnlyArray[_CaseBase] = (
        _Case("CircularTuple(Tuple)",  lambda: CircularTuple[int](Tuple[int](_createTuple()), 1)),
        _Case("CircularTuple(List)",   lambda: CircularTuple[int](_source(), 1)),
        _Case("RotatableTuple(Tuple)", lambda: RotatableTuple[int](Tuple[int](_createTuple()), 1)))
    cases: ReadOnlyArray[_CaseBase] = (*_ALL, *_equatableSubjects(), *_hashableSubjects(), *circular)

    def reversedForm(case: _CaseBase) -> _CaseBase: return _Case(f"{case.GetName()}.AsReversed()", lambda: case.Create().AsReversed())

    return (*cases, *(reversedForm(case) for case in cases))

class _Registered(Abstract, IActivatableMonitor):
    """A monitor that records whether it received an activation object, as a monitor does at its registration."""

    def __init__(self) -> None:
        super().__init__()

        self.__activable: bool = False

    def _SetActivationObject(self, activationObject: IActivationObject) -> None: self.__activable = True

    def WasActivable(self) -> bool: return self.__activable

    def IsActive(self) -> bool: return False
    def InvalidateObjects(self) -> None: pass

def _immutableViewSubjects() -> ReadOnlyArray[_CaseBase]:
    """Every case of the harness, plus the ordered set's tuple.

    That tuple is not in _ALL — it is not an indexable collection in its own right — but it is
    a subject of AsImmutable all the same, and it is where D-39 lived. A property that holds
    of every subject is enumerated over every subject, not over the ones that happen to be
    listed for other reasons.
    """

    return _ALL + (_Case("OrderedSetTuple", lambda: CreateOrderedSet(_createTuple()).AsTuple()),)

class TestImmutableViewContent(unittest.TestCase):
    """D-39: a subject's immutable view shows the subject's content.

    The ordered set's tuple delegated AsImmutable to its container instead of taking itself as
    the subject. On a reversed form that meant the view carried the direct order — (1, 2, 3)
    where the subject read (3, 2, 1) — silently, and out of reach of any type check: the
    declared return type was merely too wide, while the content was plainly wrong.

    Giving the class its own equatable view monitor fixed both at once, which is why this
    bench sits beside TestImmutableViewTyping rather than inside it. The type was the symptom;
    the subject was the cause, and a bench on the symptom would not have found it.

    Measured as local when it was found — one case in twenty-two — but the property is
    universal, so the enumeration is too.
    """

    def test_an_immutable_view_carries_the_content_of_its_subject(self) -> None:
        """One fresh collection per form: a view is memoised on first request, so reusing the
        subject would let the direct form's view answer for the reversed one's."""

        def assertCarries(subject: _ITuple[Any]) -> None:
            self.assertEqual(_snapshot(subject.AsImmutable()), _snapshot(subject))

        for case in _immutableViewSubjects():
            with self.subTest(type = case.GetName()):
                with self.subTest(form = "direct"):   assertCarries(case.Create())
                with self.subTest(form = "reversed"): assertCarries(case.Create().AsReversed())

class TestRepresentationDegrades(unittest.TestCase):
    """D2: ToString() and repr() do not raise — they are called once something has
    already gone wrong — and they do not leak the content."""

    def test_representation_does_not_raise_and_does_not_leak(self) -> None:
        """Both contents are checked for, and neither is spelled out.

        Looking for one literal string misses whichever type no longer contains it: on the
        four types whose witness mutation is SetAt(0, 9), the content stops being 1, 2, 3
        and the assertion cannot bite. A leak has two shapes anyway — handing out the
        snapshot the view was given, or reading through to what the collection now holds —
        so both are built from the collection itself.
        """

        def subTest(case: _MutableCaseBase, items: _IList[int]) -> None:
            before: ReadOnlyArray[int] = _snapshot(items)
            view: _ITuple[int] = items.AsImmutable()

            case.Mutate(items)

            contents: ReadOnlyArray[str] = tuple(", ".join(str(value) for value in content)
                                                    for content in (before, _snapshot(items)) if content)

            for text in (view.ToString(), repr(view)):
                self.assertIsInstance(text, str)

                for content in contents:
                    with self.subTest(content = content): self.assertNotIn(content, text)

        _subTests(self, subTest)

# The representatives of each family of sequences, with what each one renders: its items as it reads
# them, by repr, separated by ", ", between the delimiters of its mutability -- (...) when it is
# read-only, [...] otherwise. 4.7 §2 measured that rule on seventy sequences; one or two per family
# keep every site of the mechanism under a bench, and the Tuple and ArrayList rows are the sources
# that rendered something else.
def _renderedSequences() -> ReadOnlyArray[tuple[str, str, Function[Any], str]]:
    converters: Converters[int, str] = Converters[int, str](str, int)

    return (
        ("direct",      "List",                              _source,                                                              "[1, 2, 3]"),
        ("direct",      "ArrayList",                         _arrayList,                                                           "[1, 2, 3]"),
        ("direct",      "Tuple over a list",                 lambda: Tuple[int]([1, 2, 3]),                                        "(1, 2, 3)"),
        ("direct",      "EquatableTuple",                    _equatableSource,                                                     "(1, 2, 3)"),
        ("direct",      "ObservableCollection",              lambda: ObservableCollection[int](_source()),                         "[1, 2, 3]"),
        ("direct",      "an empty Tuple",                    lambda: Tuple[int]([]),                                               "()"),
        ("reversed",    "List.AsReversed()",                 lambda: _source().AsReversed(),                                       "[3, 2, 1]"),
        ("reversed",    "Tuple.AsReversed()",                lambda: Tuple[int]([1, 2, 3]).AsReversed(),                           "(3, 2, 1)"),
        ("reversed",    "ArrayList.AsReversed()",            lambda: _arrayList().AsReversed(),                                    "[3, 2, 1]"),
        ("read-only",   "List.AsReadOnly()",                 lambda: _source().AsReadOnly(),                                       "(1, 2, 3)"),
        ("read-only",   "ObservableCollection.AsReadOnly()", lambda: ObservableCollection[int](_source()).AsReadOnly(),            "(1, 2, 3)"),
        ("fixed size",  "List.AsFixedSize()",                lambda: _source().AsFixedSize(),                                      "[1, 2, 3]"),
        ("fixed size",  "ObservableCollection.AsFixedSize()", lambda: ObservableCollection[int](_source()).AsFixedSize(),          "[1, 2, 3]"),
        ("immutable",   "List.AsImmutable()",                lambda: _source().AsImmutable(),                                      "(1, 2, 3)"),
        ("immutable",   "List.AsImmutable().AsReversed()",   lambda: _source().AsImmutable().AsReversed(),                         "(3, 2, 1)"),
        ("conversion",  "SelectionTuple",                    lambda: SelectionTuple[int, str](Tuple[int]([1, 2, 3]), str),         "('1', '2', '3')"),
        ("conversion",  "SelectionList",                     lambda: SelectionList[int, str](_source(), converters),               "['1', '2', '3']"),
        ("conversion",  "SelectionList.AsReversed()",        lambda: SelectionList[int, str](_source(), converters).AsReversed(),  "['3', '2', '1']"),
        ("ordered set", "AsTuple()",                         lambda: CreateOrderedSet(_createTuple()).AsTuple(),                   "(1, 2, 3)"),
        ("ordered set", "AsTuple().AsReversed()",            lambda: CreateOrderedSet(_createTuple()).AsTuple().AsReversed(),      "(3, 2, 1)"),
        ("ordered set", "AsList()",                          lambda: CreateOrderedSet(_createTuple()).AsList(),                    "[1, 2, 3]"),
        ("circular",    "CircularList",                      lambda: CircularList[int](List[int]([2, 0, 1]), 1),                   "[0, 1, 2]"),
        ("circular",    "CircularList.AsReversed()",         lambda: CircularList[int](List[int]([2, 0, 1]), 1).AsReversed(),      "[2, 1, 0]"),
        ("circular",    "CircularTuple",                     lambda: CircularTuple[int](Tuple[int]([2, 0, 1]), 1),                 "(0, 1, 2)"),
        ("circular",    "RotatableTuple",                    lambda: RotatableTuple[int](Tuple[int]([2, 0, 1]), 1),                "[0, 1, 2]"),
        ("circular",    "RotatableTuple.AsCircular()",       lambda: RotatableTuple[int](Tuple[int]([2, 0, 1]), 1).AsCircular(),   "(0, 1, 2)"),
        ("circular",    "RotatableList.AsReadOnly()",        lambda: RotatableList[int](List[int]([2, 0, 1]), 1).AsReadOnly(),     "(0, 1, 2)"),
        ("circular",    "CircularList of 'a' and None",      lambda: CircularList[object](List[object](["a", None]), 0),           "['a', None]"))

# The sequences of the rendering bench that a bench can build on any items, read-only and mutable.
def _renderedSmallSequences() -> ReadOnlyArray[tuple[str, Converter[ReadOnlyArray[Any], Any]]]:
    return (
        ("Tuple over a list",               lambda items: Tuple[Any](list(items))),
        ("EquatableTuple",                  lambda items: EquatableTuple[Any](items)),
        ("ImmutableTuple",                  lambda items: CreateImmutableTuple(items)),
        ("ImmutableTuple.AsReversed()",     lambda items: CreateImmutableTuple(items).AsReversed()),
        ("List",                            lambda items: List[Any](list(items))),
        ("List.AsReversed()",               lambda items: List[Any](list(items)).AsReversed()),
        ("List.AsReadOnly()",               lambda items: List[Any](list(items)).AsReadOnly()),
        ("List.AsImmutable()",              lambda items: List[Any](list(items)).AsImmutable()),
        ("List.AsImmutable().AsReversed()", lambda items: List[Any](list(items)).AsImmutable().AsReversed()),
        ("SelectionTuple",                  lambda items: SelectionTuple[Any, str](Tuple[Any](items), str)),
        ("OrderedSet.AsTuple()",            lambda items: CreateOrderedSet(items).AsTuple()),
        ("OrderedSet.AsList()",             lambda items: CreateOrderedSet(items).AsList()),
        ("CircularTuple",                   lambda items: CircularTuple[Any](Tuple[Any](items), 0)),
        ("CircularList",                    lambda items: CircularList[Any](List[Any](list(items)), 0)))

# Sets and dictionaries render as Python does: set() for the empty set, since {} is the empty
# dictionary (4.8 §2). The sources keep str() of their Python container; the converting forms render
# what they read. The converting dictionary holds two pairs, so that a lost separator shows in it.
def _renderedMappings() -> ReadOnlyArray[tuple[str, str, Function[Any], str]]:
    converters: Converters[int, str] = Converters[int, str](str, int)

    return (
        ("set",        "an empty Set",                lambda: CreateSet(set[int]()),                                                       "set()"),
        ("set",        "Set",                         lambda: CreateSet({1, 2}),                                                           "{1, 2}"),
        ("set",        "an empty SelectionSet",       lambda: SelectionSet[int, str](CreateSet(set[int]()), converters),                   "set()"),
        ("set",        "SelectionSet",                lambda: SelectionSet[int, str](CreateSet({1, 2}), converters),                       "{'1', '2'}"),
        ("dictionary", "Dictionary",                  lambda: CreateDictionary({"a": 1}),                                                  "{'a': 1}"),
        ("dictionary", "an empty SelectionDictionary", lambda: SelectionDictionary[str, int, str](CreateDictionary(dict[str, int]()), converters), "{}"),
        ("dictionary", "SelectionDictionary",         lambda: SelectionDictionary[str, int, str](CreateDictionary({"a": 1, "b": 2}), converters), "{'a': '1', 'b': '2'}"))

class TestACollectionRendersWhatItReads(unittest.TestCase):
    """D-96, D-99, D-100 and D-112: a collection renders the items it reads, in the order it reads
    them, separated by ", ".

    Since 6468e9f one mechanism renders every sequence, the one CircularAbstract had in line. Before
    it, a reversed view rendered the collection it reverses, so in the direct order (D-96); a
    converting collection rendered its source, so the values before conversion (D-99); ArrayList
    rendered its array of handles (D-100); and the read-only views and a Tuple over a list rendered
    between brackets, as their mutable source or their Python list did -- 46 of the 70 sequences of
    4.7 §2 rendered otherwise than the mechanism. e69a028 then lost the separators of every rendering
    at once, (123) for (1, 2, 3) (D-112), and ba9f2e6 brought them back.

    No bench saw any of them: the benches of the rendering were left to be written in a block (4.8
    §1), and the benches that read a representation, TestRepresentationDegrades and the control of
    TestHarnessNonVacuity, read a revoked view, which renders a fixed message.
    """

    def test_a_sequence_renders_its_items_between_the_delimiters_of_its_mutability(self) -> None:
        """The delimiters are also held to the mutability the subject declares, and not only to the
        table: run on 4b03536, that clause catches D-101 as well, ObservableCollection.AsFixedSize()
        rendering [1, 2, 3] while it declared itself read-only."""

        for family, form, create, expected in _renderedSequences():
            with self.subTest(family = family, form = form):
                subject: Any = create()
                text: str = subject.ToString()

                self.assertEqual(text, expected, f"{form} renders {text} instead of {expected}")
                self.assertEqual(text[0], "(" if subject.GetMutability() == Mutability.ReadOnly else "[",
                                 f"{form} renders between the delimiters of another mutability than {subject.GetMutability()}")

    def test_a_sequence_of_one_item_or_of_none_renders_as_python_does(self) -> None:
        """A read-only sequence of a single item renders with a comma, (1,), as a Python tuple does: since
        144d0a51, GetTupleString keeps the form of the tuple (Immuabilité 6.1 §4.5), and the immutable
        tuples render as str(tuple) does. It rendered (1) before. A mutable one renders [1], as a Python
        list does, which is the oracle of the mutable forms, as the tuple is that of the read-only ones."""

        for items in ((), (1,), ("a",)):
            for form, create in _renderedSmallSequences():
                with self.subTest(items = items, form = form):
                    subject: Any = create(items)
                    read: list[Any] = [subject.GetAt(index) for index in range(subject.GetCount())]
                    expected: str = str(tuple(read)) if subject.GetMutability() == Mutability.ReadOnly else str(read)

                    self.assertEqual(subject.ToString(), expected)

    def test_a_set_or_a_dictionary_renders_its_items_between_braces(self) -> None:
        for family, form, create, expected in _renderedMappings():
            with self.subTest(family = family, form = form):
                text: str = create().ToString()

                self.assertEqual(text, expected, f"{form} renders {text} instead of {expected}")

# A view that reads through a revocable one: the collection, the source the view stands on, the view,
# and what the view renders while its source is alive. The reverse of the revocable is a revocable
# itself and degrades by its own message, which is the same one; the last view stands on a view that
# stands on the revocable, so the fallback is asserted at two levels.
def _overARevokedView() -> ReadOnlyArray[tuple[str, Function[Any], Converter[Any, Any], Converter[Any, Any], str]]:
    return (
        ("SelectionTuple over List.AsImmutable()",
         _source,                                  lambda items: items.AsImmutable(),                                 lambda source: SelectionTuple[int, str](source, str),          "('1', '2', '3')"),
        ("SelectionEquatableTuple over OrderedSet.AsTuple().AsImmutable()",
         lambda: CreateOrderedSet(_createTuple()), lambda items: items.AsTuple().AsImmutable(),                       lambda source: SelectionEquatableTuple[int, str](source, str), "('1', '2', '3')"),
        ("CircularTuple over List.AsImmutable()",
         lambda: List[int]([2, 0, 1]),             lambda items: items.AsImmutable(),                                 lambda source: CircularTuple[int](source, 1),                  "(0, 1, 2)"),
        ("List.AsImmutable().AsReversed()",
         _source,                                  lambda items: items.AsImmutable(),                                 lambda source: source.AsReversed(),                            "(3, 2, 1)"),
        ("SelectionTuple over List.AsImmutable(), reversed",
         _source,                                  lambda items: SelectionTuple[int, str](items.AsImmutable(), str), lambda source: source.AsReversed(),                            "('3', '2', '1')"))

class TestAViewOverARevokedViewRendersAsItsSource(unittest.TestCase):
    """D2 across a derivation, as 6468e9f settled it (4.7 §1, arbitration 3): a view standing on a
    revoked view cannot read what it would render, so it renders as its source does, which degrades
    without raising and without the content. Its other reads still raise; TestDerivedTransitivity
    asserts them, and this bench checks one only to know that the view is dead.

    The 4.6 prototype rendered such a view by the mechanism alone, and its ToString raised
    InvalidatedError where it had degraded until then. The circular tuple did raise before 6468e9f,
    since the mechanism it had in line had no fallback. No bench saw either: TestRepresentationDegrades
    reads the revoked view itself, never a view standing on it.
    """

    def test_a_view_over_a_revoked_view_renders_as_its_source(self) -> None:
        for name, create, revocable, derive, alive in _overARevokedView():
            with self.subTest(view = name):
                items: Any = create()
                source: Any = revocable(items)
                view: Any = derive(source)

                self.assertEqual(view.ToString(), alive, f"{name} renders otherwise while its source is alive")

                items.Add(9)

                self.assertTrue(_revoked(view), f"{name} still reads once its source is revoked")

                try: text: str = view.ToString()
                except DiscardedError as error: self.fail(f"{name} raises {type(error).__name__} to render over a revoked view")

                self.assertEqual(text, source.ToString(), f"{name} renders otherwise than its revoked source")
                self.assertNotIn(alive[1:-1], text, f"{name} renders the content its revoked source withholds")

def _toStringCarrier(subject: object) -> type:
    """The class that carries the ToString a subject answers with, found in its MRO rather than
    named: e69a028 moved the ToString of the sources into a mixin, and a control aimed at the class
    that carried it before would have reached nothing (D-90, D-114)."""

    return next(cls for cls in type(subject).__mro__ if "ToString" in vars(cls))

class TestTheRenderingBenchesCanFail(unittest.TestCase):
    """The benches of the rendering, run against the code as it stood before each defect was closed:
    green on the intact tree, red on the rebuilt one. A method is replaced on the class that carries
    it, reached as the carrier of ToString in the MRO of a subject rather than imported by its private
    name; a module function is replaced in the module where its caller looks it up."""

    __SEQUENCES: str = "test_a_sequence_renders_its_items_between_the_delimiters_of_its_mutability"
    __MAPPINGS: str = "test_a_set_or_a_dictionary_renders_its_items_between_braces"

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, target: Any, rebuilt: dict[str, Any]) -> None:
        self.assertEqual(_fallen(_runBenches(((bench, name),))), 0, f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, **rebuilt): broken: unittest.TestResult = _runBenches(((bench, name),))

        self.assertGreater(_fallen(broken), 0, f"{name} did not fall on the rebuilt defect")

    def test_the_benches_fall_when_the_separators_are_lost(self) -> None:
        """D-112, as at e69a028: GetCollectionString handed DoForEachItem the function its name action
        held at the call, the one that writes the first item and then rebinds action to the one that
        writes a separator first. DoForEachItem kept the object it was given and never saw the
        rebinding, so no separator was written. The function is replaced where each caller looks it
        up: in Extensions.Kernel, under the name _GetCollectionString that GetTupleString calls since 144d0a51,
        hence every sequence, and in Abstract.Mapping, under the name GetCollectionString, for the
        converting set and dictionary. The rebuilt function takes preserveTuple, which did not exist then,
        and ignores it."""

        def rebuilt(items: Iterable[Any], opening: str, closing: str, converter: Converter[Any, str] = repr, preserveTuple: bool = False) -> str:
            action: Method[Any]|None = None

            def write(item: Any) -> None:
                nonlocal action

                def _write(item: Any) -> None: stream.Write(converter(item))
                def write(item: Any) -> None:
                    stream.Write(", ")

                    _write(item)

                action = write

                _write(item)

            stream: IMemoryTextStream = MemoryTextStream()
            action = write
            result: str = ''

            with stream:
                stream.Open()

                stream.Write(opening)

                DoForEachItem(items, action)

                stream.Write(closing)

                result = stream.ToString()

            return result

        for module, name, function in ((CollectionKernel, self.__SEQUENCES, "_GetCollectionString"), (AbstractMapping, self.__MAPPINGS, "GetCollectionString")):
            with self.subTest(module = module.__name__): self.__assertFalls(TestACollectionRendersWhatItReads, name, module, {function: rebuilt})

    def test_the_bench_of_a_single_item_falls_when_the_tuple_loses_its_comma(self) -> None:
        """As before 144d0a51: GetTupleString rendered a read-only sequence of a single item as (1)."""

        render: Callable[..., str] = getattr(CollectionKernel, "_GetCollectionString")

        def rebuilt(items: Iterable[Any], opening: str, closing: str, converter: Converter[Any, str] = repr, preserveTuple: bool = False) -> str: return render(items, opening, closing, converter)

        self.__assertFalls(TestACollectionRendersWhatItReads, "test_a_sequence_of_one_item_or_of_none_renders_as_python_does", CollectionKernel, {"_GetCollectionString": rebuilt})

    def test_the_sequence_bench_falls_when_a_reversed_view_renders_what_it_reverses(self) -> None:
        """D-96, as before 6468e9f: the generic reversed views, whose ToString _ReversedAbstract
        carries, and the tuples of the ordered set, whose ToString _ReadOnlyOrderedSetTupleBase
        carries, rendered the collection they stand on, hence a reversed view in the direct order."""

        def rendering(self: Any) -> Any: return self._GetInnerContainer().ToString()

        for form, subject in (("List.AsReversed()", _source().AsReversed()), ("OrderedSet.AsTuple().AsReversed()", CreateOrderedSet(_createTuple()).AsTuple().AsReversed())):
            with self.subTest(form = form):
                self.__assertFalls(TestACollectionRendersWhatItReads, self.__SEQUENCES, _toStringCarrier(subject), {"ToString": rendering})

    def test_the_benches_fall_when_a_converting_collection_renders_its_source(self) -> None:
        """D-99, as before 6468e9f: the converting sequences, whose ToString TupleCollectionAbstractBase
        carries now, inherited that of StringableConverter, which rendered the container; the converting
        set and dictionary, whose ToString Set and Dictionary of Abstract.Mapping carry now, inherited
        that of ISelector, which rendered the items. Either way, the values before conversion."""

        def ofContainer(self: Any) -> Any: return self._GetContainer().ToString()
        def ofItems(self: Any) -> Any: return self._GetItems().ToString()

        converters: Converters[int, str] = Converters[int, str](str, int)

        for form, subject, name, rendering in (("SelectionTuple",      SelectionTuple[int, str](Tuple[int]([1]), str),                              self.__SEQUENCES, ofContainer),
                                               ("SelectionSet",        SelectionSet[int, str](CreateSet({1}), converters),                         self.__MAPPINGS,  ofItems),
                                               ("SelectionDictionary", SelectionDictionary[str, int, str](CreateDictionary({"a": 1}), converters), self.__MAPPINGS,  ofItems)):
            with self.subTest(form = form): self.__assertFalls(TestACollectionRendersWhatItReads, name, _toStringCarrier(subject), {"ToString": rendering})

    def test_the_sequence_bench_falls_when_a_source_renders_what_it_holds(self) -> None:
        """As before 6468e9f: the sources of Abstraction.Collection rendered str() of their Python
        container, so a Tuple over a list between brackets, and ArrayCollection rendered its array of
        handles (D-100). e69a028 gathered their ToString into one mixin, _IStringableTuple, which
        carries it now: the rebuilt method is set there and answers for each class as that class
        answered, one half at a time, so that each is shown to be caught."""

        carrier: type = _toStringCarrier(_arrayList())
        original: Any = vars(carrier)["ToString"]

        # A predicate rather than isinstance in line: the narrowing would type self, and the checker
        # would then refuse the protected member it reaches.
        def holdsHandles(subject: object) -> bool: return isinstance(subject, _ArrayCollection)

        def containers(self: Any) -> Any: return original(self) if holdsHandles(self) else str(self._GetContainer())
        def handles(self: Any) -> Any: return self._GetItems().ToString() if holdsHandles(self) else original(self)

        for half, rendering in (("the Python container", containers), ("the handles", handles)):
            with self.subTest(rendering = half):
                self.__assertFalls(TestACollectionRendersWhatItReads, self.__SEQUENCES, carrier, {"ToString": rendering})

    def test_the_sequence_bench_falls_when_a_read_only_view_renders_its_source(self) -> None:
        """As before 6468e9f: the read-only views, whose ToString ReadOnlyCollectionBase carries, and
        those of ObservableCollection, whose ToString _ReadOnlyObservableCollectionBase carries,
        rendered their mutable source, between brackets."""

        def rendering(self: Any) -> Any: return self._GetInnerContainer().ToString()

        for form, subject in (("List.AsReadOnly()", _source().AsReadOnly()), ("ObservableCollection.AsReadOnly()", ObservableCollection[int](_source()).AsReadOnly())):
            with self.subTest(form = form):
                self.__assertFalls(TestACollectionRendersWhatItReads, self.__SEQUENCES, _toStringCarrier(subject), {"ToString": rendering})

    def test_the_revocation_bench_falls_when_a_circular_view_renders_without_a_fallback(self) -> None:
        """As before 6468e9f: CircularAbstract of Collections.Circular, which carries the ToString of
        the circular tuple, rendered by the mechanism in line, with no fallback, and raised
        InvalidatedError over a revoked view."""

        def rendering(self: Any) -> str: return CollectionKernel.GetTupleString(self.AsIterable(), self.GetMutability())

        self.__assertFalls(TestAViewOverARevokedViewRendersAsItsSource, "test_a_view_over_a_revoked_view_renders_as_its_source",
                           _toStringCarrier(CircularTuple[int](Tuple[int]([2, 0, 1]), 1)), {"ToString": rendering})

class TestSourceRelease(unittest.TestCase):
    """D5: holding on to a revoked view does not hold on to the collection."""

    def test_a_revoked_view_does_not_pin_its_source(self) -> None:
        def subTest(case: _MutableCaseBase, items: IList[int]) -> None:
            view = items.AsImmutable()

            case.Mutate(items)

            reference = weakref.ref(items)

            del items
            gc.collect()   # the view sits in a cycle: refcounting alone never frees it

            self.assertTrue(_revoked(view))
            self.assertIsNone(reference())

        _subTests(self, subTest)

class TestDerivedTransitivity(unittest.TestCase):
    """Addendum 3 §2.1, perimeter settled by the reformulated B4: transitivity applies to
    what reads through the revocable, not to what materialises from it nor to what
    consumes it over time.

    A view — AsSequence(), AsReversed() — is built on the revocable and dies with it. A
    slice is a snapshot taken at the call, so one obtained while the revocable was alive
    legitimately survives; but obtaining one is a data access, so the call itself must
    raise once the revocable is dead. Cursors are a category of their own and are
    covered by TestCursorContract.
    """

    def test_a_view_taken_before_revocation_raises_after(self) -> None:
        reads: dict[str, Converter[object, int]] = {
            "AsSequence": lambda derived: len(cast(Sequence[int], derived)),
            "AsReversed": lambda derived: cast(ITuple[int], derived).GetCount()}

        for case in _MUTABLE:
            for name, read in reads.items():
                with self.subTest(type = case.GetName(), derivative = name):
                    items = cast(IList[int], case.Create())
                    view = items.AsImmutable()
                    derived = getattr(view, name)()

                    self.assertIsNotNone(derived)

                    case.Mutate(items)

                    self.assertRaises(DiscardedError, lambda: read(derived))

    def test_taking_a_slice_after_revocation_raises(self) -> None:
        """Obtaining a slice is a data access, so it falls under D1."""

        def subTest(case: _MutableCaseBase, items: IList[int]) -> None:
            view: ITuple[int] = items.AsImmutable()
            
            case.Mutate(items)

            self.assertRaises(DiscardedError, lambda: view.ToSlice(slice(0, 2)))

        _subTests(self, subTest)

    def test_a_slice_taken_before_revocation_is_a_snapshot(self) -> None:
        """A slice is an independent collection, so one obtained while the revocable was
        alive keeps the content it was given.

        The expected content is read from the source rather than from the slice. Reading the
        slice first is what fixes its content, so a copy that defers its read would pass
        either way — the order of the two reads is itself a coverage dimension here. The
        other direction is asserted by TestSliceIndependence.
        """

        def subTest(case: _MutableCaseBase, items: IList[int]) -> None:
            key: slice = slice(0, 2)
            expected: ReadOnlyArray[int] = _snapshot(items)[key]
            view: ITuple[int] = items.AsImmutable()
            taken = view.ToSlice(key)

            case.Mutate(items)

            self.assertEqual(_snapshot(taken), expected)

        _subTests(self, subTest)

# The two families of revocable view, one subject each: List.AsImmutable() is a _RevocableView, and
# OrderedSet.AsTuple().AsImmutable() an _EquatableRevocableView, the only equatable view in reach whose
# source can change (_revocableEquatableView says why). Each factory hands back the source, which the
# bench revokes the view through, and the tuple the view is asked of, so that the bench decides when the
# view is built.
type _RevocableViewSubject = tuple[List[int]|IOrderedSet[int], _ITuple[int]]

def _revocableViewSubjects() -> ReadOnlyArray[tuple[str, Function[_RevocableViewSubject]]]:
    def listSubject() -> _RevocableViewSubject:
        items: List[int] = _source()

        return (items, items)
    def orderedSetSubject() -> _RevocableViewSubject:
        items: IOrderedSet[int] = CreateOrderedSet(_createTuple())

        return (items, items.AsTuple())

    return (("List.AsImmutable()", listSubject), ("OrderedSet.AsTuple().AsImmutable()", orderedSetSubject))

# What a revocable view builds on its source and keeps, by accessor: its two cursors, and its reverse.
_VIEW_CURSORS: dict[str, Converter[_ITuple[int], object]] = {
    "AsQueuedCursor":  lambda view: view.AsQueuedCursor(),
    "AsStackedCursor": lambda view: view.AsStackedCursor()}
_VIEW_REVERSAL: dict[str, Converter[_ITuple[int], object]] = {"AsReversed": lambda view: view.AsReversed()}

def _cursorsOf(view: _ITuple[int]) -> ReadOnlyArray[tuple[str, IReadOnlyCountableEnumerableList[int]]]:
    return (("queued", view.AsQueuedCursor()), ("stacked", view.AsStackedCursor()))

def _cursorHead(cursor: IReadOnlyCountableEnumerableList[int]) -> int|None:
    head = cursor.TryPeek()

    return head.GetValue() if head.HasValue() else None

def _revocableViewCarrier(name: str) -> type[Any]:
    """The class that carries an attribute of the revocable views, found through the views themselves:
    the first class of a view's MRO that holds it, which is the one a call reaches. Both families have to
    agree on it, or a substitution aimed at it would reach one of them only."""

    carriers: set[type[Any]|None] = set()

    for _, create in _revocableViewSubjects():
        carriers.add(next((carrier for carrier in type(create()[1].AsImmutable()).__mro__ if name in vars(carrier)), None))

    carrier: type[Any]|None = carriers.pop()

    if carrier is None or carriers: raise LookupError(f"{name} is not carried by one class for both families of revocable view")

    return carrier

def _sourceReadsWhileBuilding(items: _ITuple[int]) -> int:
    """How many times items.AsImmutable() reads its source while it builds the view.

    Every read of a view goes through _GetSource (`4.11` §3), so its calls are counted, on the class that
    carries it, for the length of the construction. Nothing public reports a read that leaves no trace,
    so this reaches past the public API, as _counting() does, and restores the method on the way out."""

    reads: int = 0
    carrier: type[Any] = _revocableViewCarrier("_GetSource")
    original: Any = vars(carrier)["_GetSource"]

    def counted(self: Any) -> Any:
        nonlocal reads

        reads += 1

        return original(self)

    with mock.patch.object(carrier, "_GetSource", counted): items.AsImmutable()

    return reads

def _cursorProviderParts() -> tuple[Any, Any]:
    """_CursorSource and _CursorProviderUpdater, for the body that rebuilds the cursor provider of a
    revocable view as it stood before 439bca3. They have no public name and are resolved by name, as
    _cookieType() resolves the cookie, by the control and not inside the bench it runs: a rename turns
    the control red on an AttributeError instead of making the bench fall for a reason that is not the
    defect. They are not targets: what is substituted is reached through the views."""

    import WinCopies.Collections.Extensions.Revocable as revocable

    return (getattr(revocable, "_CursorSource"), getattr(revocable, "_CursorProviderUpdater"))

class TestTheCursorsOfARevokedViewDieWithIt(unittest.TestCase):
    """D-88 and D-89. The cursors of a revocable view reached its source through a _Cookie that the view
    filled as it was built: it held the source for good and went round the revocation guard. A revoked
    view therefore kept its source alive, against D5 (D-88), and its cursors' TryPeek still read it,
    against D1 (D-89). Since 439bca3 a cursor reads the source through the view's revocable cookie when it
    reads, as every other read of the view does.

    D-88 was seen: TestSourceRelease fell on six list types, and keeps that case. It takes no cursor and
    has no equatable subject, which is what the bench below adds. D-89 was seen by nothing: _readPaths
    lists no cursor, and TestCursorContract is about the enumerators of TryGetEnumerator(), not about
    AsQueuedCursor() and AsStackedCursor().
    """

    def test_a_cursor_reads_the_live_view(self) -> None:
        """The half that makes the next bench mean anything: a TryPeek that never answers would raise
        after the revocation as well."""

        expected: ReadOnlyArray[int] = _createTuple()

        for subject, create in _revocableViewSubjects():
            for kind, cursor in _cursorsOf(create()[1].AsImmutable()):
                with self.subTest(subject = subject, cursor = kind):
                    self.assertEqual(_cursorHead(cursor), expected[0], f"the {kind} cursor of {subject} has another head")
                    self.assertEqual(cursor.GetCount(), len(expected), f"the {kind} cursor of {subject} counts otherwise")
                    self.assertEqual(tuple(cursor.AsIterable()), expected, f"the {kind} cursor of {subject} reads another content")

    def test_a_cursor_taken_before_the_revocation_raises_after(self) -> None:
        """D-89. GetCount raised already, since it reads through the view; TryPeek read the source
        through the _Cookie and answered. Both are asked, since they went by different roads."""

        reads: dict[str, Converter[IReadOnlyCountableEnumerableList[int], object]] = {
            "TryPeek":  lambda cursor: cursor.TryPeek(),
            "GetCount": lambda cursor: cursor.GetCount()}

        for subject, create in _revocableViewSubjects():
            source, items = create()
            cursors: ReadOnlyArray[tuple[str, IReadOnlyCountableEnumerableList[int]]] = _cursorsOf(items.AsImmutable())

            source.Add(9)

            for kind, cursor in cursors:
                for name, read in reads.items():
                    with self.subTest(subject = subject, cursor = kind, read = name):
                        with self.assertRaises(InvalidatedError, msg = f"the {kind} cursor of the revoked {subject} answered {name}"): read(cursor)

    def test_a_revoked_view_and_its_cursors_do_not_pin_the_source(self) -> None:
        """D-88, with the cursors taken and held as well as the view: the chain `4.1` §4 measured ran
        from the view through its cursor provider to the source, and each cursor holds the same link of
        that chain as the provider."""

        for subject, create in _revocableViewSubjects():
            with self.subTest(subject = subject):
                source, items = create()
                view: _ITuple[int] = items.AsImmutable()
                cursors: ReadOnlyArray[tuple[str, IReadOnlyCountableEnumerableList[int]]] = _cursorsOf(view)

                source.Add(9)

                reference = weakref.ref(source)

                del source, items
                gc.collect()   # the view sits in a cycle: refcounting alone never frees it

                self.assertTrue(_revoked(view))
                self.assertIsNone(reference(), f"the revoked {subject} or its cursors still hold the source")

                for kind, cursor in cursors: self.assertTrue(_revoked(cursor), f"the {kind} cursor of the revoked {subject} still counts")

    def test_building_the_view_does_not_read_its_source(self) -> None:
        """The cause the two had in common: the view read its source as it was built, to fill the _Cookie
        it handed to its cursors."""

        for subject, create in _revocableViewSubjects():
            reads: int = _sourceReadsWhileBuilding(create()[1])

            with self.subTest(subject = subject): self.assertEqual(reads, 0, f"building {subject} read its source {reads} time(s)")

class TestARevokedViewHandsOutNothingItBuilds(unittest.TestCase):
    """The alignment of 85c0e89, which carries no defect number (`4.13`). A revoked view refuses what it
    builds on its source, its reverse as well as its cursors, whether or not it built it before; a live
    one hands out again what it built. At 439bca3 the cursors were refused either way, but AsReversed()
    only when first asked after the revocation: asked before, it answered again from its cache, so the
    same call on the same revoked view raised or answered depending on what had been called before. No
    bench saw it: TestDerivedTransitivity reads the reverse it took before the revocation, which raises,
    and never asks the view for it again.

    Both orders are asked of every accessor. For AsReversed() the first raised all along, its
    construction reading the source; for the cursors, both answered until 439bca3, which refuses them:
    such a cursor can read nothing, and the request says so at once instead of the first read (`4.12` §1).
    """

    def test_a_live_view_hands_out_the_same_object_twice(self) -> None:
        """The cache stays (`4.12` §6), so that two requests answer one object and nothing is built twice:
        the guard goes before the answer, not in place of the cache. It is also the half that makes the
        refusals below mean anything: the accessors answer while the view lives."""

        for subject, create in _revocableViewSubjects():
            view: _ITuple[int] = create()[1].AsImmutable()

            for name, build in (_VIEW_REVERSAL | _VIEW_CURSORS).items():
                with self.subTest(subject = subject, accessor = name): self.assertIs(build(view), build(view), f"{subject}.{name}() built anew when asked again")

    def test_a_revoked_view_hands_out_no_cursor(self) -> None:
        self.__assertRefused(_VIEW_CURSORS)

    def test_a_revoked_view_hands_out_no_reversed_view(self) -> None:
        self.__assertRefused(_VIEW_REVERSAL)

    def __assertRefused(self, accessors: dict[str, Converter[_ITuple[int], object]]) -> None:
        for subject, create in _revocableViewSubjects():
            for name, build in accessors.items():
                for order, before in (("first asked after the revocation", False), ("asked before it, then again after", True)):
                    with self.subTest(subject = subject, accessor = name, order = order):
                        source, items = create()
                        view: _ITuple[int] = items.AsImmutable()

                        if before: build(view)

                        source.Add(9)

                        with self.assertRaises(InvalidatedError, msg = f"{subject}.{name}() answered on the revoked view, {order}"): build(view)

class TestTheCursorAndAlignmentBenchesCanFail(unittest.TestCase):
    """The benches of D-88, D-89 and the alignment, run against the code as it stood before each was
    closed: green on the intact tree, red on the rebuilt one. Red on their assertions, too, and not on an
    error, which is what a substitution that no longer fits the code around it would raise. Each
    substitution is aimed at the class that carries the attribute for both families of view, found
    through the views (_revocableViewCarrier) rather than by a private name, so that a refactoring which
    moves the attribute moves the target with it. The substitutions are class attributes, patched for the
    length of a block and restored on the way out; the control is sound only on a single-threaded run,
    which is how the suite runs."""

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, target: Any, rebuilt: dict[str, Any]) -> None:
        self.assertEqual(_fallen(_runBenches(((bench, name),))), 0, f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, **rebuilt): broken: unittest.TestResult = _runBenches(((bench, name),))

        self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")
        self.assertEqual(len(broken.errors), 0, f"{name} fell on an error rather than on its assertions: {''.join(error for _, error in broken.errors)}")

    def test_the_cursor_benches_fall_when_the_cursors_hold_the_source(self) -> None:
        """As before 439bca3: _IRevocableView._CreateCursorProviderUpdater read the source as the view was
        built, and handed it to the cursors in a _Cookie that kept it and never asked the view's cookie
        again. _Cookie is gone; a function returning the source read then plays its part."""

        cursorSource, providerUpdater = _cursorProviderParts()

        def rebuilt(self: Any, updater: Any) -> Any:
            source: Any = self._AsContainer(self._GetSource())

            return providerUpdater(cursorSource(self, lambda: source), updater)

        target: type[Any] = _revocableViewCarrier("_CreateCursorProviderUpdater")

        for name in ("test_a_cursor_taken_before_the_revocation_raises_after", "test_a_revoked_view_and_its_cursors_do_not_pin_the_source", "test_building_the_view_does_not_read_its_source"):
            with self.subTest(bench = name): self.__assertFalls(TestTheCursorsOfARevokedViewDieWithIt, name, target, {"_CreateCursorProviderUpdater": rebuilt})

    def test_the_cursor_refusal_falls_when_a_revoked_view_hands_out_its_cursors(self) -> None:
        """As before 439bca3: the view handed out its cursor provider without asking whether it was
        revoked. The guard 439bca3 gave it goes through _ThrowIfRevoked since 85c0e89, carried by
        _IRevocableViewBase; it is rebuilt as doing nothing, which takes AsReversed() back to before
        85c0e89 as well — a bench this control does not run."""

        def rebuilt(self: Any) -> None: return None

        self.__assertFalls(TestARevokedViewHandsOutNothingItBuilds, "test_a_revoked_view_hands_out_no_cursor", _revocableViewCarrier("_ThrowIfRevoked"), {"_ThrowIfRevoked": rebuilt})

    def test_the_reversal_refusal_falls_when_a_revoked_view_answers_from_its_cache(self) -> None:
        """As before 85c0e89: RevocableViewAbstract._AsReversed handed out the reverse it had cached, without
        _ThrowIfRevoked. The cache is a private attribute of that class, resolved by suffix as
        _breakingRevocation resolves the cookie's."""

        def rebuilt(self: Any) -> Any:
            name: str = next(key for key in cast(dict[str, Any], vars(self)) if key.endswith("__reversedCollectionMonitor"))

            return getattr(self, name).GetValue().GetView()

        self.__assertFalls(TestARevokedViewHandsOutNothingItBuilds, "test_a_revoked_view_hands_out_no_reversed_view", _revocableViewCarrier("_AsReversed"), {"_AsReversed": rebuilt})

_SLICED: ReadOnlyArray[_CaseBase] = (*_ALL,
    _Case("a tuple over a Python list",      lambda: Tuple[int]([1, 2, 3])),
    _Case("a tuple over a range",            lambda: Tuple[int](range(1, 4))),
    _Case("an array over a UserList",        lambda: Array[int](UserList((1, 2, 3)))),
    _Case("an immutable tuple",              lambda: CreateImmutableTuple(_createTuple())),
    _Case("an immutable sorted tuple",       lambda: SortedList[int]([3, 1, 2]).ToImmutableSorted()),
    _Case("a built tuple",                   lambda: _listBuilder().Build()),
    _Case("a built sorted tuple",            lambda: _sortedListBuilder().Build()),
    _Case("OrderedSet.AsList()",             lambda: CreateOrderedSet(_createTuple()).AsList()),
    _Case("a selection tuple over a list",   lambda: SelectionTuple[int, str](_source(), str)),
    _Case("a selection list",                lambda: SelectionList[int, str](_source(), Converters[int, str](str, int))),
    _Case("a list over a selection list",    lambda: List[str](SelectionList[int, str](_source(), Converters[int, str](str, int)).AsMutableSequence())),
    _Case("a circular tuple over a list",    lambda: CircularTuple[int](_source(), 1)),
    _Case("a rotatable tuple over a list",   lambda: RotatableTuple[int](_source(), 1)),
    _Case("a rotatable equatable tuple",     lambda: RotatableEquatableTuple[int](CircularEquatableTuple[int](_equatableSource(), 1), 1)),
    _Case("a circular hashable tuple",       lambda: CircularHashableTuple[int](_hashableSource(), 1)),
    _Case("a circular array over a list",    lambda: CircularArray[int](_source(), 1)),
    _Case("a rotatable array over an array", lambda: RotatableArray[int](MakeArray(1, 2, 3), 1)),
    _Case("a circular list",                 lambda: CircularList[int](_source(), 1)))
"""The collections to slice: every case of this module, and one for each other way of giving a slice, from what holds
a Python sequence to what hands the slice over to another collection."""

def _is(items: object, kind: Any) -> bool:
    """isinstance() as a plain answer, which leaves the type of items as it is for the checkers."""

    return isinstance(items, kind)

def _slicedForms() -> Generator[tuple[str, Any]]:
    """Every collection of _SLICED, each of its chains of projections, and the immutable view of each."""

    for case in _SLICED:
        for chain in ((), *_projectionChains(case.Create())):
            name: str = ".".join((case.GetName(), *chain))
            items: Any = _projectAlong(case.Create(), chain)

            yield (name, items)
            yield (f"{name}.AsImmutable", items.AsImmutable())

class TestSliceIndependence(unittest.TestCase):
    """A slice is an independent collection: neither side sees the other's writes.

    One direction is covered upstream. TestDerivedTransitivity asserts, over the seven types,
    that writing to the source leaves a slice taken beforehand alone — and it does reach each
    type's own ToSlice, the revocable view it slices through delegating straight to it. What
    that road cannot reach is the other direction: a view is read-only, so the slice it hands
    back has no write surface at all.

    The slice is therefore taken directly here, over the types whose slice can be written.
    That subset is computed rather than named, and its complement is asserted by the second
    bench: a list of names drifts, and in this module a subset by name meant an open defect
    until the last one was retired, so one written here would be misread as a defect marker
    instead of the structural fact it is.
    """

    def test_writing_through_a_slice_does_not_reach_the_source(self) -> None:
        """The direction the defect exhibited: ArrayCollection's slice held the parent's own
        cells, so the parent saw the write. The source is read before the slice is written,
        which is the only order that establishes anything, for the reason given on
        TestDerivedTransitivity.test_a_slice_taken_before_revocation_is_a_snapshot."""

        def subTest(case: _MutableCaseBase, items: IList[int]) -> None:
            taken: IArray[int] = items.ToSlice(slice(0, 2))
            untouched: ReadOnlyArray[int] = _snapshot(items)

            taken.SetAt(1, 77)

            self.assertEqual(_snapshot(items), untouched)

        _subTestsOf(self, _writableSlices(), subTest)

    def test_a_slice_can_be_changed_no_more_than_what_it_comes_from(self) -> None:
        """What a collection refuses to its holder, its slice refuses too: a tuple gives a tuple, an array
        of a fixed size gives another one, and a list alone gives a list. A holder who is given a tuple
        would otherwise have to check whether what it takes from it is one, which the annotation says and
        the object did not: until 9b920e52, the views of a list gave a list (Collections 5.1).

        The mutability that each declares is not enough, since a rotatable tuple declares the same as an
        array, for its start: what each is counts as well."""

        for name, items in _slicedForms():
            for start in (0, 1):
                with self.subTest(carrier = name, start = start):
                    taken: Any = items.ToSlice(slice(0, 2), start) if start > 0 else items.ToSlice(slice(0, 2))

                    self.assertLessEqual(taken.GetMutability(), items.GetMutability())
                    self.assertTrue(_is(items, IListBase) or not _is(taken, IListBase), f"gives a {type(taken).__name__}, which is a list")
                    self.assertTrue(_is(items, IArray|IListBase) or not _is(taken, IArray), f"gives a {type(taken).__name__}, which is an array")

    def test_one_type_alone_slices_without_a_write_surface(self) -> None:
        """The counterpart of the subset above, and what allows it to stay implicit.

        SortedList is the one, whose builder derives from it, on structural grounds rather than
        by defect: a sorted list cannot take an arbitrary positional write and stay sorted. A type
        that gains or loses a writable slice turns this red, so the subset cannot quietly widen.
        """

        written: ReadOnlyArray[str] = tuple(case.GetName() for case in _writableSlices())

        self.assertEqual(tuple(case.GetName() for case in _MUTABLE if case.GetName() not in written), ("SortedList", "SortedListBuilder"))

# The keys the conformance benches sweep, grouped by what each one reaches. A key set chosen
# for coverage is the substance of an index-translation bench, not its decoration: the
# ReverseKey defect was wrong on exactly the keys that reach the first element, and five
# hand-picked keys, all at step 1, had all passed before the sweep was widened.
_SLICE_KEYS: ReadOnlyArray[slice] = (
    slice(0, 2),             # an interior window
    slice(1, 4),             # one running past the end
    slice(1, 4, 2),          # a step above one
    slice(0, None, 2),       # a step above one, open-ended
    slice(None, None, None), # the whole thing, spelt as Python spells it
    slice(None, None, -1),   # descending, reaching index 0 — the case None exists for
    slice(4, 0, -1),         # descending, stopping short of index 0
    slice(-2, None),         # bounds counted from the end
    slice(3, 1),             # empty: start past stop
    slice(1, 1),             # empty: bounds coincide
    slice(9, 99))            # wholly out of range

@final
class _Keyed:
    """An item compared by its key alone, and told apart by its label, so that a bench can read
    the order of equal items."""

    def __init__(self, key: int, label: str) -> None:
        self.__key: int = key
        self.__label: str = label

    def GetKey(self) -> int: return self.__key
    def GetLabel(self) -> str: return self.__label

    def __lt__(self, other: "_Keyed") -> bool: return self.__key < other.GetKey()
    def __le__(self, other: "_Keyed") -> bool: return self.__key <= other.GetKey()
    def __gt__(self, other: "_Keyed") -> bool: return self.__key > other.GetKey()
    def __ge__(self, other: "_Keyed") -> bool: return self.__key >= other.GetKey()
    def __eq__(self, other: object) -> bool: return isinstance(other, _Keyed) and self.__key == other.GetKey()
    def __hash__(self) -> int: return hash(self.__key)

def _labels(items: _IKernelTuple[_Keyed]) -> ReadOnlyArray[str]: return tuple(item.GetLabel() for item in items.AsIterable())

class TestSliceConformance(unittest.TestCase):
    """ToSlice translates indices, and the reference for that translation is Python itself.

    Written for D-38, fixed in f035e0d: ReverseKey mirrored a slice's bounds and kept its
    step, which makes a descending slice with a positive step — empty. ToSlice on a
    reversed form returned nothing, on every type; assigning through a reversed slice raised
    IndexError; deleting through one silently removed nothing. None of it was covered. The
    slice benches above read the direct forms only, and the one type whose reversed slice
    would have been read recursed before reaching it, so the gap was held open by a second
    defect.

    These benches compare against `snapshot[key]` rather than against expected content. A
    table of expected results would have to be rewritten for every type and would encode one
    reading of the semantics; Python's own slicing *is* the semantics, and comparing against
    it is what makes a wrong translation visible instead of merely different.
    """

    def __Sweep(self, taken: Converter[_CaseBase, _ITuple[Any]]) -> None:
        for case in _ALL:
            with self.subTest(type = case.GetName()):
                items: _ITuple[Any] = taken(case)
                content: ReadOnlyArray[Any] = _snapshot(items)

                for key in _SLICE_KEYS:
                    with self.subTest(key = f"{key.start}:{key.stop}:{key.step}"):
                        self.assertEqual(_snapshot(items.ToSlice(key)), content[key])

    def test_a_slice_agrees_with_python(self) -> None:
        """The direct forms. Green before f035e0d as well — which is the point of having it:
        it is what establishes that the fix changed the reversed forms and nothing else."""

        self.__Sweep(lambda case: case.Create())

    def test_a_slice_of_a_reversed_form_agrees_with_python(self) -> None:
        """The reversed forms, which is what the defect emptied. Eleven types, eleven keys, and
        the reversed form is reached through AsReversed() rather than built here: the defect
        was in the shared ReverseKey, so what matters is that every type's own reversed class
        goes through it."""

        self.__Sweep(lambda case: case.Create().AsReversed())

    def test_a_slice_from_a_start_agrees_with_python(self) -> None:
        """A start rotates what the key counts, and the reference is then Python's slice of the rotated
        items. A start outside of the collection is reduced modulo its count, as that of a circular
        collection, which hands its own over. A reversed form reads its source from the mirrored start,
        which no bench without a start can see (Collections 5.1)."""

        for name, items in _slicedForms():
            content: ReadOnlyArray[Any] = _snapshot(items)

            for start in (-4, 1, 5):
                rotation: int = start % len(content)
                rotated: ReadOnlyArray[Any] = content[rotation:] + content[:rotation]

                with self.subTest(carrier = name, start = start):
                    wrong: list[str] = [f"[{key.start}:{key.stop}:{key.step}]" for key in _SLICE_KEYS if _snapshot(items.ToSlice(key, start)) != rotated[key]]

                    self.assertEqual(wrong, [])

    def test_a_sorted_slice_from_a_start_is_no_sorted_collection(self) -> None:
        """Read from a start, sorted items can be out of order, and a bisection through them would answer
        anything. So the slice is not sorted, whatever the key: what it is must not depend on where the
        selection happens to end. It reads the right items, which the bench above holds."""

        for name, items in _slicedForms():
            if _is(items, ISortedTuple):
                with self.subTest(carrier = name):
                    self.assertIsInstance(items.ToSlice(slice(0, 2)), ISortedTuple)

                    for key in _SLICE_KEYS: self.assertNotIsInstance(items.ToSlice(key, 1), ISortedTuple)

    def test_the_key_translation_agrees_with_python_over_its_domain(self) -> None:
        """The eleven keys above hold the *effects* of the translation on three elements;
        this holds the translation itself.

        Three elements are too few to separate a wrong formula from a right one: before
        f035e0d, one of the eleven keys passed by coincidence — [1:4:2] wanted (2,) and the
        broken formula happened to return (2,). And the formula that preceded the one in
        place was wrong on a bound the eleven keys never produce, which is how it passed five
        hand-picked cases before a sweep found it wrong on 1400 of 18432.

        So the domain is swept instead: every start and stop from -8 to 8 plus None, every
        step from -3 to 3 plus None, over lengths 0 to 6, against Python's own slicing of the
        reversed content. One collection per length, since ReverseKey reads only the count.
        """

        keys: ReadOnlyArray[slice] = tuple(slice(start, stop, step)
                                           for start in (None, *range(-8, 9))
                                           for stop in (None, *range(-8, 9))
                                           for step in (None, -3, -2, -1, 1, 2, 3))

        for length in range(0, 7):
            with self.subTest(length = length):
                items: _ITuple[int] = Tuple[int](tuple(range(1, length + 1)))
                reversed_: _ITuple[int] = items.AsReversed()
                content: ReadOnlyArray[int] = _snapshot(reversed_)
                wrong: list[str] = [f"[{key.start}:{key.stop}:{key.step}]"
                                    for key in keys if _snapshot(reversed_.ToSlice(key)) != content[key]]

                # The count and a sample, not the list: a failing sweep otherwise prints thousands of
                # keys and assertEqual truncates the message that names the scale.
                self.assertEqual(len(wrong), 0, f"{len(wrong)} of {len(keys)} keys disagree with Python at length {length}; first {', '.join(wrong[:5])}")

    def test_a_sorted_slice_is_sorted_in_the_order_of_its_key(self) -> None:
        """A sorted collection slices into a sorted collection, in the order of the selection: a
        descending key gives one sorted in the reverse order, as the slice of an immutable sorted
        tuple does (fa5a2318). SortedList used to sort its slice again, so that a descending key
        came back ascending, and the sweeps above left it out; they now read every type.

        Asserted twice over: the name, so that a type which gains or loses a sorted slice turns
        this red, and the type and the content of a descending slice. Falls on 845a864c.
        """

        sorted_: ReadOnlyArray[str] = tuple(case.GetName() for case in _ALL if isinstance(case.Create().ToSlice(slice(0, 2)), ISortedTuple))

        self.assertEqual(sorted_, ("SortedList", "SortedListBuilder"))

        for case in _ALL:
            if case.GetName() in sorted_:
                with self.subTest(type = case.GetName()):
                    items: _ITuple[Any] = case.Create()
                    taken: _ITuple[Any] = items.ToSlice(slice(None, None, -1))

                    self.assertIsInstance(taken, ISortedTuple)
                    self.assertEqual(_snapshot(taken), _snapshot(items)[::-1])

    def test_a_sorted_slice_keeps_the_order_of_equal_items(self) -> None:
        """The slice of a sorted list keeps the order of the selection among equal items, as the
        slice of its immutable sorted copy does: by a negative step, the selection read in the
        order of the slice, which read in its reverse order gives back the order of the source
        (fa5a2318). Sorting the reversed selection again, as SortedList did, kept equal items
        reversed in a slice read in ascending order. Falls on 845a864c.
        """

        items: SortedList[_Keyed] = SortedList[_Keyed]()

        for value, label in ((1, "a1"), (2, "b"), (1, "a2"), (0, "z"), (1, "a3")): items.Add(_Keyed(value, label))

        source: ReadOnlyArray[str] = _labels(items)

        self.assertEqual(source, ("z", "a1", "a2", "a3", "b"))

        for key in (slice(None, None, -1), slice(3, 0, -1), slice(None, None, -2), slice(1, 4), slice(None, None, 2)):
            with self.subTest(key = f"{key.start}:{key.stop}:{key.step}"):
                taken: _ITuple[_Keyed] = items.ToSlice(key)

                self.assertEqual(_labels(taken), source[key])
                self.assertEqual(_labels(taken), _labels(items.ToImmutableSorted().ToSlice(key)))

def _assertIsNotNone[T](case: unittest.TestCase, value: T|None) -> T:
    case.assertIsNotNone(value)

    assert value is not None

    return value

class TestTheSliceBenchesCanFail(unittest.TestCase):
    """The benches of the slices from a start, and of what a slice can change, run against rebuilt defects:
    green on the intact tree, red on the rebuilt one, by an assertion."""

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, target: Any, rebuilt: dict[str, Any]) -> None:
        self.assertEqual(_fallen(_runBenches(((bench, name),))), 0, f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, **rebuilt): broken: unittest.TestResult = _runBenches(((bench, name),))

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertGreater(len(broken.failures), 0, f"{name} did not fall on the rebuilt defect")

    def test_the_start_bench_falls_when_a_reversed_form_hands_it_over_as_it_is(self) -> None:
        """The mirror of the start is its opposite. Handed over unmirrored, it reads the source from another
        item, except where twice the start is a multiple of the count."""

        def unmirrored(self: Any, key: slice, start: int) -> Any: return self._ToSlice(self.ReverseKey(key), start)

        self.__assertFalls(TestSliceConformance, "test_a_slice_from_a_start_agrees_with_python", next(cls for cls in type(Array[int]([1]).AsReversed()).__mro__ if "_ToReversedSlice" in vars(cls)), {"_ToReversedSlice": unmirrored})

    def test_the_start_bench_falls_when_a_sequence_is_read_to_its_end_alone(self) -> None:
        """A selection that goes past the end of a Python sequence goes on from its beginning."""

        def readToTheEnd(items: Any, key: slice, start: int) -> Any: return items[start % len(items):][key]

        self.__assertFalls(TestSliceConformance, "test_a_slice_from_a_start_agrees_with_python", AbstractionCollection, {"GetSlice": readToTheEnd})

    def test_the_sorted_bench_falls_when_a_sorted_list_forgets_the_start(self) -> None:
        def sorted_(self: Any, key: slice, start: int = 0) -> Any: return SortedList[int](self.AsSequence()[key])

        self.__assertFalls(TestSliceConformance, "test_a_sorted_slice_from_a_start_is_no_sorted_collection", SortedList, {"ToSlice": sorted_})

    def test_the_mutability_bench_falls_when_a_view_gives_the_slice_of_its_source(self) -> None:
        """As until 9b920e52, in each of the three ways in which a view gives a slice."""

        def ofItsSource(self: Any, key: slice, start: int = 0) -> Any: return self._GetContainer().ToSlice(key, start)
        def ofItsRevocableSource(self: Any, key: slice, start: int = 0) -> Any: return self._GetSource().ToSlice(key, start)

        for form, view, toSlice in (("AsReadOnly", _source().AsReadOnly(), ofItsSource), ("AsFixedSize", _source().AsFixedSize(), ofItsSource), ("AsImmutable", _source().AsImmutable(), ofItsRevocableSource)):
            with self.subTest(form = form):
                self.__assertFalls(TestSliceIndependence, "test_a_slice_can_be_changed_no_more_than_what_it_comes_from", next(cls for cls in type(view).__mro__ if "ToSlice" in vars(cls)), {"ToSlice": toSlice})

class TestACollectionOfAFixedSizeTakesNoItem(unittest.TestCase):
    """A collection of a fixed size has the same indices at any time, so that it takes no item and gives none
    up, and is no list. A maximum is not a fixed size: a sized list declared one until Collections 5.1, while it
    took items up to its maximum, and while its reversed form, which takes the same ones, said the contrary."""

    def test_a_list_alone_declares_that_its_count_can_change(self) -> None:
        for name, items in _slicedForms():
            with self.subTest(carrier = name): self.assertEqual(items.GetMutability() == Mutability.Mutable, _is(items, IListBase))

class TestCursorContract(unittest.TestCase):
    """Reformulated B4: TryGetEnumerator() returns a cursor, not a view. A cursor consumes
    a sequence over time instead of exposing a content, so it is not subject to
    transitivity: it is anchored on the source and invalidated straight by the registry.

    Two consequences, both asserted below. A cursor may outlive the revocable that
    produced it, and it may not outlive a mutation of the source. The first needs a
    revocation that does not mutate the source, which no collection path offers: a
    registry of its own supplies it.
    """

    def test_a_cursor_outlives_the_revocable_that_produced_it(self) -> None:
        """The half of the rule that a collection cannot show. Reached through a collection,
        the revocation of the view and the death of the cursor have one and the same cause —
        the source mutation — so no bench built that way can tell survival from coincidence.
        A registry of its own is invalidated directly instead: the view dies, the source is
        never touched, and the cursor must go on."""

        registry: RevocableViewRegistry = RevocableViewRegistry()
        items: _IList[int] = _source()
        view: _ITuple[int] = registry.CreateRevocableView(items.AsReadOnly())
        cursor: IEnumerator[int] = _assertIsNotNone(self, view.TryGetEnumerator())

        self.assertTrue(cursor.MoveNext())

        registry.InvalidateObjects()

        self.assertTrue(_revoked(view))
        self.assertTrue(cursor.MoveNext())              # the view does not carry the cursor away
        self.assertEqual(cursor.GetCurrent(), 2)
        self.assertEqual(_snapshot(items), _createTuple())   # and the source is untouched

    def test_a_cursor_is_anchored_on_the_source_and_not_on_the_view(self) -> None:
        """Telling the two anchorings apart needs a view whose revocation is decoupled from
        its source's mutations: only then does an anchoring on the view show as survival
        where an anchoring on the source shows as death.

        D-8 supplies such a view by accident — Selection.List is revoked by nothing — and
        the bench first built here rested on it, so the step 4 fix would have turned this
        test red with nothing to announce it. A registry of its own supplies the same
        configuration by construction: the view is registered with that registry, which the
        collection never notifies."""

        registry: RevocableViewRegistry = RevocableViewRegistry()
        items: _IList[int] = _source()
        view: _ITuple[int] = registry.CreateRevocableView(items.AsReadOnly())
        cursor = _assertIsNotNone(self, view.TryGetEnumerator())

        self.assertTrue(cursor.MoveNext())

        items.Add(9)

        self.assertFalse(_revoked(view))                    # decoupled by construction, not by defect
        self.assertRaises(DiscardedError, cursor.MoveNext)  # the cursor follows the source all the same

    def test_a_cursor_does_not_outlive_a_mutation_of_the_source(self) -> None:
        """Both cursor states are exercised, not only the advanced one.

        A cursor that has moved and one that never has are different states, and by this
        module's own rule the order of calls is a coverage dimension. No violation was found
        that separates them — a view's cursor dies of the view being revoked rather than
        through the enumerator registry, so removing that registration entirely leaves both
        states dying on all seven types. The second state is covered here rather than left
        to a named bench on one type, so that the absence of a separating violation stops
        being the reason anything is believed.
        """

        def subTest(case: _MutableCaseBase, items: _IList[int]) -> None:
            def exercise(source: _IList[int], advanced: bool) -> None:
                view: _ITuple[int] = source.AsImmutable()
                cursor: IEnumerator[int] = _assertIsNotNone(self, view.TryGetEnumerator())

                if advanced: self.assertTrue(cursor.MoveNext())

                case.Mutate(source)

                self.assertRaises(DiscardedError, cursor.MoveNext)

            # One collection per state: the first mutation would otherwise reach the second.
            with self.subTest(advanced = False): exercise(items, False)
            with self.subTest(advanced = True): exercise(cast(_IList[int], case.Create()), True)

        _subTests(self, subTest)

class TestEnumeratorInvalidation(unittest.TestCase):
    """F1': proof that the mechanism runs, not proof that it has not changed."""

    def test_an_active_enumerator_dies_on_mutation(self) -> None:
        def subTest(case: _MutableCaseBase, items: _IList[int]) -> None:
            enumerator: IEnumerator[int] = _assertIsNotNone(self, items.TryGetEnumerator())

            self.assertTrue(enumerator.MoveNext())

            case.Mutate(items)

            self.assertRaises(DiscardedError, enumerator.MoveNext)

        _subTests(self, subTest)

    def test_a_view_and_an_enumerator_die_on_the_same_notification(self) -> None:
        items: _IList[int] = _source()
        enumerator: IEnumerator[int] = _assertIsNotNone(self, items.TryGetEnumerator())

        enumerator.MoveNext()

        view: ITuple[int] = items.AsImmutable()

        items.Add(9)

        self.assertRaises(DiscardedError, enumerator.MoveNext)
        self.assertTrue(_revoked(view))

class TestMutateBeforeObserving(unittest.TestCase):
    """§4.4: the reverse order. That is where the registry disarming of D-2 used to hide."""

    def test_mutating_before_the_first_view_does_not_disarm_the_registry(self) -> None:
        for case in _MUTABLE:
            for count in (1, 2, 5):
                with self.subTest(type = case.GetName(), mutationsBefore = count):
                    items: IList[int] = cast(IList[int], case.Create())

                    for _ in range(count): case.Mutate(items)

                    view: ITuple[int] = items.AsImmutable()

                    case.Mutate(items)

                    self.assertTrue(_revoked(view))

type _Observers = list[tuple[ICountable, IEnumerator[Any]]]

def _observe(items: _ITuple[Any], observers: _Observers) -> None:
    """What consumer code may do while a write runs: take an immutable view of the collection, and
    start an enumerator over it."""

    enumerator: IEnumerator[Any]|None = items.TryGetEnumerator()

    if enumerator is None or not enumerator.MoveNext(): raise AssertionError("no enumerator could start over the collection")

    observers.append((items.AsImmutable(), enumerator))

def _observingAfterTheFirstItem(items: _ITuple[Any], observers: _Observers) -> Generator[int]:
    yield 9

    _observe(items, observers)

    yield 10

@final
class _ObservingCollection(Collection[int]):
    """A Python Collection of 9 and 10, whose count is known, and whose iteration observes a
    collection after its first item."""

    def __init__(self, items: _ITuple[Any], observers: _Observers) -> None:
        self.__items: _ITuple[Any] = items
        self.__observers: _Observers = observers

    def __len__(self) -> int: return 2
    def __contains__(self, item: object) -> bool: return item in (9, 10)
    def __iter__(self) -> Iterator[int]: return _observingAfterTheFirstItem(self.__items, self.__observers)

@final
class _Hook:
    """Runs an action once, at the next comparison of the items that hold it."""

    def __init__(self) -> None: self.__action: Callable[[], object]|None = None

    def Arm(self, action: Callable[[], object]) -> None: self.__action = action
    def Fire(self) -> None:
        action: Callable[[], object]|None = self.__action

        if action is not None:
            self.__action = None

            action()

@final
class _Compared:
    """An item that fires its hook whenever it is compared, which lets a bench run consumer code
    inside a sorted write."""

    def __init__(self, value: int, hook: _Hook) -> None:
        self.__value: int = value
        self.__hook: _Hook = hook

    def GetValue(self) -> int: return self.__value

    def __lt__(self, other: "_Compared") -> bool:
        self.__hook.Fire()

        return self.__value < other.GetValue()
    def __le__(self, other: "_Compared") -> bool:
        self.__hook.Fire()

        return self.__value <= other.GetValue()
    def __gt__(self, other: "_Compared") -> bool:
        self.__hook.Fire()

        return self.__value > other.GetValue()
    def __ge__(self, other: "_Compared") -> bool:
        self.__hook.Fire()

        return self.__value >= other.GetValue()
    def __eq__(self, other: object) -> bool: return isinstance(other, _Compared) and self.__value == other.GetValue()
    def __hash__(self) -> int: return hash(self.__value)

def _sized() -> ISizedList[int]:
    items: ISizedList[int]|None = TryCreateSizedList(6, [1, 2])

    if items is None: raise AssertionError("the sized list could not be created")

    return items

type _RangeWrite = tuple[str, Function[Any], Callable[[Any, Iterable[int]], object]]

_RANGE_WRITES: ReadOnlyArray[_RangeWrite] = (
    ("List.InsertRange", lambda: List[int]([1, 2]), lambda items, source: items.InsertRange(0, source)),
    ("List.AddRange", lambda: List[int]([1, 2]), lambda items, source: items.AddRange(source)),
    ("SizedList.InsertRange", _sized, lambda items, source: items.InsertRange(0, source)),
    ("SizedList.AddRange", _sized, lambda items, source: items.AddRange(source)),
    ("SortedList.AddRange", lambda: SortedList[int]([1, 2]), lambda items, source: items.AddRange(source)))
"""The range writes of the indexable lists, each with a list of 1 and 2 to write to."""

class TestAWriteReachesWhatItsConsumerCodeCreates(unittest.TestCase):
    """A write runs no consumer code between the invalidation of its registries and the change of
    its container (Immuabilité 6.9 §5, 6.10, fixed by 8c7386cd): what consumer code creates while the
    write runs, an immutable view or a started enumerator, is reached by it. A range write
    invalidates once its first item is read, so that a source that reads the list itself raises and
    leaves it as it was, reads the rest and compares, then invalidates again just before the change;
    a sorted write bisects before it invalidates.

    All these benches but the last fall on c7b93cf9, by assertion, in 17 subtests: the views and the
    enumerators that the comparisons, or the source after its first item, created escaped the write,
    save for a sized list given a generator, which it read whole first; a sized list doubled when it
    read itself, and List.AddRange kept the item it had added (Enumeration 6.5 §2.5). The last one
    guards the order of the refusal of a sized list, which c7b93cf9 also honoured, by reading the
    source whole first; its control rebuilds a list that cannot count a range without reading it."""

    def __assertReached(self, label: str, observers: _Observers) -> None:
        self.assertEqual(len(observers), 1, f"{label}: the consumer code did not run once")

        view, enumerator = observers[0]

        self.assertTrue(_revoked(view), f"{label}: an immutable view taken while the write ran escaped it")

        with self.assertRaises(DiscardedError, msg = f"{label}: an enumerator started while the write ran escaped it"): enumerator.MoveNext()

    def test_a_source_that_reads_the_list_itself_raises_and_leaves_it_as_it_was(self) -> None:
        """Its own iterable, and a generator over it: the first item read, the write invalidates, and
        the source raises at its next step, before anything is written."""

        sources: ReadOnlyArray[tuple[str, Converter[Any, Iterable[int]]]] = (
            ("its own iterable", lambda items: items.AsIterable()),
            ("a generator over it", lambda items: (item for item in items.AsIterable())))

        for label, create, write in _RANGE_WRITES:
            for source, read in sources:
                with self.subTest(write = label, source = source):
                    items: Any = create()
                    held: ReadOnlyArray[int] = tuple(items.AsIterable())

                    with self.assertRaises(InvalidatedError, msg = f"{label} of {source} did not raise"): write(items, read(items))

                    self.assertEqual(tuple(items.AsIterable()), held, f"{label} of {source} changed the list")

    def test_what_the_source_creates_after_its_first_item_dies_with_the_write(self) -> None:
        """A generator, and a Python Collection whose count is known, both of 9 and 10, observing the
        list once they have handed their first item."""

        sources: ReadOnlyArray[tuple[str, Callable[[Any, _Observers], Iterable[int]]]] = (
            ("a generator", _observingAfterTheFirstItem),
            ("a Python Collection", _ObservingCollection))

        for label, create, write in _RANGE_WRITES:
            for source, make in sources:
                with self.subTest(write = label, source = source):
                    items: Any = create()
                    observers: _Observers = []

                    write(items, make(items, observers))

                    self.assertEqual(sorted(items.AsIterable()), [1, 2, 9, 10], f"{label} of {source} did not write its items")

                    self.__assertReached(f"{label} of {source}", observers)

    def test_what_the_comparisons_of_a_sorted_write_create_die_with_it(self) -> None:
        """The comparisons of a sorted list run consumer code: Add bisects, and AddRange sorts and
        merges, before the write invalidates."""

        writes: ReadOnlyArray[tuple[str, Callable[[SortedList[_Compared], _Hook], object], ReadOnlyArray[int]]] = (
            ("Add", lambda items, hook: items.Add(_Compared(1, hook)), (0, 1, 4)),
            ("AddRange of a list", lambda items, hook: items.AddRange([_Compared(3, hook), _Compared(1, hook)]), (0, 1, 3, 4)),
            ("AddRange of a generator", lambda items, hook: items.AddRange(_Compared(value, hook) for value in (3, 1)), (0, 1, 3, 4)))

        for label, write, expected in writes:
            with self.subTest(write = label):
                hook: _Hook = _Hook()
                items: SortedList[_Compared] = SortedList[_Compared]([_Compared(0, hook), _Compared(4, hook)])
                observers: _Observers = []

                hook.Arm(lambda: _observe(items, observers))

                write(items, hook)

                self.assertEqual(tuple(item.GetValue() for item in items.AsIterable()), expected, f"{label} did not write in order")

                self.__assertReached(label, observers)

    def test_a_sized_list_refuses_a_range_whose_count_it_knows_before_invalidating(self) -> None:
        """Nine items on a list of two that holds six: a count read without iterating the source is
        refused before anything is invalidated, so the views and the enumerators already there survive
        the refusal. A generator, whose count is not known until it is read, is not concerned."""

        sources: ReadOnlyArray[tuple[str, Function[Iterable[int]]]] = (
            ("an FW List", lambda: List[int](list(range(9)))),
            ("an exact list", lambda: list(range(9))),
            ("an exact tuple", lambda: tuple(range(9))),
            ("a Python Sequence", lambda: range(9)))

        for source, create in sources:
            with self.subTest(source = source):
                items: ISizedList[int] = _sized()
                observers: _Observers = []

                _observe(items, observers)

                self.assertFalse(items.TryInsertRange(0, create()), f"the range of {source} was not refused")
                self.assertEqual(tuple(items.AsIterable()), (1, 2), f"the refusal of {source} changed the list")

                view, enumerator = observers[0]

                self.assertFalse(_revoked(view), f"the refusal of {source} revoked a view")
                self.assertTrue(enumerator.MoveNext(), f"the refusal of {source} stopped an enumerator")

class TestSelectionStratum(unittest.TestCase):
    """The Selection stratum routes to its source's registry rather than keeping one.

    This class recorded D-8 for five passes: three types kept a registry of their own,
    and the two whose source is immutable carried a third status — the defect was
    established structurally but could not be exercised, so it sat under a skip.

    The defect was architectural, not local: the adapters inherited the registry
    ownership of a root collection, so they neither routed nor armed what they owned.
    Missing base classes were added and the three now route like the other two. The
    benches below are what is left of it — the conformance, asserted rather than the
    defect recorded.

    Two shapes are exercised, because the constructors take either road depending on
    what they are handed: a source that already satisfies the target interface is kept
    and routed to, one that does not is materialised and becomes the source itself.
    """

    def test_selection_list_routes_to_its_source_registry(self) -> None:
        """The road where the source is kept: a List already satisfies IList."""

        source: _IList[int] = _source()
        items: _IList[str] = SelectionList[int, str](source, Converters[int, str](str, int))

        self.assertIs(items.GetCollectionMonitors(), source.GetCollectionMonitors())

    def test_selection_equatable_tuple_routes_to_its_source_registry(self) -> None:
        source: IEquatableTuple[int] = _equatableSource()
        items: IEquatableTuple[str] = SelectionEquatableTuple[int, str](source, str)

        self.assertIs(items.GetCollectionMonitors(), source.GetCollectionMonitors())

    def test_selection_hashable_tuple_routes_to_its_source_registry(self) -> None:
        source: IHashableTuple[int] = _hashableSource()
        items: IHashableTuple[str] = SelectionHashableTuple[int, str](source, str)

        self.assertIs(items.GetCollectionMonitors(), source.GetCollectionMonitors())

    def test_an_incompatible_source_is_materialised_and_becomes_the_source(self) -> None:
        """The other road, stated positively — it used to sit here as a skip.

        A List does not satisfy IEquatableTuple, so it is materialised. What the wrapper
        then holds is the materialisation, and the object handed in is no longer its
        source: mutating it must leave both the content and the view untouched. The two
        clauses belong together. The surviving view alone would read as a revocation that
        failed to happen; paired with the unchanged content it says the opposite, which is
        that nothing happened to revoke.
        """

        source: _IList[int] = _source()
        items: IEquatableTuple[str] = SelectionEquatableTuple[int, str](cast(Any, source), str)
        content: ReadOnlyArray[str] = _snapshot(cast(ITuple[str], items))
        view: ITuple[str] = cast(_ITuple[str], items).AsImmutable()

        source.Add(9)
        gc.collect()

        self.assertEqual(_snapshot(cast(ITuple[str], items)), content)
        self.assertFalse(_revoked(view))
        self.assertEqual(_snapshot(view), content)

    def test_a_kept_source_that_can_change_revokes_through_the_converter(self) -> None:
        """The hardest case the correction has to hold, and the one that could not be
        built when the defect was being argued about.

        Exercising a missing route on the equatable stratum needs a source that is both
        an IEquatableTuple — so that it is kept rather than materialised — and able to
        change. A census found none: the concrete ones are tuple-backed, the circular one
        changes but takes no part in the mechanism, and the ordered set's tuple would have
        served but its only public entry recursed without end. That entry was repaired,
        so the case exists now.

        It is the sharpest check available on this stratum: the source is kept, it does
        change, and the view has to die. Keep it whatever else moves — it is the one bench
        standing between this stratum and a silent return of the defect.
        """

        items = CreateOrderedSet([1, 2, 3])
        source: IEquatableTuple[int] = items.AsTuple()
        converted: IEquatableTuple[str] = SelectionEquatableTuple[int, str](source, str)

        self.assertIs(converted.GetCollectionMonitors(), source.GetCollectionMonitors())

        view: ITuple[str] = cast(_ITuple[str], converted).AsImmutable()

        self.assertEqual(_snapshot(cast(ITuple[str], converted)), ("1", "2", "3"))

        items.Add(9)
        gc.collect()

        self.assertEqual(_snapshot(source), (1, 2, 3, 9), "the kept source is expected to change")
        self.assertTrue(_revoked(view))

    def test_mutating_the_source_revokes_a_selection_view(self) -> None:
        source: _IList[int] = _source()
        items: IList[str] = SelectionList[int, str](source, Converters[int, str](str, int))
        view: ITuple[str] = cast(_ITuple[str], items).AsImmutable()

        source.Add(9)

        self.assertTrue(_revoked(view))

    def test_mutating_the_selection_itself_revokes_its_view(self) -> None:
        items: IList[str] = SelectionList[int, str](_source(), Converters[int, str](str, int))
        view: ITuple[str] = cast(_ITuple[str], items).AsImmutable()

        items.Add("9")

        self.assertTrue(_revoked(view))

class TestProjectionGenerationIdentity(unittest.TestCase):
    """C2 by producer: a projection is a producer of views in its own right.

    The benches above establish identity and distinctness on root types. A projection sits
    one level below, and the failure mode it is exposed to is a registry shared upward or
    a deduplicator keyed on the root rather than on the producer — neither of which a
    sweep over roots can see.
    """

    def test_two_views_of_one_projection_are_the_same_instance(self) -> None:
        """S11. One producer, one generation — the producer here being the projection."""

        def project(_: _MutableCaseBase, __: IList[int], projection: ITupleBase[int], ___: ITuple[int]) -> None:
            self.assertIs(projection.AsImmutable(), projection.AsImmutable())

        _project(self, project)

    def test_a_source_and_its_reversal_yield_distinct_views_that_die_together(self) -> None:
        """S12, on the projection it names.

        Distinctness alone would be satisfied by a projection whose views are simply never
        registered — which is D-8's shape — so the death of both on one mutation is
        asserted in the same breath.
        """

        for case in _MUTABLE:
            with self.subTest(type = case.GetName()):
                items: IList[int] = cast(IList[int], case.Create())
                reversal: ITupleBase[int] = cast(ITupleBase[int], items.AsReversed())

                rootView: ITuple[int] = items.AsImmutable()
                reversedView: ITuple[int] = reversal.AsImmutable()

                self.assertIsNot(rootView, reversedView)
                self.assertFalse(_revoked(rootView))
                self.assertFalse(_revoked(reversedView))

                case.Mutate(items)

                self.assertTrue(_revoked(rootView))
                self.assertTrue(_revoked(reversedView))

    def test_a_projection_that_preserves_the_content_shares_the_view(self) -> None:
        """The other face of S12, and evidence for the sharing rule step 4 has to settle.

        S12 pairs a source with its reversal, which presents a different content. The two
        remaining projection forms do not: AsReadOnly and AsFixedSize narrow the write
        surface and leave the observable content identical. Measured here, both hand back
        the very instance the root hands back — which is the candidate rule of `4.1` §4.1,
        *one revocable per distinct observable content*, showing up as behaviour rather
        than as a proposal.

        Recorded as an observation, not endorsed as a contract: what step 4 has to decide
        is whether this is the rule or an accident of the current wiring. Either way, a
        change here should be deliberate, and this bench is what makes it visible.
        """

        shared: tuple[str, ...] = ("AsReadOnly", "AsFixedSize")

        for case in _MUTABLE:
            items = cast(IList[int], case.Create())

            for name, projection in _projections(items):
                if name not in shared: continue

                with self.subTest(type = case.GetName(), projection = name):
                    self.assertIsNot(projection, items)
                    self.assertIs(cast(ITupleBase[int], projection).AsImmutable(), items.AsImmutable())

class TestConversionStratum(unittest.TestCase):
    """S10 and C7 across a conversion.

    Every derivation the benches above exercise keeps the element type: reversal changes
    the order, read-only and fixed-size narrow the write surface. A converter changes what
    the elements *are*, and it is the one form where the registration could plausibly stop
    at the adapter — the adapter holds a container of TIn and presents TOut, so it has a
    reason of its own to own a registry.
    """

    def test_mutating_the_inner_source_revokes_a_view_on_the_converter(self) -> None:
        """S10 proper: the registration reaches the root across the conversion."""

        source: _IList[int] = _source()
        items: _ConvertingTuple = _ConvertingTuple(cast(Any, source))
        view: ITuple[str] = items.AsImmutable()

        self.assertEqual(_snapshot(cast(ITuple[Any], view)), ("1", "2", "3"))

        source.Add(9)
        gc.collect()

        self.assertTrue(_revoked(view))

    def test_the_converter_routes_to_the_registry_of_its_source(self) -> None:
        """C7 read on the wiring rather than on the effect, so that a pass that revokes for
        the wrong reason does not read as conformant."""

        source: _IList[int] = _source()

        self.assertIs(_ConvertingTuple(cast(Any, source)).GetCollectionMonitors(), source.GetCollectionMonitors())

    def test_the_converting_list_routes_to_the_registry_of_its_source(self) -> None:
        """Where D-8 actually lived, and where it was fixed.

        The dossier characterised D-8 on `Abstraction.Selection`. It was not theirs: the
        converting *list* of `Abstract.Collection` kept a registry of its own while the
        converting *tuple* beside it routed, and Selection inherited the gap rather than
        introducing it. The correction landed here, by supplying the base classes the
        hierarchy was missing.
        """

        source: _IList[int] = _source()

        self.assertIs(_ConvertingList(cast(Any, source)).GetCollectionMonitors(), source.GetCollectionMonitors())

    def test_mutating_the_inner_source_revokes_a_view_on_the_converting_list(self) -> None:
        """The behavioural face of the bench above. It is the one that matters: routing
        is the mechanism, revocation is what the consumer sees."""

        source: _IList[int] = _source()
        view: ITuple[str] = _ConvertingList(cast(Any, source)).AsImmutable()

        source.Add(9)
        gc.collect()

        self.assertTrue(_revoked(view))

def _readersOfACollectionOfTheFramework() -> Iterator[tuple[str, Function[object], _ITuple[int]]]:
    """Every collection of the abstraction that reads a collection of the framework without copying it, over each
    collection of the framework that it accepts, and the forms built on such a collection: the name, a write made through
    the framework on what it reads, and the collection that reads it (D-157)."""

    def asMutableSequence(items: _IList[int]) -> MutableSequence[int]:
        if isinstance(items, MutableSequence): return cast(MutableSequence[int], items)

        raise AssertionError("a collection read is not a MutableSequence")
    def asSequence(items: _ITuple[int]) -> Sequence[int]:
        if isinstance(items, Sequence): return cast(Sequence[int], items)

        raise AssertionError("a collection read is not a Sequence")
    def sized(items: MutableSequence[int]) -> _ITuple[int]:
        result: _ITuple[int]|None = TryCreateSizedList(8, items)

        if result is None: raise AssertionError("the sized list could not be created")

        return result
    def setFirst(items: _IList[int]) -> Function[object]: return lambda: items.SetAt(0, 9)

    converters: Converters[int, int] = Converters[int, int](int, int)
    inners: ReadOnlyArray[tuple[str, Function[_IList[int]]]] = (
        ("a list", _source),
        ("a sized list", _sized),
        ("the reversed form of a list", lambda: List[int]([3, 2, 1]).AsReversed()),
        ("a circular list", lambda: CircularList[int](List[int]([3, 1, 2]), 1)),
        ("a rotatable list", lambda: RotatableList[int](List[int]([3, 1, 2]), 1)),
        ("a selection list", lambda: SelectionList[int, int](_source(), converters)),
        ("an observable collection", lambda: ObservableCollection[int](_source())))
    encapsulators: ReadOnlyArray[tuple[str, Callable[[MutableSequence[int]], _ITuple[int]]]] = (
        ("a list", lambda items: List[int](items)),
        ("an array", lambda items: Array[int](items)),
        ("a sized list", sized))

    for innerName, createInner in inners:
        for outerName, encapsulate in encapsulators:
            inner: _IList[int] = createInner()

            yield (f"{outerName} over {innerName}", setFirst(inner), encapsulate(asMutableSequence(inner)))

    tuples: ReadOnlyArray[tuple[str, Callable[[Sequence[int]], _ITuple[int]]]] = (
        ("a tuple", lambda items: Tuple[int](items)),
        ("an equatable tuple", lambda items: EquatableTuple[int](items)))

    for tupleName, createTuple in tuples:
        source: List[int] = _source()

        yield (f"{tupleName} over a list", setFirst(source), createTuple(source))

        source = _source()

        yield (f"{tupleName} over the read-only form of a list", setFirst(source), createTuple(asSequence(source.AsReadOnly())))

        array: Array[int] = Array[int]((1, 2, 3))

        yield (f"{tupleName} over an array", lambda: array.SetAt(0, 9), createTuple(array))

        sortedList: SortedList[int] = SortedList[int]((1, 2, 3))

        yield (f"{tupleName} over a sorted list", lambda: sortedList.Add(9), createTuple(sortedList))

    inner = _source()

    yield ("a circular list over a list over a list", setFirst(inner), CircularList[int](List[int](inner), 1))

    source = _source()

    yield ("a circular tuple over a tuple over the read-only form of a list", setFirst(source), CircularTuple[int](Tuple[int](asSequence(source.AsReadOnly())), 1))

    source = _source()

    yield ("a selection tuple over a tuple over the read-only form of a list", setFirst(source), SelectionTuple[int, int](Tuple[int](asSequence(source.AsReadOnly())), int))

class TestACollectionFollowsTheCollectionOfTheFrameworkThatItReads(unittest.TestCase):
    """D-157: a list, an array, a sized list or a tuple of the abstraction reads without copying a sequence that it
    receives, collections of the framework included, and a write made through the framework on such a collection reached
    none of its registries. It now subscribes to the collection of the framework that it reads, through the collection
    registry of the latter, as a circular list does: the write revokes its immutable view and invalidates its enumerators,
    and those of the forms built on it. A Python sequence escapes the framework, and is not followed."""

    def test_a_write_on_what_it_reads_revokes_its_view_and_invalidates_its_enumerators(self) -> None:
        for name, write, reader in _readersOfACollectionOfTheFramework():
            with self.subTest(collection = name):
                view: _ITuple[int] = reader.AsImmutable()
                enumerator: IEnumerator[int] = _assertIsNotNone(self, reader.TryGetEnumerator())

                self.assertTrue(enumerator.MoveNext())

                write()

                self.assertTrue(_revoked(view), f"the write of what {name} reads left its immutable view live")
                self.assertRaises(DiscardedError, enumerator.MoveNext)

    def test_its_registries_do_not_outlive_it(self) -> None:
        """The collection read may outlive the one that reads it: the subscription holds the registries of the latter
        weakly, as for a circular list, so that they leave it once the collection that reads it is dropped. A write of
        the collection read then still revokes its own view."""

        readers: ReadOnlyArray[tuple[str, Callable[[List[int]], Any]]] = (
            ("a list", lambda items: List[int](items)),
            ("an array", lambda items: Array[int](items)),
            ("a sized list", lambda items: TryCreateSizedList(8, items)),
            ("a tuple", lambda items: Tuple[int](items)))

        for name, read in readers:
            with self.subTest(collection = name):
                source: List[int] = _source()
                reader: Any = read(source)
                registries: weakref.ReferenceType[Any] = weakref.ref(reader._GetCollectionRegistries())

                reader.AsImmutable()

                del reader
                gc.collect()

                self.assertIsNone(registries(), f"the registries of {name} outlived it")

                view: _ITuple[int] = source.AsImmutable()

                source.Add(9)

                self.assertTrue(_revoked(view), f"the write of the list read by {name} no longer revokes its own view")

class TestAnArrayCollectionHoldsItsOwnCells(unittest.TestCase):
    """D-158: an ArrayCollection read an array of cells that it received, so that a cell held elsewhere and written by
    SetValue changed what it read without its registries seeing it: ToImmutable gave back the copy of before, its
    immutable view was not revoked, and its enumerators were not invalidated. It now receives items and creates its own
    cells, and ArrayList and the slices hand the cells that they create to the class that they share with it: nothing
    that a consumer holds reaches its cells. A bench on the tree before ce361ced is not possible, its constructor taking
    cells; the control rebuilds the sharing with the present constructor."""

    def test_a_write_of_what_it_was_given_does_not_reach_it(self) -> None:
        sources: ReadOnlyArray[tuple[str, Function[MutableSequence[int]]]] = (("a Python list", lambda: [1, 2, 3]), ("a list of the framework", lambda: List[int]([1, 2, 3])))

        for name, createSource in sources:
            with self.subTest(source = name):
                source: MutableSequence[int] = createSource()
                collection: ArrayCollection[int] = ArrayCollection[int](source)
                copy: object = collection.ToImmutable()

                source[0] = 9

                self.assertEqual(_snapshot(collection), (1, 2, 3), f"the write of {name} reached the ArrayCollection built on it")
                self.assertIs(collection.ToImmutable(), copy, "the ArrayCollection did not keep its copy, although it did not change")

class TestStatusCarriesTheCause(unittest.TestCase):
    """G11', the half that belongs to this chantier.

    The original G11 asked for two distinct enumerator substitutions and that the registry
    path take the second. No enumerator substitution exists any more — the whole
    `IInvalidatable*Enumerator` family was removed and the cause now travels through an
    iteration status — so the invariant was reformulated on the correspondence table.

    The mapping half of that table already lives in `Tests/Collections/Enumeration.py`,
    asserted on a synthetic status, `Faulted` included. What no synthetic status can show
    is that a real revocation reaches `Revoked` at all, and that is precisely what G11
    guarded: a path that keeps taking the old route by inertia compiles, passes, and never
    raises. So what is asserted here is the path, not the mapping.

    `Faulted` is absent by decision, not by omission: producing a genuine fault of the
    iteration body calls for a synthetic enumerator, which is the other module's business
    and where it is already covered.
    """

    def __GetStates(self) -> dict[str, tuple[IterationResult, type[InvalidOperationError]|None]]:
        return {"idle":        (IterationResult.Idle,        None),
                "completed":   (IterationResult.Completed,   None),
                "stopped":     (IterationResult.Stopped,     InvalidOperationError),
                "invalidated": (IterationResult.Invalidated, InvalidatedError),
                "revoked":     (IterationResult.Revoked,     InvalidatedError)}

    def __Build(self, state: str) -> IEnumerator[int]:
        items: _IList[int] = _source()

        match state:
            case "idle":
                return _assertIsNotNone(self, items.TryGetEnumerator())

            case "completed":
                enumerator: IEnumerator[int] = _assertIsNotNone(self, items.TryGetEnumerator())

                while enumerator.MoveNext(): pass

                return enumerator

            case "stopped":
                enumerator = _assertIsNotNone(self, items.TryGetEnumerator())

                enumerator.MoveNext()
                enumerator.Stop()

                return enumerator

            case "invalidated":
                enumerator = _assertIsNotNone(self, items.TryGetEnumerator())

                enumerator.MoveNext()
                items.Add(9)

                return enumerator

            case "revoked":
                cursor: IEnumerator[int] = _assertIsNotNone(self, items.AsImmutable().TryGetEnumerator())

                cursor.MoveNext()
                items.Add(9)

                return cursor

            case _: raise AssertionError(state)

    def test_the_table_holds_on_every_state(self) -> None:
        """Five states, reached through real collections rather than declared."""

        for state, (result, errorType) in self.__GetStates().items():
            with self.subTest(state = state):
                enumerator: IEnumerator[int] = self.__Build(state)

                gc.collect()

                status = enumerator.GetStatus()
                error = status.TryGetIterationError()

                self.assertEqual(status.GetResult(), result)

                if errorType is None: self.assertIsNone(error)
                else: self.assertIs(type(error), errorType)

    def test_revocation_does_not_fall_back_on_the_generic_error(self) -> None:
        """The clause G11 existed for.

        A revoked cursor and an invalidated enumerator must both name the cause, and a
        consumer must not have to tell them apart. Landing on a bare InvalidOperationError
        — what a path taking the old route by inertia would produce — is the failure this
        rules out, and `assertIs` on the type is what rules it out: InvalidatedError is
        itself an InvalidOperationError, so an isinstance check would accept the bug.
        """

        for state in ("invalidated", "revoked"):
            with self.subTest(state = state):
                error = self.__Build(state).GetStatus().TryGetIterationError()

                self.assertIs(type(error), InvalidatedError)
                self.assertIsInstance(error, DiscardedError)

class TestProtocolReversal(unittest.TestCase):
    """reverse() reverses, on every type that offers the door.

    The mutator table above measures the named API only; the protocol face was measured
    nowhere outside the ordered set's own module, which is how a reversal that silently
    did nothing survived a whole commit. That was D-55, found here and closed: this class
    is what keeps it closed. The door is AsMutableSequence(), so the types that decline
    it -- a sorted list, any fixed-size array -- are absent here by their own lattice
    position rather than by an exclusion, per 5.30.
    """

    def __GetSubjects(self) -> ReadOnlyArray[tuple[str, Any]]:
        """The instances to reverse.

        The conversion stratum is added by hand: it is the one type in this module that
        offers the door without sitting in the registry table, and it is one of the two
        the hook left behind when it was introduced.
        """

        subjects: list[tuple[str, Any]] = [(case.GetName(), case.Create()) for case in _MUTABLE]

        subjects.append(("ConvertingList", _ConvertingList(_source())))

        return tuple((name, items) for name, items in subjects if callable(getattr(items, "AsMutableSequence", None)))

    @staticmethod
    def __Reverse(items: Any) -> tuple[ReadOnlyArray[Any], ReadOnlyArray[Any]]:
        before: ReadOnlyArray[Any] = _snapshot(cast(_ITuple[Any], items))

        items.AsMutableSequence().reverse()

        return before, _snapshot(cast(_ITuple[Any], items))

    def test_the_reversal_reverses(self) -> None:
        subjects: ReadOnlyArray[tuple[str, Any]] = self.__GetSubjects()

        self.assertGreaterEqual(len(subjects), 4, "the reversal perimeter has emptied; this bench would prove nothing")

        for name, items in subjects:
            with self.subTest(case = name):
                before, after = self.__Reverse(items)

                self.assertEqual(after, tuple(reversed(before)),
                                 f"{name}.reverse() left the order unchanged" if after == before else f"{name}.reverse() produced {after}")

    def __AssertReversesItsContainer[TIn, TOut](self, create: Function[_IList[TIn]], converters: Converters[TIn, TOut]) -> None:
        """Reverses a selection list, by itself then through its reversed view, and checks the items
        that its container holds."""

        def reverse(items: _IList[TOut]) -> None:
            # A refusal is a failure of the bench, not an error of it.
            try: items.AsMutableSequence().reverse()
            except DuplicateKeyError as error: self.fail(f"reverse() was refused: {error}")

        def getSelection(items: _IList[TOut]) -> _IList[TOut]: return items
        def getReversedView(items: _IList[TOut]) -> _IList[TOut]: return items.AsReversed()

        for through, select in (("the selection list", getSelection), ("its reversed view", getReversedView)):
            with self.subTest(through = through):
                source: _IList[TIn] = create()
                before: ReadOnlyArray[Any] = _snapshot(source)

                reverse(select(SelectionList(source, converters)))

                self.assertEqual(_snapshot(source), tuple(reversed(before)))

    def test_a_selection_list_keeps_what_its_converters_lose(self) -> None:
        """The items of the container change places and keep their values, as they do through Swap:
        nothing is converted, so nothing of what the converters would lose is lost."""

        converters: Converters[float, int] = Converters(int, float)

        self.__AssertReversesItsContainer(lambda: MakeList(1.4, 2.6, 3.5), converters)

    def test_a_selection_list_over_an_ordered_set_is_reversed(self) -> None:
        """An ordered set refuses the momentary duplicate of a reversal by assignment, and reverses
        itself when it is asked to."""

        def shift(item: int) -> int: return item + 10
        def shiftBack(item: int) -> int: return item - 10

        self.__AssertReversesItsContainer(lambda: CreateOrderedSet(_createTuple()).AsList(), Converters(shift, shiftBack))

# ---------------------------------------------------------------------------
# The non-vacuity control, domiciled
# ---------------------------------------------------------------------------
# `2.5` §10 recorded that this control had no home: rebuilt at every pass, living outside
# the repository, reproducible only as far as a report described it. The C4 counter in
# TestLazyCreation is the counter-example it also carried — a check that the instrument
# bites, kept in the tree. This is that model applied to the harness as a whole.

# A floor, deliberately, not the figure. Measured on f26e751: the four witnesses shed 162
# assertions, and the whole suite 242 over 13 methods. An equality would be a magic number
# that churns with every type added to the tables above, and would be repaired by raising
# it — which is the one repair that destroys the control.
_NON_VACUITY_FLOOR: int = 100

@contextlib.contextmanager
def _breakingRevocation() -> Generator[None]:
    """Rebuilds D-28 for the length of the block.

    The defect: the revocation cookie overrode `_DisposeOverride` without calling
    `super()`, so the substitution installing the throwing value provider never happened
    and the view went on reading through to a live source. The replacement drops the
    `super()` call and keeps everything else the override does, so what is rebuilt is
    D-28 and not a blanket no-op.

    Like `_counting()` and the controls of this module, it reaches past the public API; it
    is confined here and restored on the way out. The substitution
    is a class attribute, hence global while it is installed: the control is sound only
    on a single-threaded run, which is how the suite runs.
    """

    cookieType: Any = _cookieType()
    original: Any = cookieType._DisposeOverride

    def broken(self: Any, reason: DiscardReason) -> None:
        # The private attribute is resolved by suffix rather than spelled out. Spelling it out
        # worked until a generic nested class was added to the cookie: under CPython 3.12 a
        # nested *generic* class makes the rest of the enclosing body mangle private names
        # with the nested class's name instead of the enclosing one, so the spelled-out name
        # silently became wrong and this control stopped reconstructing the defect. 3.13 fixes
        # the mangling and is now the floor, but the technique has no reason to depend on it.
        attributes: dict[str, Any] = cast(dict[str, Any], vars(self))
        name: str = next(key for key in attributes.keys() if key.endswith("__onDisposed"))

        getattr(self, name)(reason)

    cookieType._DisposeOverride = broken

    try: yield
    finally: cookieType._DisposeOverride = original

def _runBenches(benches: ReadOnlyArray[tuple[type[unittest.TestCase], str]]) -> unittest.TestResult:
    """Runs the named benches through a real result object.

    Calling a bench method directly would work — `subTest` is a passthrough with no active
    outcome — but only the first failing assertion would surface, and that behaviour is an
    implementation detail of unittest. A suite and a result are the public API, count every
    sub-test that falls, and keep the per-bench attribution the control is built on.
    """

    result: unittest.TestResult = unittest.TestResult()

    unittest.TestSuite(benchType(name) for benchType, name in benches).run(result)

    return result

def _fallen(result: unittest.TestResult) -> int:
    """Assertions that fell. Errors count with failures: an artificial state may produce
    either — D-33 turned one into the other without changing the total — and the control
    has no reason to distinguish them."""

    return len(result.failures) + len(result.errors)

def _fellIn(result: unittest.TestResult, name: str) -> bool:
    """Whether a named bench is among those that fell. A sub-test reports as _SubTest; the
    bench that owns it is reachable through test_case."""

    return any(getattr(getattr(test, "test_case", test), "_testMethodName", None) == name
               for test, _ in result.failures + result.errors)

class TestHarnessNonVacuity(unittest.TestCase):
    """A green harness is worth nothing unless it can go red.

    Rather than assert a count, which would churn, this names the benches that must fall
    and checks each one: four invariants, four distinct ways of falling. This class is
    never among them, which is what keeps the control from running itself. A defect that
    a single bench sees is rebuilt for that bench alone, by a method of its own.
    """

    def __GetWitnesses(self) -> ReadOnlyArray[tuple[type[unittest.TestCase], str]]:
        return ((TestWritePathCoverage, "test_every_mutator_revokes"),               # C5
                (TestRevocationIsTotal, "test_every_read_path_raises"),              # D1
                (TestGenerationIdentity, "test_generations_chain"),                  # C3
                (TestSourceRelease, "test_a_revoked_view_does_not_pin_its_source"))  # D5

    def test_the_rebuilt_defect_is_a_violation(self) -> None:
        """`2.5` §7, paid for with a false positive: establish that the violation is one
        before concluding anything from what it makes fall. A violation that leaves the
        harness green proves nothing about the harness.

        Two clauses, because D-28 has two faces. The view keeps answering; and it keeps
        answering while its own cookie already reports itself discarded — the substitution
        of the cookie lives in the private body, out of reach of the override, so H8 holds
        and the divergence is exactly the gap D-28 opens.
        """

        with _breakingRevocation():
            items: _IList[int] = _source()
            view: _ITuple[int] = items.AsImmutable()

            items.Add(9)
            gc.collect()

            self.assertFalse(_revoked(view), "D-28 rebuilt, yet the view still refuses to read")
            self.assertIn("revoked", view.ToString().lower(),
                          "the cookie should report itself discarded while the view still answers")

        restored: _IList[int] = _source()
        survivor: _ITuple[int] = restored.AsImmutable()

        restored.Add(9)
        gc.collect()

        self.assertTrue(_revoked(survivor), "the seam was not restored on the way out")

    def test_the_named_benches_fall_on_it(self) -> None:
        """Both halves are asserted. Green on an intact seam is what makes the fall
        attributable to the violation rather than to something already broken."""

        witnesses: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = self.__GetWitnesses()
        intact: unittest.TestResult = _runBenches(witnesses)

        self.assertEqual(_fallen(intact), 0, "the witnesses are expected to pass on an intact seam")

        with _breakingRevocation(): broken: unittest.TestResult = _runBenches(witnesses)

        for benchType, name in witnesses:
            with self.subTest(bench = f"{benchType.__name__}.{name}"):
                self.assertTrue(_fellIn(broken, name), f"{benchType.__name__}.{name} did not fall on the rebuilt defect")

        self.assertGreater(_fallen(broken), _NON_VACUITY_FLOOR,
                           f"only {_fallen(broken)} assertions fell; the control is losing its grip")

    def test_the_immutability_bench_falls_when_an_immutable_tuple_builds_its_registries(self) -> None:
        """As until 6773f581: a tuple that is immutable at its construction built its registries and
        its view monitor all the same. ManagedTupleBase is given them after its constructor."""

        import WinCopies.Collections.Extensions.Collection as collection

        construct: Callable[[Any], None] = getattr(collection.ManagedTupleBase, "__init__")

        def rebuilt(self: Any) -> None:
            construct(self)

            setattr(self, "_ManagedTupleBase__registryProvider", getattr(collection, "_RegistryProvider")(self._CreateRegistryProvider()))

        for name in ("test_a_subject_is_its_own_immutable_view_exactly_when_it_is_immutable", "test_the_collection_monitors_of_an_immutable_subject_do_nothing"):
            with self.subTest(bench = name):
                bench: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = ((TestImmutableViewTyping, name),)

                self.assertEqual(_fallen(_runBenches(bench)), 0, f"{name} is expected to pass on the intact tree")

                with mock.patch.object(collection.ManagedTupleBase, "__init__", rebuilt): broken: unittest.TestResult = _runBenches(bench)

                self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
                self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")

    def test_the_rotation_bench_falls_when_a_rotatable_type_reads_its_source_alone(self) -> None:
        """As at 74b1c87: a circular tuple answered the source mutability of its container, and said it was
        immutable over an immutable one while SetStart rotated it. The rotatable types are given that
        answer back."""

        def fromTheContainer(self: Any) -> Any: return self._GetInnerContainer().GetSourceMutability()

        name: str = "test_a_subject_that_rotates_is_not_immutable"
        bench: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = ((TestImmutableViewTyping, name),)

        self.assertEqual(_fallen(_runBenches(bench)), 0, f"{name} is expected to pass on the intact tree")

        with mock.patch.object(RotatableAbstract, "TryGetSourceMutability", fromTheContainer): broken: unittest.TestResult = _runBenches(bench)

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")

    def test_the_monitor_contract_bench_falls_when_a_tuple_without_a_monitor_returns_itself_regardless(self) -> None:
        """As a GetImmutableView that would not read IsImmutable: a tuple without a view monitor would
        return itself as its immutable view even once it stopped being immutable. The function is
        replaced where the tuple bases import it."""

        import WinCopies.Collections.Abstract.Collection as abstract
        import WinCopies.Collections.Extensions.Collection as collection

        def unchecked(items: Any, monitor: Any) -> Any: return items if monitor is None else monitor.GetImmutableView()

        name: str = "test_a_tuple_that_stops_being_immutable_without_a_view_monitor_raises"
        bench: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = ((TestImmutableViewTyping, name),)

        self.assertEqual(_fallen(_runBenches(bench)), 0, f"{name} is expected to pass on the intact tree")

        with mock.patch.object(collection, "GetImmutableView", unchecked), mock.patch.object(abstract, "GetImmutableView", unchecked): broken: unittest.TestResult = _runBenches(bench)

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")

    def test_the_projection_bench_falls_when_a_reversed_tuple_keeps_its_first_view(self) -> None:
        """As until 4786bbd1: a reversed tuple over a mutable source gave back the first immutable
        view that it had given. The types are private, so they are resolved by name, as the cookie
        is."""

        import WinCopies.Collections.Extensions.View.Reversed as reversedViews

        def keepingTheFirstView(asImmutable: Converter[Any, Any]) -> Converter[Any, Any]:
            def keep(self: Any) -> Any:
                if not hasattr(self, "keptView"): setattr(self, "keptView", asImmutable(self))

                return getattr(self, "keptView")

            return keep

        name: str = "test_every_projection_gives_a_new_generation_after_mutation"
        bench: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = ((TestGenerationIdentity, name),)

        self.assertEqual(_fallen(_runBenches(bench)), 0, f"{name} is expected to pass on the intact tree")

        with contextlib.ExitStack() as stack:
            for typeName in ("_ReversedTuple", "_ReversedEquatableTuple"):
                reversedType: Any = getattr(reversedViews, typeName)

                stack.enter_context(mock.patch.object(reversedType, "AsImmutable", keepingTheFirstView(reversedType.AsImmutable)))

            broken: unittest.TestResult = _runBenches(bench)

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")

    def test_the_encapsulation_bench_falls_without_the_subscription(self) -> None:
        """As at 0cf68f5e: the way through which a collection of the abstraction subscribes to the collection of the
        framework that it reads, TryRegisterMonitor of the forwarding source that holds that collection, is rebuilt to do
        nothing. The tuples, the arrays and the lists all subscribe through it since the forwarding sources (292954e0);
        the circular types, which subscribe through classes of their own, keep their subscription (D-157)."""

        import WinCopies.Collections.Abstraction.Source as source

        def unsubscribed(self: Any, received: Any) -> None: pass

        name: str = "test_a_write_on_what_it_reads_revokes_its_view_and_invalidates_its_enumerators"
        bench: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = ((TestACollectionFollowsTheCollectionOfTheFrameworkThatItReads, name),)

        self.assertEqual(_fallen(_runBenches(bench)), 0, f"{name} is expected to pass on the intact tree")

        with mock.patch.object(source.IForwardingCollectionSource, "TryRegisterMonitor", unsubscribed):
            broken: unittest.TestResult = _runBenches(bench)

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")

    def test_the_lifetime_bench_falls_when_the_subscription_holds_strongly(self) -> None:
        """The same way of subscribing is rebuilt to register the registries in the collection registry of the collection
        read through its RegisterObject, which holds them strongly: the registries of a dropped collection then stay in
        the collection it read. The collection monitors route RegisterObject to RegisterMonitor, so TryRegisterObject
        would not rebuild it."""

        import WinCopies.Collections.Abstraction.Source as source

        def register(container: Any, collectionRegistries: Any) -> None:
            monitors: Any = container.GetCollectionMonitors()

            if collectionRegistries is not None: monitors._GetRegistries().RegisterObject(collectionRegistries)
        def strongly(self: Any, collectionRegistries: Any) -> None: register(self.GetCollection(), collectionRegistries)

        name: str = "test_its_registries_do_not_outlive_it"
        bench: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = ((TestACollectionFollowsTheCollectionOfTheFrameworkThatItReads, name),)

        self.assertEqual(_fallen(_runBenches(bench)), 0, f"{name} is expected to pass on the intact tree")

        with mock.patch.object(source.IForwardingCollectionSource, "TryRegisterMonitor", strongly):
            broken: unittest.TestResult = _runBenches(bench)

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")

    def test_the_array_collection_bench_falls_when_it_shares_what_it_is_given(self) -> None:
        """D-158 rebuilt with the present constructor: the cells of an ArrayCollection read, index by index, the sequence
        that it was given, rather than hold its items."""

        import WinCopies.Collections.Abstraction.Collection as collection

        class Indexed(StructBase[Any]):
            def __init__(self, items: Any, index: int) -> None:
                super().__init__()

                self.__items: Any = items
                self.__index: int = index

            def GetValue(self) -> Any: return self.__items[self.__index]
            def SetValue(self, value: Any) -> None: self.__items[self.__index] = value

        construct: Callable[[Any, Any], None] = getattr(_ArrayCollection, "__init__")

        def sharing(self: Any, items: Any) -> None: construct(self, collection.CreateArray([Indexed(items, index) for index in range(len(items))]))

        name: str = "test_a_write_of_what_it_was_given_does_not_reach_it"
        bench: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = ((TestAnArrayCollectionHoldsItsOwnCells, name),)

        self.assertEqual(_fallen(_runBenches(bench)), 0, f"{name} is expected to pass on the intact tree")

        with mock.patch.object(ArrayCollection, "__init__", sharing): broken: unittest.TestResult = _runBenches(bench)

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")

    def test_the_sized_refusal_bench_falls_when_the_list_cannot_count_a_range_without_reading_it(self) -> None:
        """A sized list that knows no count without iterating the source reads its first item, and
        invalidates, before it can refuse: the views and the enumerators already there do not survive
        the refusal. CountIterable is rebuilt to give up on every source."""

        import WinCopies.Collections.Abstraction.Collection as collection

        name: str = "test_a_sized_list_refuses_a_range_whose_count_it_knows_before_invalidating"
        bench: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = ((TestAWriteReachesWhatItsConsumerCodeCreates, name),)

        self.assertEqual(_fallen(_runBenches(bench)), 0, f"{name} is expected to pass on the intact tree")

        def unknown(items: object) -> None: return None

        with mock.patch.object(collection, "CountIterable", unknown): broken: unittest.TestResult = _runBenches(bench)

        self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
        self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")

    def test_the_selection_reversal_benches_fall_when_it_reverses_by_assignment(self) -> None:
        """A selection list that takes the pairwise default writes back what its converters made of
        each item, and an ordered set refuses the first one."""

        def reverse(self: Any) -> None: self._ReverseDefault()

        for name in ("test_a_selection_list_keeps_what_its_converters_lose", "test_a_selection_list_over_an_ordered_set_is_reversed"):
            with self.subTest(bench = name):
                bench: ReadOnlyArray[tuple[type[unittest.TestCase], str]] = ((TestProtocolReversal, name),)

                self.assertEqual(_fallen(_runBenches(bench)), 0, f"{name} is expected to pass on the intact tree")

                with mock.patch.object(SelectionList, "_Reverse", reverse): broken: unittest.TestResult = _runBenches(bench)

                self.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
                self.assertTrue(_fellIn(broken, name), f"{name} did not fall on the rebuilt defect")

def _spanSubjects() -> ReadOnlyArray[_MutableCaseBase]:
    """The cases whose slice assignment goes through the span hook, measured rather than
    listed: those are the Extensions.IList ones, which is where CanSetRange is declared. A
    type that reaches that interface, or leaves it, is swept here with nothing to edit --
    which is what makes the clauses below facts about the family.

    The filter names the interface the hook is on, and not the Core one it sat on first. The
    two select the same three cases today, so filtering on the wrong one stayed green on a
    coincidence of the current lattice rather than on what this function states -- and a
    computed subset is only worth its computation when it is computed from the thing it is
    about.
    """

    return tuple(case for case in _MUTABLE if isinstance(case.Create(), _IList))


class TestASpanIsValidatedBeforeItIsWritten(unittest.TestCase):
    """A span replacement asks the container before it writes, on every type that offers one.

    D-58: the contiguous branch of SetValues removed the old span before knowing whether the
    new one was accepted, so a refusal reaching InsertRange had nothing left to report and
    what the removal took was gone -- measured on the sized list, where l[1:3] = (7, 8, 9)
    left [0, 3] of [0, 1, 2, 3], and on l[2:4] = (7, 8, 9, 10), which left [0, 1]. Closed by
    Extensions.IList.CanSetRange, asked while the content is still intact.

    The hook has no default answer on purpose: one that said True would reopen the defect
    silently for every constrained container that forgot to narrow it. The first clause below
    is what makes that choice survivable -- it reads the omission off the type rather than
    waiting for a consumer to be destroyed by it.
    """

    def test_every_span_subject_answers_the_hook(self) -> None:
        """Nothing in this framework enforces an abstract member at construction, so an
        implementor who forgets this one keeps the `...` body. Read off the type rather than
        called, because calling it would report the omission as a refusal."""

        # Read out of the class dictionary rather than through the attribute: the comparison
        # is one of identity against the declaration itself, and the attribute route would
        # both reach through a generic whose parameter is unbound here and count as a
        # protected access from outside.
        declared: Any = _IKernelList.__dict__["CanSetRange"]

        for case in _spanSubjects():
            with self.subTest(type = case.GetName()):
                subject: type[Any] = type(cast(IList[int], case.Create()))

                self.assertIsNot(getattr(subject, "CanSetRange", None), declared,
                                 f"{case.GetName()} inherits the abstract CanSetRange and would answer None")

    def test_a_span_that_fits_is_written(self) -> None:
        """Without this one the clause above is vacuous: a hook that refused everything would
        satisfy it, and every slice assignment in the tree would raise."""

        for case in _spanSubjects():
            with self.subTest(type = case.GetName()):
                # Cast to the Extensions face, which is the one carrying the protocol door:
                # the span hook is declared on the Core face and the door is not, so the two
                # are reached through different names for the same object.
                items: _IList[int] = cast(_IList[int], case.Create())
                before: int = items.GetCount()

                items.AsMutableSequence()[1:2] = (7, 8)

                self.assertEqual(items.GetCount(), before + 1, f"{case.GetName()} refused a span its container accepts")
                self.assertEqual((items.GetAt(1), items.GetAt(2)), (7, 8), f"{case.GetName()} wrote the span elsewhere")

    def test_the_types_left_out_are_left_out_by_their_lattice_position(self) -> None:
        """The complement of the computed subset, asserted rather than trusted, per 5.30: a
        subset by measurement says something only if what it excludes is excluded for a
        stated reason. The sorted list and its builder stop at IListBase, which has no positional
        insertion and so no span to replace; the four arrays stop at IArray, whose length is fixed.

        Measured on both faces: the six excluded are neither Extensions.IList nor Core.IList,
        so moving the filter to the first leaves the complement where it was."""

        excluded: ReadOnlyArray[str] = tuple(case.GetName() for case in _MUTABLE if case not in _spanSubjects())

        self.assertEqual(excluded, ("SortedList", "SortedListBuilder", "Array", "ArrayList", "ArrayCollection", "SizedArray"),
                         "the family moved: a type entered or left Extensions.IList")

        for case in _MUTABLE:
            if case.GetName() in excluded:
                with self.subTest(type = case.GetName()):
                    self.assertNotIsInstance(case.Create(), _IList, f"{case.GetName()} is an Extensions.IList and owes the span hook")

    def test_a_refused_span_leaves_the_content_alone(self) -> None:
        """The sized list, which is the one registry subject whose span can be refused for a
        reason of its own: the capacity. The three keys are the ones measured open."""

        for key, values in ((slice(1, 3), (7, 8, 9, 10, 11, 12)), (slice(2, 3), (7, 8, 9, 10, 11, 12)), (slice(0, 0), (7, 8, 9, 10, 11, 12, 13))):
            with self.subTest(key = str(key)):
                items: ISizedList[int] = _sizedList()
                before: ReadOnlyArray[int] = _snapshot(cast(_ITuple[int], items))

                with self.assertRaises(Exception): items.AsMutableSequence()[key] = values

                self.assertEqual(_snapshot(cast(_ITuple[int], items)), before, f"a refused span at {key} changed the content")

# The keys whose start resolves past their stop, which is what "degenerate" means here. Each
# one is degenerate for a different reason -- a plain inversion, two negative bounds, a bound
# past the end, a step above 1 -- because the behaviour below used to be decided by which
# branch of SetValues the key landed in, not by the key being empty.
_DEGENERATE: ReadOnlyArray[slice] = (slice(3, 1), slice(-1, -2), slice(2, 0), slice(4, 2), slice(3, 1, 2), slice(9, 9))

class TestADegenerateSliceIsEmptyOnEveryOperation(unittest.TestCase):
    """A start resolved past its stop is a span of no positions, for all three operations.

    The module used to answer three different things for one key: the slice read as empty and
    the deletion removed nothing, both exactly as CPython does, while the assignment alone
    raised IndexError. Measured over a 4704-key grid, that single guard put the generic
    decomposer at odds with CPython on 1584 keys -- and with the ordered set's own
    decomposer, which had never had the guard, on the same 1584.

    The refusal was an arbitration rather than a defect, and it was arbitrated away once the
    other two operations were on the table. This class is what the arbitration lacked:
    nothing asserted the old behaviour, so removing the guard broke no clause, and nothing
    would have noticed had it been removed by accident. Whichever way the next reader wants
    it, the three operations have to answer together, which is what the clauses below hold.
    """

    @staticmethod
    def __outcome(act: Function[Any], read: Function[Any]) -> tuple[str, Any]:
        """What an operation did: the exception's name or "ok", and what it left behind.

        Both are compared, and the exception only by name: a key the framework refuses where
        CPython accepts is the defect this class exists for, and so is one where both refuse
        and the content differs. Which exception type each raises is D-46's question, not
        this one's, so the type is read rather than the message."""

        try:
            act()

            return ("ok", read())
        except Exception as exception: return (type(exception).__name__, read())

    def test_the_three_operations_agree_with_cpython(self) -> None:
        """Read, delete and assign, each on its own copy, against a plain list of the same
        content. CPython is the reference because the resolution has followed slice.indices
        since D-64: resolving a bound its way and then declining what it accepts is what the
        guard did. The stepped key is in the table precisely because CPython refuses an
        assignment there -- the outcomes are compared, not assumed to succeed."""

        for case in _spanSubjects():
            for key in _DEGENERATE:
                with self.subTest(type = case.GetName(), key = str(key)):
                    content: ReadOnlyArray[int] = _snapshot(cast(_ITuple[int], cast(_IList[int], case.Create())))

                    def reference(act: Converter[list[int], Any]) -> tuple[str, Any]:
                        model: list[int] = list(content)

                        return self.__outcome(lambda: act(model), lambda: tuple(model))
                    def subject(act: Selector[Any]) -> tuple[str, Any]:
                        items: _IList[int] = cast(_IList[int], case.Create())

                        return self.__outcome(lambda: act(items.AsMutableSequence()), lambda: _snapshot(cast(_ITuple[int], items)))

                    self.assertEqual(subject(lambda door: tuple(door[key])), reference(lambda model: tuple(model[key])), "the slice did not read as CPython reads it")
                    self.assertEqual(subject(lambda door: door.__delitem__(key)), reference(lambda model: model.__delitem__(key)), "the deletion did not do what CPython does")
                    self.assertEqual(subject(lambda door: door.__setitem__(key, (7,))), reference(lambda model: model.__setitem__(key, (7,))), "the assignment did not do what CPython does")

    def test_an_assignment_of_no_items_changes_nothing(self) -> None:
        """The pure no-op, kept apart from the clause above because it is the one case where
        a wrong answer is silent: an empty right-hand side on an empty span writes nothing,
        so only the content afterwards can tell whether the call did anything at all."""

        for case in _spanSubjects():
            for key in _DEGENERATE:
                with self.subTest(type = case.GetName(), key = str(key)):
                    items: _IList[int] = cast(_IList[int], case.Create())
                    before: ReadOnlyArray[int] = _snapshot(cast(_ITuple[int], items))

                    # The outcome, not the content alone: the call must also not raise, and a
                    # bare write would report a refusal as an escaped exception rather than
                    # as this clause failing -- which is how a perturbation stops naming
                    # itself.
                    self.assertEqual(self.__outcome(lambda: items.AsMutableSequence().__setitem__(key, ()), lambda: _snapshot(cast(_ITuple[int], items))),
                                     ("ok", before), "an empty assignment on an empty span did not leave the content alone")

    def test_a_stepped_span_still_demands_its_own_length(self) -> None:
        """Non-vacuity, and the boundary of what the guard's removal gives away: an empty
        stepped span accepts no items and refuses any, which is CPython's rule for an
        extended slice. A removal that went too far would accept them here."""

        for case in _spanSubjects():
            with self.subTest(type = case.GetName()):
                items: _IList[int] = cast(_IList[int], case.Create())
                before: ReadOnlyArray[int] = _snapshot(cast(_ITuple[int], items))

                # ValueError by name, which is the cause CPython names here: the refusal is
                # the extended slice's length, not the bound. Restoring the bound guard makes
                # this clause fall on the name rather than escape as an IndexError.
                self.assertEqual(self.__outcome(lambda: items.AsMutableSequence().__setitem__(slice(3, 1, 2), (7,)), lambda: _snapshot(cast(_ITuple[int], items))),
                                 ("ValueError", before), "an empty stepped span did not refuse its items the way CPython does")

def _normalized(key: slice) -> tuple[int|None, int|None, int]:
    """A key compared semantically: a step of None is a step of 1 in Python slicing, and a
    clause that compared the two literally would call a right answer wrong."""

    return (key.start, key.stop, 1 if key.step is None else key.step)

class TestAReversedKeyIsTheMirrorOfItsKey(unittest.TestCase):
    """ReverseKey answers the mirror, for an empty span as for any other.

    D-67. It collapsed every empty span to slice(0, 0), which is the mirror of exactly one of
    them -- measured, six of seven empty keys on a four-element view came back pointing at
    the wrong end. The member is public and final on Core.IIndexableCollectionBase, and its
    name and signature promise the mirror of a key: a promise unkept is a defect, whatever
    its consumers happen to do with the answer today.

    Which is the reason this bench reads the value rather than a consumer's behaviour. The one
    consumer that revealed the wrong position -- the reversed list's slice assignment -- was
    routed through the primitive in the same lot, for D-66. Had this clause been written
    against that consumer, closing D-66 would have buried D-67 rather than exposed it.

    The step comes back unnegated, unlike a non-empty span's, and that is measured rather
    than chosen for symmetry: CPython reads resizability off the step itself and not off its
    magnitude, so negating an empty span's step of 1 would make it extended and refuse the
    insertion a caller is placing through the answer.
    """

    @staticmethod
    def __view() -> tuple[_IList[int], ReadOnlyArray[int]]:
        """A reversed view and what the inner list holds, which is what the mirror indexes."""

        items: _IList[int] = cast(_IList[int], _source())

        return (items.AsReversed(), _snapshot(cast(_ITuple[int], items)))

    def test_an_empty_span_mirrors_its_position(self) -> None:
        """The insertion point, mirrored: the count less the resolved start, which is one more
        than the mirror of an element. Each key below resolves empty for its own reason."""

        view, inner = self.__view()
        count: int = len(inner)

        for key in (slice(2, 1), slice(-1, -2), slice(1, 1), slice(0, 0), slice(count, count), slice(2, 1, 2)):
            with self.subTest(key = str(key)):
                indices: range = range(*key.indices(count))

                self.assertEqual(len(indices), 0, "the key chosen is not empty: the clause would measure the other branch")

                position: int = count - indices.start

                self.assertEqual(_normalized(view.ReverseKey(key)), (position, position, indices.step), "the empty span did not mirror its position")

    def test_the_mirror_designates_what_the_key_designates(self) -> None:
        """The whole promise, on non-empty spans: the mirrored key must reach, in the inner
        list, the elements the key reaches in the view -- in the mirrored order."""

        view, inner = self.__view()
        count: int = len(inner)

        for key in (slice(0, 2), slice(1, 3), slice(None, None), slice(0, count, 2), slice(1, None)):
            with self.subTest(key = str(key)):
                mirrored: slice = view.ReverseKey(key)

                # No inversion to add on either side: the negated step is what makes the
                # mirrored key enumerate in the view's own order, which is the whole point of
                # negating it. An inversion here would have called a right answer wrong.
                self.assertEqual(tuple(list(inner)[mirrored]), tuple(list(reversed(list(inner)))[key]),
                                 "the mirrored key does not reach the same elements")

    def test_an_empty_mirror_keeps_what_the_step_promises(self) -> None:
        """Non-vacuity on the step, and the boundary the sign decides: an empty span of step 1
        stays resizable through its mirror, and one of another step stays extended. Negating
        the step would swap the first."""

        view, inner = self.__view()

        resizable: list[int] = list(inner)
        resizable[view.ReverseKey(slice(2, 1))] = (7, 8)

        self.assertEqual(len(resizable), len(inner) + 2, "the mirror of an empty resizable span would not take items")

        extended: list[int] = list(inner)

        with self.assertRaises(ValueError): extended[view.ReverseKey(slice(2, 1, 2))] = (7,)

        self.assertEqual(tuple(extended), inner, "the mirror of an empty extended span took items")

class TestAReversedViewAssignsThroughThePrimitive(unittest.TestCase):
    """The reversed view's slice assignment does what CPython does, resizes included.

    D-66. Its protocol face mirrored the key and handed it to the inner list, which cost two
    things. A resize could not pass at all -- v[1:3] = (7,) and v[1:3] = (7, 8, 9) raised
    where CPython resizes -- because the mirror of a non-empty span carries a negated step and
    an extended slice demands its exact length; no single mirrored slice expresses a reversed
    resize, the reversal needing a negative step and the resize a step of 1. And the span was
    never offered to the container, so CanSetRange was skipped and a refusal arrived after the
    removal.

    Fourth occurrence of the shape D-55 named: a protocol face that redoes by itself what the
    layer below was built for. The reading and the deletion were already correct, measured,
    and are held here so that stays true.
    """

    @staticmethod
    def __keys() -> Generator[slice]:
        for start in (None, -2, -1, 0, 1, 3, 9):
            for stop in (None, -2, -1, 0, 1, 3, 9):
                for step in (None, 1, 2, -1): yield slice(start, stop, step)

    def test_the_three_faces_do_what_cpython_does(self) -> None:
        for key in self.__keys():
            for values in ((), (7,), (7, 8), (7, 8, 9)):
                with self.subTest(key = str(key), values = str(values)):
                    source: _IList[int] = cast(_IList[int], _source())
                    model: list[int] = list(reversed(_snapshot(cast(_ITuple[int], source))))

                    def outcome(act: Function[Any], read: Function[Any]) -> tuple[str, Any]:
                        try:
                            act()

                            return ("ok", read())
                        except Exception as exception: return (type(exception).__name__, read())

                    view: Any = source.AsReversed()
                    door: Any = view.AsMutableSequence()

                    self.assertEqual(outcome(lambda: door.__setitem__(key, values), lambda: _snapshot(cast(_ITuple[int], view))),
                                     outcome(lambda: model.__setitem__(key, values), lambda: tuple(model)), "the assignment diverged")

    def test_a_reversed_resize_passes(self) -> None:
        """Named apart because it is the half of D-66 a key grid alone would not explain: the
        span and the right-hand side have different lengths, which the mirrored extended slice
        could never accept."""

        resized: int = 0

        for values in ((7,), (7, 8), (7, 8, 9)):
            with self.subTest(values = str(values)):
                source: _IList[int] = cast(_IList[int], _source())
                view: Any = source.AsReversed()

                # Computed from a plain list of the same content rather than written out: an
                # expectation spelled against a base of another size is a clause that accuses
                # the code of its author's arithmetic.
                content: ReadOnlyArray[int] = _snapshot(cast(_ITuple[int], source))
                model: list[int] = list(reversed(content))

                model[1:3] = values

                if len(model) != len(content): resized += 1

                view.AsMutableSequence()[1:3] = values

                self.assertEqual(_snapshot(cast(_ITuple[int], view)), tuple(model), "a reversed resize did not land where CPython lands it")

        # Counted over the table rather than asserted inside it: a right-hand side of the
        # span's own length is no resize, and a guard applied per value would have called that
        # case a badly chosen key. What has to hold is that the table reaches the half this
        # clause is named for.
        self.assertGreater(resized, 0, "no value in the table resizes: the clause measures the same-length case only")

if __name__ == "__main__": unittest.main()