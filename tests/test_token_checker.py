from lanx.judge.checkers.token import TokenChecker


def test_token_checker_accepts_different_whitespace():
    result = TokenChecker().check(expected=b'5 6\n', actual=b' 5\t6 ')
    assert result.matches is True
    assert result.diagnostic is None


def test_token_checker_rejects_reordered_tokens():
    result = TokenChecker().check(expected=b'5 6\n', actual=b'6 5\n')
    assert result.matches is False
    assert result.diagnostic is not None


def test_token_checker_rejects_invalid_utf8():
    result = TokenChecker().check(expected=b'5\n', actual=b'\xff')
    assert result.matches is False
    assert result.diagnostic is not None
