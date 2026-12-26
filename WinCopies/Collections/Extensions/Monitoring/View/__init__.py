from abc import abstractmethod
from typing import final
from weakref import ReferenceType, ref

from WinCopies import Abstract
from WinCopies.Collections.Extensions.Kernel import ITuple as _ITuple
from WinCopies.Collections.Extensions.Monitoring import ICollectionViewMonitor, GenericCollectionViewMonitor
from WinCopies.Typing.Delegate import Method, Function
from WinCopies.Typing.Discard import DiscardReason

class CollectionViewMonitor[TItem, TCollection, TView, TMonitor](Abstract, ICollectionViewMonitor[TItem], GenericCollectionViewMonitor[TCollection, _ITuple[TItem]]):
    def __init__(self, items: TCollection) -> None:
        def createView() -> TView:
            def getView() -> TView:
                view: TView|None = _ref()

                return createView() if view is None else view

            view: TView = self._CreateView(self._AsReadOnly(self._GetContainer()), onDisposed)

            _ref: ReferenceType[TView] = ref(view)

            self.__view = getView

            return view

        def onDisposed(reason: DiscardReason) -> None:
            if reason.IsExplicit(): self.__view = createView

        super().__init__()

        self.__items: TCollection = items
        self.__view: Function[TView] = createView # type: ignore[no-redef]

    @abstractmethod
    def _CreateView(self, items: TCollection, onDisposed: Method[DiscardReason]) -> TView:
        ...

    @final
    def _GetContainer(self) -> TCollection: return self.__items

    @final
    def _GetImmutableView(self) -> TView: return self.__view()

    @abstractmethod
    def _AsMonitor(self, collection: TCollection) -> TMonitor:
        ...

    @final
    def _GetMonitor(self) -> TMonitor:
        return self._AsMonitor(self._GetContainer())