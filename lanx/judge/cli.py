import json
from pathlib import Path
import argparse

from lanx.domain.models import Problem, Submission, TestCase
from lanx.judge.checkers.token import TokenChecker
from lanx.judge.engine import Judge
from lanx.judge.runners.local import LocalRunner
from lanx.judge.runners.models import RunLimits
from lanx.judge.runners.docker import DockerRunner


def load_problem(path: Path) -> Problem:
    problem_text = path.read_text(encoding='utf-8')
    data = json.loads(problem_text)
    tests = []
    for entry in data['test_cases']:
        current_test = TestCase(
            number=entry['number'],
            stdin=entry['stdin'],
            expected_stdout=entry['expected_stdout']
        )
        tests.append(current_test)
    return Problem(title=data['title'], test_cases=tuple(tests))


def main():
    parser = argparse.ArgumentParser(description="Check local Python solution")
    parser.add_argument("problem", type=Path)
    parser.add_argument("solution", type=Path)
    parser.add_argument('--runner', choices=('local', 'docker'), default='local')
    args = parser.parse_args()
    try:
        problem = load_problem(args.problem)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(f'cannot load problem: {error}')
    submission = Submission(script_path=args.solution)
    if args.runner == 'docker':
        runner = DockerRunner()
    else:
        runner = LocalRunner()
    judge = Judge(runner=runner, checker=TokenChecker())
    limits = RunLimits(2, 1024 * 1024)
    result = judge.evaluate(problem, submission, limits)
    print(f'verdict={result.verdict.value}')
    print(f'passed_tests={result.passed_tests}')
    print(f'failed_test_number={result.failed_test_number}')
    print(f'max_wall_time_ms={result.max_wall_time_ms}')


if __name__ == "__main__":
    main()
