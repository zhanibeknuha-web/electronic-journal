import pytest
from app import app
from models import db
from models.models import User, Student, Teacher, Subject, Grade
from test_calculator import calculate_student_journal_stats, get_letter_grade
from types import SimpleNamespace

@pytest.fixture
def client():
    app.config.update(TESTING=True)
    with app.app_context():
        assert db.engine.url.database in (None, ":memory:")
        db.drop_all()
        db.create_all()
        yield app.test_client()
        db.session.remove()
        assert db.engine.url.database in (None, ":memory:")
        db.drop_all()

def _grade(kind, value, week=None):
    return SimpleNamespace(control_type=kind, grade=value, week_number=week)

def _teacher_records():
    user = User(username="teacher", email="teacher@example.kz", role="teacher")
    user.set_password("secret")
    db.session.add(user)
    db.session.flush()
    teacher = Teacher(user_id=user.id, full_name="Test Teacher", department="IT")
    db.session.add(teacher)
    db.session.flush()
    subject = Subject(name="Regression", teacher_id=teacher.id)
    student_user = User(username="student", email="student@example.kz", role="student")
    student_user.set_password("secret")
    db.session.add_all([subject, student_user])
    db.session.flush()
    student = Student(user_id=student_user.id, full_name="Test Student", group_name="T-1")
    db.session.add(student)
    db.session.commit()
    return user, teacher, subject, student

def _as_teacher(client, user_id):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_role"] = "teacher"

@pytest.mark.smoke
# 1. Негізгі бет пен тірі серверді тексеру
def test_smoke_home_redirects_to_login(client):
    response = client.get("/")
    assert response.status_code == 302 and response.headers["Location"].endswith("/login")

# 2. Кіру беті мен бос форма валидациясы
def test_login_page_and_empty_submission(client):
    assert client.get("/login").status_code == 200
    assert client.post("/login", data={"username": "", "password": ""}).status_code == 200

# 3. Қорғалған басқару тақтасы авторизациясыз ашылмауы тиіс
def test_dashboard_requires_login(client):
    assert client.get("/dashboard").status_code == 302

# 4. Мұғалім маршруты рөлді тексереді
def test_teacher_dashboard_requires_teacher(client):
    assert client.get("/teacher/dashboard").status_code == 302
    with client.session_transaction() as session:
        session["user_id"] = 4
        session["user_role"] = "student"
    assert client.get("/teacher/dashboard").status_code == 302

# 5. Әкімші маршруты авторизацияны талап етеді
def test_admin_students_requires_login(client):
    assert client.get("/admin/students").status_code == 302

# 6. Баға синхрондау API авторизацияны талап етеді
def test_grade_poll_requires_login(client):
    assert client.get("/api/grades/poll").status_code == 302

# 7. Логин дұрыс дерекпен сессия орнатады
def test_valid_login_sets_teacher_session(client):
    with app.app_context():
        user = User(username="teacher", email="teacher@example.kz", role="teacher")
        user.set_password("secret")
        db.session.add(user)
        db.session.commit()
    response = client.post("/login", data={"username": "teacher", "password": "secret"})
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert session["user_role"] == "teacher"

# 8. Бос журнал, апта аралықтары, салмақталған рейтинг және әріптік шкала
def test_grade_calculator_empty_weekly_and_boundaries():
    empty = calculate_student_journal_stats([])
    assert empty["total"] == 0 and len(empty["weeks"]) == 15
    grades = [_grade("Апталық", 80, 1), _grade("Апталық", 100, 8), _grade("РК1", 90), _grade("РК2", 80), _grade("Сессия", 90)]
    stats = calculate_student_journal_stats(grades)
    assert stats["tk1_avg"] == 80 and stats["r1"] == 84
    assert stats["tk2_avg"] == 100 and stats["r2"] == 92
    assert stats["rdop"] == 88 and stats["total"] == 88.8
    assert get_letter_grade(95) == ("A", "4.0") and get_letter_grade(0) == ("—", "—")

# 9. Мұғалім бағаны жаза алады, диапазоннан тыс балл қабылданбауы тиіс
def test_grade_api_saves_valid_grade_and_rejects_out_of_range(client):
    with app.app_context():
        user, teacher, subject, student = _teacher_records()
        ids = (user.id, subject.id, student.id)
    _as_teacher(client, ids[0])
    valid = client.post("/teacher/api/grade/save", json={"student_id": ids[2], "subject_id": ids[1], "field_type": "w1", "grade": 88})
    assert valid.status_code == 200 and valid.json["status"] == "success"
    bad = client.post("/teacher/api/grade/save", json={"student_id": ids[2], "subject_id": ids[1], "field_type": "w2", "grade": 101})
    assert bad.status_code == 400
    with app.app_context():
        assert Grade.query.filter_by(student_id=ids[2], subject_id=ids[1]).count() == 1

# 10. Белгісіз журнал өрісін API қабылдамауы керек
def test_grade_api_rejects_unknown_field_type(client):
    with app.app_context():
        user, teacher, subject, student = _teacher_records()
        ids = (user.id, subject.id, student.id)
    _as_teacher(client, ids[0])
    response = client.post("/teacher/api/grade/save", json={"student_id": ids[2], "subject_id": ids[1], "field_type": "unknown", "grade": 80})
    assert response.status_code == 400

