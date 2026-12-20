from dataclasses import dataclass
from enum import Enum
from math import isfinite


@dataclass
class RunLimits:
    timeout_seconds: float
    max_output_bytes: int

    def __post_init__(self) -> None:
        if not isfinite(self.timeout_seconds) or self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be finite and greater than zero")
        if type(self.max_output_bytes) is not int:
            raise TypeError("max_output_bytes must be an integer")
        if self.max_output_bytes <= 0:
            raise ValueError("max_output_bytes must be greater than zero")


class RunStatus(Enum):
    EXITED = "exited"
    TIMEOUT = "timeout"
    OUTPUT_LIMIT = "output_limit"
    SYSTEM_ERROR = "system_error"
    MEMORY_LIMIT = "memory_limit"


@dataclass
class RunResult:
    status: RunStatus
    exit_code: int | None
    stdout: str
    stderr: str
    wall_time_ms: float
    peak_memory_kb: int | None
    diagnostic: str | None
    stdout_bytes: bytes | None = None

