from pathlib import Path

import pytest

from lanx.domain.models import Problem, TestCase as Case, Submission, Verdict
from lanx.judge.checkers.exact import ExactChecker
from lanx.judge.engine import Judge
from lanx.judge.runners.models import RunLimits, RunResult, RunStatus


class NeverCalledChecker:
    def check(self, expected, actual):
        raise AssertionError("checker must not run after a failed execution")


class FixedResultRunner:
    def __init__(self):
        self.inputs = []
        self.timeouts = []
        self.status = RunStatus.EXITED
        self.exit_code = 0


    def run(self, script_path, stdin, limits):
        self.inputs.append(stdin)
        self.timeouts.append(limits.timeout_seconds)
        return RunResult(
            status=self.status,
            exit_code=self.exit_code,
            stdout='5\n',
            stderr='',
            wall_time_ms=12.0,
            peak_memory_kb=None,
            diagnostic=None,
            stdout_bytes=b'5\n'
        )


def test_judge_accepts_single_passing_case():
    test = Case(number=1, stdin='2 3\n', expected_stdout='5\n')
    problem = Problem(title='Sum of two numbers', test_cases=(test,))
    submission = Submission(Path('examples/sum_two_numbers.py'))
    judge = Judge(FixedResultRunner(), ExactChecker())
    result = judge.evaluate(problem, submission, RunLimits(2, 1024))
    assert result.verdict == Verdict.OK
    assert result.failed_test_number is None
    assert result.passed_tests == 1
    assert result.max_wall_time_ms == 12.0


def test_judge_stops_at_first_wrong_answer():
    test1 = Case(number=1, stdin='2 3\n', expected_stdout='5\n')
    test2 = Case(number=2, stdin='4 5\n', expected_stdout='9\n')
    test3 = Case(number=3, stdin='9 9\n', expected_stdout='18\n')
    problem = Problem(title='Sum of two numbers', test_cases=(test3, test1, test2))
    submission = Submission(Path('examples/sum_two_numbers.py'))
    runner = FixedResultRunner()
    judge = Judge(runner, ExactChecker())
    result = judge.evaluate(problem, submission, RunLimits(2, 1024))
    assert result.verdict == Verdict.WA
    assert result.failed_test_number == 2
    assert result.passed_tests == 1
    assert runner.inputs == ['2 3\n', '4 5\n']


@pytest.mark.parametrize("status, exit_code, expected_verdict", [
    (RunStatus.TIMEOUT, -9, Verdict.TL),
    (RunStatus.OUTPUT_LIMIT, -9, Verdict.OL),
    (RunStatus.EXITED, 1, Verdict.RE),
    (RunStatus.SYSTEM_ERROR, None, Verdict.SE),
    (RunStatus.MEMORY_LIMIT, 137, Verdict.ML)
])
def test_judge_classifies_failed_run(status, exit_code, expected_verdict):
    test = Case(number=1, stdin='2 3\n', expected_stdout='5\n')
    problem = Problem(title='Sum of two numbers', test_cases=(test,))
    submission = Submission(Path('examples/sum_two_numbers.py'))
    runner = FixedResultRunner()
    runner.status = status
    runner.exit_code = exit_code
    checker = NeverCalledChecker()
    judge = Judge(runner, checker)
    result = judge.evaluate(problem, submission, RunLimits(2, 1024))
    assert result.verdict == expected_verdict
    assert result.failed_test_number == 1
    assert result.passed_tests == 0


def test_judge_rejects_syntax_error_before_running(tmp_path):
    script_path = tmp_path / "broken.py"
    script_text = 'if True\n pass\n'
    script_path.write_text(script_text, encoding='utf-8')
    problem = Problem(title='Broken script', test_cases=(Case(number=1, stdin='', expected_stdout=''),))
    submission = Submission(script_path)
    runner = FixedResultRunner()
    judge = Judge(runner, ExactChecker())
    result = judge.evaluate(problem, submission, RunLimits(2, 1024))
    assert result.verdict == Verdict.CE
    assert result.failed_test_number is None
    assert result.passed_tests == 0
    assert result.max_wall_time_ms is None
    assert runner.inputs == []


def test_judge_rejects_empty_test_set():
    problem = Problem(title='No tests', test_cases=())
    submission = Submission(Path('examples/sum_two_numbers.py'))
    runner = FixedResultRunner()
    judge = Judge(runner, ExactChecker())
    result = judge.evaluate(problem, submission, RunLimits(2, 1024))
    assert result.verdict == Verdict.SE
    assert result.passed_tests == 0
    assert runner.inputs == []


@pytest.mark.parametrize(
    'count, expected_verdict, expected_calls',
    [(20, Verdict.OK, 20), (21, Verdict.SE, 0)]
)
def test_judge_limits_test_count(count, expected_verdict, expected_calls):
    cases = []
    for num in range(1, count + 1):
        cases.append(Case(number=num, stdin='2 3\n', expected_stdout='5\n'))
    problem = Problem(title='Multiple cases', test_cases=tuple(cases))
    submission = Submission(Path('examples/sum_two_numbers.py'))
    runner = FixedResultRunner()
    judge = Judge(runner, ExactChecker())
    result = judge.evaluate(problem, submission, RunLimits(2, 1024))
    assert result.verdict == expected_verdict
    assert len(runner.inputs) == expected_calls


@pytest.mark.parametrize(
    'now, expected_timeout, expected_verdict',
    [(101.0, 2.0, Verdict.TL), (219.5, 0.5, Verdict.SE)]
)
def test_judge_distinguished_attempt_timeout(monkeypatch, now, expected_timeout, expected_verdict):
    ticks = iter([100.0, now])
    monkeypatch.setattr('lanx.judge.engine.perf_counter', lambda: next(ticks, now))
    test = Case(number=1, stdin='2 3\n', expected_stdout='5\n')
    problem = Problem(title='Test distinguish', test_cases=(test,))
    submission = Submission(Path('examples/sum_two_numbers.py'))
    runner = FixedResultRunner()
    runner.status = RunStatus.TIMEOUT
    runner.exit_code = None
    judge = Judge(runner, NeverCalledChecker())
    result = judge.evaluate(problem, submission, RunLimits(2, 1024))
    assert result.verdict == expected_verdict
    assert runner.timeouts == [expected_timeout]
