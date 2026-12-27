"""
Unit tests for the trees (WinCopies.Collections.Linked.Tree)
"""

import unittest

from collections.abc import Iterable

from WinCopies.Collections.Enumeration.Core import IEnumerator
from WinCopies.Collections.Linked.Tree import ITree, Tree
from WinCopies.Typing.Collection import ReadOnlyArray

_BUILDS: ReadOnlyArray[tuple[str, Iterable[int]|None, ReadOnlyArray[int]]] = (
    ("no argument", None, ()),
    ("an empty source", (), ()),
    ("one item", (1,), (1,)),
    ("three items", (1, 2, 3), (1, 2, 3)))
"""The ways of building a tree, with the items it holds at its top level once built."""

class TestATreeIsBuiltWithItsItems(unittest.TestCase):
    """D-121. From 30cf3815 until 4c162b77, a tree could not be built at all: Tree() raised
    AttributeError. Since 30cf3815, the initializer of the welded list base asked for the node
    cookie, which TreeBase created only after calling it. No bench built a tree, and nothing else in
    the framework builds one. The initializer of the base no longer reads that cookie: the order of
    construction no longer matters, and the control that rebuilt it is retired."""

    def __build(self, items: Iterable[int]|None) -> ITree[int]:
        try: return Tree[int]() if items is None else Tree[int](items)
        except Exception as error: raise self.failureException(f"building a tree raised {type(error).__name__}: {error}") from error

    def __assertReads(self, tree: ITree[int], expected: ReadOnlyArray[int], name: str) -> None:
        self.assertEqual(tuple(tree.AsIterable()), expected, f"built with {name}, the tree reads another sequence")

        enumerator: IEnumerator[int]|None = tree.TryGetEnumerator()
        enumerated: list[int] = []

        if enumerator is not None:
            while enumerator.TryMoveNext(): enumerated.append(enumerator.GetCurrent())

        self.assertEqual(tuple(enumerated), expected, f"built with {name}, the tree's enumerator reads another sequence")

    def test_a_tree_holds_the_items_it_is_built_with(self) -> None:
        for name, items, expected in _BUILDS:
            with self.subTest(build = name): self.__assertReads(self.__build(items), expected, name)

    def test_a_tree_takes_items_after_it_is_built(self) -> None:
        for name, items, expected in _BUILDS:
            with self.subTest(build = name):
                tree: ITree[int] = self.__build(items)

                for value in (7, 8): tree.AddLast(value)

                self.__assertReads(tree, expected + (7, 8), name)

if __name__ == '__main__': unittest.main()
