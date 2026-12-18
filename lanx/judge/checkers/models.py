from dataclasses import dataclass


@dataclass(frozen=True)
class CheckResult:
    matches: bool
    diagnostic: str | None
