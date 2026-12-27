from collections.abc import Generator as _Generator

type ReadOnlyArray[T] = tuple[T, ...]
type Generator[T] = _Generator[T, None, None]