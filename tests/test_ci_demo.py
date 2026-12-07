from test_calculator import get_letter_grade


def test_top_grade_boundary():
    assert get_letter_grade(95) == ("A-", "3.67")
