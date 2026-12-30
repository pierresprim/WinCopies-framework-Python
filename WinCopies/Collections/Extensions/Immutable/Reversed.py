from collections.abc import Iterator, Sequence
from operator import index as _index
from typing import final, cast, SupportsIndex

from WinCopies.Collections.Extensions.Immutable import ImmutableTupleAbstract
from WinCopies.Collections.Extensions.Kernel import ITuple, IEquatableTuple, AreTuplesEqual, GetTupleString
from WinCopies.Collections.Extensions.Reversed import IReversedTuple
from WinCopies.Typing.Comparison import EquatableProtocol
from WinCopies.Typing.Generic import GenericConstraint

class ReversedImmutableTuple[TItem, TCollection](ImmutableTupleAbstract[TItem], IReversedTuple[TItem], GenericConstraint[TCollection, ITuple[TItem]]):
    """
    The view that reads an immutable tuple backwards. It holds that tuple and copies nothing, and cannot change either.

    Args:
        items: The immutable tuple to read backwards.
    """
    def __init__(self, items: TCollection) -> None:
        super().__init__()

        self.__items: TCollection = items

    @final
    def _GetContainer(self) -> TCollection: return self.__items
    @final
    def _GetInnerTuple(self) -> ITuple[TItem]: return self._GetInnerContainer()

    # ~index is the position of the same item from the other end, whatever the sign of index.
    @final
    def _GetItem(self, index: SupportsIndex|slice) -> TItem|Sequence[TItem]: return self._GetInnerTuple().AsSequence()[self.ReverseKey(index)] if isinstance(index, slice) else self._GetInnerTuple().AsSequence()[~_index(index)]

    # As for the tuple that it reads, nothing can change the items during a loop, so that Python iterates them directly.
    @final
    def _TryGetIterator(self) -> Iterator[TItem]: return reversed(self._GetInnerTuple().AsSequence())
    @final
    def _TryGetReversedIterator(self) -> Iterator[TItem]: return iter(self._GetInnerTuple().AsSequence())

    @final
    def AsSequence(self) -> Sequence[TItem]: return self

    @final
    def ToString(self) -> str: return GetTupleString(self, self.GetMutability())
class ReversedImmutableEquatableTuple[TItem: EquatableProtocol, TCollection](ReversedImmutableTuple[TItem, TCollection], IEquatableTuple[TItem]):
    """The view that reads an immutable tuple backwards, and compares by the items in the order in which it reads them."""

    def __init__(self, items: TCollection) -> None: super().__init__(items)

    @final
    def Equals(self, item: object) -> bool: return self._GetInnerTuple() == cast(ReversedImmutableEquatableTuple[TItem, TCollection], item)._GetInnerTuple() if isinstance(item, ReversedImmutableEquatableTuple) else AreTuplesEqual(self, item)