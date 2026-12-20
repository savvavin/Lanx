from lanx.domain.models import JudgeResult, Problem, Submission, Verdict
from lanx.judge.contracts import Checker, Runner
from lanx.judge.runners.models import RunLimits, RunStatus
from time import perf_counter
from dataclasses import replace


_MAX_SOURCE_BYTES = 64 * 1024
_MAX_TEST_CASES = 20
_ATTEMPT_TIMEOUT_SECONDS = 120.0


_RUN_FAILURE_VERDICTS = {
    RunStatus.TIMEOUT: Verdict.TL,
    RunStatus.OUTPUT_LIMIT: Verdict.OL,
    RunStatus.SYSTEM_ERROR: Verdict.SE,
    RunStatus.MEMORY_LIMIT: Verdict.ML
}


class Judge:
    def __init__(self, runner: Runner, checker: Checker) -> None:
        self._runner = runner
        self._checker = checker


    def evaluate(self, problem: Problem, submission: Submission, limits: RunLimits) -> JudgeResult:
        attempt_deadline = perf_counter() + _ATTEMPT_TIMEOUT_SECONDS
        if not problem.test_cases or len(problem.test_cases) > _MAX_TEST_CASES:
            return JudgeResult(
                verdict=Verdict.SE,
                failed_test_number=None,
                passed_tests=0,
                max_wall_time_ms=None
            )
        try:
            with submission.script_path.open('rb') as source_file:
                source = source_file.read(_MAX_SOURCE_BYTES + 1)
        except OSError:
            return JudgeResult(
                verdict=Verdict.SE,
                failed_test_number=None,
                passed_tests=0,
                max_wall_time_ms=None
            )
        if len(source) > _MAX_SOURCE_BYTES:
            return JudgeResult(
                verdict=Verdict.SE,
                failed_test_number=None,
                passed_tests=0,
                max_wall_time_ms=None
            )
        try:
            compile(source, str(submission.script_path), 'exec', dont_inherit=True)
        except SyntaxError:
            return JudgeResult(
                verdict=Verdict.CE,
                failed_test_number=None,
                passed_tests=0,
                max_wall_time_ms=None
            )
        passed_tests = 0
        max_wall_time_ms = None
        ordered_tests = sorted(problem.test_cases, key=lambda test: test.number)
        for test in ordered_tests:
            remaining_seconds = attempt_deadline - perf_counter()
            if remaining_seconds <= 0:
                return JudgeResult(verdict=Verdict.SE, failed_test_number=None, passed_tests=passed_tests, max_wall_time_ms=max_wall_time_ms)
            test_timeout = min(limits.timeout_seconds, remaining_seconds)
            test_limits = replace(limits, timeout_seconds=test_timeout)
            run_result = self._runner.run(submission.script_path, test.stdin, test_limits)
            if max_wall_time_ms is None or run_result.wall_time_ms > max_wall_time_ms:
                max_wall_time_ms = run_result.wall_time_ms
            if run_result.status == RunStatus.TIMEOUT and test_timeout < limits.timeout_seconds:
                return JudgeResult(verdict=Verdict.SE, failed_test_number=None, passed_tests=passed_tests, max_wall_time_ms=max_wall_time_ms)
            if run_result.status == RunStatus.EXITED and run_result.exit_code == 0 and run_result.stdout_bytes is not None:
                current_check = self._checker.check(test.expected_stdout.encode('utf-8'), run_result.stdout_bytes)
                if current_check.matches == False:
                    return JudgeResult(
                        verdict=Verdict.WA,
                        failed_test_number=test.number,
                        passed_tests=passed_tests,
                        max_wall_time_ms=max_wall_time_ms
                    )
                else:
                    passed_tests += 1
            else:
                if run_result.status == RunStatus.EXITED and run_result.exit_code is not None and run_result.exit_code != 0:
                    result_verdict = Verdict.RE
                else:
                    result_verdict = _RUN_FAILURE_VERDICTS.get(run_result.status, Verdict.SE)
                return JudgeResult(
                    verdict=result_verdict,
                    failed_test_number=test.number,
                    passed_tests=passed_tests,
                    max_wall_time_ms=max_wall_time_ms
                )
        return JudgeResult(
            verdict=Verdict.OK,
            failed_test_number=None,
            passed_tests=passed_tests,
            max_wall_time_ms=max_wall_time_ms
        )
