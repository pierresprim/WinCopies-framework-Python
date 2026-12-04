from abc import abstractmethod
from typing import Iterable

from WinCopies.Collections.Generation.Buffering import IGroupBuilder, GroupBuilder
from WinCopies.Collections.Util import MakeSequence
from WinCopies.Typing.Generic import IGenericConstraint

class IExceptionGroupBuilderBase[T: Exception](IGroupBuilder[T, ExceptionGroup[T]]):
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def TryThrow(self) -> None:
        ...
class IExceptionGroupBuilder(IExceptionGroupBuilderBase[Exception]):
    def __init__(self) -> None: super().__init__()

class _IExceptionGroupBuilder(IExceptionGroupBuilder, IGenericConstraint[Exception, ExceptionGroup[Exception]]):
    def __init__(self) -> None: super().__init__()

    def _AsContainer(self, container: ExceptionGroup[Exception]) -> Exception: return container

class ExceptionGroupBuilderBase[T: Exception](GroupBuilder[T, ExceptionGroup[T]], IExceptionGroupBuilderBase[T]):
    def __init__(self) -> None: super().__init__()

    def _CreateList(self, items: Iterable[T]) -> ExceptionGroup[T]: return ExceptionGroup[T]("Multiple exceptions occurred.", MakeSequence(*items))

    def TryThrow(self) -> None:
        exception: Exception|None = self.TryBuildGroup().TryGetValue()
        
        if exception is not None: raise exception
class ExceptionGroupBuilder(ExceptionGroupBuilderBase[Exception], _IExceptionGroupBuilder):
    def __init__(self) -> None: super().__init__()

class StrictExceptionGroupBuilderBase[T: Exception](ExceptionGroupBuilderBase[T]):
    def __init__(self) -> None: super().__init__()

    def TryThrow(self) -> None:
        group: ExceptionGroup[Exception]|None = self.Build()

        if group is not None: raise group
class StrictExceptionGroupBuilder(StrictExceptionGroupBuilderBase[Exception], _IExceptionGroupBuilder):
    def __init__(self) -> None: super().__init__()