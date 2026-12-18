from lanx.judge.checkers.exact import ExactChecker


def test_exact_checker_accepts_identical_output():
    result = ExactChecker().check(expected=b'5\n', actual=b'5\n')
    assert result.matches is True
    assert result.diagnostic is None


def test_exact_checker_rejects_missing_newline():
    result = ExactChecker().check(expected=b'5\n', actual=b'5')
    assert result.matches is False
    assert result.diagnostic is not None
