"""
Unit tests for the SQLite driver (WinCopies.Data.SQLite), on in-memory databases: the enumerations given to a
query.

sqlite3 refuses the members of the enumerations of the framework, which hold an integer or a string without being
one. The driver gives it their values instead. Reading does not convert the values back.
"""

import sqlite3
import unittest

from collections.abc import Callable
from contextlib import ExitStack
from enum import Enum
from typing import Any
from unittest import mock

import WinCopies.Data.SQLite.Query as Query

from WinCopies.Collections.Abstraction.Mapping import CreateDictionary
from WinCopies.Collections.Linked.Singly import MakeCountableEnumerableQueue
from WinCopies.Data import Column, Operator
from WinCopies.Data.Abstract import IDataBase, ITable
from WinCopies.Data.Factory import IFieldFactory
from WinCopies.Data.Field import FieldAttributes, IntegerMode, TextMode
from WinCopies.Data.Parameter import CreateFieldParameterFromValue
from WinCopies.Data.Set.Extensions import MakeColumnParameterSet, MakeConjunctionSet
from WinCopies.Data.SQLite import Connection
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Enum import IntEnum, IntFlag, StrEnum, UnorderedIntEnum
from WinCopies.Typing.Pairing import CreateDualResult

class _Kind(UnorderedIntEnum):
    First = 1
    Second = 2
class _Level(IntEnum):
    Low = 1
    High = 2
class _Options(IntFlag):
    Left = 1
    Right = 2
class _Name(StrEnum):
    Short = "s"
    Long = "l"
class _Plain(Enum):
    One = 1
    Two = 2

_MEMBERS: ReadOnlyArray[tuple[str, str, Any, Any]] = (
    ("UnorderedIntEnum", "Number", _Kind.First, _Kind.Second),
    ("IntEnum", "Number", _Level.Low, _Level.High),
    ("IntFlag", "Number", _Options.Left, _Options.Left|_Options.Right),
    ("StrEnum", "Text", _Name.Short, _Name.Long),
    ("enum.Enum", "Number", _Plain.One, _Plain.Two))
"""Each kind of enumeration, with the column that holds it and two of its members."""

def _createTable(testCase: unittest.TestCase) -> ITable:
    """A table of a number and a text, in a database of its own, closed at the end of the bench."""

    connection: Connection = Connection(":memory:")

    connection.Open()
    testCase.addCleanup(connection.Dispose)

    fields: IFieldFactory = connection.GetFactoryProvider().GetFieldFactory()
    dataBase: IDataBase = connection.GetCursor()

    return dataBase.CreateTable("Items", (fields.CreateInteger("Number", FieldAttributes.Nullable, IntegerMode.Long), fields.CreateText("Text", FieldAttributes.Nullable, TextMode.Text)),
                                (connection.GetFactoryProvider().GetIndexFactory().GetUnicityIndex("Unique", ("Number", "Text")),))

def _select(table: ITable, column: str, value: Any) -> ReadOnlyArray[Any]:
    """The values of a column in the rows where it equals the given value."""

    query: Any = table.GetQueryFactory().GetSelectionQuery(MakeColumnParameterSet(Column(column)), MakeConjunctionSet(CreateDualResult(Column(column), CreateFieldParameterFromValue(Operator.IsEqual, value))))

    with query.Execute().GetIterationContext() as rows: return tuple(row[0] for row in rows)

def _outcome(func: Callable[[], Any]) -> Any:
    """What a function returns, or the type of the error of sqlite3 that it raises, so that a refused value makes a bench fail rather than raise."""

    try: return func()
    except sqlite3.Error as e: return type(e)

def _run(bench: type[unittest.TestCase], name: str) -> unittest.TestResult:
    """Runs a bench into a result of its own."""

    result: unittest.TestResult = unittest.TestResult()

    bench(name).run(result)

    return result

class TestTheEnumerationsGivenToAQuery(unittest.TestCase):
    """A member of an enumeration is stored and sought as its value, whatever its kind and the query."""

    def test_an_inserted_member_is_found_by_the_member_and_by_its_value(self) -> None:
        for kind, column, first, second in _MEMBERS:
            with self.subTest(enumeration = kind):
                table: ITable = _createTable(self)

                for member in (first, second): self.assertIsNot(_outcome(table.GetQueryFactory().GetInsertionQuery(CreateDictionary({column: member})).Execute), sqlite3.ProgrammingError)

                self.assertEqual(_outcome(lambda: _select(table, column, second)), (second.value,))
                self.assertEqual(_outcome(lambda: _select(table, column, first.value)), (first.value,))

    def test_the_members_of_a_multiple_insertion_are_stored_as_their_values(self) -> None:
        for kind, column, first, second in _MEMBERS:
            with self.subTest(enumeration = kind):
                table: ITable = _createTable(self)

                self.assertIsNot(_outcome(table.GetQueryFactory().GetMultiInsertionQuery(MakeCountableEnumerableQueue(column), ((first,), (second,))).Execute), sqlite3.ProgrammingError)

                for member in (first, second): self.assertEqual(_outcome(lambda: _select(table, column, member.value)), (member.value,))

    def test_the_indices_of_a_table_are_read(self) -> None:
        """The query of GetIndices compares to an enumeration, and raised for every table. Only a table with one
        index is read here: the parsing of several ones is D-160."""

        self.assertEqual(_outcome(lambda: tuple(index.GetName() for index in _createTable(self).GetIndices().AsIterable())), ("sqlite_autoindex_Items_1",))

class TestTheseBenchesCanFail(unittest.TestCase):
    def test_the_benches_fall_when_the_members_are_given_as_they_are(self) -> None:
        """As at f609bc03."""

        def getArguments(values: Any) -> list[object]: return list(values)

        for name in ("test_an_inserted_member_is_found_by_the_member_and_by_its_value", "test_the_members_of_a_multiple_insertion_are_stored_as_their_values", "test_the_indices_of_a_table_are_read"):
            with self.subTest(bench = name):
                self.assertTrue(_run(TestTheEnumerationsGivenToAQuery, name).wasSuccessful())

                with ExitStack() as stack:
                    stack.enter_context(mock.patch.object(Query, "GetArguments", getArguments))

                    broken: unittest.TestResult = _run(TestTheEnumerationsGivenToAQuery, name)

                self.assertEqual(broken.errors, [])
                self.assertGreater(len(broken.failures), 0)

if __name__ == '__main__': unittest.main()