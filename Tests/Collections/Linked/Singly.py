"""
Unit tests for the singly linked lists (WinCopies.Collections.Linked.Singly), and for the stacks
and queues of every other family, which all implement the interfaces of this module.

IListBase gives a stack two ways of taking several items at once: PushItems pushes them one by
one, so that they pop in reverse, and PushRange lays them as a block, in the order received. A
queue tells the two apart in nothing. Until D-109 closed, the families did not agree on either
-- the list cursors, the singly linked lists and the doubly linked ones each kept their own
order under the one interface -- and no bench pushed anything onto a stack. So the order is
asserted here on every family at once, in one table, where a family that drifts stands out
against the others.
"""

import unittest

from collections.abc import Callable, Iterable, Iterator
from typing import Any, cast
from unittest import mock

import WinCopies.Collections.Linked.Singly as Singly
import WinCopies.Collections.Linked.Singly.Buffer as Buffer

from WinCopies.Collections import EnumerationOrder
from WinCopies.Collections.Abstract.Linked import SinglyLinkedList, SinglyLinkedListBase
from WinCopies.Collections.Abstraction.Collection import CreateList
from WinCopies.Collections.Abstraction.Selection import Converters
from WinCopies.Collections.Abstraction.Selection.Collection import List as SelectionList
from WinCopies.Collections.Core import ICountable
from WinCopies.Collections.Core.Buffering.Collection import BufferedStackBase
from WinCopies.Collections.Enumeration.Core import IEnumerable
from WinCopies.Collections.Linked.Doubly.Welded import CreateList as CreateDoublyList
from WinCopies.Collections.Linked.Singly import IListBase, IList, IReadOnlyList
from WinCopies.Collections.Linked.Singly.Priority import PriorityLevel, PriorityItemList, IPriorityList, PriorityQueue, PriorityStack
from WinCopies.Typing import INullable
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Delegate import Function, Converter

type _Factory = Function[IListBase[int]]
type _Creator = Converter[Iterable[int], IListBase[int]]
type _Push = Callable[[IListBase[int], Iterable[int]], bool]
type _Observation = tuple[int|None, int|None, ReadOnlyArray[int]|None]

_PUSHED: ReadOnlyArray[int] = (1, 2, 3)

_OPERATIONS: ReadOnlyArray[tuple[str, _Push]] = (
    ("PushItems", lambda items, pushed: items.PushItems(pushed)),
    ("PushRange", lambda items, pushed: items.PushRange(pushed)))

_ORDERS: dict[tuple[str, str], ReadOnlyArray[int]] = {
    ("stack", "PushItems"): (3, 2, 1, 9), ("stack", "PushRange"): (1, 2, 3, 9),
    ("queue", "PushItems"): (9, 1, 2, 3), ("queue", "PushRange"): (9, 1, 2, 3)}
"""What a collection holding 9 pops once [1, 2, 3] is pushed onto it: on a stack, the items
pushed one by one come off in reverse and the block in the order it was given; on a queue, both
come off after the 9, in the order given."""

def _drain(items: IListBase[int]) -> ReadOnlyArray[int]:
    """Everything the collection pops, from the first item out to the last, emptying it."""

    popped: list[int] = []

    while True:
        item: INullable[int] = items.TryPop()

        if not item.HasValue(): return tuple(popped)

        popped.append(item.GetValue())

def _head(items: IListBase[int]) -> int|None:
    head: INullable[int] = items.TryPeek()

    return head.GetValue() if head.HasValue() else None

def _selection(items: list[int]) -> SelectionList[int, int]:
    """A converting list over items, which reads each of them plus 10."""

    return SelectionList[int, int](CreateList(items), Converters[int, int](lambda item: item + 10, lambda item: item - 10))

def _prioritised[T: IPriorityList[int, PriorityLevel]](items: T, values: Iterable[int] = (9,)) -> T:
    """A priority list, which takes no items when it is created, given values at its normal level."""

    for value in values: items.Push(value)

    return items

class _ShiftedSinglyLinkedList(SinglyLinkedList[int, int]):
    """Abstract/Linked has no concrete wrapper of its own: this one reads each item of the list it
    wraps plus 10, as the probes of D-109 did. It writes IsEmpty, GetOrder and AsReadOnly, which the
    base leaves to its subclasses; AsReadOnly, which nothing here asks, only raises."""

    def __init__(self, items: IList[int]) -> None: super().__init__(items)

    def _Convert(self, item: int) -> int: return item + 10
    def _ConvertBack(self, item: int) -> int: return item - 10

    def IsEmpty(self) -> bool: return self._GetInnerContainer().IsEmpty()

    def GetOrder(self) -> EnumerationOrder: return self._GetInnerContainer().GetOrder()

    def AsReadOnly(self) -> IReadOnlyList[int]: raise NotImplementedError()

_FAMILIES: ReadOnlyArray[tuple[str, _Factory, _Factory]] = (
    ("list cursor",                        lambda: CreateList([9]).AsStackedCursor(),                   lambda: CreateList([9]).AsQueuedCursor()),
    ("SelectionList cursor",               lambda: _selection([-1]).AsStackedCursor(),                  lambda: _selection([-1]).AsQueuedCursor()),
    ("Linked.Singly",                      lambda: Singly.CreateStack([9]),                             lambda: Singly.CreateQueue([9])),
    ("Linked.Singly, countable",           lambda: Singly.CreateCountableEnumerableStack([9]),          lambda: Singly.CreateCountableEnumerableQueue([9])),
    ("Linked.Singly.Buffer",               lambda: Buffer.CreateBufferedStack([9]),                     lambda: Buffer.CreateBufferedQueue([9])),
    ("Linked.Singly.Buffer, countable",    lambda: Buffer.CreateCountableEnumerableBufferedStack([9]),  lambda: Buffer.CreateCountableEnumerableBufferedQueue([9])),
    ("Linked.Singly.Priority",             lambda: _prioritised(PriorityStack[int]()),                  lambda: _prioritised(PriorityQueue[int]())),
    ("Linked.Doubly cursor",               lambda: CreateDoublyList([9]).AsStackedCursor(),             lambda: CreateDoublyList([9]).AsQueuedCursor()),
    ("Abstract.Linked over Linked.Singly", lambda: _ShiftedSinglyLinkedList(Singly.CreateStack([-1])), lambda: _ShiftedSinglyLinkedList(Singly.CreateQueue([-1]))))
"""Every family of stacks and queues at hand, each holding 9 alone: its stack, then its queue. The
converting families hold -1 and read it as 9."""

class TestEveryStackAndQueuePushesInOneOrder(unittest.TestCase):
    """D-91 and D-109. The list cursor's stack inserted each item at the index of the one before
    it, so that [1, 2, 3] pushed onto [9] read [2, 3, 1, 9] (D-91). Once that was fixed, the cursors
    and Abstraction.Linked laid the items as a block while Linked.Singly pushed them one by one,
    under the one IStack (D-109). Its correction parted PushItems from PushRange, and on the way
    left a stack created from items popping them in the order given, PushRange doing nothing on
    Abstraction.Linked and Abstract.Linked, and PriorityStack's PushRange pushing one by one. No
    bench pushed anything onto a stack, so each was seen with a probe."""

    def test_every_family_pushes_items_one_by_one_and_a_range_as_a_block(self) -> None:
        for family, stack, queue in _FAMILIES:
            for kind, create in (("stack", stack), ("queue", queue)):
                for operation, push in _OPERATIONS:
                    with self.subTest(family = family, kind = kind, operation = operation):
                        items: IListBase[int] = create()

                        push(items, _PUSHED)

                        self.assertEqual(_drain(items), _ORDERS[kind, operation], f"{operation} on the {kind} of {family} pops another order")

    def test_a_stack_created_from_items_pops_them_in_reverse(self) -> None:
        """Creation pushes the items one by one. When 4f86c23 made it lay them as a block, the
        three callers that reverse a sequence through a stack stopped reversing, and 561 benches
        fell elsewhere in the suite (4.29 §3); this one names the cause."""

        stacks: ReadOnlyArray[tuple[str, _Creator]] = (
            ("Linked.Singly.CreateStack",                                   Singly.CreateStack),
            ("Linked.Singly.CreateCountableEnumerableStack",                Singly.CreateCountableEnumerableStack),
            ("Linked.Singly.Buffer.CreateBufferedStack",                    Buffer.CreateBufferedStack),
            ("Linked.Singly.Buffer.CreateCountableEnumerableBufferedStack", Buffer.CreateCountableEnumerableBufferedStack))

        for family, create in stacks:
            with self.subTest(family = family): self.assertEqual(_drain(create(_PUSHED)), (3, 2, 1), f"{family}({list(_PUSHED)}) pops another order")

    def test_every_family_pushes_a_single_item_on_top_or_at_the_back(self) -> None:
        """Push lays one item: on top of a stack, behind the last item of a queue. No bench pushed a
        single item onto a stack that held anything, and the draft of c4a38fd5 laid it on top and
        again at the bottom (Enumeration 6.7 §3)."""

        for family, stack, queue in _FAMILIES:
            for kind, create in (("stack", stack), ("queue", queue)):
                with self.subTest(family = family, kind = kind):
                    items: IListBase[int] = create()

                    for value in _PUSHED: items.Push(value)

                    self.assertEqual(_drain(items), _ORDERS[kind, "PushItems"], f"Push on the {kind} of {family} pops another order")

class _SourceError(Exception):
    """What a failing source raises, so that a bench tells it from any error of the collection."""

def _failing() -> Iterator[int]:
    yield 1
    yield 2

    raise _SourceError()

_SINGLY_LINKED: ReadOnlyArray[tuple[str, str, _Creator, bool]] = (
    ("Linked.Singly.CreateQueue",                                   "queue", Singly.CreateQueue,                            False),
    ("Linked.Singly.CreateCountableQueue",                          "queue", Singly.CreateCountableQueue,                   True),
    ("Linked.Singly.CreateEnumerableQueue",                         "queue", Singly.CreateEnumerableQueue,                  False),
    ("Linked.Singly.CreateCountableEnumerableQueue",                "queue", Singly.CreateCountableEnumerableQueue,         True),
    ("Linked.Singly.CreateStack",                                   "stack", Singly.CreateStack,                            False),
    ("Linked.Singly.CreateCountableStack",                          "stack", Singly.CreateCountableStack,                   True),
    ("Linked.Singly.CreateEnumerableStack",                         "stack", Singly.CreateEnumerableStack,                  False),
    ("Linked.Singly.CreateCountableEnumerableStack",                "stack", Singly.CreateCountableEnumerableStack,         True),
    ("Linked.Singly.Buffer.CreateBufferedQueue",                    "queue", Buffer.CreateBufferedQueue,                    False),
    ("Linked.Singly.Buffer.CreateCountableBufferedQueue",           "queue", Buffer.CreateCountableBufferedQueue,           True),
    ("Linked.Singly.Buffer.CreateCountableEnumerableBufferedQueue", "queue", Buffer.CreateCountableEnumerableBufferedQueue, True),
    ("Linked.Singly.Buffer.CreateBufferedStack",                    "stack", Buffer.CreateBufferedStack,                    False),
    ("Linked.Singly.Buffer.CreateCountableBufferedStack",           "stack", Buffer.CreateCountableBufferedStack,           True),
    ("Linked.Singly.Buffer.CreateCountableEnumerableBufferedStack", "stack", Buffer.CreateCountableEnumerableBufferedStack, True),
    ("Linked.Singly.Priority.PriorityQueue",                        "queue", lambda items: _prioritised(PriorityQueue[int](), items), False),
    ("Linked.Singly.Priority.PriorityStack",                        "stack", lambda items: _prioritised(PriorityStack[int](), items), False))
"""The stacks and queues of Linked/Singly, each with whether its count is asserted: that of every
countable one. The countable buffers count the items they are created with since D-110 closed, and
their count is asserted since."""

def _enumerate(items: IListBase[int]) -> ReadOnlyArray[int]|None:
    """The items of a collection that enumerates them, read without popping any."""

    return tuple(cast(IEnumerable[int], items).AsIterable()) if isinstance(items, IEnumerable) else None

def _observe(items: IListBase[int], counted: bool) -> _Observation:
    """What a reader sees of a collection: its head, its count when it is asserted, and its items
    when it enumerates them."""

    return (_head(items), items.GetCount() if counted and isinstance(items, ICountable) else None, _enumerate(items))

class TestASinglyLinkedPushIsAtomic(unittest.TestCase):
    """D-109, its point (3). From 4f86c23, Linked.Singly's StackBase laid a block from the top down,
    holding the former content aside in a local and hanging it back under the block only once the
    source was spent: a source that failed left the block without the content, [1, 2] where [9]
    was, and a source that read the stack saw it so (4.29 §5). A queue, which pushed one by one,
    kept the start of the block, and a countable list counted it. e81d816 builds the block apart
    and welds it on at once, for the queues as for the stacks, and counts what it pushed only after
    the weld: the collection changes whole or not at all. No bench gave a push a source that
    fails."""

    def test_a_source_that_fails_leaves_the_collection_as_it_was(self) -> None:
        for family, _, create, counted in _SINGLY_LINKED:
            for operation, push in _OPERATIONS:
                with self.subTest(family = family, operation = operation):
                    items: IListBase[int] = create([9])
                    before: _Observation = _observe(items, counted)

                    with self.assertRaises(_SourceError, msg = f"{operation} on {family} did not let the source's error through"): push(items, _failing())

                    self.assertEqual(_observe(items, counted), before, f"{operation} on {family} kept part of a block whose source failed")
                    self.assertEqual(_drain(items), (9,), f"{operation} on {family} lost or kept items when its source failed")

    def test_a_source_that_reads_the_collection_sees_it_as_it_was(self) -> None:
        for family, kind, create, counted in _SINGLY_LINKED:
            for operation, push in _OPERATIONS:
                with self.subTest(family = family, operation = operation):
                    items: IListBase[int] = create([9])
                    before: _Observation = _observe(items, counted)
                    seen: list[_Observation] = []

                    def reading() -> Iterator[int]:
                        yield 1
                        yield 2

                        seen.append(_observe(items, counted))

                        yield 3

                    push(items, reading())

                    self.assertEqual(seen, [before], f"the source of {operation} on {family} saw the collection while it was pushed onto")
                    self.assertEqual(_drain(items), _ORDERS[kind, operation], f"{operation} on {family} pops another order once its source is spent")

_QUEUES: ReadOnlyArray[tuple[str, _Creator]] = tuple((family, create) for family, kind, create, _ in _SINGLY_LINKED if kind == "queue")

class TestAQueueKeepsWhatItHeldWhenABlockFollows(unittest.TestCase):
    """D-109, the regressions of its point (3). The weld of e81d816 hangs a block under the last
    node of a queue, and takes a queue without one for an empty queue; but Push, on an empty queue,
    recorded the first node alone, so that a block pushed after it took the place of its item
    (4.37 §3). 5f36430 has that Push record the last node too. A buffered queue still lost its
    content, whether it was created with it or given it by Push: e81d816 renamed _SetLast to
    _SetLastCookie everywhere but in Buffer.py, so that BufferedQueue defined the setter under the
    old name, the one the weld calls did nothing, and its last node was never recorded (4.38 §3),
    until d4c9197. No bench pushed a block onto a queue that held anything."""

    def test_a_block_follows_a_single_push(self) -> None:
        for family, create in _QUEUES:
            for operation, push in _OPERATIONS:
                with self.subTest(family = family, operation = operation):
                    items: IListBase[int] = create(())

                    items.Push(9)
                    push(items, _PUSHED)

                    self.assertEqual(_drain(items), (9, 1, 2, 3), f"{operation} on {family} after a single Push pops another order")

    def test_a_block_follows_what_the_queue_was_created_with(self) -> None:
        for family, create in _QUEUES:
            for operation, push in _OPERATIONS:
                with self.subTest(family = family, operation = operation):
                    items: IListBase[int] = create([9])

                    push(items, _PUSHED)

                    self.assertEqual(_drain(items), (9, 1, 2, 3), f"{operation} on {family} created with [9] pops another order")

                    items = create([8, 9])

                    items.TryPop()
                    push(items, (1, 2))

                    self.assertEqual(_drain(items), (9, 1, 2), f"{operation} on {family} created with [8, 9] and popped once pops another order")

def _popOnce(items: IListBase[int]) -> None: items.TryPop()
def _clear(items: IListBase[int]) -> None: items.Clear()

class TestAnEmptiedCollectionTakesABlockAsAnEmptyOneDoes(unittest.TestCase):
    """D-120. e6e3bf32 had TryPop call _OnRemoved alone, where it had gone through _OnCleared when it
    took the last node. A queue emptied by TryPop kept that node for its last one, and the weld of a
    block, which reads the last node, hung the block under it, out of reach of the empty head: [9],
    popped, then given [1, 2, 3] by PushItems or PushRange, popped nothing. Push, which starts from
    the empty head, was spared. d4a353b8 calls _OnCleared when TryPop takes the last node. A
    collection emptied by TryPop or by Clear takes a block as one created empty does, the stacks
    included, whose weld reads the head and not the last node. No bench pushed a block onto a
    collection it had emptied."""

    def test_an_emptied_collection_pops_a_block_as_an_empty_one_does(self) -> None:
        emptyings: ReadOnlyArray[tuple[str, ReadOnlyArray[int], Callable[[IListBase[int]], Any]]] = (
            ("one TryPop", (9,), _popOnce), ("TryPop until empty", (8, 9), _drain), ("Clear", (8, 9), _clear))

        for family, _, create, _ in _SINGLY_LINKED:
            for emptying, held, empty in emptyings:
                for operation, push in _OPERATIONS:
                    with self.subTest(family = family, emptying = emptying, operation = operation):
                        fresh: IListBase[int] = create(())
                        items: IListBase[int] = create(held)

                        empty(items)
                        push(fresh, _PUSHED)
                        push(items, _PUSHED)

                        self.assertEqual(_drain(items), _drain(fresh), f"{operation} on {family} emptied by {emptying} pops another sequence than on an empty one")

class TestThePriorityListsPopTheHighestLevelFirst(unittest.TestCase):
    """Found while measuring D-109 (4.33 §3) and closed by 66cde57. A priority list keeps one list
    per level, at the index of the level less the lowest one; _Convert turned that difference back
    into a PriorityLevel, so that every level above Normal, whose difference names no level,
    raised ValueError. No bench pushed at a level."""

    def test_one_item_at_every_level_pops_from_the_highest_down(self) -> None:
        lists: ReadOnlyArray[tuple[str, Function[IPriorityList[int, PriorityLevel]]]] = (("PriorityQueue", PriorityQueue[int]), ("PriorityStack", PriorityStack[int]))

        for family, create in lists:
            with self.subTest(family = family):
                items: IPriorityList[int, PriorityLevel] = create()

                for level in PriorityLevel: items.PushAt(level, level.value)

                self.assertEqual(_drain(items), tuple(range(PriorityLevel.Highest.value, PriorityLevel.Lowest.value - 1, -1)), f"{family} pops its levels in another order")

class TestAConvertingListStacksOnTop(unittest.TestCase):
    """D-92. A converting list's cursors write through a cursor of its source, and both went through
    the source's queued one: Push on the stacked cursor of a SelectionList appended at the end, as a
    queue does. TryPeek and TryPop read the front of both, which is why only Push showed it. No
    bench asked a converting list for a cursor."""

    def test_each_cursor_pushes_at_its_own_end(self) -> None:
        """The list reads [11, 12, 13]."""

        cursors: ReadOnlyArray[tuple[str, Converter[SelectionList[int, int], IListBase[int]], ReadOnlyArray[int]]] = (
            ("stacked", lambda items: items.AsStackedCursor(), (10, 11, 12, 13)),
            ("queued",  lambda items: items.AsQueuedCursor(),  (11, 12, 13, 10)))

        for kind, cursorOf, pushed in cursors:
            with self.subTest(cursor = kind):
                items: SelectionList[int, int] = _selection([1, 2, 3])
                cursor: IListBase[int] = cursorOf(items)

                cursor.Push(10)

                self.assertEqual(tuple(items.AsIterable()), pushed, f"Push(10) on the {kind} cursor wrote elsewhere")
                self.assertEqual(_head(cursor), pushed[0], f"the {kind} cursor peeks another item")

                popped: INullable[int] = cursor.TryPop()

                self.assertEqual(popped.GetValue() if popped.HasValue() else None, pushed[0], f"the {kind} cursor pops another item")
                self.assertEqual(tuple(items.AsIterable()), pushed[1:], f"TryPop on the {kind} cursor removed another item")

type _Buffered = Buffer.IBufferedQueue[int]|Buffer.IBufferedStack[int]

_BUFFERS: ReadOnlyArray[tuple[str, str, Converter[Iterable[int], _Buffered]]] = (
    ("BufferedQueue",                    "queue", Buffer.BufferedQueue[int]),
    ("EnumerableBufferedQueue",          "queue", Buffer.EnumerableBufferedQueue[int]),
    ("CountableBufferedQueue",           "queue", Buffer.CountableBufferedQueue[int]),
    ("CountableEnumerableBufferedQueue", "queue", Buffer.CountableEnumerableBufferedQueue[int]),
    ("BufferedStack",                    "stack", Buffer.BufferedStack[int]),
    ("EnumerableBufferedStack",          "stack", Buffer.EnumerableBufferedStack[int]),
    ("CountableBufferedStack",           "stack", Buffer.CountableBufferedStack[int]),
    ("CountableEnumerableBufferedStack", "stack", Buffer.CountableEnumerableBufferedStack[int]))
"""Every buffer, with the kind of list it is."""

def _read(kind: str, held: ReadOnlyArray[int]) -> ReadOnlyArray[int]:
    """What a buffer created with held reads from its head: a queue in the order given, a stack in
    reverse."""

    return held if kind == "queue" else tuple(reversed(held))

def _turned(read: ReadOnlyArray[int], moves: int) -> ReadOnlyArray[int]:
    """What a buffer that read so reads after that many moves, each sending its head to the back."""

    moves %= len(read)

    return read[moves:] + read[:moves]

class TestABufferTurnsOnMove(unittest.TestCase):
    """D-119. Move() on a buffer advanced its head and linked the old one nowhere. A queue kept it
    linked to the rest but not after its last node: [1, 2, 3] read [2, 3] after it, and an item
    pushed after it was laid after the old head, out of reach, until b20109e5. A stack, which kept
    no bottom node, dropped its old top: [3, 2, 1] read [2, 1], until c4a38fd5 had the buffered
    stacks keep their bottom. A move turns the buffer, as SetStart turns a circular list: the head
    goes to the back, after the last item of a queue and under the bottom of a stack. The read-only
    view moves its buffer too, since moving is what a buffer is for. A move changes no count: the
    count of a countable buffer is read since D-110 closed."""

    def __assertReads(self, items: _Buffered, expected: ReadOnlyArray[int]) -> None:
        if isinstance(items, ICountable): self.assertEqual(items.GetCount(), len(expected), "it counts another number of items")

        enumerated: ReadOnlyArray[int]|None = _enumerate(items)

        if enumerated is not None: self.assertEqual(enumerated, expected, "its enumeration reads another sequence")

        self.assertEqual(_drain(items), expected, "it pops another sequence")

    def test_a_move_sends_the_head_to_the_back(self) -> None:
        for name, kind, create in _BUFFERS:
            for held, moves in (((1, 2), 1), ((1, 2, 3), 1), ((1, 2, 3), 2), ((1, 2, 3), 3)):
                with self.subTest(type = name, held = held, moves = moves):
                    items: _Buffered = create(held)
                    expected: ReadOnlyArray[int] = _turned(_read(kind, held), moves)

                    for _ in range(moves): self.assertIs(items.Move(), True)

                    self.assertEqual(_head(items), expected[0])
                    self.__assertReads(items, expected)

    def test_a_push_after_a_move_lands_where_its_list_puts_it(self) -> None:
        """Behind the moved head on a queue, on top of a stack."""

        for name, kind, create in _BUFFERS:
            with self.subTest(type = name):
                items: _Buffered = create((1, 2, 3))
                turned: ReadOnlyArray[int] = _turned(_read(kind, (1, 2, 3)), 1)

                items.Move()
                items.Push(4)

                self.__assertReads(items, turned + (4,) if kind == "queue" else (4,) + turned)

    def test_the_read_only_view_moves_its_buffer(self) -> None:
        for name, kind, create in _BUFFERS:
            with self.subTest(type = name):
                items: _Buffered = create((1, 2, 3))

                self.assertIs(items.AsReadOnly().Move(), True)
                self.__assertReads(items, _turned(_read(kind, (1, 2, 3)), 1))

    def test_a_move_answers_none_when_empty_and_false_on_a_single_item(self) -> None:
        """Neither moves anything: an empty buffer has no head, and a single item is its own back."""

        for name, _, create in _BUFFERS:
            for held, answer in (((), None), ((1,), False)):
                with self.subTest(type = name, held = held):
                    items: _Buffered = create(held)

                    self.assertIs(items.Move(), answer)
                    self.__assertReads(items, held)

_BUFFERED_STACKS: ReadOnlyArray[tuple[str, Converter[Iterable[int], _Buffered]]] = tuple((name, create) for name, kind, create in _BUFFERS if kind == "stack")

def _pushEach(items: IListBase[int], values: Iterable[int]) -> None:
    for value in values: items.Push(value)

def _pushThenItems(items: IListBase[int]) -> None:
    items.Push(1)
    items.PushItems((2, 3))
def _pushThenRange(items: IListBase[int]) -> None:
    items.Push(1)
    items.PushRange((3, 2))
def _poppedThenItems(items: IListBase[int]) -> None:
    items.TryPop()
    items.PushItems((1, 2, 3))
def _clearedThenPushed(items: IListBase[int]) -> None:
    items.Clear()
    _pushEach(items, (1, 2, 3))

_FILLINGS: ReadOnlyArray[tuple[str, ReadOnlyArray[int], Callable[[IListBase[int]], Any]]] = (
    ("created with the items",            (1, 2, 3), lambda items: None),
    ("Push, item by item",                (),        lambda items: _pushEach(items, (1, 2, 3))),
    ("PushItems",                         (),        lambda items: items.PushItems((1, 2, 3))),
    ("PushRange",                         (),        lambda items: items.PushRange((3, 2, 1))),
    ("Push, then PushItems",              (),        _pushThenItems),
    ("Push, then PushRange",              (),        _pushThenRange),
    ("emptied by TryPop, then PushItems", (9,),      _poppedThenItems),
    ("emptied by Clear, then Push",       (8, 9),    _clearedThenPushed))
"""The ways of filling a stack, each from what it is created with, that leave it reading [3, 2, 1],
1 at the bottom."""

class TestABufferedStackKeepsItsBottom(unittest.TestCase):
    """D-119, its stacks. A buffered stack turns by hanging its old top under its bottom node, which
    it keeps since c4a38fd5: the first item laid on an empty stack, or the bottom of the first block
    welded onto it, and left alone by whatever is laid on top. A way of filling that forgets the
    bottom shows only on the next move, which loses the old top; the draft of c4a38fd5 took the top
    of a block for the bottom (Enumeration 6.7 §3). No bench moved a stack."""

    def test_a_move_turns_the_stack_however_it_was_filled(self) -> None:
        for name, create in _BUFFERED_STACKS:
            for filling, held, fill in _FILLINGS:
                with self.subTest(type = name, filling = filling):
                    items: _Buffered = create(held)

                    fill(items)

                    self.assertIs(items.Move(), True)
                    self.assertEqual(_drain(items), (2, 1, 3), f"{name} filled by {filling} pops another sequence after a move")

    def test_a_push_between_two_moves_leaves_the_bottom_where_it_is(self) -> None:
        """[2, 1, 3] after the first move, [4, 2, 1, 3] after the push, [2, 1, 3, 4] after the
        second move."""

        for name, create in _BUFFERED_STACKS:
            for filling, held, fill in _FILLINGS:
                with self.subTest(type = name, filling = filling):
                    items: _Buffered = create(held)

                    fill(items)
                    items.Move()
                    items.Push(4)
                    items.Move()

                    self.assertEqual(_drain(items), (2, 1, 3, 4), f"{name} filled by {filling} pops another sequence after two moves around a push")

_COUNTABLE_BUFFERS: ReadOnlyArray[tuple[str, Converter[Iterable[int], Buffer.ICountableBuffer[int]]]] = (
    ("CountableBufferedQueue",           Buffer.CountableBufferedQueue[int]),
    ("CountableBufferedStack",           Buffer.CountableBufferedStack[int]),
    ("CountableEnumerableBufferedQueue", Buffer.CountableEnumerableBufferedQueue[int]),
    ("CountableEnumerableBufferedStack", Buffer.CountableEnumerableBufferedStack[int]))

class TestACountableBufferCountsWhatItIsBuiltWith(unittest.TestCase):
    """D-110. A countable buffer handed the items it was built with to its inner buffer, past the
    counter of its wrapper: built with [9], it counted 0, then 1 after a Push and 4 after three more
    items (Collections 4.29 §6). 91d578bb builds the inner buffer empty and pushes the items through
    the wrapper, as the other countable lists do. No bench read the count of a buffer built with
    items."""

    def test_the_count_includes_the_items_built_with(self) -> None:
        for name, create in _COUNTABLE_BUFFERS:
            for held in ((), (9,), (1, 2, 3)):
                with self.subTest(type = name, held = held):
                    items: Buffer.ICountableBuffer[int] = create(held)

                    self.assertEqual(items.GetCount(), len(held), f"{name} built with {list(held)} counts another number of items")

                    items.Push(5)

                    self.assertEqual(items.GetCount(), len(held) + 1, f"{name} built with {list(held)} counts another number of items after a Push")

                    items.PushItems((1, 2, 3))

                    self.assertEqual(items.GetCount(), len(held) + 4, f"{name} built with {list(held)} counts another number of items after PushItems")
                    self.assertEqual(len(_drain(items)), len(held) + 4, f"{name} built with {list(held)} pops another number of items than it was given")
                    self.assertEqual(items.GetCount(), 0, f"{name} built with {list(held)} counts items once emptied")

def _run(bench: type[unittest.TestCase], name: str) -> unittest.TestResult:
    result: unittest.TestResult = unittest.TestResult()

    bench(name).run(result)

    return result

def _detachedBlock(self: Any, items: Iterable[Any]) -> None:
    """Linked.Singly's StackBase.PushItems as it stood at 4f86c23, which 70e4d1e renamed PushRange
    and e81d816 replaced: the first item becomes the top with nothing under it, the others are
    chained below it, and the former content is hung back under the last of them once the source
    is spent."""

    push: Callable[[Any], Any]|None = None

    def pushFirst(item: Any) -> Any:
        cookie: Any

        def pushNext(item: Any) -> Any:
            nonlocal cookie

            return (cookie := self._SetNext(item, cookie))

        nonlocal push

        cookie = self._SetFirstCookie(item)

        push = pushNext

        return cookie

    first: Any = self._GetFirst()
    cookie: Any = None

    push = pushFirst

    for value in items: cookie = push(value)

    if not (first is None or cookie is None): cookie.SetNext(first)

class TestTheStackAndQueueBenchesCanFail(unittest.TestCase):
    """The benches above, run against the code as it stood before each fix: green on the intact
    tree, red on the rebuilt one. A class is reached through its public name or through the
    object, and is the one that carries the attribute rebuilt, or carried it then."""

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, target: Any, rebuilt: dict[str, Any]) -> None:
        self.assertTrue(_run(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, **rebuilt): broken: unittest.TestResult = _run(bench, name)

        self.assertFalse(broken.wasSuccessful(), f"{name} did not fall on the rebuilt defect")

    def test_the_order_bench_falls_when_the_list_cursor_misplaces_its_items(self) -> None:
        """As before fea5bdb (D-91): BufferedStackBase.PushItems, which carries the push of the list
        cursors' stack and of the converting list's, which hands it on, inserted each item at the
        index of the one before it. As at fea5bdb, before edf8dbe: it laid the items as a block,
        added onto an empty stack and inserted from the top down otherwise, one TryInsert each,
        which swallowed a refusal (4.1 §7, 4.28 §2)."""

        def misplaced(self: Any, items: Iterable[Any]) -> None:
            adder: Callable[[int, Any], None]|None = None
            i: int = 0

            def insert(index: int, item: Any) -> None: self._GetSpecializedContainer().TryInsert(index, item)
            def add(index: int, item: Any) -> None:
                nonlocal adder

                if self.IsEmpty(): self._GetSpecializedContainer().Add(item)
                else: insert(index, item)

                adder = insertItem

            def insertItem(index: int, item: Any) -> None:
                nonlocal i

                i += 1

                insert(index, item)

            adder = add

            for item in items: adder(i, item)

        def inserted(self: Any, items: Iterable[Any]) -> None:
            adder: Callable[[Any], None]|None = None

            def add(item: Any) -> None:
                def add(item: Any) -> None: self._GetSpecializedContainer().Add(item)
                def insert(item: Any) -> None:
                    nonlocal adder

                    i: int = 0

                    def insert(index: int, item: Any) -> None: self._GetSpecializedContainer().TryInsert(index, item)
                    def insertItem(item: Any) -> None:
                        nonlocal i

                        i += 1

                        insert(i, item)

                    insert(i, item)

                    adder = insertItem

                nonlocal adder

                if self.IsEmpty():
                    add(item)

                    adder = add

                else: insert(item)

            adder = add

            for item in items: adder(item)

        for state, rebuilt in (("before fea5bdb", misplaced), ("before edf8dbe", inserted)):
            with self.subTest(state = state):
                self.__assertFalls(TestEveryStackAndQueuePushesInOneOrder, "test_every_family_pushes_items_one_by_one_and_a_range_as_a_block", BufferedStackBase, {"PushItems": rebuilt})

    def test_the_order_bench_falls_when_a_doubly_linked_stack_pushes_no_range(self) -> None:
        """As before 210a2b4. PushRange was abstract in IListBase since 70e4d1e, and an abstract
        method does nothing when it is called: Abstraction.Linked.StackBase did not define it, and
        its PushItems laid the items as a block, through AddFirstItems; nor did
        Abstract.Linked.SinglyLinkedListBase, which carries the wrappers' pushes. Each is rebuilt
        alone. Abstraction.Linked is gone since 2131975: the doubly linked stack is now the stacked
        cursor of the doubly linked list, and the class that carries its pushes is reached through
        that cursor."""

        def block(self: Any, items: Iterable[Any]) -> None: self._GetSpecializedContainer().AddFirstItems(items)
        def nothing(self: Any, items: Iterable[Any]) -> None: return None

        doubly: type = next(cls for cls in type(CreateDoublyList([9]).AsStackedCursor()).__mro__ if "PushRange" in vars(cls))

        for base, target, rebuilt in (("the doubly linked stacked cursor", doubly, {"PushItems": block, "PushRange": nothing}),
                                      ("Abstract.Linked.SinglyLinkedListBase", SinglyLinkedListBase, {"PushRange": nothing})):
            with self.subTest(base = base):
                self.__assertFalls(TestEveryStackAndQueuePushesInOneOrder, "test_every_family_pushes_items_one_by_one_and_a_range_as_a_block", target, rebuilt)

    _STACK_BASES: ReadOnlyArray[tuple[str, type]] = (("StackBase", Singly.StackBase), ("BottomTrackingStack", Singly.BottomTrackingStack))
    """StackBase, which every singly linked stack derives from, and BottomTrackingStack,
    StackAbstract until ec06f0ee, which the buffered stacks derive from since c4a38fd5 and which
    derives from StackBase since 6db57790. A substitution that once went to StackBase goes to each
    of them alone: on StackBase it reaches every stack, on BottomTrackingStack the buffered ones
    alone, so that the bench is seen to reach both."""

    def test_the_creation_bench_falls_when_a_stack_lays_its_items_as_a_block(self) -> None:
        """As at 4f86c23, until 70e4d1e: Linked.Singly's StackBase carried a PushItems that laid the
        items as a block. That PushItems is _IStackAdder's since e81d816. The buffered stacks had
        their own from c4a38fd5, _IStackAdderBase's, then _IBottomTrackingStackAdder's from
        ec06f0ee, and push through _IStackAdder's again since 6db57790. The substitution gives it
        back to StackBase, then to BottomTrackingStack."""

        for base, target in self._STACK_BASES:
            with self.subTest(base = base): self.__assertFalls(TestEveryStackAndQueuePushesInOneOrder, "test_a_stack_created_from_items_pops_them_in_reverse", target, {"PushItems": _detachedBlock})

    def test_the_atomicity_benches_fall_when_a_stack_detaches_its_content(self) -> None:
        """As before e81d816: Linked.Singly's StackBase carried a PushRange, the PushItems of 4f86c23
        renamed, that detached the former content until the source was spent. That PushRange is
        _IAdder's since e81d816; the substitution gives it back to StackBase, then to
        BottomTrackingStack."""

        for name in ("test_a_source_that_fails_leaves_the_collection_as_it_was", "test_a_source_that_reads_the_collection_sees_it_as_it_was"):
            for base, target in self._STACK_BASES:
                with self.subTest(bench = name, base = base): self.__assertFalls(TestASinglyLinkedPushIsAtomic, name, target, {"PushRange": _detachedBlock})

    def test_the_single_push_bench_falls_when_a_buffered_stack_also_appends_at_the_bottom(self) -> None:
        """As in the draft of c4a38fd5 (Enumeration 6.7 §3): the _Push of StackAbstract,
        BottomTrackingStack from ec06f0ee, took the body of QueueBase._Push and added the stack's
        push to it, so that each item went on top and again after the bottom node, which became
        it. The buffered stacks push through StackBase._Push since 6db57790; the substitution gives
        BottomTrackingStack a _Push of its own again."""

        def onTopAndAtTheBottom(self: Any, value: Any, first: Any) -> None:
            bottom: Any = self._GetLastCookie()

            self._SetFirstCookie(value, first.GetNode())
            self._SetLastCookie(self._SetNext(value, first if bottom is None else bottom))

        self.__assertFalls(TestEveryStackAndQueuePushesInOneOrder, "test_every_family_pushes_a_single_item_on_top_or_at_the_back", Singly.BottomTrackingStack, {"_Push": onTopAndAtTheBottom})

    def test_the_queue_bench_falls_when_a_single_push_records_no_last_node(self) -> None:
        """As before 5f36430: ListBase.Push, on an empty collection, recorded the first node alone,
        whether the collection was a stack or a queue."""

        def firstOnly(self: Any, value: Any) -> None:
            first: Any = self._GetFirstCookie()

            if first is None: self._SetFirstCookie(value)
            else: self._Push(value, first)

        self.__assertFalls(TestAQueueKeepsWhatItHeldWhenABlockFollows, "test_a_block_follows_a_single_push", Singly.ListBase, {"Push": firstOnly})

    def test_the_queue_bench_falls_when_a_buffered_queue_records_no_last_node(self) -> None:
        """As before d4c9197: BufferedQueue defined _SetLast, so that its _SetLastCookie was the
        abstract method of _IQueueAdderBase, which does nothing. That interface is IAdder from
        c4a38fd5, and ILastNodeProvider since cff11bd3."""

        def unrecorded(self: Any, node: Any) -> None: return None

        self.__assertFalls(TestAQueueKeepsWhatItHeldWhenABlockFollows, "test_a_block_follows_what_the_queue_was_created_with", Buffer.BufferedQueue, {"_SetLastCookie": unrecorded})

    def test_the_priority_bench_falls_when_a_level_index_is_made_a_level(self) -> None:
        """As before 66cde57: PriorityItemList._Convert made the index of a level a PriorityLevel."""

        def converted(self: Any, level: PriorityLevel) -> int: return (level - PriorityLevel.Lowest).value

        self.__assertFalls(TestThePriorityListsPopTheHighestLevelFirst, "test_one_item_at_every_level_pops_from_the_highest_down", PriorityItemList, {"_Convert": converted})

    def test_the_converting_cursor_bench_falls_when_the_stack_writes_through_the_queue(self) -> None:
        """As before c196445: _Buffer sent every write through the queued cursor of its source, the
        stacked buffer's too. c196445 gave each buffer the hook _AsCursor, which the stacked one,
        reached through the object, carries: the substitution has it ask for the queued cursor
        again."""

        def queued(self: Any, source: Any) -> Any: return source.AsQueuedCursor()

        self.__assertFalls(TestAConvertingListStacksOnTop, "test_each_cursor_pushes_at_its_own_end", type(_selection([0]).AsStackedCursor()), {"_AsCursor": queued})

    def test_the_move_bench_falls_when_the_head_only_advances(self) -> None:
        """D-119. As before b20109e5: AbstractBufferedQueue._OnSetFirst, which the move of every
        buffered queue reached, set the new head and the new last node without linking them. As
        before c4a38fd5: AbstractBufferedStack._OnSetFirst set the new head alone. Both are
        AbstractBuffer's one _OnSetFirst since c4a38fd5; each is rebuilt alone, on the class that
        carried it."""

        def advanced(self: Any, first: Any, last: Any) -> None:
            self._SetFirst(first)
            self._SetLastCookie(last)

        def headOnly(self: Any, first: Any, last: Any) -> None: self._SetFirst(first)

        rebuilt: ReadOnlyArray[tuple[str, type, Any]] = (("queue", Buffer.AbstractBufferedQueue, advanced), ("stack", Buffer.AbstractBufferedStack, headOnly))

        for name in ("test_a_move_sends_the_head_to_the_back", "test_a_push_after_a_move_lands_where_its_list_puts_it", "test_the_read_only_view_moves_its_buffer"):
            for kind, target, move in rebuilt:
                with self.subTest(bench = name, kind = kind): self.__assertFalls(TestABufferTurnsOnMove, name, target, {"_OnSetFirst": move})

        for name in ("test_a_move_turns_the_stack_however_it_was_filled", "test_a_push_between_two_moves_leaves_the_bottom_where_it_is"):
            with self.subTest(bench = name, kind = "stack"): self.__assertFalls(TestABufferedStackKeepsItsBottom, name, Buffer.AbstractBufferedStack, {"_OnSetFirst": headOnly})

    def test_the_bottom_benches_fall_when_a_way_of_filling_forgets_the_bottom(self) -> None:
        """Two ways a buffered stack can lose its bottom. As in the draft of c4a38fd5 (Enumeration
        6.7 §3): the weld of _IStackAdderBase, _IBottomTrackingStackAdder from ec06f0ee, took the
        top of the block for the bottom, also when the stack held something; that weld is
        _IStackAdder's since 6db57790, the one of every stack, reached through the object. As
        StackBase has it, which keeps no bottom: BottomTrackingStack._OnSetLast, through which a
        first push and a weld onto an empty stack both set the bottom since 6db57790, does
        nothing."""

        def topAsBottom(self: Any, first: Any, last: Any, range: bool) -> None:
            head: Any = self._GetFirstCookie()

            if range: first, last = last, first

            self._SetFirst(last)

            if head is not None: first.SetNext(head.GetNode())

            self._SetLastCookie(last)

        def unrecorded(self: Any, last: Any) -> None: return None

        welder: type = next(cls for cls in type(Buffer.BufferedStack[int]()).__mro__ if "_Weld" in vars(cls))

        for name in ("test_a_move_turns_the_stack_however_it_was_filled", "test_a_push_between_two_moves_leaves_the_bottom_where_it_is"):
            for state, target, rebuilt in (("the draft's weld", welder, {"_Weld": topAsBottom}), ("a bottom never recorded", Singly.BottomTrackingStack, {"_OnSetLast": unrecorded})):
                with self.subTest(bench = name, state = state): self.__assertFalls(TestABufferedStackKeepsItsBottom, name, target, rebuilt)

    def test_the_count_bench_falls_when_the_items_bypass_the_counter(self) -> None:
        """As before 91d578bb (D-110): the countable buffers handed the items they were built with to
        their inner buffer. _CountableBufferBase, reached by name, carries the constructor of
        CountableBufferedQueue and CountableBufferedStack, whose inner buffers take no items since
        91d578bb: the rebuilt constructor pushes the items into the inner buffer before handing it on,
        which has the same effect. CountableEnumerableBufferedQueueAbstract and
        CountableEnumerableBufferedStackAbstract carry their own. Each is rebuilt alone, and hands
        its inner buffer to the class that follows it in the order of resolution, as super() did:
        CountableCollectionAbstract, then CountableEnumerableBufferBase."""

        countableBufferBase: type = getattr(Buffer, "_CountableBufferBase")

        def throughTheInnerBuffer(self: Any, values: Iterable[Any]) -> None:
            inner: Any = self._CreateBuffer()

            inner.PushItems(values)

            Singly.CountableCollectionAbstract.__init__(self, inner) # pyright: ignore[reportUnknownMemberType]

        def builtWithTheItems(buffer: type) -> Callable[[Any, Iterable[Any]], None]:
            def rebuilt(self: Any, values: Iterable[Any]) -> None: Buffer.CountableEnumerableBufferBase.__init__(self, buffer(values)) # pyright: ignore[reportUnknownMemberType]

            return rebuilt

        rebuilt: ReadOnlyArray[tuple[str, type, Callable[[Any, Iterable[Any]], None]]] = (
            ("_CountableBufferBase", countableBufferBase, throughTheInnerBuffer),
            ("CountableEnumerableBufferedQueueAbstract", Buffer.CountableEnumerableBufferedQueueAbstract, builtWithTheItems(Buffer.EnumerableBufferedQueue)),
            ("CountableEnumerableBufferedStackAbstract", Buffer.CountableEnumerableBufferedStackAbstract, builtWithTheItems(Buffer.EnumerableBufferedStack)))

        for base, target, constructor in rebuilt:
            with self.subTest(base = base): self.__assertFalls(TestACountableBufferCountsWhatItIsBuiltWith, "test_the_count_includes_the_items_built_with", target, {"__init__": constructor})

    def test_the_answer_bench_falls_when_an_empty_buffer_answers_false(self) -> None:
        """A move that answers False on an empty buffer, as on a single item: the two cases a caller
        tells apart by the answer would read alike."""

        original: Any = getattr(Buffer.BufferBase, "Move")

        def conflated(self: Any) -> bool|None:
            answer: bool|None = original(self)

            return False if answer is None else answer

        self.__assertFalls(TestABufferTurnsOnMove, "test_a_move_answers_none_when_empty_and_false_on_a_single_item", Buffer.BufferBase, {"Move": conflated})


    def test_the_emptied_collection_bench_falls_when_the_last_pop_skips_the_clean_up(self) -> None:
        """As at e6e3bf32 (D-120): ListBase.TryPop called _OnRemoved alone, also when it took the last
        node."""

        def removedOnly(self: Any) -> Any:
            result: Any = getattr(self, "_ListBase__TryPop")()

            if result.HasValue(): self._OnRemoved()

            return result

        self.__assertFalls(TestAnEmptiedCollectionTakesABlockAsAnEmptyOneDoes, "test_an_emptied_collection_pops_a_block_as_an_empty_one_does", Singly.ListBase, {"TryPop": removedOnly})

if __name__ == '__main__': unittest.main()
