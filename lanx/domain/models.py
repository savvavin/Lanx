from dataclasses import dataclass
from pathlib import Path
from enum import Enum


@dataclass(frozen=True)
class TestCase:
    number: int
    stdin: str
    expected_stdout: str


@dataclass(frozen=True)
class Problem:
    title: str
    test_cases: tuple[TestCase, ...]


@dataclass(frozen=True)
class Submission:
    script_path: Path


class Verdict(Enum):
    OK = 'OK'
    WA = 'WA'
    TL = 'TL'
    RE = 'RE'
    CE = 'CE'
    OL = 'OL'
    SE = 'SE'
    ML = 'ML'


@dataclass(frozen=True)
class JudgeResult:
    verdict: Verdict
    failed_test_number: int | None
    passed_tests: int
    max_wall_time_ms: float | None
