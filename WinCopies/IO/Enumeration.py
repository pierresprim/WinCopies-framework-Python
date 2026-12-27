from WinCopies.Collections.Enumeration.Core import IEnumerator
from WinCopies.IO import IDirEntry
from WinCopies.IO.DirEntry import DirEntry
from WinCopies.Typing.Collection import Generator

def Enumerate(dirEntry: IDirEntry) -> Generator[IDirEntry]:
    with dirEntry.GetRecursiveEnumerator() as entries:
        for dirEntry in entries.AsIterator(): yield dirEntry

def TryGetEnumeratorFromPath(path: str) -> IEnumerator[IDirEntry]|None:
    return DirEntry.FromPath(path).TryGetRecursiveEnumerator()
def GetEnumeratorFromPath(path: str) -> IEnumerator[IDirEntry]:
    return DirEntry.FromPath(path).GetRecursiveEnumerator()

def EnumerateFromPath(path: str) -> Generator[IDirEntry]:
    return Enumerate(DirEntry.FromPath(path))