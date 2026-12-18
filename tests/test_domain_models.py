from dataclasses import FrozenInstanceError
import pytest
from lanx.domain import models


def test_problem_keeps_test_cases_immutable():
    test = models.TestCase(number=1, stdin='2 3\n', expected_stdout='5\n')
    problem = models.Problem(title='Sum of two numbers', test_cases=(test,))
    with pytest.raises(FrozenInstanceError):
        test.expected_stdout = '6\n'
    with pytest.raises(FrozenInstanceError):
        problem.test_cases = ()
