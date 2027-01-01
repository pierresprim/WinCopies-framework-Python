"""
Unit tests for the safe parameter of the loops of WinCopies.Collections.Loop and of
WinCopies.Collections.Iteration.Traversal.

The parameter had no bench. Its forms are documented on each loop (c24750fa, c9b30e00). False lets
the first exception propagate at once. True catches each Exception, goes on, and raises them once the
iteration is over, the exception alone or an ExceptionGroup of them all. A method does the same, and
is called once the iteration is over with whether an exception was caught, and with True when an
exception that is not caught interrupts the iteration. An IExceptionGroupBuilderProvider does the same
as a method, through its Finalize method, except that the exceptions are collected by the builder it
creates, which decides how they are raised (47ca786e). The event managers rely on the last form
(Enumeration 9.3).

Each bench runs on the seven loops that take the parameter, over the items 0 to 3, with an action
that raises on the items it is told to.
"""

import copy
import pickle
import unittest

from collections.abc import Callable, Iterable, Sequence
from contextlib import ExitStack
from typing import cast, Any
from unittest import mock

import WinCopies.Collections.Iteration.Traversal as Traversal
import WinCopies.Collections.Loop as Loop

from WinCopies import Abstract
from WinCopies.Collections.Iteration.Traversal import IExceptionGroupBuilderProvider
from WinCopies.Collections.Util import CreateSequence
from WinCopies.Typing.Collection import ReadOnlyArray
from WinCopies.Typing.Delegate import Method
from WinCopies.Typing.Extensions import IExceptionGroupBuilder, ExceptionGroupBuilder, ExceptionGroupBuilderBase

type _Safe = bool|IExceptionGroupBuilderProvider|Method[bool]
type _Loop = Callable[[Sequence[int], Method[int], _Safe], object]
type _Outcome = tuple[str, object]

_ITEMS: ReadOnlyArray[int] = (0, 1, 2, 3)

class _Interruption(BaseException):
    """Stands for KeyboardInterrupt or SystemExit, which the runner of the benches handles itself."""

def _outcome(call: Callable[[], object]) -> _Outcome:
    """Runs a call and returns how it ended. A rebuilt defect may raise where the code raises nothing:
    the benches assert on the outcome, so that they fall on their assertions rather than on an error."""

    try: return ("returned", call())
    except (Exception, _Interruption) as exception: return ("raised", exception)

def _while(items: Sequence[int], action: Method[int], safe: _Safe) -> object:
    position: list[int] = [0]

    def condition() -> bool:
        return position[0] < len(items)
    def act() -> None:
        item: int = items[position[0]]

        position[0] += 1

        action(item)

    return Loop.While(condition, act, safe)
def _until(items: Sequence[int], action: Method[int], safe: _Safe) -> object:
    position: list[int] = [0]

    def condition() -> bool:
        return position[0] >= len(items)
    def act() -> None:
        item: int = items[position[0]]

        position[0] += 1

        action(item)

    return Loop.Until(condition, act, safe)
def _forEachItemUntil(loop: Callable[[Sequence[int], Callable[[int], bool], _Safe], object]) -> _Loop:
    def run(items: Sequence[int], action: Method[int], safe: _Safe) -> object:
        def predicate(item: int) -> bool:
            action(item)

            return False

        return loop(items, predicate, safe)

    return run
def _forEachItem(items: Sequence[int], action: Method[int], safe: _Safe) -> object:
    def predicate(item: int) -> bool:
        action(item)

        return True

    return Loop.ForEachItem(items, predicate, safe)

# The loops that take the safe parameter, named once.
_LOOPS: ReadOnlyArray[tuple[str, _Loop]] = (
    ("While", _while),
    ("Until", _until),
    ("ForEachItemUntil", _forEachItemUntil(Loop.ForEachItemUntil)),
    ("Iteration.Traversal.ForEachItemUntil", _forEachItemUntil(Traversal.ForEachItemUntil)),
    ("ForEachItem", _forEachItem),
    ("TryDoForEachItem", Loop.TryDoForEachItem),
    ("DoForEachItem", Loop.DoForEachItem))

class _Action:
    """Records the items it is given, and raises on those it is told to."""

    def __init__(self, failures: dict[int, BaseException]) -> None:
        self.__failures: dict[int, BaseException] = failures
        self.__items: list[int] = []

    def __call__(self, item: int) -> None:
        self.__items.append(item)

        failure: BaseException|None = self.__failures.get(item)

        if failure is not None: raise failure

    def GetItems(self) -> ReadOnlyArray[int]:
        return tuple(self.__items)

class _Thrown(Exception):
    """What the builder of the benches raises: the exceptions it collected, as it received them."""

    def __init__(self, exceptions: ReadOnlyArray[object]) -> None:
        super().__init__(exceptions)

        self.exceptions: ReadOnlyArray[object] = exceptions

class _Builder(ExceptionGroupBuilder):
    """Records when it is asked to raise, and raises _Thrown with what it collected."""

    def __init__(self, steps: list[tuple[str, object]]) -> None:
        super().__init__()

        self.__steps: list[tuple[str, object]] = steps

    def TryThrow(self) -> None:
        group: ExceptionGroup[Exception]|None = self.Build()
        exceptions: ReadOnlyArray[object] = () if group is None else tuple(group.exceptions)

        self.__steps.append(("TryThrow", exceptions))

        if group is not None: raise _Thrown(exceptions)

class _Provider(Abstract, IExceptionGroupBuilderProvider):
    """Records each step the loop takes with it."""

    def __init__(self) -> None:
        super().__init__()

        self.steps: list[tuple[str, object]] = []

    def CreateExceptionGroupBuilder(self) -> IExceptionGroupBuilder:
        self.steps.append(("CreateExceptionGroupBuilder", None))

        return _Builder(self.steps)

    def Finalize(self, errored: bool) -> None:
        self.steps.append(("Finalize", errored))

class _LoopBench(unittest.TestCase):
    def _run(self, loop: _Loop, failures: dict[int, BaseException], safe: _Safe) -> tuple[_Outcome, ReadOnlyArray[int]]:
        action: _Action = _Action(failures)

        return _outcome(lambda: loop(_ITEMS, action, safe)), action.GetItems()

    def _assertRaised(self, outcome: _Outcome, exception: BaseException) -> None:
        self.assertEqual(outcome[0], "raised", "the loop was expected to raise")
        self.assertIs(outcome[1], exception, f"the loop raised {outcome[1]!r} rather than {exception!r}")

class TestTheSafeModesOfTheLoops(_LoopBench):
    """False, True and a method, as their documentation states them (c24750fa)."""

    def test_false_lets_the_first_failure_propagate_at_once(self) -> None:
        for name, loop in _LOOPS:
            with self.subTest(loop = name):
                failure: ValueError = ValueError(1)
                outcome, items = self._run(loop, {1: failure, 3: TypeError(3)}, False)

                self._assertRaised(outcome, failure)
                self.assertEqual(items, (0, 1), "the loop went on after the failure")

    def test_true_goes_on_and_raises_a_single_failure_alone(self) -> None:
        for name, loop in _LOOPS:
            with self.subTest(loop = name):
                failure: ValueError = ValueError(1)
                outcome, items = self._run(loop, {1: failure}, True)

                self._assertRaised(outcome, failure)
                self.assertEqual(items, _ITEMS, "the loop stopped at the failure")

    def test_true_goes_on_and_raises_several_failures_in_an_exception_group(self) -> None:
        for name, loop in _LOOPS:
            with self.subTest(loop = name):
                first: ValueError = ValueError(1)
                last: TypeError = TypeError(3)
                outcome, items = self._run(loop, {1: first, 3: last}, True)

                self.assertEqual(items, _ITEMS, "the loop stopped at a failure")
                self.assertEqual(outcome[0], "raised")
                self.assertIs(type(outcome[1]), ExceptionGroup)
                self.assertEqual(cast(ExceptionGroup[Exception], outcome[1]).exceptions, (first, last))

    def test_the_group_of_several_failures_can_be_copied_and_pickled(self) -> None:
        """b068a9d4 built the group by ExceptionGroup[T](…), which kept the type parameter in
        __orig_class__, and pickle could not find it again; d8543a35 builds it without the subscript
        (Enumeration 9.5)."""

        def pickled(group: object) -> object:
            return pickle.loads(pickle.dumps(group))

        duplicates: ReadOnlyArray[tuple[str, Callable[[object], object]]] = (("copy", copy.copy), ("pickle", pickled))

        for name, loop in _LOOPS:
            for by, duplicate in duplicates:
                with self.subTest(loop = name, by = by):
                    outcome: _Outcome = self._run(loop, {1: ValueError(1), 3: TypeError(3)}, True)[0]

                    self.assertIs(type(outcome[1]), ExceptionGroup)

                    duplicated: _Outcome = _outcome(lambda: duplicate(outcome[1]))

                    self.assertEqual(duplicated[0], "returned", f"the group could not be duplicated: {duplicated[1]!r}")
                    self.assertEqual([(type(member), str(member)) for member in cast(ExceptionGroup[Exception], duplicated[1]).exceptions], [(ValueError, "1"), (TypeError, "3")])

    def test_an_interruption_propagates_at_once_in_safe_mode(self) -> None:
        for name, loop in _LOOPS:
            with self.subTest(loop = name):
                interruption: _Interruption = _Interruption()
                outcome, items = self._run(loop, {1: interruption, 3: ValueError(3)}, True)

                self._assertRaised(outcome, interruption)
                self.assertEqual(items, (0, 1), "the loop went on after the interruption")

    def test_a_method_is_called_once_with_whether_an_exception_was_caught(self) -> None:
        cases: ReadOnlyArray[tuple[str, dict[int, BaseException], int|None, list[bool]]] = (("no failure", {}, None, [False]),
                                                                                         ("a failure", {1: ValueError(1)}, 1, [True]),
                                                                                         ("an interruption", {1: _Interruption()}, 1, [True]))

        for name, loop in _LOOPS:
            for case, failures, raised, received in cases:
                with self.subTest(loop = name, case = case):
                    calls: list[bool] = []
                    outcome, items = self._run(loop, failures, calls.append)

                    self.assertEqual(calls, received, "the method was not called once, with whether an exception was caught")

                    if raised is None: self.assertEqual(outcome[0], "returned")
                    else: self._assertRaised(outcome, failures[raised])

                    self.assertEqual(items, (0, 1) if case == "an interruption" else _ITEMS)

class TestAProviderChoosesTheBuilderAndTheEnd(_LoopBench):
    """An IExceptionGroupBuilderProvider (47ca786e): the loop creates one builder for the iteration, when it
    catches the first Exception, pushes into it each Exception it catches, calls Finalize once the iteration
    is over, then lets the builder raise. On an interruption, Finalize is called with True, and the
    interruption propagates as it is: the builder, if there is one, is not asked to raise."""

    def test_without_failure_the_provider_only_finalizes(self) -> None:
        """A builder that would collect nothing is not created: most iterations catch no exception, and creating
        the builder was a third of the cost of a safe loop over one item."""

        for name, loop in _LOOPS:
            with self.subTest(loop = name):
                provider: _Provider = _Provider()
                outcome, items = self._run(loop, {}, provider)

                self.assertEqual(outcome[0], "returned")
                self.assertEqual(items, _ITEMS)
                self.assertEqual(provider.steps, [("Finalize", False)])

    def test_the_failures_go_to_the_builder_which_raises_them_after_the_end(self) -> None:
        for name, loop in _LOOPS:
            with self.subTest(loop = name):
                provider: _Provider = _Provider()
                first: ValueError = ValueError(1)
                last: TypeError = TypeError(3)
                outcome, items = self._run(loop, {1: first, 3: last}, provider)

                self.assertEqual(items, _ITEMS, "the loop stopped at a failure")
                self.assertEqual(provider.steps, [("CreateExceptionGroupBuilder", None), ("Finalize", True), ("TryThrow", (first, last))])
                self.assertEqual(outcome[0], "raised")
                self.assertIs(type(outcome[1]), _Thrown, f"the loop raised {outcome[1]!r} rather than what the builder raises")

    def test_an_interruption_ends_the_iteration_and_propagates(self) -> None:
        for name, loop in _LOOPS:
            with self.subTest(loop = name):
                provider: _Provider = _Provider()
                interruption: _Interruption = _Interruption()
                outcome, items = self._run(loop, {1: interruption, 3: ValueError(3)}, provider)

                self._assertRaised(outcome, interruption)
                self.assertEqual(items, (0, 1))
                self.assertEqual(provider.steps, [("Finalize", True)])

    def test_an_interruption_after_a_failure_propagates_without_it(self) -> None:
        for name, loop in _LOOPS:
            with self.subTest(loop = name):
                provider: _Provider = _Provider()
                interruption: _Interruption = _Interruption()
                outcome, items = self._run(loop, {0: ValueError(0), 1: interruption}, provider)

                self._assertRaised(outcome, interruption)
                self.assertEqual(items, (0, 1))
                self.assertEqual(provider.steps, [("CreateExceptionGroupBuilder", None), ("Finalize", True)])

def _runBench(bench: type[unittest.TestCase], name: str) -> unittest.TestResult:
    result: unittest.TestResult = unittest.TestResult()

    bench(name).run(result)

    return result

def _rebuilt(stopsAtTheFirstFailure: bool = False, endsOnAnInterruption: bool = True, usesTheProvider: bool = True, raisesBeforeTheEnd: bool = False, createsAtOnce: bool = False, createsAtEachFailure: bool = False) -> Callable[[Any, Any], Any]:
    """A __ProcessSafe with one of its guarantees taken away."""

    def processSafe(func: Any, finalizer: Any) -> Any:
        provider: bool = isinstance(finalizer, IExceptionGroupBuilderProvider)
        create: Any = finalizer.CreateExceptionGroupBuilder if provider and usesTheProvider else ExceptionGroupBuilder
        exceptions: Any = create() if createsAtOnce else None
        end: Any = finalizer.Finalize if provider else finalizer

        def onError(exception: Exception) -> None:
            nonlocal exceptions

            if stopsAtTheFirstFailure: raise exception

            if exceptions is None or createsAtEachFailure: exceptions = create()

            exceptions.Push(exception)
        def throw() -> None:
            if exceptions is not None: exceptions.TryThrow()

        try: result: Any = func(onError)
        except BaseException:
            if endsOnAnInterruption and end is not None: end(True)

            raise

        if raisesBeforeTheEnd: throw()

        if end is not None: end(exceptions is not None and exceptions.HasItems())

        throw()

        return result

    return processSafe

class TestTheLoopBenchesCanFail(unittest.TestCase):
    """Each bench above, run against a __ProcessSafe that breaks one of its guarantees: green on the
    intact tree, red on the rebuilt one, and red on its assertions rather than on an error."""

    def __assertFalls(self, bench: type[unittest.TestCase], name: str, processSafe: Callable[[Any, Any], Any]) -> None:
        self.assertTrue(_runBench(bench, name).wasSuccessful(), f"{name} is expected to pass on the intact tree")

        with ExitStack() as stack:
            members: dict[str, Any] = {"__ProcessSafe": processSafe}

            stack.enter_context(mock.patch.multiple(Traversal, **members))

            broken: unittest.TestResult = _runBench(bench, name)

        self.assertFalse(broken.wasSuccessful(), f"{name} did not fall on the rebuilt defect")
        self.assertEqual(broken.errors, [], f"{name} fell on an error rather than on its assertions")

    def test_the_benches_that_go_on_fall_when_the_loop_stops_at_the_first_failure(self) -> None:
        """As in the review of 92d6099d, where the safe mode of ForEachItemUntil() stopped at the first
        exception (Enumeration 9.2 §3.2)."""

        for bench, name in ((TestTheSafeModesOfTheLoops, "test_true_goes_on_and_raises_a_single_failure_alone"),
                            (TestTheSafeModesOfTheLoops, "test_true_goes_on_and_raises_several_failures_in_an_exception_group"),
                            (TestAProviderChoosesTheBuilderAndTheEnd, "test_the_failures_go_to_the_builder_which_raises_them_after_the_end")):
            with self.subTest(bench = name): self.__assertFalls(bench, name, _rebuilt(stopsAtTheFirstFailure = True))

    def test_the_interruption_benches_fall_when_the_end_runs_only_on_a_normal_exit(self) -> None:
        """As before the review of 92d6099d (Enumeration 9.2 §3.3)."""

        for bench, name in ((TestTheSafeModesOfTheLoops, "test_a_method_is_called_once_with_whether_an_exception_was_caught"),
                            (TestAProviderChoosesTheBuilderAndTheEnd, "test_an_interruption_ends_the_iteration_and_propagates"),
                            (TestAProviderChoosesTheBuilderAndTheEnd, "test_an_interruption_after_a_failure_propagates_without_it")):
            with self.subTest(bench = name): self.__assertFalls(bench, name, _rebuilt(endsOnAnInterruption = False))

    def test_the_provider_benches_fall_when_the_builder_of_the_provider_is_ignored(self) -> None:
        self.__assertFalls(TestAProviderChoosesTheBuilderAndTheEnd, "test_the_failures_go_to_the_builder_which_raises_them_after_the_end", _rebuilt(usesTheProvider = False))

    def test_the_provider_benches_fall_when_the_builder_is_created_at_once(self) -> None:
        """As until 9619b0eb."""

        for name in ("test_without_failure_the_provider_only_finalizes", "test_an_interruption_ends_the_iteration_and_propagates"):
            with self.subTest(bench = name): self.__assertFalls(TestAProviderChoosesTheBuilderAndTheEnd, name, _rebuilt(createsAtOnce = True))

    def test_the_benches_of_several_failures_fall_when_each_failure_creates_a_builder(self) -> None:
        """What __ProcessSafe would do if the loop received its first delegate, rather than reading the current one."""

        for bench, name in ((TestTheSafeModesOfTheLoops, "test_true_goes_on_and_raises_several_failures_in_an_exception_group"),
                            (TestAProviderChoosesTheBuilderAndTheEnd, "test_the_failures_go_to_the_builder_which_raises_them_after_the_end")):
            with self.subTest(bench = name): self.__assertFalls(bench, name, _rebuilt(createsAtEachFailure = True))

    def test_the_provider_bench_falls_when_the_builder_raises_before_the_end(self) -> None:
        self.__assertFalls(TestAProviderChoosesTheBuilderAndTheEnd, "test_the_failures_go_to_the_builder_which_raises_them_after_the_end", _rebuilt(raisesBeforeTheEnd = True))


    def test_the_copy_bench_falls_when_the_group_is_subscripted_by_a_type_parameter(self) -> None:
        """As from b068a9d4 to d8543a35."""

        def subscripted[T: Exception](self: Any, items: Iterable[T]) -> Any: return ExceptionGroup[T]("Multiple exceptions occurred.", CreateSequence(items))

        bench: str = "test_the_group_of_several_failures_can_be_copied_and_pickled"

        self.assertTrue(_runBench(TestTheSafeModesOfTheLoops, bench).wasSuccessful(), f"{bench} is expected to pass on the intact tree")

        with mock.patch.multiple(ExceptionGroupBuilderBase, _CreateList = subscripted): broken: unittest.TestResult = _runBench(TestTheSafeModesOfTheLoops, bench)

        self.assertFalse(broken.wasSuccessful(), f"{bench} did not fall on the rebuilt defect")
        self.assertEqual(broken.errors, [], f"{bench} fell on an error rather than on its assertions")
if __name__ == "__main__": unittest.main()