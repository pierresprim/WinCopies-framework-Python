from __future__ import annotations

from abc import abstractmethod
from collections.abc import Container as ContainerBase
from typing import final



from WinCopies import IStringable, Abstract

from WinCopies.Collections.Abstraction.Enumeration import TryCreateEnumerator
from WinCopies.Collections.Core import ISwappable, IClearable, IReadOnlyCollection as IReadOnlyCollectionBase
from WinCopies.Collections.Enumeration.Core import ICountableEnumerable, IEnumerator, CountableEnumerable
from WinCopies.Collections.Extensions import Container
from WinCopies.Collections.Extensions.Core import ITuple, IEquatableTuple, IList
from WinCopies.Collections.Mapping import (IReadOnlySet as IReadOnlySetBase, ISet as ISetBase,
                                           IReadOnlyDictionary as IReadOnlyDictionaryBase, IDictionary as IDictionaryBase,
                                           IReadOnlyOrderedSet as IReadOnlyOrderedSetBase, IOrderedSet as IOrderedSetBase)

from WinCopies.Typing import INullable
from WinCopies.Typing.Comparison import HashableProtocol
from WinCopies.Typing.Delegate import Method, IFunction, ValueFunctionUpdater
from WinCopies.Typing.Pairing import IKeyValuePair

# TODO: Should implement a Mapping abstractor provider.
class IReadOnlyDictionary[TKey: HashableProtocol, TValue](IReadOnlyDictionaryBase[TKey, TValue], ICountableEnumerable[IKeyValuePair[TKey, TValue]], IStringable):
    def __init__(self) -> None: super().__init__()

    @final
    def IsResumable(self) -> bool|None: return True
    
    @abstractmethod
    def GetKeys(self) -> ICountableEnumerable[TKey]:
        ...
    @abstractmethod
    def GetValues(self) -> ICountableEnumerable[TValue]:
        ...
# TODO: Should implement a MutableMapping abstractor provider.
class IDictionary[TKey: HashableProtocol, TValue](IDictionaryBase[TKey, TValue], IReadOnlyDictionary[TKey, TValue]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReadOnly(self) -> IReadOnlyDictionary[TKey, TValue]:
        ...

class IReadOnlySet[T: HashableProtocol](IReadOnlySetBase[T], ICountableEnumerable[T], IStringable):
    def __init__(self) -> None: super().__init__()

    @final
    def IsResumable(self) -> bool|None: return True
class ISet[T: HashableProtocol](ISetBase[T], IReadOnlySet[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReadOnly(self) -> IReadOnlySet[T]:
        ...

class IReadOnlyOrderedSet[T: HashableProtocol](IReadOnlySet[T], IReadOnlyOrderedSetBase[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsTuple(self) -> IEquatableTuple[T]:
        ...
class IOrderedSet[T: HashableProtocol](IOrderedSetBase[T], ISet[T], IReadOnlyOrderedSet[T]):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def AsReadOnly(self) -> IReadOnlyOrderedSet[T]:
        ...

    @abstractmethod
    def AsList(self) -> IList[T]:
        ...

class IReadOnlyKeyedSet[TKey: HashableProtocol, TValue](ICountableEnumerable[ITuple[TValue]], IReadOnlyCollectionBase):
    def __init__(self) -> None: super().__init__()

    @final
    def IsResumable(self) -> bool|None: return True
    
    @abstractmethod
    def GetKeys(self) -> IReadOnlyOrderedSet[TKey]:
        ...
class IKeyedSet[TKey: HashableProtocol, TValue](IReadOnlyKeyedSet[TKey, TValue], IClearable):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def TryAdd(self, values: ITuple[TValue]) -> bool:
        ...

    @abstractmethod
    def AsReadOnly(self) -> IReadOnlyKeyedSet[TKey, TValue]:
        ...

@final
class _SetContainer[T: HashableProtocol](Container[T]):
    def __init__(self, items: IReadOnlySet[T]) -> None:
        super().__init__()

        self.__items: IReadOnlySet[T] = items
    
    def Contains(self, value: T|object) -> bool: return self.__items.Contains(value)
@final
class _ReadOnlySetContainerUpdater[T: HashableProtocol](ValueFunctionUpdater[ContainerBase[T]]):
    def __init__(self, items: _ReadOnlySet[T], updater: Method[IFunction[ContainerBase[T]]]) -> None:
        super().__init__(updater)

        self.__items: _ReadOnlySet[T] = items
    
    def _GetValue(self) -> ContainerBase[T]: return _SetContainer[T](self.__items)

class _ReadOnlySet[T: HashableProtocol](CountableEnumerable[T], IReadOnlySet[T]):
    def __init__(self, items: IReadOnlySet[T]) -> None:
        def update(func: IFunction[ContainerBase[T]]) -> None: self.__container = func
        
        super().__init__()

        self.__set: IReadOnlySet[T] = items
        self.__container: IFunction[ContainerBase[T]] = _ReadOnlySetContainerUpdater[T](self, update) # type: ignore[no-redef]
    
    @final
    def _GetItems(self) -> IReadOnlySet[T]:
        return self.__set
    
    @final
    def GetCount(self) -> int: return self._GetItems().GetCount()
    
    @final
    def Contains(self, value: T|object) -> bool: return self.__set.Contains(value)
    
    @final
    def TryGetEnumerator(self) -> IEnumerator[T]|None: return TryCreateEnumerator(self._GetItems().TryGetEnumerator())
    
    def ToString(self) -> str: return self._GetItems().ToString()
    
    @final
    def AsContainer(self) -> ContainerBase[T]: return self.__container.GetValue()
@final
class _ReadOnlySetUpdater[T: HashableProtocol](ValueFunctionUpdater[IReadOnlySet[T]]):
    def __init__(self, items: Set[T], updater: Method[IFunction[IReadOnlySet[T]]]) -> None:
        super().__init__(updater)

        self.__items: Set[T] = items
    
    def _GetValue(self) -> IReadOnlySet[T]: return _ReadOnlySet[T](self.__items)

class Set[T: HashableProtocol](Abstract, CountableEnumerable[T], ISet[T]):
    def __init__(self) -> None:
        def update(func: IFunction[IReadOnlySet[T]]) -> None: self.__readOnly = func
        
        super().__init__()

        self.__readOnly: IFunction[IReadOnlySet[T]] = _ReadOnlySetUpdater[T](self, update) # type: ignore[no-redef]
    
    @final
    def AsReadOnly(self) -> IReadOnlySet[T]: return self.__readOnly.GetValue()
    
    @final
    def AsContainer(self) -> ContainerBase[T]: return self.AsReadOnly().AsContainer()

@final
class _ReadOnlyDictionary[TKey: HashableProtocol, TValue](CountableEnumerable[IKeyValuePair[TKey, TValue]], IReadOnlyDictionary[TKey, TValue]):
    # TODO: Should inherit from Mapping
    def __init__(self, dictionary: DictionaryBase[TKey, TValue]) -> None:
        super().__init__()

        self.__dictionary: DictionaryBase[TKey, TValue] = dictionary
    
    def IsEmpty(self) -> bool: return self.__dictionary.IsEmpty()
    
    def GetCount(self) -> int: return self.__dictionary.GetCount()
    
    def ContainsKey(self, key: TKey) -> bool: return self.__dictionary.ContainsKey(key)
    
    def TryGetValue(self, key: TKey) -> INullable[TValue]: return self.__dictionary.TryGetValue(key)
    
    def GetKeys(self) -> ICountableEnumerable[TKey]: return self.__dictionary.GetKeys()
    def GetValues(self) -> ICountableEnumerable[TValue]: return self.__dictionary.GetValues()
    
    def TryGetEnumerator(self) -> IEnumerator[IKeyValuePair[TKey, TValue]]|None: return TryCreateEnumerator(self.__dictionary.TryGetEnumerator())
    
    def ToString(self) -> str: return self.__dictionary.ToString()
@final
class _ReadOnlyDictionaryUpdater[TKey: HashableProtocol, TValue](ValueFunctionUpdater[IReadOnlyDictionary[TKey, TValue]]):
    def __init__(self, dictionary: DictionaryBase[TKey, TValue], updater: Method[IFunction[IReadOnlyDictionary[TKey, TValue]]]) -> None:
        super().__init__(updater)

        self.__dictionary: DictionaryBase[TKey, TValue] = dictionary
    
    def _GetValue(self) -> IReadOnlyDictionary[TKey, TValue]: return _ReadOnlyDictionary[TKey, TValue](self.__dictionary)

class DictionaryBase[TKey: HashableProtocol, TValue](Abstract, CountableEnumerable[IKeyValuePair[TKey, TValue]], IDictionary[TKey, TValue]):
    # TODO: Should inherit from Mapping
    def __init__(self) -> None:
        def update(func: IFunction[IReadOnlyDictionary[TKey, TValue]]) -> None: self.__readOnly = func
        
        super().__init__()

        self.__readOnly: IFunction[IReadOnlyDictionary[TKey, TValue]] = _ReadOnlyDictionaryUpdater[TKey, TValue](self, update) # type: ignore[no-redef]
    
    @final
    def IsEmpty(self) -> bool: return self.GetCount() < 1
    
    @final
    def AsReadOnly(self) -> IReadOnlyDictionary[TKey, TValue]: return self.__readOnly.GetValue()
class Dictionary[TKey: HashableProtocol, TValue](DictionaryBase[TKey, TValue], ISwappable[TKey, TValue]):
    def __init__(self) -> None: super().__init__()
    
    @final
    def _Move(self, x: TKey, y: TKey) -> None: self.Add(y, self.Remove(x))