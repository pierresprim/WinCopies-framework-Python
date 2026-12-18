"""
Unit tests for the streams of WinCopies.IO.Stream: the contract of their opening, and the views that they give.

The opening follows the contract written in the docstrings of IStream and IFile (IO 0.1 §3): Open answers
True when it opens the stream, False when the stream was already open, which it leaves as it is, and raises
IOError when it cannot open it; TryOpen answers None instead of raising. The views are asked only once their
stream is open: asked before, they stay None (D-154, IO 0.1 §4), which these benches do not freeze.
"""

import os
import tempfile
import unittest

from contextlib import ExitStack
from io import StringIO
from typing import Any
from unittest import mock

import WinCopies.IO.Stream as Stream

from WinCopies.IO.Stream import FileMode, BinaryFile, MemoryTextStream, TextFile

def _run(bench: type[unittest.TestCase], name: str) -> unittest.TestResult:
    """Runs a bench into a result of its own."""

    result: unittest.TestResult = unittest.TestResult()

    bench(name).run(result)

    return result
def _assertFalls(testCase: unittest.TestCase, bench: type[unittest.TestCase], name: str, *patches: Any) -> None:
    """Checks that a bench passes on the intact tree, and fails on the tree that the patches rebuild. It
    must fail by an assertion: an error could come from the rebuilding rather than from the bench."""

    testCase.assertTrue(_run(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

    with ExitStack() as stack:
        for patch in patches: stack.enter_context(patch)

        broken: unittest.TestResult = _run(bench, name)

    testCase.assertEqual(len(broken.errors), 0, f"{name} raised on the rebuilt defect")
    testCase.assertGreater(len(broken.failures), 0, f"{name} did not fall on the rebuilt defect")

class _Files(unittest.TestCase):
    """Gives each bench a directory of its own, removed after it."""

    def setUp(self) -> None:
        directory: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory()

        self.addCleanup(directory.cleanup)

        self.directory: str = directory.name

    def _GetPath(self, name: str, content: str|None = None) -> str:
        """Returns the path of a file of the directory of this bench, written with the given content if there is one."""

        path: str = os.path.join(self.directory, name)

        if content is not None:
            with open(path, "w", newline='') as file: file.write(content)

        return path

class TestAStreamOpensAsItsContractSays(_Files):
    """The contract of the opening (IO 0.1 §3), on the files, on the memory stream, and through the views,
    which delegate their opening to their stream.

    Until 53456a20, OpenFile answered True on a file that was already open, and the Open of MemoryTextStream
    replaced its StringIO with an empty one, without closing the first, and answered True. TryParse, which
    calls TryOpen on a stream that may be open, then emptied the memory stream that it was given (IO 0.1 §2)."""

    def test_a_file_opens_once_and_is_then_left_as_it_is(self) -> None:
        for fileType, content, read in ((TextFile, "abc", "abc"), (BinaryFile, "abc", b"abc")):
            with self.subTest(fileType = fileType.__name__):
                file: Any = fileType(self._GetPath(f"{fileType.__name__}.txt", content))

                self.addCleanup(file.Close)

                self.assertIs(file.OpenFile(FileMode.Read), True)
                self.assertTrue(file.IsOpen())

                for fileMode in FileMode:
                    if fileMode is not FileMode.Null:
                        with self.subTest(fileMode = fileMode.name):
                            self.assertIs(file.OpenFile(fileMode), False)
                            self.assertIs(file.TryOpenFile(fileMode), False)

                self.assertIs(file.Open(), False)
                self.assertIs(file.TryOpen(), False)
                self.assertEqual(file.Read(3), read)
    def test_a_file_that_cannot_be_opened_raises_or_answers_none(self) -> None:
        for fileType in (TextFile, BinaryFile):
            with self.subTest(fileType = fileType.__name__):
                file: Any = fileType(self._GetPath("missing.txt"))

                self.assertIsNone(file.TryOpenFile(FileMode.Read))
                self.assertIsNone(file.TryOpen())

                with self.assertRaises(IOError): file.OpenFile(FileMode.Read)
                with self.assertRaises(IOError): file.Open()

                self.assertFalse(file.IsOpen())
    def test_a_closed_file_opens_again(self) -> None:
        file: TextFile = TextFile(self._GetPath("closed.txt", "abc"))

        self.assertIs(file.OpenFile(FileMode.Read), True)
        self.assertIs(file.Close(), True)
        self.assertIs(file.OpenFile(FileMode.Read), True)
        self.assertEqual(file.Read(3), "abc")
        self.assertIs(file.Close(), True)

    def test_a_memory_stream_opens_once_and_keeps_its_content(self) -> None:
        stream: MemoryTextStream = MemoryTextStream()

        self.assertIs(stream.Open(), True)

        stream.Write("abc")

        self.assertIs(stream.Open(), False)
        self.assertIs(stream.TryOpen(), False)
        self.assertEqual(stream.TryToString(), "abc")

        stream.Close()

    def test_a_view_opens_its_stream_as_the_stream_does(self) -> None:
        """The view of an open memory stream, then that of a file closed after the view was given, which
        opens it again."""

        stream: MemoryTextStream = MemoryTextStream()

        stream.Open()
        stream.Write("abc")

        view: Any = stream.TryAsStreamReader()

        self.assertIsNotNone(view)
        self.assertTrue(view.IsOpen())
        self.assertIs(view.Open(), False)
        self.assertIs(view.TryOpen(), False)
        self.assertEqual(stream.TryToString(), "abc")

        stream.Close()

        file: TextFile = TextFile(self._GetPath("view.txt", "abc"))

        self.addCleanup(file.Close)

        file.OpenFile(FileMode.Read)

        view = file.TryAsStreamReader()

        file.Close()

        self.assertIsNotNone(view)
        self.assertFalse(view.IsOpen())
        self.assertIs(view.TryOpen(), True)
        self.assertTrue(file.IsOpen())
        self.assertEqual(view.Read(3), "abc")

class TestATextStreamGivesTheViewsOfWhatItCanDo(_Files):
    """AsStreamReader, AsStreamWriter, AsReader and AsWriter of ITextStream (53456a20), asked on an open
    stream: each gives the view that its Try form gives, and raises IOError where that form gives None."""

    def test_a_stream_gives_the_views_that_it_can_and_raises_for_the_others(self) -> None:
        memory: MemoryTextStream = MemoryTextStream()

        memory.Open()
        memory.Write("abc")
        memory.TrySetPosition(0)

        self.addCleanup(memory.Close)

        readFile: TextFile = TextFile(self._GetPath("read.txt", "abc"))
        writeFile: TextFile = TextFile(self._GetPath("write.txt"))

        self.addCleanup(readFile.Close)
        self.addCleanup(writeFile.Close)

        readFile.OpenFile(FileMode.Read)
        writeFile.OpenFile(FileMode.Write)

        for name, stream, readable, writable in (("memory", memory, True, True), ("read", readFile, True, False), ("write", writeFile, False, True)):
            with self.subTest(stream = name):
                if readable:
                    self.assertIsNotNone(stream.AsStreamReader())
                    self.assertEqual(stream.AsReader().read(3), "abc")
                else:
                    with self.assertRaises(IOError): stream.AsStreamReader()
                    with self.assertRaises(IOError): stream.AsReader()

                if writable:
                    self.assertIsNotNone(stream.AsStreamWriter())
                    self.assertIsNotNone(stream.AsWriter())
                else:
                    with self.assertRaises(IOError): stream.AsStreamWriter()
                    with self.assertRaises(IOError): stream.AsWriter()

class TestTheseBenchesCanFail(unittest.TestCase):
    """The benches of this module, against rebuilt defects: green on the intact tree, red on the rebuilt one."""

    def test_the_file_bench_falls_when_an_open_file_answers_true(self) -> None:
        """As at 1c4a6c0e: OpenFile leaves an open file as it is, but answers True."""

        def openFile(self: Any, fileMode: FileMode) -> bool:
            if not self.IsOpen(): setattr(self, "_FileStreamBase__stream", self._Open(self.GetPath(), fileMode.ToString(self.GetOpenType())))

            return True

        _assertFalls(self, TestAStreamOpensAsItsContractSays, "test_a_file_opens_once_and_is_then_left_as_it_is", mock.patch.object(Stream.FileStreamBase, "OpenFile", openFile))
    def test_the_memory_benches_fall_when_an_open_memory_stream_opens_again(self) -> None:
        """As at 1c4a6c0e: Open of MemoryTextStream replaces its StringIO with an empty one, and answers True."""

        def reopen(self: Any) -> bool:
            setattr(self, "_MemoryTextStream__stream", StringIO(newline=''))

            return True

        for name in ("test_a_memory_stream_opens_once_and_keeps_its_content", "test_a_view_opens_its_stream_as_the_stream_does"):
            with self.subTest(bench = name): _assertFalls(self, TestAStreamOpensAsItsContractSays, name, mock.patch.object(MemoryTextStream, "Open", reopen))
    def test_the_view_bench_falls_when_a_missing_view_gives_none(self) -> None:
        """The views give what their Try form gives, None included, instead of raising."""

        def given[T](view: T|None) -> T|None: return view

        _assertFalls(self, TestATextStreamGivesTheViewsOfWhatItCanDo, "test_a_stream_gives_the_views_that_it_can_and_raises_for_the_others",
                     mock.patch.object(Stream, "_AsStreamReader", given), mock.patch.object(Stream, "_AsStreamWriter", given))

if __name__ == '__main__': unittest.main()