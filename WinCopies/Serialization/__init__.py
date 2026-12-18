from abc import abstractmethod
from typing import overload, final, Literal

from WinCopies import IInterface, Abstract
from WinCopies.Collections.Enumeration.Recursive import IRecursivelyScannable
from WinCopies.IO.Stream import IStreamReader, ITextStreamReader, IBinaryStreamReader

class IDataReader[T](IInterface):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def TryParse(self) -> IRecursivelyScannable[T]|None:
        ...
    @abstractmethod
    def Parse(self) -> IRecursivelyScannable[T]:
        ...

class DataReader[TItem, TData](Abstract, IDataReader[TItem]):
    def __init__(self, stream: IStreamReader[TData]) -> None:
        super().__init__()

        self.__stream: IStreamReader[TData] = stream

    @overload
    def __Open(self, throw: Literal[True]) -> IRecursivelyScannable[TItem]: ...
    @overload
    def __Open(self, throw: Literal[False]) -> IRecursivelyScannable[TItem]|None: ...
    
    @final
    def __Open(self, throw: bool) -> IRecursivelyScannable[TItem]|None:
        stream: IStreamReader[TData] = self._GetStream()

        if throw: stream.Open()
        elif stream.TryOpen() is None: return None

        return self._Parse(stream)
    
    @final
    def _GetStream(self) -> IStreamReader[TData]:
        return self.__stream
    
    @abstractmethod
    def _Parse(self, stream: IStreamReader[TData]) -> IRecursivelyScannable[TItem]:
        ...
    
    @final
    def TryParse(self) -> IRecursivelyScannable[TItem]|None: return self.__Open(False)
    @final
    def Parse(self) -> IRecursivelyScannable[TItem]: return self.__Open(True)

class TextDataReader[T](DataReader[T, str]):
    def __init__(self, stream: ITextStreamReader) -> None: super().__init__(stream)
class BinaryDataReader[T](DataReader[T, bytes]):
    def __init__(self, stream: IBinaryStreamReader) -> None: super().__init__(stream)