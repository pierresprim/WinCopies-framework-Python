"""
Unit tests for WinCopies.Serialization.XML, and for the parsing of DataReader, through the XML reader.

The XML module of Python is the oracle: iterparse gives the events that GetGenerator should give, and
ElementTree.iter the elements that the recursive iteration of a parsed stream should give, in the same order.
"""

import os
import tempfile
import unittest

from collections.abc import Iterator
from contextlib import ExitStack
from io import StringIO
from typing import Any, Literal
from unittest import mock
from xml.etree.ElementTree import fromstring, iterparse

import WinCopies.Serialization as Serialization
import WinCopies.Serialization.XML as XML

from WinCopies.Collections.Enumeration.Recursive.Scannable import Events
from WinCopies.IO.Stream import FileMode, IStreamReader, MemoryTextStream, TextFile
from WinCopies.Typing.Pairing import CreateDualResult
from WinCopies.Typing.Reflection.Enum import EnumerateFieldValues, TryConvertFromString

type _EventName = Literal["start", "end"]

_DOCUMENT: str = "<a><b><d/></b><c/></a>"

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

def _getMemoryStream() -> MemoryTextStream:
    """Returns an open memory stream that holds the document, read from its start."""

    stream: MemoryTextStream = MemoryTextStream()

    stream.Open()
    stream.Write(_DOCUMENT)
    stream.TrySetPosition(0)

    return stream
def _getTags(elements: Any) -> list[str]:
    return [element.tag for element in elements]

class TestTheGeneratorGivesTheEventsAskedFor(unittest.TestCase):
    """GetGenerator, on the oracle of iterparse, for each combination of events.

    Until 3241833c, it gave nothing: getEventNames compared the integer values that EnumerateFieldValues
    gives with the members of Events, which a Flag never equals, so that iterparse was given no event to
    report (IO 0.1 §4)."""

    def test_each_event_asked_for_is_given_in_the_order_of_the_document(self) -> None:
        cases: tuple[tuple[Events, tuple[_EventName, ...]], ...] = ((Events.Start, ("start",)), (Events.End, ("end",)), (Events.Start | Events.End, ("start", "end")))

        for events, names in cases:
            with self.subTest(events = events):
                stream: MemoryTextStream = _getMemoryStream()

                self.addCleanup(stream.Close)

                reader: Any = stream.TryAsStreamReader()

                expected: list[tuple[str, str]] = [(element.tag, event) for event, element in iterparse(StringIO(_DOCUMENT), events = names)]

                self.assertEqual([(pair.GetKey().tag, "start" if pair.GetValue() == Events.Start else "end") for pair in XML.GetGenerator(reader, events)], expected)

class TestAReaderParsesItsStream(unittest.TestCase):
    """Parse and TryParse of DataReader, through the XML reader, whose parsing gives the elements in the
    order of ElementTree.iter.

    Until 53456a20, DataReader did not implement Parse, which IDataReader declares: the call ran the body of
    the abstract method, and gave None. TryParse opens the stream that it is given through TryOpen, which
    answers False on an open stream: the memory stream that answered True emptied itself (IO 0.1 §2)."""

    def setUp(self) -> None:
        directory: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory()

        self.addCleanup(directory.cleanup)

        self.directory: str = directory.name

    def __getClosedFile(self) -> tuple[TextFile, Any]:
        """Returns a file that holds the document, and its reader view, given while the file was open and
        kept once the file is closed: asked on a closed file, the view stays None (D-154)."""

        path: str = os.path.join(self.directory, "document.xml")

        with open(path, "w", newline='') as file: file.write(_DOCUMENT)

        textFile: TextFile = TextFile(path)

        self.addCleanup(textFile.Close)

        textFile.OpenFile(FileMode.Read)

        view: Any = textFile.TryAsStreamReader()

        textFile.Close()

        return (textFile, view)

    def test_an_open_stream_is_parsed_whole(self) -> None:
        expected: list[str] = _getTags(fromstring(_DOCUMENT).iter())

        for parse in ("Parse", "TryParse"):
            with self.subTest(parse = parse):
                stream: MemoryTextStream = _getMemoryStream()

                self.addCleanup(stream.Close)

                view: Any = stream.TryAsStreamReader()
                result: Any = getattr(XML.Reader(view), parse)()

                self.assertIsNotNone(result)
                self.assertEqual(stream.TryToString(), _DOCUMENT)
                self.assertEqual(_getTags(result.AsRecursivelyIterable()), expected)
    def test_a_closed_stream_is_opened_then_parsed(self) -> None:
        expected: list[str] = _getTags(fromstring(_DOCUMENT).iter())

        for parse in ("Parse", "TryParse"):
            with self.subTest(parse = parse):
                textFile, view = self.__getClosedFile()

                result: Any = getattr(XML.Reader(view), parse)()

                self.assertIsNotNone(result)
                self.assertTrue(textFile.IsOpen())
                self.assertEqual(_getTags(result.AsRecursivelyIterable()), expected)

                textFile.Close()
    def test_a_stream_that_cannot_be_opened_is_not_parsed(self) -> None:
        """The file is removed once closed: TryParse answers None, and Parse raises IOError."""

        textFile, view = self.__getClosedFile()

        os.remove(textFile.GetPath())

        self.assertIsNone(XML.Reader(view).TryParse())

        with self.assertRaises(IOError): XML.Reader(view).Parse()

class TestTheseBenchesCanFail(unittest.TestCase):
    """The benches of this module, against rebuilt defects: green on the intact tree, red on the rebuilt one."""

    def test_the_benches_fall_when_the_generator_compares_values_with_members(self) -> None:
        """As at 53456a20: GetGenerator compares the values that EnumerateFieldValues gives with the members
        of Events. The parsing looks GetGenerator up in the module, and falls with it."""

        def getGenerator(stream: IStreamReader[str], events: Events) -> Iterator[Any]:
            def getEventNames() -> Iterator[_EventName]:
                values: Any = EnumerateFieldValues(events)

                for event in values:
                    match event:
                        case Events.Start: yield "start"
                        case Events.End: yield "end"

                        case _: pass

            event: Events|None = None

            for item in iterparse(stream.AsReader(), events = tuple(getEventNames())):
                if (event := TryConvertFromString(Events, item[0], lambda name, value: name is not None and name.lower() == value.lower())) is not None: yield CreateDualResult(item[1], event)

        for bench, name in ((TestTheGeneratorGivesTheEventsAskedFor, "test_each_event_asked_for_is_given_in_the_order_of_the_document"),
                            (TestAReaderParsesItsStream, "test_an_open_stream_is_parsed_whole"), (TestAReaderParsesItsStream, "test_a_closed_stream_is_opened_then_parsed")):
            with self.subTest(bench = name): _assertFalls(self, bench, name, mock.patch.object(XML, "GetGenerator", getGenerator))
    def test_the_parsing_benches_fall_when_parse_is_not_implemented(self) -> None:
        """As at 1c4a6c0e: DataReader does not implement Parse, whose call runs the body of the abstract
        method of IDataReader."""

        def parse(self: Any) -> Any: return None

        for name in ("test_an_open_stream_is_parsed_whole", "test_a_closed_stream_is_opened_then_parsed", "test_a_stream_that_cannot_be_opened_is_not_parsed"):
            with self.subTest(bench = name): _assertFalls(self, TestAReaderParsesItsStream, name, mock.patch.object(Serialization.DataReader, "Parse", parse))
    def test_the_open_stream_bench_falls_when_an_open_memory_stream_opens_again(self) -> None:
        """As at 1c4a6c0e: Open of MemoryTextStream replaces its StringIO with an empty one, which the
        TryParse of 53456a20 then parses."""

        def reopen(self: Any) -> bool:
            setattr(self, "_MemoryTextStream__stream", StringIO(newline=''))

            return True

        _assertFalls(self, TestAReaderParsesItsStream, "test_an_open_stream_is_parsed_whole", mock.patch.object(MemoryTextStream, "Open", reopen))

if __name__ == '__main__': unittest.main()