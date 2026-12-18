from lanx.judge.checkers.models import CheckResult


class ExactChecker:
    def check(self, expected: bytes, actual: bytes) -> CheckResult:
        if expected == actual:
            return CheckResult(matches=True, diagnostic=None)
        else:
            return CheckResult(matches=False, diagnostic='output differs')
