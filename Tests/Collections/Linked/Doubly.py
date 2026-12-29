"""
Unit tests for doubly linked lists (WinCopies.Collections.Linked.Doubly)
"""

import gc
import unittest
from collections.abc import Callable, Iterable
from contextlib import ExitStack, contextmanager
from typing import Any, List as PyList, cast
from unittest import mock

import WinCopies.Collections.Linked.Doubly.Welded as Welded
import WinCopies.Collections.Linked.Enumeration as LinkedEnumeration

from WinCopies import Abstract
from WinCopies.Collections import EnumerationOrder
from WinCopies.Collections.Abstraction.Collection import CreateList
from WinCopies.Collections.Core import ICountable
from WinCopies.Collections.Core.Enumeration import ResumableTupleEnumerator
from WinCopies.Collections.Enumeration.Core import IEnumerator
from WinCopies.Collections.Generation.Iteration import IIterator
from WinCopies.Collections.Linked.Doubly import IReadOnlyList
from WinCopies.Collections.Linked.Doubly.Core import IReadWriteList
from WinCopies.Collections.Linked.Doubly.Node import INode, DoublyLinkedNodeAbstract, DoublyLinkedNodeBase
from WinCopies.Collections.Linked.Doubly.Welded import (
    IDoublyLinkedNode, ICountableLinkedListNode,
    IList, ICountableList,
    List, CountableList)
from WinCopies.Collections.Linked.Node import ITwoWayLinkedListCookie, IEnumerableLinkedListCookie, ITwoWayEnumerableLinkedListCookie
from WinCopies.Collections.Linked.Tree import Tree
from WinCopies.Delegates import Self
from WinCopies.Typing import INullable
from WinCopies.Typing.Collection import Generator
from WinCopies.Typing.Delegate import Method, Function, Converter, NullableSelector, IndexedValueFunction, RichOperator

def __populateList(l: IReadWriteList[int], action: IndexedValueFunction[IReadWriteList[int], INode[int]], value: int = 3) -> None:
    for i in range(0, value): action(i + 1, l)

def _populateList(l: IReadWriteList[int], value: int = 3) -> None:
    __populateList(l, lambda value, l: l.AddLastNode(value), value)
def _populateListR(l: IReadWriteList[int], value: int = 3) -> None:
    __populateList(l, lambda value, l: l.AddFirstNode(value), value)

def _assertEmpty[T](test: unittest.TestCase, l: IReadOnlyList[T]) -> None:
    test.assertTrue(l.IsEmpty())
    test.assertFalse(l.HasItems())
def _assertNotEmpty[T](test: unittest.TestCase, l: IReadOnlyList[T]) -> None:
    test.assertFalse(l.IsEmpty())
    test.assertTrue(l.HasItems())

def _assertNotNone[T](test: unittest.TestCase, value: T|None, action: Method[T]) -> None:
    if value is None:
        test.assertIsNotNone(value)

        raise SystemError()
    
    action(value)

def _assertNodeValue[T](test: unittest.TestCase, l: IList[T], node: IDoublyLinkedNode[T]|None, value: T) -> None:
    _assertNotEmpty(test, l)

    _assertNotNone(test, node, lambda node: test.assertEqual(node.GetValue(), value))

def _assertNullValue[T](test: unittest.TestCase, l: IList[T], value: INullable[T]) -> None:
    _assertEmpty(test, l)

    test.assertFalse(value.HasValue())

def __assertNullableValue[T](test: unittest.TestCase, l: IList[T], expected: T, actual: INullable[T]) -> None:
    test.assertTrue(actual.HasValue())

    test.assertEqual(actual.GetValue(), expected)
def _assertNullableValue[T](test: unittest.TestCase, l: IList[T], expected: T, actual: INullable[T]) -> None:
    _assertNotEmpty(test, l)

    __assertNullableValue(test, l, expected, actual)

def _assertValue[T](test: unittest.TestCase, l: IList[T], expected: T, actual: T|None) -> None:
    _assertNotEmpty(test, l)

    test.assertEqual(actual, expected)

def _assertValueAndEmpty[T](test: unittest.TestCase, l: IList[T], expected: T, actual: INullable[T]) -> None:
    __assertNullableValue(test, l, expected, actual)
    _assertEmpty(test, l)

def _assertEnumeration[T](test: unittest.TestCase, l: IList[int], enumeratorConverter: Converter[IList[int], IEnumerator[T]|None], valueConverter: Converter[T, int]) -> None:
    def enumerate(enumerator: IEnumerator[T]) -> None:
        values: PyList[int] = []
        
        for value in enumerator.AsIterator(): values.append(valueConverter(value))

        test.assertEqual(values, [1, 2, 3])

    _populateList(l)
    _assertNotNone(test, enumeratorConverter(l), enumerate)

def _assertNext(test: unittest.TestCase, l: IList[int], value: int, action: RichOperator[IDoublyLinkedNode[int], int], values: tuple[int, int]) -> None:
    def assertNotNone[T](value: T|None, action: Method[T]) -> None:
        _assertNotNone(test, value, action)
    
    def assertNext(node: IDoublyLinkedNode[int]) -> None:
        def assertNext(expected: int) -> None:
            def assertNext(_node: IDoublyLinkedNode[int]) -> None:
                nonlocal node

                test.assertEqual((node := _node).GetValue(), expected)

            assertNotNone(node.GetNext(), assertNext)
        
        assertNotNone(l.GetFirst(), lambda _node: assertNotNone(_node.GetNext(), lambda __node: test.assertIsNotNone(action(__node, value))))

        test.assertEqual(node.GetValue(), 1)
        assertNext(values[0])
        assertNext(values[1])
        assertNext(3)

    assertNotNone(l.GetFirst(), assertNext)

def _assertRemoveNode(test: unittest.TestCase, l: IList[int], value: int, converter: Converter[IList[int], IDoublyLinkedNode[int]|None]) -> None:
    def remove(node: IDoublyLinkedNode[int]) -> None:
        removedValue = node.RemoveNode()

        test.assertEqual(removedValue, value)
        
        # The new node must be 2
        _assertNotNone(test, converter(l), lambda _node: test.assertEqual(_node.GetValue(), 2))

    _assertNotNone(test, converter(l), remove)

def _assertCount[T](test: unittest.TestCase, l: ICountableList[T], value: int) -> None:
    test.assertEqual(l.GetCount(), value)

def _assertRemove(test: unittest.TestCase, l: ICountableList[int], method: Converter[IReadWriteList[int], INullable[int]]) -> None:
    def remove(value: int) -> None:
        method(l)

        _assertCount(test, l, value)
    
    l.AddLast(1)
    l.AddLast(2)
    l.AddLast(3)

    _assertCount(test, l, 3)

    remove(2)
    remove(1)
    remove(0)

def _assertRemoveAll(test: unittest.TestCase, l: IList[int], method: Converter[IReadWriteList[int], INullable[int]]) -> None:
    _populateList(l)

    for _ in range(3): method(l)
    
    _assertEmpty(test, l)

def _assertAddMultipleTimes(test: unittest.TestCase, l: IList[int], first: int, last: int, initializer: Method[IList[int]]) -> None:
    def assertNotNone[T](value: T|None, action: NullableSelector[T]) -> None:
        _assertNotNone(test, value, lambda _value: test.assertIsNone(action(_value)))
    def assertNodeValue(node: IDoublyLinkedNode[int]|None, value: int) -> None:
        _assertNodeValue(test, l, node, value)
    
    def getFirst() -> IDoublyLinkedNode[int]|None: return l.GetFirst()
    def getLast() -> IDoublyLinkedNode[int]|None: return l.GetLast()

    initializer(l)

    assertNodeValue(getFirst(), first)
    assertNodeValue(getLast(), last)

    assertNotNone(getFirst(), lambda node: node.GetPrevious())
    assertNotNone(getLast(), lambda node: node.GetNext())

class TestList(unittest.TestCase):
    """Tests for the List[T] class - common doubly linked list."""

    def setUp(self) -> None:
        """Initializes an empty list before each test"""

        self.__list: IList[int] = List[int]()

    # Basic tests - Add and retrieve

    def test_empty_list_is_empty(self) -> None:
        """A new list should be empty"""
        
        _assertEmpty(self, self.__list)

    def test_add_first_single_item(self) -> None:
        """Add new item at the beginning of an empty list"""

        l: IList[int] = self.__list
        
        def addNode(value: int) -> None: _assertNodeValue(self, l, l.AddFirst(value), value)
        
        addNode(42)

    def test_add_last_single_item(self) -> None:
        """Add new item at the end of an empty list"""

        l: IList[int] = self.__list

        def addNode(value: int) -> None: _assertNodeValue(self, l, l.AddLast(value), value)
        
        addNode(42)

    def test_add_first_multiple_items(self) -> None:
        """Add multiple items at the beginning (reversed order)"""

        _assertAddMultipleTimes(self, self.__list, 3, 1, _populateListR)

    def test_add_last_multiple_items(self) -> None:
        """Add multiple items at the end (preserved order)"""

        _assertAddMultipleTimes(self, self.__list, 1, 3, _populateList)

    def test_add_mixed_first_and_last(self) -> None:
        """Add to both beginning and end"""

        l: IList[int] = self.__list

        def addFirst(value: int) -> None: l.AddFirst(value)
        def addLast(value: int) -> None: l.AddLast(value)
        
        addLast(2)      # [2]
        addFirst(1)     # [1, 2]
        addLast(3)      # [1, 2, 3]
        addFirst(0)     # [0, 1, 2, 3]

        _assertNodeValue(self, l, l.GetFirst(), 0)
        _assertNodeValue(self, l, l.GetLast(), 3)

    # TryGetFirst and TryGetLast tests

    def test_try_get_first_empty_list(self) -> None:
        """TryGetFirst on empty list should return a null (empty) value"""

        l: IList[int] = self.__list

        _assertNullValue(self, l, l.TryGetFirst())

    def test_try_get_last_empty_list(self) -> None:
        """TryGetLast on empty list should return a null (empty) value"""

        l: IList[int] = self.__list

        _assertNullValue(self, l, l.TryGetLast())

    def test_try_get_first_with_items(self) -> None:
        """TryGetFirst with items must return the first one"""

        l: IList[int] = self.__list

        _populateList(l, 2)

        _assertNullableValue(self, l, 1, l.TryGetFirst())

    def test_try_get_last_with_items(self) -> None:
        """TryGetFirst with items must return the last one"""

        l: IList[int] = self.__list

        _populateList(l, 2)

        _assertNullableValue(self, l, 2, l.TryGetLast())

    def test_try_get_first_value_or_none(self) -> None:
        """TryGetFirstValueOrNone must return None when the list is empty"""

        l: IList[int] = self.__list

        self.assertIsNone(l.TryGetFirstValueOrNone())

        l.AddLast(42)

        _assertValue(self, l, 42, l.TryGetFirstValueOrNone())

    def test_try_get_last_value_or_none(self) -> None:
        """TryGetLastValueOrNone must return None when the list is empty"""

        l: IList[int] = self.__list

        self.assertIsNone(l.TryGetLastValueOrNone())

        l.AddLast(42)

        _assertValue(self, l, 42, l.TryGetLastValueOrNone())

    def test_try_get_first_value_with_default(self) -> None:
        """TryGetFirstValue with default value"""

        l: IList[int] = self.__list

        self.assertEqual(l.TryGetFirstValue(-1), -1)

        l.AddLast(42)

        _assertValue(self, l, 42, l.TryGetFirstValue(-1))

    def test_try_get_last_value_with_default(self) -> None:
        """TryGetLastValue with default value"""

        l: IList[int] = self.__list

        self.assertEqual(l.TryGetLastValue(-1), -1)

        l.AddLast(42)

        _assertValue(self, l, 42, l.TryGetLastValue(-1))

    # Remove tests

    def test_remove_first_empty_list(self) -> None:
        """RemoveFirst on an empty list must return a null (empty) value"""
        self.assertFalse(self.__list.TryRemoveFirst().HasValue())

    def test_remove_last_empty_list(self) -> None:
        """RemoveLast on an empty list must return a null (empty) value"""
        self.assertFalse(self.__list.TryRemoveLast().HasValue())

    def test_remove_first_single_item(self) -> None:
        """Remove first item on a list with only one item"""

        l: IList[int] = self.__list

        l.AddLast(42)

        _assertValueAndEmpty(self, l, 42, l.TryRemoveFirst())

    def test_remove_last_single_item(self) -> None:
        """Remove last item on a list with only one item"""

        l: IList[int] = self.__list

        l.AddLast(42)

        _assertValueAndEmpty(self, l, 42, l.TryRemoveLast())

    def test_remove_first_multiple_items(self) -> None:
        """Remove first item when multiple items"""

        l: IList[int] = self.__list

        _populateList(l)

        _assertNullableValue(self, l, 1, l.TryRemoveFirst())

        # Check that the new first is 2
        _assertNodeValue(self, l, l.GetFirst(), 2)

    def test_remove_last_multiple_items(self) -> None:
        """Remove last item when multiple items"""

        l: IList[int] = self.__list

        _populateList(l)

        _assertNullableValue(self, l, 3, l.TryRemoveLast())

        # Check that the new last is 2
        _assertNodeValue(self, l, l.GetLast(), 2)

    def test_remove_all_items_from_start(self) -> None:
        """Remove all items from the beginning"""

        _assertRemoveAll(self, self.__list, lambda l: l.TryRemoveFirst())

    def test_remove_all_items_from_end(self) -> None:
        """Remove all items from the end"""
        
        _assertRemoveAll(self, self.__list, lambda l: l.TryRemoveLast())

    # Clear tests

    def test_clear_empty_list(self) -> None:
        """Clear on an empty list should not raise any error"""

        l: IList[int] = self.__list
        
        l.Clear()

        _assertEmpty(self, l)

    def test_clear_list_with_items(self) -> None:
        """Clear must remove all items from the list"""

        l: IList[int] = self.__list

        _populateList(l)

        l.Clear()

        _assertEmpty(self, l)

        self.assertIsNone(l.GetFirst())
        self.assertIsNone(l.GetLast())

    # Tests AddFirstItems / AddLastItems

    def test_add_first_items_from_list(self) -> None:
        """Add multiple items at the beginning from an iterable"""

        l: IList[int] = self.__list

        _populateList(l)

        self.assertTrue(l.AddFirstItems((4, 5, 6)))

        _assertNodeValue(self, l, l.GetFirst(), 4)
        _assertNodeValue(self, l, l.GetLast(), 3)

    def test_add_last_items_from_list(self) -> None:
        """Add multiple items at the end from an iterable"""

        l: IList[int] = self.__list

        _populateList(l)

        self.assertTrue(l.AddLastItems((4, 5, 6)))
        
        _assertNodeValue(self, l, l.GetFirst(), 1)
        _assertNodeValue(self, l, l.GetLast(), 6)

    def test_add_first_items_none(self) -> None:
        """AddFirstItems with None must return False"""

        self.assertFalse(self.__list.AddFirstItems(None))

    def test_add_last_items_none(self) -> None:
        """AddLastItems with None must return False"""
        
        self.assertFalse(self.__list.AddLastItems(None))

    def test_add_first_values_varargs(self) -> None:
        """Add values via *args at the beginning"""

        l: IList[int] = self.__list
        
        _populateList(l)

        self.assertTrue(l.AddFirstValues(4, 5, 6))
        
        _assertNodeValue(self, l, l.GetFirst(), 4)
        _assertNodeValue(self, l, l.GetLast(), 3)

    def test_add_last_values_varargs(self) -> None:
        """Add values via *args at the end"""

        l: IList[int] = self.__list
        
        _populateList(l)

        self.assertTrue(l.AddLastValues(4, 5, 6))

        _assertNodeValue(self, l, l.GetFirst(), 1)
        _assertNodeValue(self, l, l.GetLast(), 6)

    # Tests des énumérateurs

    def test_enumerate_empty_list(self) -> None:
        """Enumerate from an empty list: since 30cf3815, an enumerator that reads nothing rather than None"""
        
        enumerator: IEnumerator[int]|None = self.__list.TryGetEnumerator()

        self.assertIsNotNone(enumerator)
        self.assertFalse(cast(IEnumerator[int], enumerator).TryMoveNext())

    def test_enumerate_list_with_items(self) -> None:
        """Enumerate from a list with items"""
        
        _assertEnumeration(self, self.__list, lambda l: l.TryGetEnumerator(), Self)

    def test_enumerate_nodes(self) -> None:
        """Enumerate nodes"""
        
        _assertEnumeration(self, self.__list, lambda l: l.TryGetNodeEnumerator(), lambda node: node.GetValue())

    def test_as_queued_enumerator(self) -> None:
        """FIFO enumerator - remove items"""

        l: IList[int] = self.__list
        
        _populateList(l)

        iterator: Generator[int] = l.AsQueuedGenerator()
        values: PyList[int] = []

        for value in iterator: values.append(value)

        # Values should be: 1, 2, 3
        self.assertEqual(values, [1, 2, 3])

        # The list should be empty after enumeration
        _assertEmpty(self, l)

    def test_as_stacked_enumerator(self) -> None:
        """LIFO enumerator - remove items"""

        l: IList[int] = self.__list

        _populateList(l)

        iterator: Generator[int] = l.AsStackedGenerator()
        values: PyList[int] = []

        for value in iterator: values.append(value)

        # Values should be: 3, 2, 1 (reversed order)
        self.assertEqual(values, [3, 2, 1])

        # The list should be empty after enumeration
        _assertEmpty(self, l)

    # Tests AsReadOnly

    def test_as_read_only(self) -> None:
        """Create a read-only view of the list"""

        l: IList[int] = self.__list
        
        _populateList(l, 2)

        readOnly: IReadOnlyList[int] = l.AsReadOnly()

        self.assertIsNotNone(readOnly)
        
        _assertNotEmpty(self, readOnly)

        # Vérifier que les valeurs sont accessibles
        self.assertEqual(readOnly.TryGetFirstValueOrNone(), 1)
        self.assertEqual(readOnly.TryGetLastValueOrNone(), 2)

class TestListNode(unittest.TestCase):
    """Tests for node operations on List[T]"""

    def setUp(self) -> None:
        """Initialize a list with some items"""

        l: IList[int] = List[int]()

        self.__list: IList[int] = l
        
        _populateList(l)

    def test_node_get_value(self) -> None:
        """Retrieve value from a node"""
        
        _assertNodeValue(self, self.__list, self.__list.GetFirst(), 1)

    def test_node_get_next(self) -> None:
        """Navigate to the next node"""

        l: IList[int] = self.__list
        
        _assertNotNone(self, l.GetFirst(), lambda first: _assertNodeValue(self, l, first.GetNext(), 2))

    def test_node_get_previous(self) -> None:
        """Navigate to the previous node"""

        l: IList[int] = self.__list

        _assertNotNone(self, l.GetLast(), lambda last: _assertNodeValue(self, l, last.GetPrevious(), 2))

    def test_node_get_list(self) -> None:
        """Retrieve the list from a node"""

        l: IList[int] = self.__list

        def assertGetList(node: IDoublyLinkedNode[int]) -> None:
            _assertNotNone(self, node.GetList(), lambda l: self.assertIs(l, l))
        
        _assertNotNone(self, l.GetFirst(), assertGetList)

    def test_node_set_previous(self) -> None:
        """Insert a value before an existing node"""
        
        _assertNext(self, self.__list, 15, lambda node, value: node.SetPrevious(value), (15, 2))

    def test_node_set_next(self) -> None:
        """Insert a value after an existing node"""

        _assertNext(self, self.__list, 25, lambda node, value: node.SetNext(value), (2, 25))

    def test_node_set_previous_at_first(self) -> None:
        """Inserting before the first node must create a new first"""

        def assertEqual(node: IDoublyLinkedNode[int]) -> None:
            # Check that 0 has become the first value
            self.assertEqual(node.GetValue(), 0)
            
            _assertNotNone(self, node.GetNext(), lambda node: self.assertEqual(node.GetValue(), 1))

        l: IList[int] = self.__list
        
        _assertNotNone(self, l.GetFirst(), lambda first: self.assertIsNotNone(self, first.SetPrevious(0)))
        _assertNotNone(self, l.GetFirst(), assertEqual)

    def test_node_set_next_at_last(self) -> None:
        """Inserting after the last node must create a new last"""

        def assertEqual(node: IDoublyLinkedNode[int]) -> None:
            # Check that 0 has become the last value
            self.assertEqual(node.GetValue(), 4)
            
            _assertNotNone(self, node.GetPrevious(), lambda node: self.assertEqual(node.GetValue(), 3))
        
        l: IList[int] = self.__list
        
        _assertNotNone(self, l.GetLast(), lambda last: self.assertIsNotNone(self, last.SetNext(4)))
        _assertNotNone(self, l.GetLast(), assertEqual)

    def test_node_remove_first(self) -> None:
        """Remove the first node via Remove()"""

        _assertRemoveNode(self, self.__list, 1, lambda l: l.GetFirst())

    def test_node_remove_last(self) -> None:
        """Remove the last node via Remove()"""

        _assertRemoveNode(self, self.__list, 3, lambda l: l.GetLast())

    def test_node_remove_middle(self) -> None:
        """Remove a node at middle"""

        def assertEqual(first: IDoublyLinkedNode[int]) -> None:
            self.assertEqual(first.GetValue(), 1)
            
            _assertNotNone(self, first.GetNext(), lambda node: self.assertEqual(node.GetValue(), 3))
        
        l: IList[int] = self.__list

        _assertNotNone(self, l.GetFirst(), lambda first: _assertNotNone(self, first.GetNext(), lambda middle: self.assertEqual(middle.RemoveNode(), 2)))

        # Structure should be: 1 -> 3
        _assertNotNone(self, l.GetFirst(), assertEqual)

    def test_node_remove_only_item(self) -> None:
        """Remove the only node"""

        l: IList[int] = List[int]()

        node: IDoublyLinkedNode[int] = l.AddLast(42)

        self.assertEqual(node.RemoveNode(), 42)
        
        _assertEmpty(self, l)

class TestCountableList(unittest.TestCase):
    """Tests for the CountableList[T] class - list with counter"""

    def setUp(self) -> None:
        """Initialize an empty list before each test"""

        self.__list: ICountableList[int] = CountableList[int]()

    def test_empty_list_count_is_zero(self) -> None:
        """An empty list must have a counter set to 0"""
        
        l: ICountableList[int] = self.__list

        _assertCount(self, l, 0)
        _assertEmpty(self, l)

    def test_count_after_add_first(self) -> None:
        """The counter must increment after a call to AddFirst"""

        def add(value: int) -> None:
            self.__list.AddFirst(value)

            _assertCount(self, self.__list, value)
        
        add(1)
        add(2)
        add(3)

    def test_count_after_add_last(self) -> None:
        """The counter must increment after a call to AddLast"""

        def add(value: int) -> None:
            self.__list.AddLast(value)

            _assertCount(self, self.__list, value)
        
        add(1)
        add(2)
        add(3)

    def test_count_after_remove_first(self) -> None:
        """The counter must decrement after a call to RemoveFirst"""
        
        _assertRemove(self, self.__list, lambda l: l.TryRemoveFirst())

    def test_count_after_remove_last(self) -> None:
        """The counter must decrement after a call to RemoveLast"""
        
        _assertRemove(self, self.__list, lambda l: l.TryRemoveLast())

    def test_count_after_clear(self) -> None:
        """The counter must be 0 after a call to Clear"""
        
        l: ICountableList[int] = self.__list
        
        _populateList(l)

        _assertCount(self, l, 3)

        l.Clear()

        _assertCount(self, l, 0)
        _assertEmpty(self, l)

    def test_count_with_node_operations(self) -> None:
        """The counter must correspond to the operations on the nodes"""
        
        l: ICountableList[int] = self.__list

        nodeOne: ICountableLinkedListNode[int] = l.AddLast(1)
        
        _assertCount(self, l, 1)

        # Add via SetNext on the node
        nodeOne.SetNext(2)
        
        _assertCount(self, l, 2)

        # Add via SetPrevious on the node
        nodeOne.SetPrevious(0)

        _assertCount(self, l, 3)

        # Remove a node
        nodeOne.Remove()

        _assertCount(self, l, 2)

    def test_enumerate_countable_list(self) -> None:
        """Enumerate a CountableList"""
        
        l: ICountableList[int] = self.__list

        _populateList(l)

        _assertNotNone(self, l.TryGetEnumerator(), lambda enumerator: self.assertEqual(tuple(enumerator.AsIterator()), (1, 2, 3)))

    def test_countable_node_get_list(self) -> None:
        """The node must be able to retrieve the countable list"""
        
        l: ICountableList[int] = self.__list

        _assertNotNone(self, l.AddLast(42).GetList(), lambda l: self.assertIs(l, l))

    def test_as_sized(self) -> None:
        """The list must be compatible with the Sized class"""
        
        l: ICountableList[int] = self.__list
        
        _populateList(l, 2)

        self.assertEqual(len(l.AsSized()), 2)

class TestListWithStrings(unittest.TestCase):
    """Tests with other data types than int"""

    def test_string_list(self) -> None:
        """Test with strings"""

        l: IList[str] = List[str]()

        l.AddLast("hello")
        l.AddLast("world")

        _assertNodeValue(self, l, l.GetFirst(), "hello")
        _assertNodeValue(self, l, l.GetLast(), "world")

    def test_float_list(self) -> None:
        """Test with floating point numbers"""
        
        l: IList[float] = List[float]()

        l.AddLast(3.14)
        l.AddLast(2.71)
        
        _assertNotNone(self, l.TryGetEnumerator(), lambda enumerator: self.assertEqual(tuple(enumerator.AsIterator()), (3.14, 2.71)))

class TestEdgeCases(unittest.TestCase):
    """Tests for edge cases"""

    def test_add_and_remove_alternating(self) -> None:
        """Alternate addition and deletion"""

        l: IList[int] = List[int]()

        l.AddLast(1)
        l.TryRemoveFirst()
        
        _assertEmpty(self, l)

        l.AddFirst(2)
        l.TryRemoveLast()
        
        _assertEmpty(self, l)

    def test_large_list(self) -> None:
        """Test with a large list"""
        
        def assertEqual(enumerator: IEnumerator[int]) -> None:
            values: PyList[int] = list(enumerator.AsIterator())
            
            self.assertEqual(len(values), 1000)
            self.assertEqual(values[0], 0)
            self.assertEqual(values[999], 999)

        l: IList[int] = List[int]()

        # Add 1000 items
        for i in range(1000): l.AddLast(i)

        # Check the first and last
        _assertNodeValue(self, l, l.GetFirst(), 0)
        _assertNodeValue(self, l, l.GetLast(), 999)

        # Enumerate all items
        _assertNotNone(self, l.TryGetEnumerator(), assertEqual)

    def test_multiple_clears(self) -> None:
        """Multiple successive Clear()"""
        
        def addAndClear(l: IList[int], value: int) -> None:
            l.AddLast(value)
            l.Clear()
            
            _assertEmpty(self, l)

            l.Clear()  # Clear on already empty list
            
            _assertEmpty(self, l)

        l: IList[int] = List[int]()

        addAndClear(l, 1)
        addAndClear(l, 2)

    def test_node_chain_navigation(self) -> None:
        """Full navigation through nodes"""
        
        def navigate(func: Function[IDoublyLinkedNode[int]|None], selector: NullableSelector[IDoublyLinkedNode[int]], values: list[int]) -> None:
            current: IDoublyLinkedNode[int]|None = func()
            _values: PyList[int] = []

            while current is not None:
                _values.append(current.GetValue())
                
                current = selector(current)

            self.assertEqual(_values, values)

        l: IList[int] = List[int]()
        
        _populateList(l, 5)

        # Forward navigation
        navigate(l.GetFirst, lambda node: node.GetNext(), [1, 2, 3, 4, 5])

        # Backward navigation
        navigate(l.GetLast, lambda node: node.GetPrevious(), [5, 4, 3, 2, 1])

def _countableBuilds() -> tuple[tuple[str, Function[Iterable[int]|None], tuple[int, ...]], ...]:
    return (("none", lambda: None, ()),
            ("empty", lambda: (), ()),
            ("one item", lambda: (0,), (0,)),
            ("two items", lambda: (0, 1), (0, 1)),
            ("three items", lambda: (0, 1, 2), (0, 1, 2)),
            ("a one-shot iterator", lambda: iter((0, 1, 2)), (0, 1, 2)),
            ("a range", lambda: range(5), (0, 1, 2, 3, 4)))

class TestACountableListIsBuiltWithItsItems(unittest.TestCase):
    """D-117. A countable list built with two items or more raised AttributeError. Its inner list was
    populated during its own construction, and from the second item on, the welded add path asked the
    outer list for its last node before the outer list had assigned the inner one. No bench built a
    countable list with items: they all built it empty and populated it afterwards."""

    def test_the_items_given_at_construction_are_its_content(self) -> None:
        for name, items, expected in _countableBuilds():
            with self.subTest(items = name):
                l: ICountableList[int] = CountableList[int](items())

                self.assertEqual(tuple(l.AsIterable()), expected, f"built with {name}, the list does not hold them")
                self.assertEqual(l.GetCount(), len(expected), f"built with {name}, the list miscounts them")
                self.assertEqual(l.TryGetFirstValueOrNone(), expected[0] if expected else None, f"built with {name}, the first item is another")
                self.assertEqual(l.TryGetLastValueOrNone(), expected[-1] if expected else None, f"built with {name}, the last item is another")

                node: ICountableLinkedListNode[int]|None = l.GetFirst()

                while node is not None:
                    self.assertIs(node.GetList(), l, f"built with {name}, a node belongs to another list")

                    node = node.GetNext()

class TestAReversedLinkedListReadsInReverse(unittest.TestCase):
    """D-118. A reversed doubly linked list read its last item only. GetValueIteratorFromNode built the
    two-way node enumerator without the order it was given, so the reversed view started from the last
    node and went on towards the end: [0, 1, 2] read [2]. No bench read a reversed linked list."""

    def __AssertReadsInReverse(self, kind: str, count: int, items: IList[int]|ICountableList[int]) -> None:
        forward: tuple[int, ...] = tuple(range(count))
        backward: tuple[int, ...] = tuple(reversed(forward))
        reversedItems: IList[int]|ICountableList[int] = items.AsReversed()
        enumerator: IEnumerator[int]|None = reversedItems.TryGetEnumerator()

        self.assertEqual(tuple(reversedItems.AsIterable()), backward, f"the reversed {kind} of {forward} reads another sequence")
        self.assertEqual(() if enumerator is None else tuple(enumerator.AsIterator()), backward, f"the enumerator of the reversed {kind} of {forward} reads another sequence")
        self.assertEqual(tuple(reversedItems.AsReversed().AsIterable()), forward, f"the reversed {kind} of {forward}, reversed again, reads another sequence")

    def test_the_reversed_view_reads_the_list_backwards(self) -> None:
        for count in range(5):
            with self.subTest(type = "List", count = count): self.__AssertReadsInReverse("List", count, List[int](range(count)))
            with self.subTest(type = "CountableList", count = count): self.__AssertReadsInReverse("CountableList", count, CountableList[int](range(count)))

def _read(enumerator: IEnumerator[int]|None) -> tuple[int, ...]:
    found: PyList[int] = []

    if enumerator is not None:
        while enumerator.TryMoveNext(): found.append(enumerator.GetCurrent())

    return tuple(found)

_LINKED_LISTS: tuple[tuple[str, Converter[Iterable[int], IList[int]|ICountableList[int]]], ...] = (("List", List[int]), ("CountableList", CountableList[int]))
_LINKED_SIDES: tuple[tuple[str, Converter[IList[int]|ICountableList[int], IList[int]|ICountableList[int]], bool], ...] = (
    ("the list", lambda items: items, False),
    ("its reversed view", lambda items: items.AsReversed(), True))

type _Started = IList[int]|ICountableList[int]|Tree[int]

_STARTED_SIDES: tuple[tuple[str, Converter[Iterable[int], _Started], str, Converter[Any, _Started], bool], ...] = (
    *((kind, create, side, view, backwards) for kind, create in _LINKED_LISTS for side, view, backwards in _LINKED_SIDES),
    ("Tree", Tree[int], "the tree", lambda items: items, False))
"""The lists, each read from itself and from its reversed view, and the tree, which has no reversed view."""

class TestALinkedEnumeratorReadsItsListWhenItStarts(unittest.TestCase):
    """Since 30cf3815, a node enumerator holds a cookie of its list and reads the first or the last node
    when it starts, not when it is built: E1 and E2 of Enumeration.6, which no bench read. The mutations
    are made before the start, so that no invalidation is ever involved. On both doubly linked lists, on
    their reversed views, which start from the last node, and on Tree, for its flat enumeration, whose node
    enumerator derives from NodeEnumeratorBase rather than from TwoWayNodeEnumeratorBase."""

    def test_an_enumerator_built_on_an_empty_list_reads_what_was_added_before_it_started(self) -> None:
        for kind, create, side, view, backwards in _STARTED_SIDES:
            with self.subTest(type = kind, side = side):
                items: _Started = create(())
                enumerator: IEnumerator[int]|None = view(items).TryGetEnumerator()

                items.AddLast(1)
                items.AddLast(2)

                self.assertEqual(_read(enumerator), (2, 1) if backwards else (1, 2))

    def test_a_reset_reads_from_the_node_that_ends_the_list_when_it_starts_again(self) -> None:
        for kind, create, side, view, backwards in _STARTED_SIDES:
            with self.subTest(type = kind, side = side):
                items: _Started = create((1, 2))
                enumerator: IEnumerator[int] = cast(IEnumerator[int], view(items).TryGetEnumerator())

                _read(enumerator)

                items.AddFirst(0)
                items.AddLast(3)

                self.assertTrue(enumerator.TryReset())
                self.assertEqual(_read(enumerator), (3, 2, 1, 0) if backwards else (0, 1, 2, 3))

def _directions(items: Any) -> tuple[PyList[Any], PyList[Any]]:
    """The values of a list read from its head forwards, then from its tail backwards."""

    forwards: PyList[Any] = []
    backwards: PyList[Any] = []
    node: Any = items.GetFirstNode()

    while node is not None and len(forwards) < 8:
        forwards.append(node.GetValue())
        node = node.GetNext()

    node = items.GetLastNode()

    while node is not None and len(backwards) < 8:
        backwards.append(node.GetValue())
        node = node.GetPrevious()

    return forwards, backwards

class TestAMovedNodeStaysInItsList(unittest.TestCase):
    """D-134: a move went through Remove, so that the moved node forgot its list and the count of a
    countable list went down, and it left the head or the tail of the list as it was. The resumable
    cursors, whose registry moves their node to give the default one, were not moved (Registre 10)."""

    def test_a_node_moved_to_the_bottom_is_the_tail(self) -> None:
        items: List[int] = Welded.MakeList(1, 2, 3)
        node: Any = items.GetFirstNode()

        self.assertTrue(node.TryMoveToBottom())
        self.assertIs(items.GetLastNode(), node)
        self.assertEqual(_directions(items), ([2, 3, 1], [1, 3, 2]))

    def test_a_node_moved_to_the_top_is_the_head(self) -> None:
        items: List[int] = Welded.MakeList(1, 2, 3)
        node: Any = items.GetLastNode()

        self.assertTrue(node.TryMoveToTop())
        self.assertIs(items.GetFirstNode(), node)
        self.assertEqual(_directions(items), ([3, 1, 2], [2, 1, 3]))

    def test_a_moved_node_can_be_moved_again_and_removed(self) -> None:
        items: List[int] = Welded.MakeList(1, 2, 3)
        node: Any = items.GetFirstNode()

        node.TryMoveToBottom()

        self.assertTrue(node.TryMoveToTop())
        self.assertEqual(_directions(items), ([1, 2, 3], [3, 2, 1]))

        node.TryMoveToBottom()
        node.Remove()

        self.assertEqual(_directions(items), ([2, 3], [3, 2]))

    def test_a_move_keeps_the_count_of_a_countable_list(self) -> None:
        items: CountableList[int] = Welded.MakeCountableList(1, 2, 3)
        node: Any = items.GetFirstNode()

        node.TryMoveToBottom()

        self.assertEqual(items.GetCount(), 3)

        node.Remove()

        self.assertEqual(items.GetCount(), 2)

    def test_a_cursor_moved_to_the_top_is_the_one_resumed_by_default(self) -> None:
        tupleEnumerator: Any = ResumableTupleEnumerator[int](CreateList([10, 11, 12]))
        items: List[int] = Welded.MakeList(10, 11, 12)
        nodeEnumerator: Any = items.TryGetResumableNodeEnumerator()

        cases: tuple[tuple[str, Any, Function[object]], ...] = (("indexable", tupleEnumerator, lambda: tupleEnumerator.GetCurrent()), ("linked list", nodeEnumerator, lambda: nodeEnumerator.GetCurrent().GetValue()))

        for name, enumerator, current in cases:
            with self.subTest(enumerator = name):
                enumerator.TryMoveNext()

                first: Any = enumerator.PlaceCursor()

                enumerator.TryMoveNext()
                enumerator.PlaceCursor()
                enumerator.TryMoveNext()
                enumerator.MoveToTop(first)
                enumerator.Resume()

                self.assertEqual(current(), 10)

_RANGE_REMOVALS: tuple[tuple[str, bool, Method[INode[int]], IndexedValueFunction[int, range]], ...] = (
    ("RemoveRangeBefore", False, lambda node: node.RemoveRangeBefore(False), lambda position, count: range(position, count)),
    ("RemoveRangeBefore", True, lambda node: node.RemoveRangeBefore(True), lambda position, count: range(position + 1, count)),
    ("RemoveRangeAfter", False, lambda node: node.RemoveRangeAfter(False), lambda position, count: range(position + 1)),
    ("RemoveRangeAfter", True, lambda node: node.RemoveRangeAfter(True), lambda position, count: range(position)))

def _rangeRemovals() -> Generator[tuple[int, int, str, bool, Method[INode[int]], range]]:
    """Each range removal on each node of a list of three nodes and of five, with the positions of the
    nodes it leaves. The list holds 0 to count - 1, so that a position is also the value of its node."""

    for count in (3, 5):
        for position in range(count):
            for method, inclusive, remove, left in _RANGE_REMOVALS: yield count, position, method, inclusive, remove, left(position, count)

class TestARangeRemovalLeavesTheRestOfItsList(unittest.TestCase):
    """Since 78b92bc4, RemoveRangeBefore and RemoveRangeAfter end, and a countable list counts the nodes
    they remove: D-137 and D-144 (Enumeration 8.1 §3.4, Enumeration 8.2 §5 and §6). Before, they never
    returned when the exclusive range held two nodes or more, since the traversal of the nodes to
    unregister gave the first one again and again and moved from the node the method was called on
    (D-137), and the branches that detach the nodes themselves, without going through RemoveNode or
    Clear, left the count of a countable list as it was (D-144). No bench removed a range. On every node
    of a list of three nodes and of five, with both methods and both values of inclusive."""

    def test_the_list_holds_the_nodes_left_and_only_them(self) -> None:
        for kind, create in _LINKED_LISTS:
            for count, position, method, inclusive, remove, left in _rangeRemovals():
                with self.subTest(type = kind, count = count, position = position, method = method, inclusive = inclusive):
                    items: IList[int]|ICountableList[int] = create(())
                    nodes: tuple[INode[int], ...] = tuple(items.AddLast(value) for value in range(count))

                    remove(nodes[position])

                    self.assertEqual(tuple(items.AsIterable()), tuple(left), "the list reads other values")
                    self.assertEqual(_directions(items), (list(left), list(reversed(left))), "the nodes, read from both ends, are linked to others")
                    self.assertIs(items.GetFirst(), nodes[left[0]] if left else None, "the head is another node")
                    self.assertIs(items.GetLast(), nodes[left[-1]] if left else None, "the tail is another node")

                    for index, node in enumerate(nodes):
                        if index in left: self.assertIs(node.GetList(), items, f"node {index} is left, and does not belong to the list")
                        else: self.assertIsNone(node.GetList(), f"node {index} is removed, and still belongs to a list")

    def test_the_count_of_a_countable_list_is_the_number_of_nodes_left(self) -> None:
        for count, position, method, inclusive, remove, left in _rangeRemovals():
            with self.subTest(count = count, position = position, method = method, inclusive = inclusive):
                items: ICountableList[int] = CountableList[int]()
                nodes: tuple[ICountableLinkedListNode[int], ...] = tuple(items.AddLast(value) for value in range(count))

                remove(nodes[position])

                self.assertEqual(items.GetCount(), len(left))

class _FixedAtConstruction(Abstract, ITwoWayLinkedListCookie[Any]):
    """The cookie of a list, read once: the nodes a node enumerator held before 30cf3815."""
    def __init__(self, cookie: ITwoWayLinkedListCookie[Any]) -> None:
        super().__init__()

        self.__first: Any = cookie.GetFirst()
        self.__last: Any = cookie.GetLast()

    def GetFirst(self) -> Any: return self.__first
    def GetLast(self) -> Any: return self.__last

def _runLinkedBench(bench: type[unittest.TestCase], name: str) -> unittest.TestResult:
    result: unittest.TestResult = unittest.TestResult()

    bench(name).run(result)

    return result

class TestTheCountableAndReversalBenchesCanFail(unittest.TestCase):
    """The benches of D-117 and D-118, run against the code as it stood before their fix: green on the
    intact tree, red on the rebuilt one. A class is reached through its public name or through the
    object, and is the one that carries the attribute rebuilt; a module function is replaced where it
    is looked up at the call."""

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, target: Any, rebuilt: dict[str, Any]) -> None:
        self.assertTrue(_runLinkedBench(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, **rebuilt): broken: unittest.TestResult = _runLinkedBench(bench, name)

        self.assertFalse(broken.wasSuccessful(), f"{name} did not fall on the rebuilt defect")

    def test_the_construction_bench_falls_when_the_inner_list_is_populated_before_it_is_assigned(self) -> None:
        """As before c1a0d2a4 (D-117): CountableList.__init__, which CountableList carries, handed its
        items to the inner list, which populated itself in its own initializer, before CountableList
        had assigned it. Rebuilt in that order: the inner list, built empty, is populated before it is
        assigned. Its type is reached through the object."""

        innerType: type = type(CountableList[int]()._GetItems()) # pyright: ignore[reportPrivateUsage]

        def populatedFirst(self: Any, items: Iterable[Any]|None = None) -> None:
            super(CountableList, cast(CountableList[Any], self)).__init__()

            inner: Any = innerType(self, CountableList._CountableListProvider(self)) # pyright: ignore[reportPrivateUsage]

            inner.AddLastItems(items)

            self._CountableList__items = inner

        self.__assertFalls(TestACountableListIsBuiltWithItsItems, "test_the_items_given_at_construction_are_its_content", CountableList, {"__init__": populatedFirst})

    def test_the_reversal_bench_falls_when_the_order_is_dropped(self) -> None:
        """As before c1a0d2a4 (D-118): the value enumerator of a reversed view built without the order it
        was given. Since 30cf3815, the reversed view builds it through GetValueEnumeratorFromNode, which
        Welded imports, and the substitution follows it there."""

        def orderDropped[T](cookie: IEnumerableLinkedListCookie[T]|ITwoWayEnumerableLinkedListCookie[T], enumerationOrder: EnumerationOrder = EnumerationOrder.FIFO) -> IEnumerator[T]:
            return LinkedEnumeration.GetValueEnumerator(LinkedEnumeration.NodeEnumerator[T](cookie))

        self.__assertFalls(TestAReversedLinkedListReadsInReverse, "test_the_reversed_view_reads_the_list_backwards", Welded, {"GetValueEnumeratorFromNode": orderDropped})

    def test_the_start_benches_fall_when_the_enumerator_fixes_its_nodes_at_construction(self) -> None:
        """As before 30cf3815: the node enumerator held the node it was given when it was built. Rebuilt on
        TwoWayNodeEnumeratorBase, which every node enumerator of the doubly linked lists derives from, and on
        NodeEnumeratorBase, which that of Tree derives from, each alone: the cookie it is given is read once,
        at construction, and the benches fall on the types whose enumerators derive from it, and only on
        them."""

        twoWay: Any = getattr(LinkedEnumeration.TwoWayNodeEnumeratorBase, "__init__")
        oneWay: Any = getattr(LinkedEnumeration.NodeEnumeratorBase, "__init__")

        def fixedAtConstruction(self: Any, cookie: ITwoWayLinkedListCookie[Any], order: EnumerationOrder = EnumerationOrder.FIFO) -> None: twoWay(self, _FixedAtConstruction(cookie), order)
        def fixedAtConstructionOneWay(self: Any, cookie: ITwoWayLinkedListCookie[Any]) -> None: oneWay(self, _FixedAtConstruction(cookie))

        rebuilt: tuple[tuple[type, Any, set[str]], ...] = (
            (LinkedEnumeration.TwoWayNodeEnumeratorBase, fixedAtConstruction, {"List", "CountableList"}),
            (LinkedEnumeration.NodeEnumeratorBase, fixedAtConstructionOneWay, {"Tree"}))

        for name in ("test_an_enumerator_built_on_an_empty_list_reads_what_was_added_before_it_started", "test_a_reset_reads_from_the_node_that_ends_the_list_when_it_starts_again"):
            for target, substitute, types in rebuilt:
                with self.subTest(bench = name, base = target.__name__):
                    self.assertTrue(_runLinkedBench(TestALinkedEnumeratorReadsItsListWhenItStarts, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

                    with mock.patch.multiple(target, __init__ = substitute): broken: unittest.TestResult = _runLinkedBench(TestALinkedEnumeratorReadsItsListWhenItStarts, name)

                    self.assertEqual(broken.errors, [], f"{name} fell on an error rather than on its assertions")
                    self.assertEqual({getattr(test, "params")["type"] for test, _ in broken.failures}, types, f"{name} did not fall on the types whose enumerators derive from {target.__name__}, and only on them")

class TestTheRangeRemovalBenchesCanFail(unittest.TestCase):
    """The benches of D-137 and D-144, run against the range removals as they stood before 78b92bc4:
    green on the intact tree, red on the rebuilt one. The range removals are rebuilt on
    DoublyLinkedNodeAbstract, which carries them, and the hook on the countable node, which redefines it,
    and whose type is reached through the object."""

    def __assertFalls(self, name: str, target: Any, rebuilt: dict[str, Any]) -> None:
        self.assertTrue(_runLinkedBench(TestARangeRemovalLeavesTheRestOfItsList, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

        with mock.patch.multiple(target, **rebuilt): broken: unittest.TestResult = _runLinkedBench(TestARangeRemovalLeavesTheRestOfItsList, name)

        self.assertFalse(broken.wasSuccessful(), f"{name} did not fall on the rebuilt defect")

    def test_the_count_bench_falls_when_the_countable_node_keeps_the_count_to_itself(self) -> None:
        """As before 78b92bc4 (D-144): the branches that detach the nodes themselves told the countable
        list nothing. Rebuilt by a countable node that gives no countable cookie, as the base does, so
        that the range removals count nothing. The countable node gives its cookie through
        _GetCountableCookie, which replaced the hook _OnRangeRemoved of 78b92bc4."""

        def withoutCookie(self: Any, l: Any) -> None: return None

        self.__assertFalls("test_the_count_of_a_countable_list_is_the_number_of_nodes_left", type(CountableList[int]((0,)).GetFirst()), {"_GetCountableCookie": withoutCookie})

    def test_the_range_removal_benches_fall_when_the_traversal_gives_its_first_node_again(self) -> None:
        """As before 78b92bc4 (D-137, and D-144 with it, since the methods called no hook): the traversal
        of the nodes to unregister gave its first node again and again, and moved from the node the
        method was called on. Rebuilt as it was, with a bound: past two hundred steps, the traversal
        raises, so that a removal that would never end is an error of the bench, not a hang of the suite."""

        def unregister(origin: Any, node: Any, neighbour: Converter[Any, Any]) -> None:
            def enumerate(node: Any) -> Generator[Any]:
                steps: int = 0

                yield node

                _node: Any = neighbour(node)

                while _node is not None:
                    steps += 1

                    if steps > 200: raise RuntimeError("the range removal does not end")

                    yield node

                    _node = neighbour(origin)

            for _node in enumerate(node): _node._Unregister()

        def getPrevious(node: Any) -> Any: return node.GetPrevious()
        def getNext(node: Any) -> Any: return node.GetNext()

        def before(self: Any, inclusive: bool = False) -> None:
            previousNode: Any = self.GetPrevious()

            if previousNode is None:
                if inclusive: self.Remove()

                return

            l: Any = self._GetInnerList()

            if inclusive:
                node: Any = self.GetNext()

                if node is None:
                    if l is not None: l.Clear()

                    return

                if l is not None:
                    self._Unregister()

                    unregister(self, previousNode, getPrevious)

                    self._SetFirstNode(node._AsNode())

                self._DoublyLinkedNodeAbstract__RemoveFirst(node, None)

                return

            if l is not None:
                unregister(self, previousNode, getPrevious)

                self._SetFirstNode(self._AsNode())

            self._DoublyLinkedNodeAbstract__RemoveLast(previousNode, None)
        def after(self: Any, inclusive: bool = False) -> None:
            nextNode: Any = self.GetNext()

            if nextNode is None:
                if inclusive: self.Remove()

                return

            l: Any = self._GetInnerList()

            if inclusive:
                node: Any = self.GetPrevious()

                if node is None:
                    if l is not None: l.Clear()

                    return

                if l is not None:
                    self._Unregister()

                    unregister(self, nextNode, getNext)

                    self._SetLastNode(node._AsNode())

                self._DoublyLinkedNodeAbstract__RemoveLast(node, None)

                return

            if l is not None:
                unregister(self, nextNode, getNext)

                self._SetLastNode(self._AsNode())

            self._DoublyLinkedNodeAbstract__RemoveFirst(nextNode, None)

        for name in unittest.defaultTestLoader.getTestCaseNames(TestARangeRemovalLeavesTheRestOfItsList):
            with self.subTest(bench = name): self.__assertFalls(name, DoublyLinkedNodeAbstract, {"RemoveRangeBefore": before, "RemoveRangeAfter": after})

@contextmanager
def _collectorDisabled() -> Generator[None]:
    enabled: bool = gc.isenabled()

    gc.disable()

    try: yield
    finally:
        if enabled: gc.enable()

class TestTheMoveBenchesCanFail(unittest.TestCase):
    """The benches of D-134, run against the moves as they stood before 79b798cb: green on the intact
    tree, red on the rebuilt one. The moves are rebuilt on DoublyLinkedNodeBase, which carries them.

    The rebuilt moves corrupt the list of the cursors of an enumerator, so that a cursor collected in the
    middle of a bench may never leave it, and the search of a living one never ends. The collector is
    disabled while they run."""

    def test_the_move_benches_fall_when_a_move_goes_through_remove(self) -> None:
        def top(self: Any) -> bool|None:
            if self._GetInnerList() is None: return False

            if self.GetPrevious() is None: return None

            cookie: Any = self._GetItemCookie()

            self.Remove()

            node: Any = self._GetCookie().GetFirst(cookie)

            if node is None: return False

            self._AsLinkedNode(node)._SetPrevious(self._AsNode())
            self._SetNext(node)

            return True
        def bottom(self: Any) -> bool|None:
            if self._GetInnerList() is None: return False

            if self.GetNext() is None: return None

            cookie: Any = self._GetItemCookie()

            self.Remove()

            node: Any = self._GetCookie().GetLast(cookie)

            if node is None: return False

            self._AsLinkedNode(node)._SetNext(self._AsNode())
            self._SetPrevious(node)

            return True

        for name in unittest.defaultTestLoader.getTestCaseNames(TestAMovedNodeStaysInItsList):
            with self.subTest(bench = name):
                self.assertTrue(_runLinkedBench(TestAMovedNodeStaysInItsList, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

                with _collectorDisabled(), mock.patch.multiple(DoublyLinkedNodeBase, TryMoveToTop = top, TryMoveToBottom = bottom): broken: unittest.TestResult = _runLinkedBench(TestAMovedNodeStaysInItsList, name)

                self.assertFalse(broken.wasSuccessful(), f"{name} did not fall on the moves as they were")

def _readNodes(enumerator: IEnumerator[Any]|None) -> tuple[Any, ...]:
    """The values of the nodes that a node enumerator reads."""

    found: PyList[Any] = []

    if enumerator is not None:
        while enumerator.TryMoveNext(): found.append(enumerator.GetCurrent().GetValue())

    return tuple(found)

_REVERSED_NODE_PATHS: tuple[tuple[str, Converter[IList[int]|ICountableList[int], IEnumerator[Any]|None]], ...] = (
    ("TryGetNodeEnumerator()", lambda items: items.TryGetNodeEnumerator()),
    ("TryGetResumableNodeEnumerator()", lambda items: items.TryGetResumableNodeEnumerator()),
    ("AsNodeEnumerable()", lambda items: items.AsNodeEnumerable().TryGetEnumerator()))

def _resumed(items: IList[int]|ICountableList[int]) -> tuple[object, ...]:
    """What the resumable node enumerator of a list reads through the sequence of Enumeration 8.6 §2.2:
    two steps, a cursor placed and a step, the resumption at the cursor and a step, the return of the
    cursor to the top and a step; then whether it steps past the end."""

    enumerator: Any = items.TryGetResumableNodeEnumerator()
    read: PyList[object] = []

    def current() -> None:
        read.append(enumerator.GetCurrent().GetValue())
    def step() -> None:
        enumerator.MoveNext()
        current()

    enumerator.MoveNext()
    step()

    cursor: Any = enumerator.PlaceCursor()

    step()
    enumerator.Resume(cursor)
    current()
    step()
    enumerator.MoveToTop(cursor)
    current()
    step()

    return (*read, enumerator.MoveNext())

class TestTheNodesOfAReversedListAreReadBackwards(unittest.TestCase):
    """D-145. The node enumerators of a reversed view were built without an order, so they read its
    source forwards: the reversed view of [1, 2, 3] read [3, 2, 1] by value, but [1, 2, 3] by node, from
    TryGetNodeEnumerator(), TryGetResumableNodeEnumerator() and AsNodeEnumerable(), on both welded
    lists. Since 9d58d94a, the four factories of the reversed views build them with
    EnumerationOrder.LIFO (Enumeration 8.6 §2.2)."""

    def test_its_node_enumerators_read_the_list_backwards(self) -> None:
        for kind, create in _LINKED_LISTS:
            for path, obtain in _REVERSED_NODE_PATHS:
                for count in range(5):
                    with self.subTest(type = kind, path = path, count = count): self.assertEqual(_readNodes(obtain(create(range(count)).AsReversed())), tuple(reversed(range(count))), f"the nodes of the reversed {kind} of {tuple(range(count))}, read from {path}, come in another order")

    def test_its_resumable_enumerator_behaves_as_in_the_direct_order(self) -> None:
        """The reversed view of [1, 2, 3, 4] against the direct order of [4, 3, 2, 1], operation by
        operation, cursors included: both read 3, 2, 3, 2, 2, 1, then end."""

        for kind, create in _LINKED_LISTS:
            with self.subTest(type = kind):
                self.assertEqual(_resumed(create((4, 3, 2, 1))), (3, 2, 3, 2, 2, 1, False), f"the resumable node enumerator of the {kind} of (4, 3, 2, 1) reads another sequence")
                self.assertEqual(_resumed(create((1, 2, 3, 4)).AsReversed()), (3, 2, 3, 2, 2, 1, False), f"the resumable node enumerator of the reversed {kind} of (1, 2, 3, 4) does not read as in the direct order")

class TestTheViewsOfAReversedListFollowIt(unittest.TestCase):
    """D-146. The read-only view and the node enumerable of a reversed CountableList were built over the
    inner list of its source rather than over the reversed view: CountableList.AsReversed().AsReadOnly()
    and AsReversed().AsNodeEnumerable() read [1, 2, 3] forwards, where those of List read it backwards.
    Since cfd3fb40, the reversed countable view builds its enumeration cookie over itself, as the
    reversed List does (Enumeration 8.6 §2.1). Both welded lists are read, so that they are seen to
    agree."""

    def test_its_read_only_view_and_its_node_enumerable_read_the_list_backwards(self) -> None:
        for kind, create in _LINKED_LISTS:
            for count in range(5):
                with self.subTest(type = kind, count = count):
                    reversedItems: IList[int]|ICountableList[int] = create(range(count)).AsReversed()
                    backward: tuple[int, ...] = tuple(reversed(range(count)))

                    self.assertEqual(tuple(reversedItems.AsReadOnly().AsIterable()), backward, f"the read-only view of the reversed {kind} of {tuple(range(count))} reads another sequence")
                    self.assertEqual(tuple(node.GetValue() for node in reversedItems.AsNodeEnumerable().AsIterable()), backward, f"the node enumerable of the reversed {kind} of {tuple(range(count))} reads another sequence")

_READ_ONLY_REVERSALS: tuple[tuple[str, Converter[IList[int]|ICountableList[int], Any], tuple[int, ...]], ...] = (
    ("AsReadOnly().AsReversed()", lambda items: items.AsReadOnly().AsReversed(), (3, 2, 1)),
    ("AsReversed().AsReadOnly().AsReversed()", lambda items: items.AsReversed().AsReadOnly().AsReversed(), (1, 2, 3)),
    ("AsReadOnly().AsReversed().AsReversed()", lambda items: items.AsReadOnly().AsReversed().AsReversed(), (1, 2, 3)))
"""The paths that reverse a read-only view, each with what it reads over [1, 2, 3]."""
_WRITERS: tuple[str, ...] = ("AddFirst", "AddLast", "TryRemoveFirst", "TryRemoveLast", "Clear")

def _end(found: INullable[int]) -> int|None:
    return found.GetValue() if found.HasValue() else None

class TestAReversedReadOnlyViewAgreesWithItsEnds(unittest.TestCase):
    """D-147, and a fifth defect found on the way. The reversed view of a read-only view took its ends
    from the list it wrapped and its order from the source of that list: over [1, 2, 3],
    AsReversed().AsReadOnly().AsReversed() read [3, 2, 1], with 1 first and 3 last. Reversed again, it
    gave back the list it wrapped: AsReadOnly().AsReversed().AsReversed() was the writable list itself,
    and for CountableList its private inner list. Since 731c5ff5, the reversed view of a read-only view
    is the read-only view of the reversed view, so the paths meet on the same views (Enumeration 8.6
    §3.2)."""

    def test_each_path_reads_in_the_order_of_its_ends(self) -> None:
        for kind, create in _LINKED_LISTS:
            for path, obtain, expected in _READ_ONLY_REVERSALS:
                with self.subTest(type = kind, path = path):
                    view: Any = obtain(create((1, 2, 3)))

                    self.assertEqual((tuple(view.AsIterable()), _end(view.TryGetFirst()), _end(view.TryGetLast())), (expected, expected[0], expected[-1]), f"{path} of the {kind} of (1, 2, 3) does not read from its first item to its last")

    def test_each_path_stays_read_only(self) -> None:
        for kind, create in _LINKED_LISTS:
            for path, obtain, _ in _READ_ONLY_REVERSALS:
                with self.subTest(type = kind, path = path):
                    items: IList[int]|ICountableList[int] = create((1, 2, 3))
                    view: Any = obtain(items)

                    self.assertIsNot(view, items, f"{path} of the {kind} gave back the list itself")
                    self.assertEqual(tuple(member for member in _WRITERS if hasattr(view, member)), (), f"{path} of the {kind} can write")

    def test_the_paths_meet_on_the_same_views(self) -> None:
        """AsReadOnly().AsReversed() is AsReversed().AsReadOnly(), and AsReadOnly().AsReversed().AsReversed()
        is AsReadOnly()."""

        for kind, create in _LINKED_LISTS:
            with self.subTest(type = kind):
                items: IList[int]|ICountableList[int] = create((1, 2, 3))

                self.assertIs(items.AsReadOnly().AsReversed(), items.AsReversed().AsReadOnly(), f"the reversed view of the read-only view of the {kind} is not the read-only view of its reversed view")
                self.assertIs(items.AsReadOnly().AsReversed().AsReversed(), items.AsReadOnly(), f"the read-only view of the {kind}, reversed twice, is not that read-only view")

_FILTERS: tuple[tuple[str, Callable[[int], bool], tuple[int, ...]], ...] = (
    ("every item", lambda value: True, (3, 2, 1, 0)),
    ("the odd items", lambda value: value % 2 == 1, (3, 1)))
"""The filters that the generators are read through, each with what it yields over [3, 2, 1, 0]."""
_GENERATORS: tuple[tuple[str, bool], ...] = (("AsGenerator()", False), ("AsNodeGenerator()", True))
_BACKWARDS: tuple[tuple[str, Callable[[IList[int]|ICountableList[int], bool], IIterator[Any]]], ...] = (
    ("its reversed view", lambda items, nodes: items.AsReversed().AsNodeGenerator() if nodes else items.AsReversed().AsGenerator()),
    ("EnumerationOrder.LIFO", lambda items, nodes: items.AsNodeGenerator(EnumerationOrder.LIFO) if nodes else items.AsGenerator(EnumerationOrder.LIFO)))
"""The two ways of consuming a list backwards: from its reversed view, and in the LIFO order, which
delegates to it."""

def _generated(generator: IIterator[Any], predicate: Callable[[int], bool], nodes: bool) -> tuple[int, ...]:
    """What a generator of the welded lists yields through a filter, the values of the nodes for a node
    generator."""

    if nodes: return tuple(node.GetValue() for node in generator.Include(lambda node: predicate(node.GetValue())))

    return tuple(generator.Include(predicate))

class TestTheGeneratorsOfAReversedListWalkBackwards(unittest.TestCase):
    """D-148. The consuming generators of a reversed view started from the last node of its source and
    walked by GetNext(), which finds none there: over [0, 1, 2, 3], AsGenerator() of the reversed view
    yielded [3] and left [2, 1, 0], and so did AsGenerator(EnumerationOrder.LIFO) of the list, which
    delegates to it, and the count of CountableList stayed at 3. Since 2b24e54d, the reversed views walk
    by GetPrevious(), and their generators behave as those of the direct order over [3, 2, 1, 0],
    filtered or not, the count included (Enumeration 8.6 §3.1)."""

    def test_its_generators_yield_and_leave_as_in_the_direct_order(self) -> None:
        for kind, create in _LINKED_LISTS:
            for generator, nodes in _GENERATORS:
                for way, obtain in _BACKWARDS:
                    for selection, predicate, expected in _FILTERS:
                        with self.subTest(type = kind, generator = generator, way = way, selection = selection):
                            items: IList[int]|ICountableList[int] = create((0, 1, 2, 3))
                            direct: IList[int]|ICountableList[int] = create((3, 2, 1, 0))
                            reference: tuple[int, ...] = _generated(direct.AsNodeGenerator() if nodes else direct.AsGenerator(), predicate, nodes)

                            self.assertEqual((_generated(obtain(items, nodes), predicate, nodes), reference), (expected, expected), f"{generator} of the {kind} of (0, 1, 2, 3), through {way}, does not yield {selection} as in the direct order")
                            self.assertEqual(tuple(items.AsReversed().AsIterable()), tuple(direct.AsIterable()), f"{generator} of the {kind} of (0, 1, 2, 3), through {way}, leaves another sequence than in the direct order")

                            if isinstance(items, ICountable) and isinstance(direct, ICountable): self.assertEqual(items.GetCount(), direct.GetCount(), f"{generator} of the {kind} of (0, 1, 2, 3), through {way}, leaves another count than in the direct order")

class _ReversedReadOnlyAsBefore:
    """The reversed view of a read-only view as _ReversedReadOnlyList stood before 731c5ff5, reduced to
    what the benches read: its ends were those of the list it wrapped, swapped; it enumerated the source
    of that list backwards, whatever that list was; and reversed again, it gave that list back. The
    class was removed by 8d6806dc, and the cookies that it read the source through by 67ab91fc."""

    def __init__(self, items: Any) -> None:
        self.__items: Any = items
        self.__source: Any = items._GetInnerList() if isinstance(items, getattr(Welded, "_ReversedReadOnlyListAbstract")) else items

    def TryGetFirst(self) -> Any: return self.__items.TryGetLast()
    def TryGetLast(self) -> Any: return self.__items.TryGetFirst()
    def AsIterable(self) -> Iterable[Any]:
        values: PyList[Any] = list(self.__source.AsIterable())

        values.reverse()

        return values
    def AsReversed(self) -> Any: return self.__items

def _unordered(enumerator: str) -> Any:
    """A factory of node enumerators of a reversed view, as before 9d58d94a: without an order."""

    built: Any = getattr(Welded, enumerator)

    def unordered(self: Any, cookie: Any) -> Any:
        return built(cookie)

    return unordered

class TestTheReversedViewBenchesCanFail(unittest.TestCase):
    """The benches of D-145 to D-148, run against the code as it stood before their fix: green on the
    intact tree, red on the rebuilt one, on their assertions rather than on an error, and on the types
    where the defect lies, and only on them. A class is reached by name when private."""

    def __assertFallsOn(self, bench: type[unittest.TestCase], rebuilt: tuple[tuple[Any, dict[str, Any]], ...], types: set[str]) -> None:
        for name in unittest.defaultTestLoader.getTestCaseNames(bench):
            with self.subTest(bench = name):
                self.assertTrue(_runLinkedBench(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

                with ExitStack() as patches:
                    for target, members in rebuilt: patches.enter_context(mock.patch.multiple(target, **members))

                    broken: unittest.TestResult = _runLinkedBench(bench, name)

                self.assertEqual(broken.errors, [], f"{name} fell on an error rather than on its assertions")
                self.assertEqual({getattr(test, "params")["type"] for test, _ in broken.failures}, types, f"{name} did not fall on the types where the rebuilt defect lies, and only on them")

    def test_the_node_benches_fall_when_the_reversed_views_build_their_node_enumerators_without_an_order(self) -> None:
        """As before 9d58d94a (D-145): the four factories of the reversed views, in _ReversedList and
        _ReversedCountableListBase."""

        rebuilt: tuple[tuple[Any, dict[str, Any]], ...] = (
            (getattr(Welded, "_ReversedList"), {"_GetNodeEnumerator": _unordered("DoublyLinkedNodeEnumerator"), "_GetResumableNodeEnumerator": _unordered("ResumableDoublyLinkedNodeEnumerator")}),
            (getattr(Welded, "_ReversedCountableListBase"), {"_GetNodeEnumerator": _unordered("CountableLinkedListNodeEnumerator"), "_GetResumableNodeEnumerator": _unordered("ResumableCountableLinkedListNodeEnumerator")}))

        self.__assertFallsOn(TestTheNodesOfAReversedListAreReadBackwards, rebuilt, {"List", "CountableList"})

    def test_the_view_bench_falls_when_the_reversed_countable_view_builds_its_cookie_over_its_source(self) -> None:
        """As before cfd3fb40 (D-146): _ReversedCountableListBase built its enumeration cookie over the
        inner list of its source. The reversed List was right: only CountableList falls."""

        readOnly: Any = getattr(Welded, "_ReadOnlyCountableEnumerableListBase")

        def overItsSource(self: Any, cookie: Any) -> Any: return readOnly(self._GetInnerList(), cookie)

        self.__assertFallsOn(TestTheViewsOfAReversedListFollowIt, ((getattr(Welded, "_ReversedCountableListBase"), {"_CreateEnumerationCookie": overItsSource}),), {"CountableList"})

    def test_the_read_only_benches_fall_on_the_reversed_read_only_view_as_it_was(self) -> None:
        """As before 731c5ff5 (D-147 and the fifth defect): the two updaters that build the reversed view
        of a read-only view build _ReversedReadOnlyAsBefore instead. Each bench falls on its own path:
        the order on the second, the writable list on the third, the identities on both."""

        def asBefore(attribute: str) -> Any:
            def build(self: Any) -> Any:
                return _ReversedReadOnlyAsBefore(getattr(self, attribute))

            return build

        rebuilt: tuple[tuple[Any, dict[str, Any]], ...] = (
            (getattr(Welded, "_ReversedReadOnlyListUpdater"), {"_GetValue": asBefore("_ReversedReadOnlyListUpdater__items")}),
            (getattr(Welded, "_ReversedReadOnlyCountableListUpdater"), {"_GetValue": asBefore("_ReversedReadOnlyCountableListUpdater__items")}))

        self.__assertFallsOn(TestAReversedReadOnlyViewAgreesWithItsEnds, rebuilt, {"List", "CountableList"})

    def test_the_generator_bench_falls_when_the_reversed_views_walk_forwards(self) -> None:
        """As before 2b24e54d (D-148): the three _GetNextNode() of the reversed views answering GetNext(),
        in _ReversedList, _ReversedCountableListBase and _ReversedCountableList."""

        def forwards(self: Any, node: Any) -> Any: return node.GetNext()

        rebuilt: tuple[tuple[Any, dict[str, Any]], ...] = tuple((getattr(Welded, name), {"_GetNextNode": forwards}) for name in ("_ReversedList", "_ReversedCountableListBase", "_ReversedCountableList"))

        self.__assertFallsOn(TestTheGeneratorsOfAReversedListWalkBackwards, rebuilt, {"List", "CountableList"})

if __name__ == '__main__': unittest.main()
