from __future__ import annotations

from abc import abstractmethod
from collections.abc import Sized, Container as ContainerBase, Iterable, Iterator, Collection as _Collection, Sequence as _Sequence, MutableSequence as _MutableSequence
from typing import Self as Self, final, Any

from WinCopies.Collections.Core import (ICountableCollection, IReadOnlyCountableList,
                                        IListAbstract,
                                        ICountableList as ICountableListBase)
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IReversableCountableEnumerable, GetIterator, AsIterator
from WinCopies.Collections.Util import GetSequenceIndex, GetSequenceInsertionIndex

class IReadOnlyCollection[T](IReadOnlyCountableList[T], ICountableEnumerable[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def IsResumable(self) -> bool|None: return True
    
    @abstractmethod
    def AsCollection(self) -> _Collection[T]:
        ...
    
    def AsSized(self) -> Sized: return self.AsCollection()
    def AsContainer(self) -> ContainerBase[T]: return self.AsCollection()
    def AsIterable(self) -> Iterable[T]: return self.AsCollection()

class IEnumerableCollection[T](IReadOnlyCollection[T], ICountableCollection[T]):
    def __init__(self) -> None: super().__init__()

class ICollection[T](IEnumerableCollection[T], ICountableListBase[T]):
    def __init__(self) -> None: super().__init__()

class ISequence[T](IReadOnlyCollection[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsSequence(self) -> _Sequence[T]:
        ...

    def AsSized(self) -> Sized: return self.AsSequence()
    def AsContainer(self) -> ContainerBase[T]: return self.AsSequence()
    def AsIterable(self) -> Iterable[T]: return self.AsSequence()
    def AsCollection(self) -> _Collection[T]: return self.AsSequence()
class IMutableSequence[T](ISequence[T], ICollection[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsMutableSequence(self) -> _MutableSequence[T]:
        ...

    def AsSized(self) -> Sized: return self.AsMutableSequence()
    def AsContainer(self) -> ContainerBase[T]: return self.AsMutableSequence()
    def AsIterable(self) -> Iterable[T]: return self.AsMutableSequence()
    def AsCollection(self) -> _Collection[T]: return self.AsMutableSequence()
    def AsSequence(self) -> _Sequence[T]: return self.AsMutableSequence()

class ReadOnlyCollectionBase[T](_Collection[T], IReadOnlyCollection[T]):
    def __init__(self) -> None: super().__init__()
    
    def _TryGetIterator(self) -> Iterator[T]|None: return AsIterator(self.TryGetEnumerator())
    
    @final
    def __len__(self) -> int: return self.GetCount()
    
    @final
    def AsSized(self) -> Sized: return self
    @final
    def AsContainer(self) -> ContainerBase[T]: return self
    @final
    def AsIterable(self) -> Iterable[T]: return self
    @final
    def AsCollection(self) -> _Collection[T]: return self
class ReadOnlyCollection[T](ReadOnlyCollectionBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def __contains__(self, x: object) -> bool: return self.Contains(x)
    
    @final
    def __iter__(self) -> Iterator[T]: return GetIterator(self._TryGetIterator())

class ReadOnlySequenceBase[T](_Sequence[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _TryGetReversedIterator(self) -> Iterator[T]|None:
        """
        Gets a new iterator over the items of this sequence, from the last one to the first one.

        Returns:
            A new iterator over the items in the reverse order, or None if there is nothing to iterate over."""
        ...

    @final
    def __reversed__(self) -> Iterator[T]: return GetIterator(self._TryGetReversedIterator())

    @final
    def count(self, value: Any) -> int: return super().count(value)
    @final
    def index(self, value: Any, start: int = 0, stop: int|None = None) -> int: return super().index(value, start, len(self) if stop is None else stop)
class ReadOnlySequence[T](ReadOnlySequenceBase[T], ReadOnlyCollectionBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def __contains__(self, x: object) -> bool: return self.Contains(x)
    
    @final
    def __iter__(self) -> Iterator[T]: return GetIterator(self._TryGetIterator())

class MutableSequenceBase[T](_MutableSequence[T], ReadOnlySequenceBase[T]):
    def __init__(self) -> None: super().__init__()

class _IMutableSequence[T](IMutableSequence[T]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def _ReverseDefault(self) -> None:
        ...

    @abstractmethod
    def _Reverse(self) -> None: # TODO: Should be part of public API and available for arrays and lists
        ...

class Sequence[T](ReadOnlySequence[T], ISequence[T], IReversableCountableEnumerable[T]):
    def __init__(self) -> None: super().__init__()

    def _TryGetReversedIterator(self) -> Iterator[T]|None: return AsIterator(self.AsReversed().TryGetEnumerator())
    
    @final
    def AsSequence(self) -> _Sequence[T]: return self
class MutableSequence[T](MutableSequenceBase[T], Sequence[T], _IMutableSequence[T], IListAbstract[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _ReverseDefault(self) -> None:
        return super().reverse()
    
    @final
    def AsMutableSequence(self) -> _MutableSequence[T]: return self

    @final
    def append(self, value: T) -> None: self.Add(value)

    @final
    def __iadd__(self, values: Iterable[T]) -> Self:
        self.AddRange(values)

        return self

    @final
    def insert(self, index: int, value: T) -> None: self.Insert(GetSequenceInsertionIndex(index, self.GetCount()), value)

    @final
    def pop(self, index: int = -1) -> T:
        count: int = self.GetCount()
        item: T = self[index := GetSequenceIndex(index, count)]

        self.RemoveAt(index)

        return item
    @final
    def remove(self, value: T) -> None: self.Remove(value)

    @final
    def reverse(self) -> None: self._Reverse()

    @final
    def extend(self, values: Iterable[T]) -> None: self.AddRange(values)

    @final
    def clear(self) -> None: self.Clear()

class IDefaultMutableSequence[T](_IMutableSequence[T]):
    def __init__(self) -> None: super().__init__()

    @final
    def _Reverse(self) -> None: self._ReverseDefault()