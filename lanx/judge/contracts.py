from typing import Protocol
from pathlib import Path
from lanx.judge.runners.models import RunResult, RunLimits
from lanx.judge.checkers.models import CheckResult


class Checker(Protocol):
    def check(self, expected: bytes, actual: bytes) -> CheckResult:
        ...


class Runner(Protocol):
    def run(self, script_path: Path, stdin: str, limits: RunLimits) -> RunResult:
        ...
