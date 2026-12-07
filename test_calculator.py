"""Электрондық журналдың бағалау көрсеткіштерін есептеу."""
from typing import Iterable, Any


def get_letter_grade(score):
    """0–100 шкаласын әріптік бағаға және GPA мәніне түрлендіреді."""
    if score is None or score <= 0:
        return '—', '—'
    scale = [
        (95, 'A', '4.0'), (90, 'A-', '3.67'), (85, 'B+', '3.33'),
        (80, 'B', '3.0'), (75, 'B-', '2.67'), (70, 'C+', '2.33'),
        (65, 'C', '2.0'), (60, 'C-', '1.67'), (55, 'D+', '1.33'),
        (50, 'D', '1.0'), (25, 'FX', '0.0'), (0, 'F', '0.0'),
    ]
    for threshold, letter, gpa in scale:
        if score >= threshold:
            return letter, gpa
    return 'F', '0.0'


def calculate_student_journal_stats(grades_list: Iterable[Any]) -> dict:
    """15 апта, РК және емтихан нәтижелерінен журнал рейтингтерін есептейді.

    Р1/Р2 = 60% апталық орташа + 40% аралық бақылау.
    Рдоп = екі рейтингтің орташа мәні; қорытынды = 60% Рдоп + 40% емтихан.
    """
    weeks = {i: None for i in range(1, 16)}
    rk1 = rk2 = exam = None
    for grade in grades_list:
        if grade.control_type == 'Апталық' and grade.week_number and 1 <= grade.week_number <= 15:
            weeks[grade.week_number] = round(grade.grade, 1)
        elif grade.control_type == 'РК1':
            rk1 = round(grade.grade, 1)
        elif grade.control_type == 'РК2':
            rk2 = round(grade.grade, 1)
        elif grade.control_type in ('Сессия', 'Емтихан'):
            exam = round(grade.grade, 1)

    first = [weeks[i] for i in range(1, 8) if weeks[i] is not None]
    tk1_avg = round(sum(first) / len(first), 1) if first else 0.0
    if tk1_avg > 0 and rk1 is not None:
        r1 = round(0.6 * tk1_avg + 0.4 * rk1, 1)
    else:
        r1 = rk1 if rk1 is not None else (tk1_avg if tk1_avg > 0 else 0.0)

    second = [weeks[i] for i in range(8, 16) if weeks[i] is not None]
    tk2_avg = round(sum(second) / len(second), 1) if second else 0.0
    if tk2_avg > 0 and rk2 is not None:
        r2 = round(0.6 * tk2_avg + 0.4 * rk2, 1)
    else:
        r2 = rk2 if rk2 is not None else (tk2_avg if tk2_avg > 0 else 0.0)

    present_ratings = [rating for rating in (r1, r2) if rating > 0]
    rdop = round(sum(present_ratings) / len(present_ratings), 1) if present_ratings else 0.0
    total = round(0.6 * rdop + 0.4 * exam, 1) if rdop > 0 and exam is not None else 0.0
    letter, gpa = get_letter_grade(total)
    return {
        'weeks': weeks, 'tk1_avg': tk1_avg, 'rk1': rk1, 'r1': r1,
        'tk2_avg': tk2_avg, 'rk2': rk2, 'r2': r2, 'rdop': rdop,
        'exam': exam, 'total': total, 'letter': letter, 'gpa': gpa,
    }
