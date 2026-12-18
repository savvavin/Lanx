from lanx.judge.checkers.models import CheckResult


class TokenChecker:
    def check(self, expected: bytes, actual: bytes) -> CheckResult:
        expected_tokens = expected.decode('utf-8').split()
        try:
            actual_tokens = actual.decode('utf-8').split()
        except UnicodeDecodeError:
            return CheckResult(matches=False, diagnostic='output is not valid UTF-8')

        if expected_tokens == actual_tokens:
            return CheckResult(matches=True, diagnostic=None)
        else:
            return CheckResult(matches=False, diagnostic='output tokens differ')
