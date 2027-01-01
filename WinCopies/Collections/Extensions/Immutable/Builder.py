from abc import abstractmethod
from collections.abc import Sequence, MutableSequence
from typing import final

from WinCopies import IInterface, Abstract
from WinCopies.Collections import EmptyException
from WinCopies.Collections.Registry.Collection import IViewProvider
from WinCopies.Typing import InvalidOperationError
from WinCopies.Typing.Delegate import Converter

class IImmutableBuilder[T](IInterface):
    """Gathers items, and builds an immutable collection of type T that takes them over without copying them."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def Build(self, revoke: bool = True) -> T:
        """
        Builds an immutable collection of the items of this builder, which no longer holds them.

        Args:
            revoke: Whether to revoke this builder, even if it has no items. A revoked builder can no longer be read nor written. Otherwise, this builder is left empty, and can be used again.

        Returns:
            The immutable collection built.

        Raises:
            EmptyException: If this builder has no items.
            InvalidOperationError: If this builder was already revoked.

        Remarks:
            As any write does, this method revokes the immutable views of this builder and invalidates its enumerators, unless this builder is empty and revoke is False, since nothing changes then.
        """
        ...
    @abstractmethod
    def TryBuild(self, revoke: bool = True) -> T|None:
        """
        Builds an immutable collection of the items of this builder, which no longer holds them, if it has any.

        Args:
            revoke: Whether to revoke this builder, even if it has no items. A revoked builder can no longer be read nor written. Otherwise, this builder is left empty, and can be used again.

        Returns:
            - The immutable collection built.
            - None, if this builder has no items, or was already revoked.

        Remarks:
            As any write does, this method revokes the immutable views of this builder and invalidates its enumerators, unless this builder is empty and revoke is False, since nothing changes then.
        """
        ...

@final
class BuilderStorage[TItem, TImmutable](Abstract):
    """
    Holds the list in which a builder gathers its items, and builds from it an immutable collection of type TImmutable.

    This storage creates the list itself, and never receives one, so that nothing else can hold it unless it took it from this storage.

    Args:
        creator: Creates the immutable collection, which takes over the list that it receives.

    Remarks:
        A storage gives access to its list publicly, for the builder that holds it. That builder must keep it private or protected, so that its consumer cannot reach the list.
    """
    def __init__(self, creator: Converter[Sequence[TItem], TImmutable]) -> None:
        super().__init__()

        self.__creator: Converter[Sequence[TItem], TImmutable] = creator
        self.__items: MutableSequence[TItem]|None = []

    def TryGetItems(self) -> MutableSequence[TItem]|None:
        """
        Gets the list of this storage, if it was not revoked.

        Returns:
            - The list of this storage.
            - None, if this storage was revoked.

        Remarks:
            The list must not be kept beyond the operation that needs it. Once TryBuild was called, it belongs to the immutable collection, which would change with it.
        """
        return self.__items
    def GetItems(self) -> MutableSequence[TItem]:
        """
        Gets the list of this storage.

        Returns:
            The list of this storage.

        Raises:
            InvalidOperationError: If this storage was revoked.

        Remarks:
            The list must not be kept beyond the operation that needs it. Once TryBuild was called, it belongs to the immutable collection, which would change with it.
        """
        items: MutableSequence[TItem]|None = self.__items

        if items is None: raise InvalidOperationError("Build() or TryBuild() revoked this builder. Pass False to keep it usable.")

        return items

    def TryBuild(self, revoke: bool) -> TImmutable|None:
        """
        Builds an immutable collection that takes over the list of this storage, if it has items.

        Args:
            revoke: Whether to revoke this storage, even if it has no items. Otherwise, it holds a new list, which is empty.

        Returns:
            - The immutable collection built.
            - None, if the list was empty, or if this storage was already revoked.
        """
        items: MutableSequence[TItem]|None = self.__items

        if items is None: return None

        # The list is given up before the immutable collection is created, so that nothing can write to it through this storage in between.
        self.__items = None if revoke else []

        return self.__creator(items) if len(items) > 0 else None

class ImmutableBuilderBase[TItem, TImmutable](IImmutableBuilder[TImmutable], IViewProvider):
    """A builder that gathers its items in a BuilderStorage."""

    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _GetStorage(self) -> BuilderStorage[TItem, TImmutable]:
        """Gets the storage in which this builder gathers its items."""
        ...

    @final
    def __TryBuild(self, items: Sequence[TItem], revoke: bool) -> TImmutable|None:
        if len(items) == 0 and not revoke: return None

        self._InvalidateViews()

        return self._GetStorage().TryBuild(revoke)

    @final
    def Build(self, revoke: bool = True) -> TImmutable:
        result: TImmutable|None = self.__TryBuild(self._GetStorage().GetItems(), revoke)

        if result is None: raise EmptyException()

        return result
    @final
    def TryBuild(self, revoke: bool = True) -> TImmutable|None:
        items: Sequence[TItem]|None = self._GetStorage().TryGetItems()

        return None if items is None else self.__TryBuild(items, revoke)