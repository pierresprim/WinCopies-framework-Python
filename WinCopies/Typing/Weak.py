"""
Weak references and finalizers.

The types of this module hold an object weakly, so that they do not keep it alive.

- Finalizer runs an action when its object dies, unless it was removed before. WeakReferenceFinalizer also gives its object while it is alive, until it is removed, and DisposableFinalizer invalidates or disposes it on an explicit request.
- DisposableReference holds its object without a callback, so that nothing runs when the object dies, and invalidates or disposes it on an explicit request only.
- The registers that CreateWeakReferenceRegister and CreateDisposableReferenceRegister return give a weak reference to an object, which a structure stores, and receive the node under which the structure stores it. The reference invalidates or disposes its object on an explicit request. The first register removes the node when the object dies, through a finalizer; the second sets none, and the structure drops the node itself once it finds the object dead.
- UpdatableWeakReference holds an object without a callback, and can be given another object, or none, at any time.
"""
from __future__ import annotations

from abc import abstractmethod
from typing import final, Any
from weakref import finalize, ref

from WinCopies import IInterface, Abstract
from WinCopies.Collections.Generation import IRemovable
from WinCopies.Delegates import NoAction, DoNothing, FuncNone
from WinCopies.Typing.Delegate import Action, Method, NullableFunction
from WinCopies.Typing.Discard import DiscardReason, IInvalidatable

class Finalizer(Abstract, IRemovable):
    def __init__(self, obj: object, action: Action) -> None:
        def remove() -> None:
            finalizer.detach()

            self.__remove = NoAction
        
        super().__init__()

        finalizer: finalize[Any, object] = finalize(obj, action)

        self.__remove: Action = remove # type: ignore[no-redef]
    
    def Remove(self) -> None: self.__remove()
class WeakReferenceFinalizer[T](Finalizer):
    def __init__(self, obj: T, action: Action) -> None:
        super().__init__(obj, action)

        self.__tryGetValue: NullableFunction[T] = ref(obj)
    
    def TryGetValue(self) -> T|None: return self.__tryGetValue()
    
    def Remove(self) -> None:
        super().Remove()

        self.__tryGetValue = FuncNone
class DisposableFinalizer[T: IInvalidatable](WeakReferenceFinalizer[T], IInvalidatable):
    def __init__(self, obj: T, action: Action) -> None:
        def dispose(invalidate: bool) -> None:
            obj: IInvalidatable|None = self.TryGetValue()

            if obj is not None:
                obj.Invalidate() if invalidate else obj.Dispose()

                self.Remove()

        super().__init__(obj, action)

        self.__dispose: Method[bool] = dispose
    
    def Remove(self) -> None:
        super().Remove()

        self.__dispose = DoNothing
    
    def _Dispose(self, reason: DiscardReason) -> None:
        if reason.IsExplicit(): self.__dispose(reason == DiscardReason.Invalidated)
class DisposableReference[T: IInvalidatable](Abstract, IRemovable, IInvalidatable):
    """
    Holds an object weakly, without a callback, and invalidates or disposes it on an explicit request, once, if it is still alive.

    Unlike DisposableFinalizer, it sets no finalizer, so that nothing runs when the object dies. DisposableFinalizer releases implicitly, when its object dies, and suits the resources that must be released then. This type releases explicitly only, and suits the structures that drop the entries of dead objects themselves.

    Args:
        obj: The object to hold.
    """
    def __init__(self, obj: T) -> None:
        def dispose(invalidate: bool) -> None:
            obj: T|None = self.TryGetValue()

            if obj is not None:
                obj.Invalidate() if invalidate else obj.Dispose()

                self.Remove()
        
        super().__init__()

        self.__tryGetValue: NullableFunction[T] = ref(obj)
        self.__dispose: Method[bool] = dispose
    
    def TryGetValue(self) -> T|None: return self.__tryGetValue()
    
    def Remove(self) -> None:
        self.__tryGetValue = FuncNone
        self.__dispose = DoNothing
    
    def _Dispose(self, reason: DiscardReason) -> None:
        if reason.IsExplicit(): self.__dispose(reason == DiscardReason.Invalidated)

type WeakReference[T: IInvalidatable] = _WeakReference[T]

class IWeakReferenceRegister[T: IInvalidatable](IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetCookie(self) -> WeakReference[T]:
        ...
    
    @abstractmethod
    def RegisterNode(self, node: IRemovable) -> None:
        ...

class IWeakReferenceBase[T](IInterface):
    """
    Gives the object that a reference holds weakly, if it is still alive.
    """
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def TryGetValue(self) -> T|None:
        """
        Returns the object that this reference holds, if it is still alive.

        Returns:
            - The object that this reference holds.
            - None: this reference holds no object, or the object it held has died."""
        ...
class IWeakReference[T](IWeakReferenceBase[T], IInvalidatable):
    def __init__(self) -> None: super().__init__()
@final
class _WeakReference[T: IInvalidatable](Abstract, IWeakReference[T]):
    @final
    class _Register[_T: IInvalidatable](Abstract, IWeakReferenceRegister[_T]):
        def __init__(self, obj: _T, cookie: _WeakReference[_T]) -> None:
            super().__init__()

            self.__obj: _T = obj
            self.__weakReference: _WeakReference[_T] = cookie
        
        def GetCookie(self) -> _WeakReference[_T]: return self.__weakReference
        
        def RegisterNode(self, node: IRemovable) -> None: self.GetCookie()._RegisterNode(self.__obj, node)
    
    def __init__(self) -> None:
        super().__init__()

        self.__finalizer: DisposableFinalizer[T]|None = None
    
    def TryGetValue(self) -> T|None:
        finalizer: DisposableFinalizer[T]|None = self.__finalizer

        return None if finalizer is None else finalizer.TryGetValue()
    
    def _Dispose(self, reason: DiscardReason) -> None:
        finalizer: DisposableFinalizer[T]|None = self.__finalizer

        if finalizer is not None:
            match reason:
                case DiscardReason.Invalidated: finalizer.Invalidate()
                case DiscardReason.Disposed: finalizer.Dispose()

                case _: pass
    
    def _RegisterNode(self, obj: T, node: IRemovable) -> None:
        self.__finalizer = DisposableFinalizer[T](obj, node.Remove)

    @staticmethod
    def _CreateRegister(obj: T) -> IWeakReferenceRegister[T]:
        return _WeakReference._Register[T](obj, _WeakReference[T]())

def CreateWeakReferenceRegister[T: IInvalidatable](obj: T) -> IWeakReferenceRegister[T]:
    return _WeakReference[T]._CreateRegister(obj) # pyright: ignore[reportPrivateUsage]

class IDisposableReferenceRegister[T: IInvalidatable](IInterface):
    def __init__(self) -> None: super().__init__()
    
    @abstractmethod
    def GetCookie(self) -> IWeakReference[T]:
        ...
    
    @abstractmethod
    def RegisterNode(self, node: IRemovable) -> None:
        ...
@final
class _DisposableReference[T: IInvalidatable](Abstract, IWeakReference[T]):
    @final
    class _Register[_T: IInvalidatable](Abstract, IDisposableReferenceRegister[_T]):
        def __init__(self, obj: _T, cookie: _DisposableReference[_T]) -> None:
            super().__init__()

            self.__obj: _T = obj
            self.__disposableReference: _DisposableReference[_T] = cookie
        
        def GetCookie(self) -> _DisposableReference[_T]: return self.__disposableReference
        
        def RegisterNode(self, node: IRemovable) -> None: self.GetCookie()._RegisterNode(self.__obj, node)
    
    def __init__(self) -> None:
        super().__init__()

        self.__reference: DisposableReference[T]|None = None
    
    def TryGetValue(self) -> T|None:
        reference: DisposableReference[T]|None = self.__reference

        return None if reference is None else reference.TryGetValue()
    
    def _Dispose(self, reason: DiscardReason) -> None:
        reference: DisposableReference[T]|None = self.__reference

        if reference is not None:
            match reason:
                case DiscardReason.Invalidated: reference.Invalidate()
                case DiscardReason.Disposed: reference.Dispose()

                case _: pass
    
    def _RegisterNode(self, obj: T, node: IRemovable) -> None:
        # The node is not removed when the object dies. The registry that holds the cookie drops the node itself, once it finds the object dead.
        self.__reference = DisposableReference[T](obj)

    @staticmethod
    def _CreateRegister(obj: T) -> IDisposableReferenceRegister[T]:
        return _DisposableReference._Register[T](obj, _DisposableReference[T]())

def CreateDisposableReferenceRegister[T: IInvalidatable](obj: T) -> IDisposableReferenceRegister[T]:
    return _DisposableReference[T]._CreateRegister(obj) # pyright: ignore[reportPrivateUsage]

class IUpdatableWeakReference[T](IWeakReferenceBase[T]):
    """
    A weak reference whose object can be set and unset, without a callback: once its object dies, it keeps its reference until it is set or unset again.
    """
    def __init__(self) -> None: super().__init__()

    @abstractmethod
    def HasReference(self) -> bool:
        """
        Tells whether this reference was given an object since it was last unset, whether that object is still alive or not.

        Returns:
            True if this reference was given an object since it was last unset, False otherwise."""
        ...
    @abstractmethod
    def HasValue(self) -> bool:
        """
        Tells whether this reference holds an object that is still alive.

        Returns:
            True if this reference holds an object that is still alive, False otherwise."""
        ...
    
    @abstractmethod
    def SetValue(self, value: T) -> T|None:
        """
        Makes this reference hold an object weakly, in place of the one it held.

        Args:
            value: The object to hold.

        Returns:
            - The object that this reference held before, if it was still alive.
            - None otherwise."""
        ...
    @abstractmethod
    def UnsetValue(self) -> T|None:
        """
        Makes this reference hold no object.

        Returns:
            - The object that this reference held before, if it was still alive.
            - None otherwise."""
        ...
class UpdatableWeakReference[T](Abstract, IUpdatableWeakReference[T]):
    """
    Holds an object weakly, through a weakref.ref without a callback, which it replaces at each change of its object.
    """
    def __init__(self) -> None:
        super().__init__()

        self.__value: ref[T]|None = None

    @final
    def __UpdateValue(self, value: ref[T]|None) -> T|None:
        result: T|None = self.TryGetValue()

        self.__value = value

        return result

    @final
    def HasReference(self) -> bool: return self.__value is not None
    @final
    def HasValue(self) -> bool:
        value: ref[T]|None = self.__value
        
        return False if value is None else value() is not None

    @final
    def TryGetValue(self) -> T|None:
        value: ref[T]|None = self.__value

        return None if value is None else value()
    
    @final
    def SetValue(self, value: T) -> T|None: return self.__UpdateValue(ref(value))
    @final
    def UnsetValue(self) -> T|None: return self.__UpdateValue(None)