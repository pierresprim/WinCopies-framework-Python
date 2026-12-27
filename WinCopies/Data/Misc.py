from abc import abstractmethod
from typing import final

from WinCopies import IInterface
from WinCopies.Typing.Enum import UnorderedIntEnum

class ITableNameFormater(IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def FormatTableName(self, name: str) -> str:
        ...

class IQueryBase[T](ITableNameFormater):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def GetQuery(self) -> T|None:
        ...

class JoinType(UnorderedIntEnum):
    Null = 0
    Inner = 1
    Outer = 2

    @final
    def ToString(self) -> str:
        def getName() -> str: return self.name.upper()
        
        match self:
            case JoinType.Inner | JoinType.Outer: return getName()
            
            case _: return ''